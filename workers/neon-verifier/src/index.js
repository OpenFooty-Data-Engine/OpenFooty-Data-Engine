import postgres from "postgres";

const MAX_OBSERVATIONS_PER_RUN = 20;
const MAX_GROUPS_PER_RUN = 40;
const MAX_RESPONSE_BYTES = 1_000_000;
const FETCHER_VERSION = "openfooty-source-fetcher-v1";
const SUPPORTED_CONTENT_TYPES = ["text/html", "text/plain", "application/json"];

function safeHttpsUrl(value) {
  try {
    const url = new URL(value);
    if (url.protocol !== "https:" || url.username || url.password || (url.port && url.port !== "443")) return null;
    if (url.hostname === "localhost" || url.hostname.endsWith(".local") || /^\d{1,3}(\.\d{1,3}){3}$/.test(url.hostname)) return null;
    return url;
  } catch {
    return null;
  }
}

function sameRegisteredOrigin(sourceUrl, baseUrl) {
  const requested = safeHttpsUrl(sourceUrl);
  const registered = safeHttpsUrl(baseUrl);
  if (!requested || !registered || requested.origin !== registered.origin) return false;
  const basePath = registered.pathname.endsWith("/") ? registered.pathname : registered.pathname + "/";
  return requested.pathname === registered.pathname || requested.pathname.startsWith(basePath);
}

function normalizeWhitespace(value) {
  return String(value || "").replace(/[\t\n\r ]+/g, " ").trim();
}

function htmlToText(value) {
  return String(value || "")
    .replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, " ")
    .replace(/<style\b[^>]*>[\s\S]*?<\/style>/gi, " ")
    .replace(/<!--[\s\S]*?-->/g, " ")
    .replace(/<[^>]+>/g, " ")
    .replace(/&nbsp;|&#160;/gi, " ")
    .replace(/&amp;/gi, "&")
    .replace(/&quot;/gi, '"')
    .replace(/&#39;|&apos;/gi, "'")
    .replace(/&lt;/gi, "<")
    .replace(/&gt;/gi, ">")
    .replace(/&#(\d+);/g, (_, n) => {
      const point = Number(n);
      return point <= 0x10ffff ? String.fromCodePoint(point) : " ";
    })
    .replace(/&#x([0-9a-f]+);/gi, (_, n) => {
      const point = parseInt(n, 16);
      return point <= 0x10ffff ? String.fromCodePoint(point) : " ";
    });
}

async function readLimited(response, maxBytes) {
  if (!response.body) {
    const bytes = new Uint8Array(await response.arrayBuffer());
    if (bytes.byteLength > maxBytes) throw new Error("response_too_large");
    return new TextDecoder().decode(bytes);
  }
  const reader = response.body.getReader();
  const chunks = [];
  let total = 0;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    total += value.byteLength;
    if (total > maxBytes) {
      await reader.cancel();
      throw new Error("response_too_large");
    }
    chunks.push(value);
  }
  const joined = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    joined.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return new TextDecoder().decode(joined);
}

async function fetchEvidence(row, fetchImpl) {
  if (!sameRegisteredOrigin(row.source_url, row.base_url)) throw new Error("source_host_not_registered");
  const requested = safeHttpsUrl(row.source_url);
  const response = await fetchImpl(requested.toString(), {
    method: "GET",
    redirect: "manual",
    headers: {
      accept: "text/html,application/json,text/plain;q=0.9",
      "user-agent": "OpenFootyEvidenceFetcher/1.0"
    },
    signal: AbortSignal.timeout(15000)
  });
  if (response.status !== 200) throw new Error(response.status >= 300 && response.status < 400 ? "redirect_not_followed" : "source_http_not_200");
  const contentType = (response.headers.get("content-type") || "").split(";")[0].trim().toLowerCase();
  if (!SUPPORTED_CONTENT_TYPES.some(type => contentType === type || (type === "application/json" && contentType.endsWith("+json")))) {
    throw new Error("unsupported_content_type");
  }
  const body = await readLimited(response, MAX_RESPONSE_BYTES);
  const extracted = contentType === "text/html" ? htmlToText(body) : body;
  const quote = normalizeWhitespace(row.structured_claim?.quote);
  const normalizedResponse = normalizeWhitespace(extracted);
  const numericValue = String(row.candidate_payload?.numeric_value ?? "");
  if (quote.length < 20 || quote.length > 4000 || !normalizedResponse.includes(quote)) {
    throw new Error("source_quote_not_found");
  }
  if (!numericValue || !quote.includes(numericValue)) throw new Error("quote_does_not_contain_candidate_value");
  const finalUrl = response.url || requested.toString();
  if (!sameRegisteredOrigin(finalUrl, row.base_url)) throw new Error("redirect_origin_mismatch");
  return { finalUrl, contentType, rawResponse: body };
}

export function createVerifierWorker({
  connect = connectionString => postgres(connectionString, { max: 1, idle_timeout: 5, connect_timeout: 10, prepare: false }),
  fetchImpl = fetch,
  logger = console
} = {}) {
  return {
    async scheduled(_controller, env) {
      if (!env.VERIFIER_DB?.connectionString) {
        logger.error("openfooty-source-verifier not configured");
        return;
      }
      let sql;
      const summary = { examined: 0, fetched: 0, attested: 0, fetch_failed: 0, registered: 0, promoted: 0, unchanged: 0, quarantined: 0, conflicted: 0, provisional: 0 };
      try {
        sql = connect(env.VERIFIER_DB.connectionString);
        const pending = await sql.unsafe(
          `SELECT o.observation_id,o.evidence_id,o.candidate_payload,e.structured_claim,
                  e.source_url,s.base_url,
                  (a.evidence_id IS NOT NULL AND a.attested_numeric_value =
                    CASE
                      WHEN COALESCE(o.candidate_payload->>'numeric_value','') ~ '^-?[0-9]+(\\.[0-9]+)?$'
