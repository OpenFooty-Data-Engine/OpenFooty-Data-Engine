# OpenFooty Universal Bulk Loader

The generic loader accepts normalized, evidence-bound JSON batches from HTTPS
sources. Source-specific adapters must enforce the repository's source switches,
operation permissions, publisher terms, and record-level quality checks. Every
item needs an exact source URL, retrieval time, structured claim and evidence
hash. Data is never fabricated.

## Safety model

- Development branch only: `rebuild-schema-dev` /
  `br-polished-block-biwg82yd`.
- Requires `CONFIRM_BRANCH=br-polished-block-biwg82yd`.
- Reads the database URL from `NEON_DATABASE_URL` (or the existing
  `OPENFOOTY_CANONICAL_DATABASE_URL`); never put credentials in files.
- The canonical database is the PostgreSQL `openfooty` database on **Layerbase**
  in the standard deployment (`*.pooler.cedar.cloud.layerbase.dev`).
- Canonical writes are made only by
  `openfooty.promote_ingestion_batch()`.
- Promotion is opt-in with `--promote`; real commits additionally require
  `--commit`. The default is a full dry run that rolls the transaction back.
- Accepted results and current kickoff schedules are preflighted and skipped.
  Conflicting incoming scores are written to `differences.csv`; existing
  canonical results are never overwritten.
- A promotion outcome other than `promoted` or `unchanged` aborts and rolls
  back the entire batch.
- Team keys are not invented or registered by this loader. Unmatched identity
  work belongs in a reviewed mapping file.
- No paid API, paid runner, or paid library is required.

## Input format

Create a JSON object following the existing
`neon-ai-ingestion-v1` contract. Each item has `item_key`, `perimeter`,
`natural_key`, `payload`, and `evidence`. Example:

```json
{
  "batch_id": "c2c95e31-1e54-5b7c-94a8-60788e5a57f1",
  "submitted_by": "openfooty-universal-loader",
  "items": [{
    "item_key": "fixture-result-001",
    "perimeter": "result",
    "natural_key": {
      "fixture_key": "eng-premier-league:2026-27:home-away-md1",
      "result_basis": "regulation"
    },
    "payload": {"home_score": 2, "away_score": 1},
    "evidence": {
      "source_url": "https://example.org/match/123",
      "retrieved_at": "2026-12-24T10:00:00Z",
      "observed_at": "2026-12-24T09:55:00Z",
      "claim": {"home": "Home FC", "away": "Away FC", "score": "2-1"},
      "excerpt": "Home FC 2-1 Away FC",
      "method_version": "source-adapter-v1",
      "classification": "provisional",
      "confidence": 0.85
    }
  }]
}
```

The example is a schema illustration only; replace it with real researched
data and a real source URL. The evidence hash is generated from the captured
evidence packet when omitted. If the adapter downloaded a file, it should
supply the SHA-256 of the actual downloaded bytes and set
`claim.hash_scope` accordingly.

## Run locally

Install the project and database extra:

```bash
pip install -e ".[database]"
export NEON_DATABASE_URL='postgresql://...'
export CONFIRM_BRANCH='br-polished-block-biwg82yd'
PYTHONPATH=src python loader/openfooty_loader.py --input loader/inbox/batch.json --promote --dry-run
```

Inspect `loader/out/run_report.json`, `skipped.csv` and `differences.csv`.
Only after a clean dry run, commit explicitly:

```bash
PYTHONPATH=src python loader/openfooty_loader.py --input loader/inbox/batch.json --promote --commit
```

## GitHub Actions

The workflow is manual-only at first. Configure repository secret
`NEON_DATABASE_URL` and repository variable `CONFIRM_BRANCH`. Keep the
workflow on dry-run until the first development-branch run has been reviewed.
Do not add a schedule until the owner confirms Phase 4 verification.

## Current implementation boundary

This first loader release consumes normalized JSON. Source-specific Internet
retrieval/parsing belongs in adapters that produce this contract; adapters can
be added without changing the Neon promotion path. The included team map is a
header-only starter because a complete team export has not been attached to
this branch. Unknown team identities must remain unmatched, not guessed.


## Source policy and Phase 1 mapping

The initial pilot uses OpenFootball's football.json dataset for fixtures and
full-time results. Its repository dedicates its data and scripts to the public
domain (CC0-style unrestricted use). The adapter must retain the exact raw JSON
URL, retrieval timestamp and SHA-256 of downloaded bytes.

The original brief names football-data.co.uk as its preferred CSV source.
However, the publisher's current site states that its free datasets are for
private individual use and excludes commercial use and data-training products
using automated bots/scrapers/AI. Because this project is an automated
prediction-data pipeline, this source is not used by the automated loader.
Reassess only if the publisher provides explicit written permission or a
license covering this use.

The team_name_map.csv now contains 156 source-name rows across the eight
configured 2026-27 competitions. The 20 current Premier League teams have
verified existing IDs and keys. Of the 136 names collected for the other
seven competitions, 96 matched an existing canonical team with a key, 31
identify existing teams that still need a lookup key, and 9 remain unmatched.
Only rows marked matched are eligible for fixture reconciliation. The
needs_key and unmatched rows are reported; no team rows or keys are created
by the loader. Proposed keys are review-only and are never registered by the
script.

OpenFootball match data supplies fixtures, dates and scores, not the detailed
team-statistic fields in the original brief. Statistics must come from a
separately permitted source and must not be promoted until the database's
specific source/competition/season/metric authority scope is approved.


## Internet retrieval: free-tier football-data.org

The manual workflow .github/workflows/load-football-data-org.yml runs the
source-specific Internet adapter in loader/football_data_org_loader.py. It
uses the existing free-tier football-data.org credential stored as the
FOOTBALL_DATA_API_TOKEN GitHub secret. It does not call paid endpoints.

The adapter:
- reads the approved competition mapping in config/football_data_org_competitions.json;
- fetches one competition-season match list and, only for missing results,
  fetches individual match-detail records;
- keeps below the published free-plan rate of 10 requests/minute (6.1 seconds
  between requests; maximum 1 list + 8 detail requests per run);
- reconciles teams through the reviewed team_name_map.csv and fixtures through
  season, ordered team pair and date within +/- 1 day;
- reports unmatched identities, ambiguous pairings, schedule differences and
  conflicting accepted scores without overwriting anything;
- stages only missing final regulation scores through the ingestion contract;
- records the exact per-match detail URL and SHA-256 of the actual downloaded
  response bytes; and
- invokes openfooty.promote_ingestion_batch() only when explicitly requested.

The free plan covers up to 12 competitions, has delayed scores and a 10
requests/minute limit. This adapter currently uses eight configured
competitions. It does not provide detailed team-match statistics. The
live database's source_authority_scopes currently approves only yellow_cards
and interceptions for Championship 2026-27 from three specific sources.
This adapter therefore loads results only; it does not bypass the statistics
authority requirement or create new authority scopes. The
football-data.org terms require the attribution text
"Football data provided by the Football-Data.org API" in the app or website.
The source is approved for collection and canonical ingestion, but its current
source-control record excludes training and prediction; ingestion does not
automatically make those rows model-eligible.

## Bounded Football-Data.co.uk historical backfill

The manual workflow .github/workflows/load-football-data-co-uk.yml implements
the brief's CSV path for exact owner-approved league-season scopes. The source
is limited to private, non-commercial research use; no raw-data redistribution
or AI model training is enabled. Its published guidance permits only light
automation (no more than twice weekly), so this workflow has **no schedule**.
The loader combines committed evidence timestamps with GitHub Actions workflow
history and caps collection at two retrieval sessions in any rolling seven-day
window. Do not trigger extra runs or use a daily schedule. Workflow reruns are blocked. Use the GitHub Actions workflow for FDC collection; local dry-runs are not recorded in GitHub workflow history, so do not repeat local downloads within the same rolling-week limit.

Current exact loader scopes are:
- SP2 2526 — Spanish Segunda Division 2025-26
- F2 2526 — French Ligue 2 2025-26
- SC0 2526 — Scottish Premiership 2025-26
- T1 2526 — Turkish Super Lig 2025-26
- E0 2526 — Premier League 2025-26 pilot/idempotency check

The first useful backfill dry run is SP2 2526 because the live readiness audit
shows completed fixtures without accepted results in that season. The E0
2526 plan example is already populated in Neon, so it is not the best first
gap-filling run. The loader uses reviewed map entries plus unique exact canonical-name or
registered-alias matches that already have a lookup key. It emits
team_map_suggestions.csv for review; needs_key and unmatched names are never
used, and fuzzy matching is not performed.

The database's `source_authority_scopes` table is no longer an adapter-level
gate. Mapped metrics are authorized from the source-control
`canonical_ingestion` permission together with an active canonical team-scope
statistic definition in `openfooty.statistic_definitions`. Metrics without an
active team definition (currently `red_cards`) are reported in
`statistics_blocked.csv` and are not submitted. The loader never inserts
authority rows and never writes canonical tables; `openfooty.promote_ingestion_batch()`
remains the only promotion path.

Results and statistics are submitted in separate deterministic batches of at
most 500 items (results first), so a statistics issue cannot roll back a
successful result batch. Each team-statistic item carries the canonical
`team_id` and a `valid_at` equal to the current fixture kickoff; a fixture
without a kickoff has its statistics skipped with
`fixture_kickoff_missing_no_team_statistic_valid_at` rather than submitted.
Kickoff and accepted results are never overwritten.

Because a season can exceed the contract's 500-item batch limit, a real
(non-dry) multi-batch promotion is not globally atomic: if a later batch fails,
earlier batches remain committed. Re-running the same CSV is safe because each
chunk has a deterministic batch id and an idempotent replay reconciles already
committed chunks. Always inspect a dry-run first.

The football-data.org free-tier adapter remains available for current-season
results/schedules, but it does not provide detailed match statistics and its
source-control record excludes training and prediction use. It is not a
replacement for the permitted historical CSV research path.

## First dry run

Configure these GitHub Actions values (never commit credentials):
- Secret NEON_DATABASE_URL: a connection string for Neon branch
  rebuild-schema-dev only.
- Secret FOOTBALL_DATA_API_TOKEN: the existing free-tier API token.
- Variable CONFIRM_BRANCH: br-polished-block-biwg82yd.

Open the manual workflow and run league SP2, season 2526, perimeters
result,fixture_schedule,team_statistic, promote=true, dry_run=true. This
executes the database-owned promotion function and rolls back the complete
transaction. Review loader/out/run_report.txt, run_report.json,
team_map_suggestions.csv, unmatched.csv, differences.csv,
statistics_blocked.csv and proposed_keys.csv before any real commit.
