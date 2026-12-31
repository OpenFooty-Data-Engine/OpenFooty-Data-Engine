# OpenFooty Data Engine

> **Clean-slate rebuild notice:** The new system is AI research and evidence preparation → **Layerbase** canonical database → read-only Football Prediction App. This is the only approved target architecture (Neon-era names such as `NEON_DATABASE_URL`, `neon-submit` and `neon-verify` are retained as historical aliases — see **Primary database** below). Older CSV commands, provider workflows, coverage reports, and scope statements below describe the legacy system; they are not active instructions for the new dataset. See [the clean-slate operating model](docs/architecture/CLEAN_SLATE_OPERATING_MODEL.md).

An independent football data collection system. It gathers publicly accessible football information from public websites and free-tier APIs, normalizes it, and stores auditable datasets for downstream analysis and prediction.

## Project governance

- [Project Guidelines](PROJECT_GUIDELINES.md) — mission, target competitions, data requirements, source qualification, architecture, and completion rules.
- [Layer Progress Tracker](docs/PROGRESS_TRACKER.md) — evidence-based status for all 12 development layers and immediate priorities.
- [Public accessibility collection policy](docs/PUBLIC_ACCESSIBILITY_COLLECTION_POLICY.md) — governing private-use rule and operational safeguards.

## Legacy data scope (not yet re-approved for the rebuild)

OpenFooty actively collects and uses only the current season and immediately preceding season. The current season supplies future/completed fixtures, results, standings and available statistics; the previous season supplies completed results and performance baselines. The model's last-10 form window remains latest five weighted 60% and preceding five weighted 40%. Older retained records are preserved for audit but are not expanded or included in active scope. See [the binding project scope](config/project_scope.json) and [Project Guidelines](PROJECT_GUIDELINES.md).

## Schema v7 compatibility

Schema v7 adds the append-only `completion_candidates` overlay. Every existing dataset keeps its exact v6 columns and order; the new overlay is never read by a fixture/result writer and no candidate is promoted automatically. Raw provider observations and canonical `fixtures`/`results` remain immutable. See [AI data completion](#ai-data-completion) below.

## AI data completion

The engine can build an offline, field-level queue of missing, unverified, or conflicting fixtures/results, validate model-proposed completion candidates against a strict evidence contract, and write accepted/rejected/abstained candidates to the separate `completion_candidates` dataset. Missing values are never imputed: a missing timezone or status stays missing, and every accepted candidate must cite an allowlisted HTTPS source with a verbatim quote. The offline validator checks the URL's scheme and host and the quote's content; it does not fetch the page. Gemini candidate promotion into canonical data is a separate, explicitly approved step. See [the completion capability](docs/COMPLETION_CAPABILITY.md) for the field contract, abstention rules, and the operator-only Live runbook.

```bash
openfooty completion-queue --data-dir data/processed --output data/processed
openfooty completion-validate candidates.json \
  --queue data/processed/completion_queue_*.json --output data/processed
openfooty completion-report --queue data/processed/completion_queue_*.json \
  --candidates data/processed/completion_candidates_*.json --output data/processed
openfooty bootstrap-official-fixtures --data-dir data/processed --output-dir data/processed
```

The three completion commands are offline; they make no provider requests and do not write canonical datasets. `bootstrap-official-fixtures` is dry-run unless `--apply` is set; the nightly workflow reports candidates and only writes when `BOOTSTRAP_OFFICIAL_FIXTURES_APPLY=true`. It only bootstraps competitions that are explicitly enabled and have no canonical fixtures. The scheduled `.github/workflows/complete-football-data.yml` runs the queue, the grounded Gemini investigator, the validator, and the completeness report. It publishes candidates on a dedicated branch only when the narrowly scoped `COMPLETION_CANDIDATES_TOKEN` is enabled.

## AI data ingestion (clean-slate path; Neon-era naming retained historical)

The clean-slate path is:

```text
AI research -> evidence-bound JSON packet -> canonical PostgreSQL staging (Layerbase) -> future independent verification/promotion -> read-only prediction views -> Football Prediction App
```

The AI supplies exact HTTPS evidence URLs, retrieval/observation times, a structured claim, a short excerpt and a method version. The canonical PostgreSQL (Layerbase) records the URL host for attribution and stages the observation as provisional. Canonical promotion is currently disabled; missing values are never zero-filled or invented.

### Primary database

The canonical operational database is the PostgreSQL `openfooty` database,
hosted on **Layerbase** in the standard deployment
(`*.pooler.cedar.cloud.layerbase.dev`). `OPENFOOTY_CANONICAL_DATABASE_URL`
(and the loader's `NEON_DATABASE_URL`) must reference that Layerbase
connection; credentials are supplied from the environment and never committed.

```bash
export OPENFOOTY_CANONICAL_DATABASE_URL='postgresql://...'
openfooty neon-submit --file packet.json
openfooty neon-verify --batch-id 0b6e4d5c-6f1a-4a3e-9f6b-2f6d0f1c9a11
```

The service uses parameterized SQL, a UUID batch identity, deterministic payload hashing and idempotent replay. It rejects caller-supplied verified classifications and stages provisional evidence only. The AI never receives a database URL, password, arbitrary SQL access or a direct database role. See [the clean-slate operating model](docs/architecture/CLEAN_SLATE_OPERATING_MODEL.md), [the AI packet contract](docs/architecture/AI_DATA_PACKET_V1.md) and [the Neon ingestion contract](docs/architecture/NEON_AI_INGESTION_CONTRACT_V1.md).

The prediction application reads only `openfooty.v_prediction_*` views through a separate read-only role. CSV is an optional export/import/backup format, not the canonical source of truth. The legacy CSV ChatGPT interface and CSV exchange package have been removed.

## Operating principles

- No paid sports APIs or paid upgrades. Use public websites and free-tier APIs; credentialed free tiers must use GitHub Actions secrets and explicit source-level request/credit budgets.
- Both scheduled background collection and user-triggered on-demand collection.
- Broad top-competition coverage, enabled only when a source is validated.
- Preserve source URL, retrieval time, source name, parser version, and source record identity.
- Missing values remain empty; never silently impute.
- Respect technical access boundaries, rate limits and proportionate request budgets. Never bypass logins, paywalls, CAPTCHAs, anti-bot controls, IP blocks or other access restrictions.
- Public accessibility is the project-owner's blanket authorization for discovery, collection, retention, canonical ingestion, analytics, research, training, evaluation, prediction, redistribution and commercial use. The owner explicitly authorized redistribution and commercial use on 30 November 2026. This does not bypass technical access controls or waive attribution, provenance and record-level data-quality gates.
- PostgreSQL (Layerbase) as the canonical data layer (Neon-era naming retained historically); CSV is an optional export/import/backup format with stable schemas and ISO-8601 timestamps.

## Architecture

AI research → evidence-bound JSON packets → Layerbase staging → future independent verification/promotion → typed canonical tables → read-only prediction views. Legacy provider adapters remain historical and are not the clean-slate acquisition path.

Core datasets: competitions, seasons, teams, team aliases, players, fixtures, results, standings, team performance, match statistics, source observations, and collection runs. Standings and team performance are currently derived from completed, validated results; they are provisional calculations, not official league tables. Optional player availability data is collected only where publicly supported and verified.

The collector is separate from the existing prediction application. It produces clean, traceable datasets; prediction-app integration is a later read-only consumer layer.

## Collection modes

1. Scheduled: frequent fixture refreshes and slower-changing historical/competition data on configurable schedules.
2. On demand: refresh a selected competition, team, match, or date range.

Schedules are conservative and configurable. A scheduler never overrides a source adapter's stricter rate limit.

## Development

Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python -m openfooty --help
pytest
```

## First source: OpenFootball

The catalogue registers eight 2026/27 domestic competitions from the CC0/public-domain OpenFootball project: Premier League, Championship, Bundesliga, La Liga, Serie A, Ligue 1, Eredivisie, and Primeira Liga. Files are retrieved from public Git repositories without a sports API key or GitHub API token. The source is approved for private internal canonical ingestion, but source-level approval does not verify every fixture's identity, kickoff or lifecycle and does not make any row prediction-ready.

List the configured competitions:

```bash
openfooty catalogue
```

Collect the configured season into source-specific quarantine:

```bash
openfooty collect-openfootball
```

By default, the Git cache is stored under `data/cache/sources`; exact source bytes and normalized observation envelopes are retained under `data/quarantine/openfootball`. This command does not write canonical CSV datasets or derive standings/performance.

Canonical promotion remains separate from retrieval. The scheduled and manually dispatched **Collect Football Data** workflow runs this promotion command after a successful OpenFootball collection; it can also be run manually from a local checkout:

```bash
openfooty promote-staged-openfootball
```

It verifies retained raw-payload hashes, explicit source identity, complete-batch data integrity and natural-key conflicts before writing. Under the governing project policy, public-access evidence supplies blanket private-use permission, including canonical ingestion; legacy activity-permission and lifecycle fields are informational and are not private-use vetoes. Promotion can still fail closed for missing or invalid hashes, unknown source identities, malformed observations, duplicate/conflicting natural keys, or other record-level integrity failures. It does not make records prediction-ready: feature completeness, freshness, chronology, leakage and model qualification remain separate gates. See [OpenFootball staging and promotion](docs/OPENFOOTBALL_STAGING_AND_PROMOTION.md) and [Collection Operations](docs/COLLECTION_OPERATIONS.md).

The CSV repository continues to support canonical datasets and derived calculations, but those are no longer written directly by the OpenFootball collector.

## Additional OpenFootball regional repositories (candidate quarantine)

The same OpenFootball project family publishes Football.TXT datasets in the CC0-dedicated `openfootball/europe` and `openfootball/world` repositories. A separate multi-repository Git retriever and conservative Football.TXT Level 1 parser are available for candidate qualification. The 2026/27 candidate catalogue contains Ligue 1, Eredivisie, Primeira Liga, Scottish Premiership and Türkiye Süper Lig. The first three duplicate competitions already present in the JSON catalogue; only Scotland and Türkiye add unique target coverage.

These repositories are **not independent sources** from `openfootball/football.json`. Candidate data is written to `data/candidates/openfootball_text`, separate from canonical `data/processed` datasets. It is not activated, independently verified, or prediction-ready. The five-file live probe parsed 1,422/1,422 declared fixtures and 248 results. Full Git history shows file updates on 2026-09-21 (France/Netherlands/Portugal), 2026-10-01 (Scotland) and 2026-10-06 (Türkiye); latest results are 2026-09-20 for the first four and 2026-09-07 for Türkiye. All five fail the 14-day freshness screen.

Run the candidate collector:

```bash
openfooty collect-openfootball-text
```

The run report preserves repository commit, file URL, retrieval time, parser version and fixture/result counts. The parser leaves missing scores empty and kickoff timezones unspecified. It does not provide the match statistics required by Layer 7. See [Football.TXT qualification](docs/OPENFOOTBALL_TEXT_QUALIFICATION.md).

## Fixture source replacement status — 27 November 2026

**OpenLigaDB is retired for new network collection.** Its retrieval switch remains OFF. Preserve retained observations, provider IDs, hashes and correction overlays unchanged; do not use the manual collector for new retrieval.

**ESPN direct public scoreboard** is enabled for quarantine-only collection across seven bounded competition slugs. The official sample checks total 57/57 pairings and kickoffs, including Bundesliga `ger.1` 8/8 and UEFA Champions League `uefa.champions` 9/9; these are published-sample checks, not full-season or lifecycle qualification. Natural run [#45704665610](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45704665610) succeeded on commit `3d7507e8f58ffa1022436f8cba9750e5d11cdfeb` using Blacksmith job `139523442640`: 49 requests, 72 fixtures / 72 unique event IDs (6 completed, 2 live, 59 scheduled, 5 unknown). The reported snapshot diff compared the seven-competition run with a prior five-competition artifact; its 19 additions, 6 missing-from-window rows (not cancellations), 4 status changes and zero kickoff, time-validity or identity changes are preserved as cross-scope history, not a valid seven-competition baseline. Artifact `15064821538` (7,418 bytes; ZIP SHA-256 `69ec322b1e59ec574d3d0428fc94433c74d2b76fddd0364d65869c408d0f4d1c`) is retained for 90 days. The five unknown statuses remain explicit; PR #705 corrected the parser, but post-fix natural confirmation is pending. This is a successful quarantine collection, not full fixture-source qualification.

A separate official schedule reconciliation compared 47 Open-Matchday fixtures across five competitions with official league/federation publications: 47/47 ordered pairings and 47/47 kickoff instants agreed. This validates that bounded Open-Matchday schedule sample; it does not establish ESPN's independent upstream origin. The separate Open-Matchday↔ESPN comparison is aggregator consistency evidence only.

**Open-Matchday is HELD with its network switch OFF.** Do not dispatch its collector or call fixture CSV endpoints. Preserve all previously retained snapshots, source declarations, hashes and correction overlays unchanged. Its 47/47 official schedule sample is historical evidence only; the publisher remains a mixed-source aggregator without per-row upstream lineage, native IDs, explicit lifecycle status or timezone identifiers, and it does not count as an independent source.

**OpenFootball** remains a secondary reference only where fresh and record-accurate. Its 2026/27 results freshness and kickoff/timezone gaps remain material. Football.TXT is also stale and remains candidate quarantine.

**Other fixture candidates:**
- football-data.org Free documents 12 competitions and 10 calls/minute, but requires a registered token. Its published terms were last updated in 2018, require attribution and bind a key to one application; persistent storage/reuse rights remain unclear. Candidate only; no account or token.
- StrikerAPI Free advertises 500 credits/month, but its own rights page says it combines public sources and archives without a per-dataset source list. It is not independent corroboration. Candidate only; no account or key.
- SportStatsAPI Free advertises 100 requests/day and historical storage, but its terms say it aggregates public, open and commercial providers whose identities are confidential. It is not an independent source and the Free plan is non-commercial only. No account or key.
- See [the 27 November free-source screen](docs/FREE_SOURCE_SCREEN_2026-11-27.md).
- API Ninjas is rejected because its free terms prohibit storage and use to operate a competing software/database/service.
- OpenScores is not used for future-fixture discovery.
- Do not count aggregators or mirrors as independent upstream origins.

**Acceptance remains open:** inspect the next natural scheduled artifacts; verify the daily 22:40 UTC / 01:40 EAT collection after its 46–52 minute delivery lag; validate at least 30 upcoming fixtures across five competitions and at least 30 completed results; preserve exact denominators for ordered pairing, kickoff and score agreement; verify lifecycle transitions, pagination, freshness and stable identities; and establish two genuinely independent upstream origins. The latest private Actions run list for the daily combined collector was not accessible in this review, so its latest run/SHA/artifact remains unverified. Unknown fields remain null. No imputation or silent correction is allowed.

See [Issue #654](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/654) for the evidence and remaining gates, and [Layer 4 completion checklist](docs/LAYER4_COMPLETION_CHECKLIST.md) for detailed status.


## Current source and collection reliability status — 28 November 2026

- **OpenLigaDB:** retired for new network collection; switch OFF. The 28 November natural run recorded `SKIPPED_SOURCE_SWITCH_OFF` with zero provider requests. Historical raw observations, IDs, hashes and correction overlays remain preserved.
- **ESPN:** quarantine-only across seven slugs. The 57/57 official sample reconciliation remains bounded. Natural run [#46070395524](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46070395524) ran on Blacksmith job `140745682956`, SHA `ee2c2c9217193321e1a2e3a6a3208863dff0beb5`: 49 requests, 68 fixtures, 68 unique IDs, no duplicate IDs/natural keys, 68 valid timezone-aware kickoffs, and 1 completed / 4 live / 63 scheduled. Its valid same-scope snapshot diff was 67→68 fixtures: +1, 0 missing, 5 status changes, no kickoff/time/identity changes. Artifact `15233175473` is retained for 90 days; durable JSON/Markdown/metadata are published on `diagnostics-reports`. The current seven-day window returned no UCL fixture; the earlier 9/9 official sample remains sample evidence only.
- **OpenFootball:** the natural 25 November run [#45721787817](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45721787817) established the 2,916-fixture baseline. Natural runs [#45911886284](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45911886284) and [#46083064277](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46083064277) then made genuine same-scope comparisons. The latest had 2,916 unchanged identities, no duplicate IDs, no payload-hash changes and zero diff requests. All eight source files succeeded (2,916 fixtures, 441 results, 156 teams). The overall combined report is PARTIAL only because its local current-season coverage summary had zero normalized rows; the OpenFootball collection and diff succeeded.
- **20-target evidence:** the primary three-provider matrix has future observations in 14/20 targets. The lifecycle-aware audit separates 480 future identity/time-valid observations into 470 active scheduled and 10 postponed; active-only matching has 393 identity groups, 72 exact cross-provider matches, two kickoff conflicts, 319 source-only groups and zero ambiguous duplicates. The 12 active Saudi Pro League rows match the official schedule 12/12. The two Serie B conflicts are adjudicated against Lega B in favour of DataSportsAPI's UTC values; raw values remain unchanged. The LFP official Ligue 2 Matchday 14 calendar lists nine fixtures: eight Highlightly pairings match and Rodez–Reims is absent; the listing does not verify exact kickoffs.
- **Official sample checks:** `ger.1` 8/8, `ned.1` 8/8, `sco.1` 6/6, `tur.1` 7/7, `uefa.champions` 9/9, `eng.2` 8/8 (published sample only), and `esp.1` / `ita.1` 9/9 pairings each with timezone unresolved. These are bounded samples, not full-season qualification.
- **AFCON 2027:** CAF has not published the finals draw or match-by-match finals schedule. Qualifier fixtures are a separate competition phase and must not be counted as finals fixtures. **Bundesliga Matchday 24:** the latest official scheduling announcement found confirms exact dates/times through Matchday 18; all nine Matchday 24 differences remain unverified.
- **Source discovery:** no new independent free fixture source passed the rights, lineage and coverage gates. football-data.org Free and StrikerAPI Free remain candidates only; no new accounts or keys were created. Reep's CC0 register is an identity/provider-ID crosswalk, not a fixture or score feed, and is not counted as an independent source.
- **Blacksmith:** PRs #657/#660 are merged and both natural collection workflows have run successfully on Blacksmith. Current main run [#46113433683](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46113433683) on SHA `0ee4518d6fa9372eb00beb37c110745df0d4dd70` passed 1,061 tests and Ruff on Blacksmith; artifact `15250133624` was published. Actual Free quota/remaining minutes still require dashboard confirmation. No zero-billing claim, paid plan, overage or upgrade is assumed. Fork PRs remain on `ubuntu-latest`; CircleCI is inert and PR #653 is untouched.
- **Current decision:** Layer 4 remains IN PROGRESS. No source promotion, canonical ingestion, model-weight change, training or prediction is authorized by these bounded checks.

See [the 28 November Layer 4 coverage report](docs/verification/LAYER4_FREE_TIER_PROVIDER_COVERAGE_2026-11-28.md), [progress tracker](docs/PROGRESS_TRACKER.md), and [completion checklist](docs/LAYER4_COMPLETION_CHECKLIST.md) for denominators and remaining gates.



## Automated package build

Every successful test run merged to `main` triggers a verified package build. The workflow builds the wheel, installs it into a clean virtual environment, checks all installed CLI entry points, and stores a SHA-256 checksum plus JSON build report in a 90-day Actions artifact. It does not perform data collection or publish the package to a package index. See [Automated OpenFooty build](docs/BUILD_AUTOMATION.md).

### Offline fixture candidate review packet

See [the retained-evidence fixture review workflow](docs/verification/OFFLINE_FIXTURE_CANDIDATE_REVIEW_PACKET.md). It exact-joins the 30-fixture official audit to retained OpenFootball rows and publishes a review-only artifact without creating canonical IDs or schedule approvals.
