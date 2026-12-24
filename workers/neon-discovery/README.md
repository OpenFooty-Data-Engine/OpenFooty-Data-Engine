# OpenFooty independent internet-discovery Worker

This Worker is intended to perform its own public-web search and retrieval on a 15-minute Cron schedule. It does not consume GitHub Actions artifacts, CSV uploads, or discoveries handed over by another collector.

## Current implementation scope

- Reads bounded fixture gaps from Neon using the SECURITY DEFINER function introduced in migration 044.
- Searches the public web directly through DuckDuckGo HTML results.
- Fetches result pages itself, only when the origin matches an active registered OpenFooty source.
- Parses JSON-LD Event/SportsEvent markup and requires the target home/away teams to match before accepting a kickoff timestamp.
- Stages discoveries through `stage_ai_ingestion_batch`; every observation remains provisional.
- Does not write canonical tables or execute any promotion function.
- Logs search, result, page, event-match, staging and error metrics.

This first vertical slice discovers exact kickoff timestamps from registered public sources. It does not yet extract final scores, match/team/player statistics, availability or tactical profiles. Those require their own schema-aware parsers and evidence verification; they must not be treated as completed by this slice.

## Limits and safeguards

Eight target fixtures, eight search queries, twelve page fetches, 350 KB per page, HTTPS only, manual redirects (no redirect following), active registered source origins only, 15-minute Cron. Search-engine blocking or markup changes are reported as zero/failed search metrics; the Worker must never invent fallback data.

## DEV setup

- Hyperdrive binding uses the existing DEV-only verifier connection.
- Apply migration 044 to the DEV branch before deploying.
- Deploy only to the DEV Cloudflare account/Worker.
- Add `DISCOVERY_RUN_TOKEN` only if authenticated manual diagnostics are needed. Cron does not depend on it.
- Do not configure production credentials or deploy to production as part of this change.

## Completion criteria

This Worker is not considered complete until an actual scheduled or authenticated run demonstrates non-zero independent search and page-fetch metrics, at least one evidence-backed candidate staged in Neon, and a subsequent independent verification/promotion path for each supported data perimeter. A staged provisional observation is not canonical data.
