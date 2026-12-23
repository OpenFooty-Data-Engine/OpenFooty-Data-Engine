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
                        THEN (o.candidate_payload->>'numeric_value')::numeric
                      ELSE NULL
                    END) AS is_attested,
                  (g.observation_id IS NOT NULL) AS is_registered
             FROM openfooty.ingestion_item_observations o
             JOIN openfooty.evidence_records e ON e.evidence_id=o.evidence_id
             JOIN openfooty.sources s ON s.source_id=e.source_id
             JOIN openfooty.ingestion_batch_items i ON i.batch_item_id=o.batch_item_id
             LEFT JOIN openfooty.evidence_fetch_attestations a ON a.evidence_id=o.evidence_id
             LEFT JOIN openfooty.evidence_fetch_retry_state r ON r.evidence_id=o.evidence_id
             LEFT JOIN openfooty.ingestion_candidate_group_evidence g ON g.observation_id=o.observation_id
            WHERE o.perimeter='team_statistic'
              AND o.promotion_status='provisional'
              -- Do not fetch observations outside an explicitly approved competition/season/metric/source scope.
              -- This keeps unrelated provisional records from consuming the bounded fetch queue.
              AND EXISTS (
                  SELECT 1
                    FROM openfooty.source_authority_scopes scope
                   WHERE scope.source_id=e.source_id
                     AND scope.perimeter='team_statistic'
                     AND scope.approval_status='approved'
                     AND scope.competition_key IN ('*',COALESCE(o.natural_key->>'competition_key','*'))
                     AND scope.season_key IN ('*',COALESCE(o.natural_key->>'season_key','*'))
                     AND scope.metric_key IN ('*',COALESCE(o.natural_key->>'metric_key','*'))
                     AND scope.valid_from <= COALESCE(e.observed_at,e.retrieved_at)
                     AND (scope.valid_to IS NULL OR scope.valid_to >= COALESCE(e.observed_at,e.retrieved_at))
              )
              -- Apply the same quote-shape checks as fetchEvidence before spending a network request.
              AND length(btrim(COALESCE(e.structured_claim->>'quote',''))) BETWEEN 20 AND 4000
              AND COALESCE(o.candidate_payload->>'numeric_value','') <> ''
              AND position(
                    (o.candidate_payload->>'numeric_value') in (e.structured_claim->>'quote')
                  ) > 0
              AND (
                  (a.evidence_id IS NULL AND (r.next_attempt_at IS NULL OR r.next_attempt_at<=now()))
                  OR (a.evidence_id IS NOT NULL AND g.observation_id IS NULL)
              )
            ORDER BY o.created_at,o.observation_id
            LIMIT $1`,
          [MAX_OBSERVATIONS_PER_RUN]
        );

        const groupIds = new Set();
        for (const row of pending) {
          summary.examined += 1;
          if (!row.is_attested) {
            try {
              const fetched = await fetchEvidence(row, fetchImpl);
              await sql.unsafe(
                "SELECT openfooty.attest_team_statistic_source_fetch($1::uuid,$2::text,200::smallint,$3::text,$4::text,$5::text)",
                [row.observation_id, fetched.finalUrl, fetched.contentType, fetched.rawResponse, FETCHER_VERSION]
              );
              summary.fetched += 1;
              summary.attested += 1;
            } catch (error) {
              const safeReasons = [
                "source_host_not_registered","redirect_not_followed","source_http_not_200",
                "unsupported_content_type","response_too_large","source_quote_not_found",
                "quote_does_not_contain_candidate_value","redirect_origin_mismatch"
              ];
              const failureCode = safeReasons.includes(error?.message)
                ? error.message
                : "source_fetch_or_database_failed";
              try {
                await sql.unsafe(
                  "SELECT openfooty.record_source_fetch_failure($1::uuid,$2::text)",
                  [row.observation_id, failureCode]
                );
              } catch { /* Keep the fetch failure bounded even if retry-state persistence is unavailable. */ }
              summary.fetch_failed += 1;
              const databaseCode = typeof error?.code === "string" && /^[0-9A-Z]{5}$/.test(error.code)
                ? error.code
                : "unknown";
              logger.warn("openfooty source evidence item deferred", {
                reason: failureCode,
                error_class: typeof error?.name === "string" ? error.name : "unknown",
                database_code: databaseCode
              });
              continue;
            }
          }
          try {
            const registered = await sql.unsafe(
              "SELECT openfooty.register_team_statistic_candidate($1::uuid) AS candidate_group_id",
              [row.observation_id]
            );
            if (registered[0]?.candidate_group_id) {
              groupIds.add(registered[0].candidate_group_id);
              summary.registered += row.is_registered ? 0 : 1;
            }
          } catch {
            logger.warn("openfooty candidate registration deferred", { reason: "candidate_registration_failed" });
          }
        }

        const retryable = await sql.unsafe(
          `SELECT candidate_group_id
             FROM openfooty.ingestion_candidate_groups
            WHERE created_at >= now() - interval '14 days'
              AND (
                  verification_status IN ('collecting','eligible')
                  OR (verification_status='quarantined' AND verified_at < now()-interval '6 hours')
              )
            ORDER BY created_at,candidate_group_id
            LIMIT $1`,
          [MAX_GROUPS_PER_RUN]
        );
        for (const row of retryable) groupIds.add(row.candidate_group_id);

        for (const groupId of groupIds) {
          const result = await sql.unsafe(
            "SELECT * FROM openfooty.promote_verified_team_statistic_candidate_group($1::uuid)",
            [groupId]
          );
          const status = result[0]?.promotion_status;
          if (status === "promoted") summary.promoted += 1;
          else if (status === "unchanged") summary.unchanged += 1;
          else if (status === "conflicted") summary.conflicted += 1;
          else if (status === "quarantined") summary.quarantined += 1;
          else summary.provisional += 1;
        }
      } catch (error) {
        logger.error("openfooty source verifier run failed", {
          code: typeof error?.code === "string" ? error.code : "unknown",
          reason: "database_or_scheduler_failure"
        });
      } finally {
        if (sql) { try { await sql.end({ timeout: 1 }); } catch { /* Hyperdrive owns pooled connections. */ } }
      }
      logger.info("openfooty source verifier run complete", summary);
    },
    async fetch() {
      return new Response("not_found", { status: 404 });
    }
  };
}

export default createVerifierWorker();

                        THEN (o.candidate_payload->>'numeric_value')::numeric
                      ELSE NULL
                    END) AS is_attested,
                  (g.observation_id IS NOT NULL) AS is_registered
             FROM openfooty.ingestion_item_observations o
             JOIN openfooty.evidence_records e ON e.evidence_id=o.evidence_id
             JOIN openfooty.sources s ON s.source_id=e.source_id
             JOIN openfooty.ingestion_batch_items i ON i.batch_item_id=o.batch_item_id
             LEFT JOIN openfooty.evidence_fetch_attestations a ON a.evidence_id=o.evidence_id
             LEFT JOIN openfooty.evidence_fetch_retry_state r ON r.evidence_id=o.evidence_id
             LEFT JOIN openfooty.ingestion_candidate_group_evidence g ON g.observation_id=o.observation_id
            WHERE o.perimeter='team_statistic'
              AND o.promotion_status='provisional'
              -- Do not fetch observations outside an explicitly approved competition/season/metric/source scope.
              -- This keeps unrelated provisional records from consuming the bounded fetch queue.
              AND EXISTS (
                  SELECT 1
                    FROM openfooty.source_authority_scopes scope
                   WHERE scope.source_id=e.source_id
                     AND scope.perimeter='team_statistic'
                     AND scope.approval_status='approved'
                     AND scope.competition_key IN ('*',COALESCE(o.natural_key->>'competition_key','*'))
                     AND scope.season_key IN ('*',COALESCE(o.natural_key->>'season_key','*'))
                     AND scope.metric_key IN ('*',COALESCE(o.natural_key->>'metric_key','*'))
                     AND scope.valid_from <= COALESCE(e.observed_at,e.retrieved_at)
                     AND (scope.valid_to IS NULL OR scope.valid_to >= COALESCE(e.observed_at,e.retrieved_at))
              )
              -- Apply the same quote-shape checks as fetchEvidence before spending a network request.
              AND length(btrim(COALESCE(e.structured_claim->>'quote',''))) BETWEEN 20 AND 4000
              AND COALESCE(o.candidate_payload->>'numeric_value','') <> ''
              AND position(
                    (o.candidate_payload->>'numeric_value') in (e.structured_claim->>'quote')
                  ) > 0
              AND (
                  (a.evidence_id IS NULL AND (r.next_attempt_at IS NULL OR r.next_attempt_at<=now()))
                  OR (a.evidence_id IS NOT NULL AND g.observation_id IS NULL)
              )
            ORDER BY o.created_at,o.observation_id
            LIMIT $1`,
          [MAX_OBSERVATIONS_PER_RUN]
        );

        const groupIds = new Set();
        for (const row of pending) {
          summary.examined += 1;
          if (!row.is_attested) {
            try {
              const fetched = await fetchEvidence(row, fetchImpl);
              await sql.unsafe(
                "SELECT openfooty.attest_team_statistic_source_fetch($1::uuid,$2::text,200::smallint,$3::text,$4::text,$5::text)",
                [row.observation_id, fetched.finalUrl, fetched.contentType, fetched.rawResponse, FETCHER_VERSION]
              );
              summary.fetched += 1;
              summary.attested += 1;
            } catch (error) {
              const safeReasons = [
                "source_host_not_registered","redirect_not_followed","source_http_not_200",
                "unsupported_content_type","response_too_large","source_quote_not_found",
                "quote_does_not_contain_candidate_value","redirect_origin_mismatch"
              ];
              const failureCode = safeReasons.includes(error?.message)
                ? error.message
                : "source_fetch_or_database_failed";
              try {
                await sql.unsafe(
                  "SELECT openfooty.record_source_fetch_failure($1::uuid,$2::text)",
                  [row.observation_id, failureCode]
                );
              } catch { /* Keep the fetch failure bounded even if retry-state persistence is unavailable. */ }
              summary.fetch_failed += 1;
              logger.warn("openfooty source evidence item deferred", { reason: failureCode });
              continue;
            }
          }
          try {
            const registered = await sql.unsafe(
              "SELECT openfooty.register_team_statistic_candidate($1::uuid) AS candidate_group_id",
              [row.observation_id]
            );
            if (registered[0]?.candidate_group_id) {
              groupIds.add(registered[0].candidate_group_id);
              summary.registered += row.is_registered ? 0 : 1;
            }
          } catch {
            logger.warn("openfooty candidate registration deferred", { reason: "candidate_registration_failed" });
          }
        }

        const retryable = await sql.unsafe(
          `SELECT candidate_group_id
             FROM openfooty.ingestion_candidate_groups
            WHERE created_at >= now() - interval '14 days'
              AND (
                  verification_status IN ('collecting','eligible')
                  OR (verification_status='quarantined' AND verified_at < now()-interval '6 hours')
              )
            ORDER BY created_at,candidate_group_id
            LIMIT $1`,
          [MAX_GROUPS_PER_RUN]
        );
        for (const row of retryable) groupIds.add(row.candidate_group_id);

        for (const groupId of groupIds) {
          const result = await sql.unsafe(
            "SELECT * FROM openfooty.promote_verified_team_statistic_candidate_group($1::uuid)",
            [groupId]
          );
          const status = result[0]?.promotion_status;
          if (status === "promoted") summary.promoted += 1;
          else if (status === "unchanged") summary.unchanged += 1;
          else if (status === "conflicted") summary.conflicted += 1;
          else if (status === "quarantined") summary.quarantined += 1;
          else summary.provisional += 1;
        }
      } catch (error) {
        logger.error("openfooty source verifier run failed", {
          code: typeof error?.code === "string" ? error.code : "unknown",
          reason: "database_or_scheduler_failure"
        });
      } finally {
        if (sql) { try { await sql.end({ timeout: 1 }); } catch { /* Hyperdrive owns pooled connections. */ } }
      }
      logger.info("openfooty source verifier run complete", summary);
    },
    async fetch() {
      return new Response("not_found", { status: 404 });
    }
  };
}

export default createVerifierWorker();
