# OpenFooty Data Engine

An independent football data collection system. It gathers publicly accessible football information from public websites and free-tier APIs, normalizes it, and stores auditable datasets for downstream analysis and prediction.

## Project governance

- [Project Guidelines](PROJECT_GUIDELINES.md) — mission, target competitions, data requirements, source qualification, architecture, and completion rules.
- [Layer Progress Tracker](docs/PROGRESS_TRACKER.md) — evidence-based status for all 12 development layers and immediate priorities.
- [Public accessibility collection policy](docs/PUBLIC_ACCESSIBILITY_COLLECTION_POLICY.md) — governing private-use rule and operational safeguards.

## Binding data scope

OpenFooty actively collects and uses only the current season and immediately preceding season. The current season supplies future/completed fixtures, results, standings and available statistics; the previous season supplies completed results and performance baselines. The model's last-10 form window remains latest five weighted 60% and preceding five weighted 40%. Older retained records are preserved for audit but are not expanded or included in active scope. See [the binding project scope](config/project_scope.json) and [Project Guidelines](PROJECT_GUIDELINES.md).

## Operating principles

- No paid sports APIs or paid upgrades. Use public websites and free-tier APIs; credentialed free tiers must use GitHub Actions secrets and explicit source-level request/credit budgets.
- Both scheduled background collection and user-triggered on-demand collection.
- Broad top-competition coverage, enabled only when a source is validated.
- Preserve source URL, retrieval time, source name, parser version, and source record identity.
- Missing values remain empty; never silently impute.
- Respect technical access boundaries, rate limits and proportionate request budgets. Never bypass logins, paywalls, CAPTCHAs, anti-bot controls, IP blocks or other access restrictions.
- Public accessibility is the project-owner's blanket permission assumption for private internal discovery, collection, retention, canonical ingestion, analytics, research, training, evaluation and prediction. This does not establish public redistribution or commercial rights, and it does not waive record-level data-quality gates.
- CSV as the portable data layer: stable schemas, UTF-8, ISO-8601 timestamps, atomic writes, deduplication, and validation.

## Architecture

Public football websites and documented free-tier APIs → source adapters → source-specific fetch policy/rate limiter/cache/raw evidence → parsers → validation/entity resolution → CSV repository.

Core datasets: competitions, seasons, teams, team aliases, fixtures, results, standings, team performance, match statistics, source observations, and collection runs. Standings and team performance are currently derived from completed, validated results; they are provisional calculations, not official league tables. Optional player availability data is collected only where publicly supported and verified.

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

The catalogue registers eight 2026/27 domestic competitions from the CC0/public-domain OpenFootball project: Premier League, Championship, Bundesliga, La Liga, Serie A, Ligue 1, Eredivisie, and Primeira Liga. Files are retrieved from public Git repositories without a sports API key or GitHub API token. All eight JSON files have passed live retrieval, parser, and integrity checks. The source remains `parser_tested`, not `active`, until repeated freshness monitoring and independent identity/coverage corroboration are completed.

List the configured competitions:

```bash
openfooty catalogue
```

Collect the configured season into source-specific quarantine:

```bash
openfooty collect-openfootball
```

By default, the Git cache is stored under `data/cache/sources`; exact source bytes and normalized observation envelopes are retained under `data/quarantine/openfootball`. This command does not write canonical CSV datasets or derive standings/performance.

Canonical promotion is a separate command:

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

## Fixture source replacement status — 25 November 2026

**OpenLigaDB is retired for new network collection.** Its source switch is OFF. Preserve all previously retained raw observations, provider IDs, hashes and correction overlays unchanged; do not use the manual collector command for new retrieval. The natural 25 November scheduled run confirmed `SKIPPED_SOURCE_SWITCH_OFF` with zero provider requests.

The direct ESPN public scoreboard is the active replacement candidate and remains **quarantine-only**. The current `main` scheduled run covered five competitions (Premier League, Ligue 1, Primeira Liga, Spanish Segunda and Italian Serie B): 35 date-scoped requests, 59 fixtures and 59 unique provider event IDs. This is a successful collection sample, not full-season or full-lifecycle certification.

PR [#659](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/659) proposes expanding ESPN to seven competitions by adding Bundesliga and UEFA Champions League. Its bounded official-schedule evidence is 57/57 ordered pairings and 57/57 exact published kickoff instants across the seven sampled competitions. The seven-day request budget is 49, below the 50-request ceiling. The expanded branch is still under CI and documentation review; do not treat the seven-competition schedule as accepted until the first natural scheduled artifact is inspected.

OpenFootball remains a secondary reference only where fresh and record-accurate. Aggregators and mirrors are not counted as independent upstream origins. Unknown kickoff, lifecycle, identity and result fields remain unknown; no silent correction or imputation is allowed.

See [Issue #654](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/issues/654) for the source-replacement acceptance gates and [Layer 4 completion checklist](docs/LAYER4_COMPLETION_CHECKLIST.md) for current status.
