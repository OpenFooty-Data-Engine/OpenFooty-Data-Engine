# StrikerAPI Free-tier qualification

**Status:** implementation prepared; live qualification awaits the repository secret `STRIKERAPI_API_KEY`.

## Scope

The adapter queries the 12 StrikerAPI league enums that overlap the current 20-target registry. It requests a 30-day completed-results window and a 30-day upcoming-fixture window using the documented `list_games` endpoint. Each request costs 2 credits, so the expected initial run is 24 calls / 48 credits before pagination. Pagination is bounded to five pages per league/status query.

## Credential and cost controls

- The API key is read only from the `STRIKERAPI_API_KEY` environment variable.
- Never commit the API key, print it, include it in diagnostics, or pass it as a command-line argument.
- The workflow is manual-dispatch only; no recurring schedule is added.
- A local persisted ledger reserves credits before each request and fails closed before exceeding 500 credits/month or 200 credits/run.
- GitHub Actions cache preserves the monthly ledger between manual runs. The workflow uses a concurrency group to prevent simultaneous budget races. Because Actions cache is not a transactional billing service, the provider's live credit balance remains the final authority; do not run parallel workflows or spend the remaining wallet balance.
- No paid wallet, paid plan or upgrade is enabled.

## Data handling

Each response page is retained byte-for-byte under the qualification artifact with SHA-256, endpoint, request parameters and retrieval time. Normalized rows preserve provider-native game/team IDs, ordered home/away teams, raw status, score, date, original kickoff, parsed UTC kickoff, and null/missingness flags. No values are imputed.

The report is quarantine/qualification evidence only. It does not write canonical fixtures/results, training data or predictions.

## Source limitations already known

StrikerAPI documents fixtures/results as available and lineups/box scores and match events as partial. Possession may be missing for some competitions/seasons. It does not publish record-level upstream lineage or a per-record revision history. Therefore:

- Do not count it as independent corroboration of sources it may aggregate.
- Reconcile ordered pairings, UTC kickoffs and completed scores against official schedules/results.
- Inspect freshness, duplicates, pagination and status semantics by competition.
- Treat match statistics as field-by-field and competition-by-competition coverage, not universal coverage.
- Preserve provider payloads and observed changes; the provider may overwrite records without revision history.

## Live run prerequisites

1. Create a free StrikerAPI account and API key; do not add a payment method or wallet.
2. Add the key to GitHub repository Settings → Secrets and variables → Actions as `STRIKERAPI_API_KEY`.
3. Keep the source switch enabled only for the intended manual qualification run.
4. Run **StrikerAPI free-tier qualification** once and inspect its JSON, Markdown and raw-payload artifact before any further requests.

Official documentation: https://strikerapi.com/docs/list-games, https://strikerapi.com/docs/atlas, https://strikerapi.com/docs/timing-and-rights.
