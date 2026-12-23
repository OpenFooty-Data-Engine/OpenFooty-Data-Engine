import postgres from "postgres";

const MAX_BODY_BYTES = 1_000_000;
const MAX_ITEMS = 10;
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const ALLOWED_PERIMETERS = new Set(["fixture", "fixture_schedule", "result", "team_statistic", "player_statistic", "tactical_assessment", "tactical_profile", "availability", "standing_snapshot"]);

function json(data, status = 200) {
  return new Response(JSON.stringify(data), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });
}

async function tokenMatches(candidate, expected) {
  if (typeof candidate !== "string" || !expected) return false;
  const encoder = new TextEncoder();
  const hashes = await Promise.all([candidate, expected].map(value => crypto.subtle.digest("SHA-256", encoder.encode(value))));
  const a = new Uint8Array(hashes[0]), b = new Uint8Array(hashes[1]);
  let diff = 0;
  for (let i = 0; i < a.length; i += 1) diff |= a[i] ^ b[i];
  return diff === 0;
}

function validatePacket(packet) {
  if (!packet || typeof packet !== "object" || Array.isArray(packet)) return "JSON body must be an object";
  if (!UUID_RE.test(packet.batch_id || "")) return "batch_id must be a UUID";
  if (!Array.isArray(packet.items) || packet.items.length < 1 || packet.items.length > MAX_ITEMS) return "items must contain between 1 and 10 entries";
  const seen = new Set();
  for (const [index, item] of packet.items.entries()) {
    if (!item || typeof item !== "object" || Array.isArray(item)) return "items[" + index + "] must be an object";
    for (const key of ["item_key", "perimeter", "natural_key", "candidate_payload", "evidence"]) {
      if (!(key in item)) return "items[" + index + "]." + key + " is required";
    }
    if (typeof item.item_key !== "string" || !item.item_key.trim() || item.item_key.length > 200) return "items[" + index + "].item_key is invalid";
    if (seen.has(item.item_key)) return "item_key values must be unique within a batch";
    seen.add(item.item_key);
    if (!ALLOWED_PERIMETERS.has(item.perimeter)) return "items[" + index + "].perimeter is unsupported";
    if (!item.natural_key || typeof item.natural_key !== "object" || Array.isArray(item.natural_key) || !Object.keys(item.natural_key).length) return "items[" + index + "].natural_key must be a non-empty object";
    if (!item.candidate_payload || typeof item.candidate_payload !== "object" || Array.isArray(item.candidate_payload)) return "items[" + index + "].candidate_payload must be an object";
    const evidence = item.evidence;
    if (!evidence || typeof evidence !== "object" || Array.isArray(evidence)) return "items[" + index + "].evidence must be an object";
    if (!UUID_RE.test(evidence.source_id || "")) return "items[" + index + "].evidence.source_id must be a UUID";
    let sourceUrl;
    try { sourceUrl = new URL(evidence.source_url); } catch { return "items[" + index + "].evidence.source_url must be HTTPS"; }
    if (sourceUrl.protocol !== "https:" || sourceUrl.username || sourceUrl.password) return "items[" + index + "].evidence.source_url must be HTTPS without embedded credentials";
    if (typeof evidence.content !== "string" || evidence.content.trim().length < 20 || evidence.content.length > 20_000) return "items[" + index + "].evidence.content must contain 20-20000 characters";
    if (typeof evidence.method_version !== "string" || !evidence.method_version.trim() || evidence.method_version.length > 200) return "items[" + index + "].evidence.method_version is required";
    if (item.perimeter === "team_statistic") {
      for (const key of ["fixture_key", "team_key", "metric_key"]) {
        if (typeof item.natural_key[key] !== "string" || !item.natural_key[key].trim()) return "items[" + index + "].natural_key." + key + " is required for team statistics";
      }
      const value = String(item.candidate_payload.numeric_value ?? "");
      const claim = evidence.structured_claim;
      if (!/^-?[0-9]+(\\.[0-9]+)?$/.test(value)) return "items[" + index + "].candidate_payload.numeric_value must be numeric";
      if (!claim || typeof claim !== "object" || Array.isArray(claim)) return "items[" + index + "].evidence.structured_claim is required for team statistics";
      if (String(claim.numeric_value ?? "") !== value) return "items[" + index + "].evidence.structured_claim.numeric_value must match candidate_payload.numeric_value";
      if (typeof claim.quote !== "string" || claim.quote.trim().length < 20 || claim.quote.length > 4000 || !claim.quote.includes(value)) return "items[" + index + "].evidence.structured_claim.quote must quote the numeric claim (20-4000 characters)";
    }
  }
  return null;
}

export function createWorker({ connect = connectionString => postgres(connectionString, { max: 1, idle_timeout: 5, connect_timeout: 10, prepare: false }), logger = console } = {}) {
  return {
    async fetch(request, env) {
      const url = new URL(request.url);
      if (request.method === "GET" && url.pathname === "/healthz") return json({ ok: true, service: "openfooty-neon-ingest", mode: "staging-only" });
      if (request.method !== "POST" || url.pathname !== "/v1/ingest/batches") return json({ error: "not_found" }, 404);
      if (!env.OPENFOOTY_INGEST_TOKEN || !env.HYPERDRIVE?.connectionString) return json({ error: "service_not_configured" }, 503);
      const authorization = request.headers.get("authorization") || "";
      const suppliedToken = authorization.startsWith("Bearer ") ? authorization.slice(7) : "";
      if (!(await tokenMatches(suppliedToken, env.OPENFOOTY_INGEST_TOKEN))) return json({ error: "unauthorized" }, 401);
      if (!(request.headers.get("content-type") || "").toLowerCase().startsWith("application/json")) return json({ error: "content_type_must_be_application_json" }, 415);
      if (Number(request.headers.get("content-length") || 0) > MAX_BODY_BYTES) return json({ error: "request_too_large" }, 413);
      const bytes = await request.arrayBuffer();
      if (bytes.byteLength > MAX_BODY_BYTES) return json({ error: "request_too_large" }, 413);
      let packet;
      try { packet = JSON.parse(new TextDecoder().decode(bytes)); } catch { return json({ error: "invalid_json" }, 400); }
      const validationError = validatePacket(packet);
      if (validationError) return json({ error: "invalid_packet", detail: validationError }, 400);
      let sql;
      try {
        sql = connect(env.HYPERDRIVE.connectionString);
        // Bind the item array as a native PostgreSQL JSONB parameter. Do not pre-stringify it:
        // postgres.js sql.json tags the value with the JSONB OID for unambiguous binding.
        const rows = await sql.unsafe("SELECT * FROM openfooty.stage_ai_ingestion_batch($1::uuid, $2::jsonb)", [packet.batch_id, sql.json(packet.items)]);
        const result = rows[0];
        if (!result) return json({ error: "staging_returned_no_result" }, 502);
        return json({ batch_id: result.batch_id, staged_items: result.staged_items, batch_status: result.batch_status, evidence_classification: "provisional", canonical_promotion: false }, 202);
      } catch (error) {
        // Log only allowlisted PostgreSQL metadata and known, static function reasons.
        // Never log SQL text, parameters, request bodies, raw error messages, or secrets.
        const diagnostic = {};
        for (const key of ["code", "severity", "constraint", "schema", "table", "column", "routine"]) {
          if (typeof error?.[key] === "string" && error[key].length <= 200) diagnostic[key] = error[key];
        }
        const safeReasons = new Map([
          ["batch id and JSON array required", "invalid_batch_envelope"],
          ["batch must contain between 1 and 10 items", "invalid_batch_size"],
          ["each item must contain item_key, perimeter, natural_key, candidate_payload and evidence", "invalid_item_contract"],
          ["unsupported perimeter or malformed item", "invalid_perimeter_or_payload"],
          ["evidence requires source_id, HTTPS URL, content (20+ chars), and method_version", "invalid_evidence_requirements"],
          ["unknown or inactive evidence source", "unknown_or_inactive_source"]
        ]);
        diagnostic.reason = safeReasons.get(typeof error?.message === "string" ? error.message : "") || "database_rejected_batch";
        logger.error("openfooty-neon-ingest staging database failure", diagnostic);
        return json({ error: "staging_failed", message: "The batch was not accepted. Check source registration, batch identity, and database availability." }, 502);
      } finally {
        if (sql) { try { await sql.end({ timeout: 1 }); } catch { /* Hyperdrive owns pooled connections. */ } }
      }
    }
  };
}

export default createWorker();
