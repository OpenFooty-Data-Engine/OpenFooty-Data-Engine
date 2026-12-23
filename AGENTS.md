# OpenFooty Data Engine — agent notes

## Commands

- Run tests: `python -m pytest -q`
- Compile changed modules: `python -m py_compile <files>`
- CLI help: `PYTHONPATH=src python -m openfooty.cli --help`
- Completeness: `PYTHONPATH=src python -m openfooty.completeness --data-dir data/processed --output diagnostics`
- Backtest universe: `PYTHONPATH=src python -m openfooty.backtest_universe --data-dir data/processed --output diagnostics`
- ESPN statistics ingest: `PYTHONPATH=src python -m openfooty.espn_statistics_ingestion --artifact <export> --data-dir data/processed --output data/processed`
- Approved provider collection: `PYTHONPATH=src python -m openfooty.cli collect-football-data-org`, `collect-statsbomb-open-data`, `collect-thesportsdb`
- Provider fixture promotion: `PYTHONPATH=src python -m openfooty.cli ingest-provider-fixtures --artifact <export> --data-dir data/processed --output data/processed`
- Forward corpus: `PYTHONPATH=src python -m openfooty.cli build-forward-corpus --now <UTC> ...`
- Readiness table: `PYTHONPATH=src python -m openfooty.cli readiness-report --corpus <corpus.json> --forward <forward.json>`
- Horizon sensitivity: `PYTHONPATH=src python -m openfooty.cli horizon-sensitivity --t7 <corpus.json> --t1 <corpus.json>`
- Serie B historical overlay: `PYTHONPATH=src python -m openfooty.cli reconcile-serie-b-history --football-charts-csv <csv> --espn-crosscheck`
- SOS opponent diagnostic: `PYTHONPATH=src python -m openfooty.cli sos-eligibility-report --team-registry <snapshot> --competition it-serie-b --season it-serie-b:2026-27 --previous-season it-serie-b:2025-26`

## Data safety rules

- ESPN's canonical statistics scope has an owner-approved 55-pair
  allowlist in `config/espn_statistics_canonical_scope.v1.json`, backed by
  immutable records in `config/espn_statistics_canonical_scope.approval.v1.json`.
  The latest approval hash must match the canonical scope before ingestion.
- Scope approval is not model-use approval. `config/source_controls.json`
  explicitly excludes ESPN training and prediction; keep both model-readiness
  flags false and do not insert ESPN rows into prediction eligibility.
- The scope contains pairs beyond the seven currently qualified ESPN collection
  competitions. Collection qualification, approved team identity, exact fixture
  binding, full-match period, provenance, score agreement and conflict checks
  remain mandatory. An allowlisted pair outside qualified collection scope
  remains blocked.
- `config/espn_statistics_canonical_scope.proposed.v1.json` remains a proposal,
  not an approval; `load_scope` rejects it.
- Never write canonical rows from a zero-row or blocked collection report.
- A zero-evaluable backtest universe is `BLOCKED_*`, not success.
- DataSportsAPI is retired and `ENTITLEMENT_BLOCKED`. Cornerflick is enabled
  for scheduled collection; its disclosed upstream lineage is not independent
  corroboration. LiveScoreFootball is an ESPN mirror hold.
- Preserve zero values. `str(value or "")` turns `0` into an empty string;
  `provider_fixture_contract.clean` handles this correctly.

## Verification entry points

- `tests/test_espn_statistics_ingestion.py`
- `tests/test_espn_match_statistics.py`
- `tests/test_espn_match_summaries.py`
- `tests/test_completeness.py`
- `tests/test_backtest_universe.py`
- `tests/test_quarantine_promotion.py`

## Serie B reconstruction (2026-12-19)

- `reconcile-serie-b-history` verifies the pinned Football Charts SHA-256 and
  writes an evidence overlay only. It never writes canonical rows.
- 378 of 390 Football Charts Serie B 2025/26 rows match a canonical fixture and
  all 378 agree on the final score. 179 kickoff conflicts remain; ESPN `ita.2`
  corroborates the Football Charts UTC time for 178 of them. One remains
  unresolved.
- The 12 unmatched rows are post-season play-offs absent from the canonical
  regular-season schedule.
- `sos-eligibility-report` keeps the ten-match requirement unchanged. It reports
  per-opponent shortfalls, missing results, missing kickoff observations and
  identity exclusions.
- The forward registry is missing 2025/26 links for Delfino Pescara, AC Reggiana
  1919, Spezia Calcio and SSC Bari. Do not invent those links or lower thresholds.

## Historical season collection

- The 2025/26 Bundesliga source file uses a bare `score: [home, away]` list for
  12 matches. `OpenFootballAdapter` accepts both that legacy form and the
  `score: {ft, ht}` object form. Do not treat bare-list zero scores as missing.
- Historical collection catalogue:
  `config/openfootball_bundesliga_2025_26.toml`.
- `promote-staged-openfootball --datasets results --reuse-existing-entities`
  keeps an existing result only when its content matches and fails closed on a
  different score. It never rewrites competition metadata.
- The 2025/26 identity proposal was approved on 2026-12-19:
  `diagnostics/BT_02_2025_26_IDENTITY_APPROVAL_DECISION_2026-12-19.json`.
  The approved snapshot is
  `data/identity/openfootball_2025_26_owner_approved_2026-12-19/identity_registry.v1.snapshot.json`.
  The base 2026/27 seed snapshot is unchanged.
- `backtest-universe` defaults to the approved 2025/26 snapshot. A 2026/27
  target may use 2025/26 history; a 2025/26 target uses in-season history only.

## Availability reconstruction (BT-03)

- Policy: `config/availability_reconstruction.v1.json`.
- Results use a declared 3-hour post-kickoff lag; match statistics use 24 hours.
- `observed_retrieval` is the only live-path mode. `reconstructed_kickoff_plus_lag`
  is evaluation-only and is rejected on the live path.
- History rows carry `availability_basis` and `availability_utc`; the as-of
  filter compares `availability_utc`.
- Reconstructed rows must retain `availability_policy_version`,
  `availability_source`, `reconstructed_at_utc`, `original_retrieved_at_utc`
  and `applied_lag_hours`. Missing fields fail closed.

## Backtest corpus (BT-04)

- `openfooty build-backtest-corpus` builds the T-7 corpus from completed fixtures.
- Included count must reconcile with the BT-01 evaluable universe.
- History uses reconstructed availability. The target uses `evaluation_as_of`;
  its raw retrieval timestamp is retained separately.
- Exclusions are explicit and counted. A row is excluded when either team has
  fewer than ten prior completed matches.
- The corpus is not a model fit, probability, or model-skill claim.

## Class-frequency baseline (BT-06)

- `openfooty class-frequency-baseline --corpus <corpus.json>` reports the
  Laplace add-one historical home/draw/away frequencies.
- The 2025/26 holdout starts after 90 earlier results. The 2026/27 holdout uses
  all 306 completed 2025/26 results.
- The report sets `model_predictions` to `NO_MODEL_PREDICTIONS` and does not
  report accuracy, Brier, log loss or calibration.
- A class-frequency baseline is a reference point, not a model-skill claim.

## Forward corpus (BT-05)

- `openfooty build-forward-corpus --now <UTC> ...` selects fixtures in the next
  seven days and writes one content-addressed record per fixture per run date.
- A fixture is ready only when lifecycle, fixture identity, schedule evidence,
  ten-match history and package readiness all pass. Every other fixture carries
  an explicit block reason.
- The 2026-12-19 run has 73 fixtures in the horizon, 49 ready packages and 24
  blocked packages. All 24 blocks are `INSUFFICIENT_HISTORY`, mostly promoted
  teams without ten prior completed matches in the same competition.
- Canonical fixtures, results and statistics are joined on canonical fixture
  identity, not on provider source. A fixture collected from one provider can
  carry verified results or statistics promoted from another provider. Every
  joined row keeps its own provenance and chronology checks.
- No provider request, canonical write, model prediction or package overwrite
  occurs.

## Readiness report (BT-07)

- `openfooty readiness-report --corpus <corpus.json> --forward <forward.json>`
  publishes the backtest and forward tables together.
- The report keeps `model_predictions` as `NO_MODEL_PREDICTIONS` and reports no
  accuracy, Brier, log loss or calibration.
- Statistics coverage remains zero; do not present row counts as verified
  statistics.

## Horizon sensitivity (BT-08)

- The T-1 corpus is written separately from the T-7 corpus. The two are never
  merged and each keeps its own content hash.
- `openfooty horizon-sensitivity --t7 <corpus.json> --t1 <corpus.json>` reports
  shared fixtures, changed row hashes, coverage by season and outcome counts.
- The T-1 corpus uses `as_of = kickoff - 1 day`. It must be generated after the
  retained result retrieval times; otherwise reconstruction fails closed.
- The report keeps `model_predictions` as `NO_MODEL_PREDICTIONS` and claims no
  model skill.

## ESPN statistics identity audit (FR-00)

- `scripts/audit_espn_identity.py` reads the retained ESPN archive, canonical
  identity registry, fixtures and optional forward report. It writes a
  reviewable register only; it never creates links, approvals or canonical rows.
- Exact-name matches are `PROPOSED_EXACT_NAME` review candidates. They are not
  approved aliases, and a scope approval without approved ESPN links promotes
  zero rows.
- The approved statistics scope remains owner-controlled in
  `config/espn_statistics_canonical_scope.v1.json`; the proposal file is not
  loaded by ingestion.

## Canonical source reconciliation and promotion gate (2026-12-19)

- `scripts/regenerate_source_capability_matrix.py` rebuilds
  `docs/source_capability_matrix.v2.json` from `config/source_controls.json`
  plus actual canonical row counts. `implementation.canonical_ingestion` is
  observed output, not an adapter claim.
- `scripts/verify_approved_source_canonical_rows.py` fails when an approved
  source has zero canonical rows after a successful ingestion report, or
  when a required approved statistics source has no canonical rows. The daily
  workflow runs it with `espn,pitchapi,cornerflick`.
- `scripts/compare_forward_corpora.py` compares two forward reports fixture by
  fixture and emits JSON plus Markdown. A rebuild at the same baseline time is
  required for an apples-to-apples comparison.
- The 19 December rebuild kept 49/73 ready and 24/73 blocked; all blockers are
  `INSUFFICIENT_HISTORY`. Do not lower the ten-match threshold to clear them.

## Approved source adapters (2026-12-19)

- `openfooty collect-football-data-org` uses
  `config/football_data_org_competitions.json`, an 18-request cap and a
  6.1-second request gap. It requires `FOOTBALL_DATA_API_TOKEN`.
- `openfooty collect-statsbomb-open-data` reads a pinned commit from
  `config/statsbomb_open_data.json`, normalizes historical matches and derives
  bounded event statistics. It never fetches a mutable branch.
- `openfooty collect-thesportsdb` reads
  `config/thesportsdb_competitions.json` with the free test key (`123`; the old
  key `3` is permanently disabled) and a 20-request cap. The free tier returns
  only a bounded event window, so it never creates a canonical season.
- All three write a provider fixture export. Promote it with
  `openfooty ingest-provider-fixtures --artifact <export> --data-dir data/processed --output data/processed`.
- Promotion matches canonical fixtures by competition, season, normalized team
  names and identity fallback. It never overwrites an existing fixture, result,
  standing or statistic. A missing historical fixture is created only when no
  same-pairing fixture exists nearby.
- A provider observation is reported as `unmatched` or `ambiguous`; it is never
  guessed into canonical storage. Conflicts remain in the report.
- Workflows: `collect-football-data-org.yml`, `collect-statsbomb-open-data.yml`
  and `collect-thesportsdb.yml`. Each keeps raw responses on a private archive
  branch and uploads its export plus ingestion report.
- `canonical_ingestion` in the capability matrix remains observed output.
  `canonical_ingestion_implemented` records that the adapter exists before the
  first scheduled run writes rows.
- Observed 2026-12-19: StatsBomb 101 canonical rows (40 fixtures, 40 results,
  20 statistics, 1 team); TheSportsDB 6 standings rows with 11 retained
  conflicts and 20 unmatched observations. football-data.org awaits its first
  scheduled run.

## Retired provider integrations

- The provider integrations removed from the codebase are permanently retired.
- Do not reintroduce them, request credentials for them, or cite them in status reports.
- Treat any remaining references as stale documentation and remove them rather than repairing them.

## Neon canonical data path (2026-12-20)

- The clean-slate architecture is AI research -> evidence-bound JSON packet ->
  Neon staging -> future independent verification/promotion -> read-only
  prediction views -> app. Do not add a second canonical store or CSV write path.
- `openfooty neon-submit --file packet.json` and `openfooty neon-verify
  --batch-id <uuid>` use `OPENFOOTY_CANONICAL_DATABASE_URL` and
  `src/openfooty/neon_ingestion.py`. The submit path stages provisional
  evidence only and rejects caller-supplied `verified` classifications.
- Canonical promotion is disabled until an independently verified,
  database-owned orchestrator is implemented and tested. Ingestion roles must
  not execute either promotion function or write canonical tables directly.
- The prediction app reads only `openfooty.v_prediction_*` views through
  `OPENFOOTY_APP_READONLY_DATABASE_URL`. It never reads staging or writes.
- The legacy CSV ChatGPT interface, `csv_exchange` package, `chatgpt-data` CLI,
  `csv-export` and `csv-import` commands are removed. Do not reintroduce them.
- CSV remains an optional export/import/backup format only. `CsvStore` and the
  legacy provider adapters are historical; they are not the canonical path.
- Contracts and deployment boundaries: `docs/architecture/`.
