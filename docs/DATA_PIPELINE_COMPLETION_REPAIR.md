# Data Pipeline Completion and Integration Repair

Status date: 19 December 2026. This document records the repair work and the
remaining blockers. It is an engineering status, not a claim that the canonical
datasets are complete.

## 0. DataSportsAPI replacement (19 December 2026)

DataSportsAPI is retired after the free trial ended with HTTP 402. The source
switch is OFF, the provider policy blocks collection, the scheduled and manual
qualification paths no longer call it, and canonical ingestion is explicitly
excluded. Its adapter, collectors, workflows, scripts and dedicated tests have
been removed. Historical rows and raw artifacts remain immutable audit
evidence.

The same cleanup removed the source integration code for OpenLigaDB (retired),
API-Football (never enabled), API Ninjas (switched off) and GOAL API
(unregistered and blocked). Offline audit utilities that read retained
artifacts remain for provenance review; no network entry point for these
sources remains.

ESPN is the direct replacement for team-level match statistics:

1. The existing weekly ESPN scoreboard collector remains the only network
   entry point and keeps its 49-request weekly budget.
2. The existing ESPN summary collector archives team-level boxscore metrics on
   the `espn-summary-archive` branch and now publishes
   `diagnostics/espn_statistics.json` with every archived observation.
3. The main collection workflow downloads that export and runs
   `openfooty ingest-espn-statistics`.
4. The ingestion writes only to `data/processed/match_statistics.csv`. It
   requires exactly one canonical fixture match by competition, season, date
   and team pair, and it requires the canonical score to agree when a result
   exists. Unmatched, ambiguous, score-conflicting and statistic-conflicting
   records are reported and left untouched.

ESPN canonical ingestion is approved for team statistics only. Training and
prediction remain explicitly excluded until a separate owner decision.

### Serie B historical reconstruction (19 December 2026)

The pinned Football Charts Serie B 2025/26 archive was reconciled against the
canonical schedule without writing canonical rows. All 378 matched fixtures
agree on the final score. The reconciliation found 179 kickoff conflicts: the
canonical OpenFootball-derived local clock is one hour early for 178 of them,
and the independent ESPN `ita.2` scoreboard corroborates the Football Charts UTC
time. One kickoff remains unresolved. Twelve rows are post-season play-off
matches absent from the canonical regular-season schedule.

The new `sos-eligibility-report` shows that the ten scheduled Serie B 2026/27
targets do not yet have complete opponent history: 75 of 130 opponent slots are
below the ten-match minimum, one target is blocked by unresolved official team
identity, and only 114 history rows pass the identity, kickoff, result and
provenance gates. The ten-match requirement was not lowered. See
`docs/SERIE_B_HISTORY_RECONCILIATION.md`.

## 1. What changed

| Area | Change | Main artifact |
| --- | --- | --- |
| Source authorization | ADP-08 replaces licence/terms gating with recorded public-access authorization. Publisher notices stay as provenance. Technical access controls remain enforceable. | `src/openfooty/source_control.py`, `config/official_competition_sources.json` |
| Source discovery | One inventory for every target competition: registered adapter, candidate official/federation source, technical probe, fixture and missing-clock counts. | `src/openfooty/official_source_discovery.py` |
| Identity review | One packet per audited fixture, with canonical IDs, official names, official kickoff, candidate official events, evidence hash and a non-approving review status. | `src/openfooty/identity_review.py` |
| Date conflicts | Conflicts are classified instead of silently overwritten. Outcomes include timezone-only, stale canonical, identity mismatch, competition mismatch and unresolved conflict. | `src/openfooty/date_conflict_investigation.py` |
| Promotion trace | Every published-but-unpromoted kickoff is traced through evidence, identity, canonical-clock and promotion stages. The trace reports `WOULD_PROMOTE` or `BLOCKED` without writing canonical data. | `src/openfooty/kickoff_promotion_trace.py` |
| Publication watch | Date-only and unpublished fixtures receive a deterministic next-check time and cadence. | `src/openfooty/kickoff_publication_watcher.py` |

## 2. Measured state after the repair

These values come from the 17 December 2026 local replay of the collection
artifacts, not from estimates.

| Measurement | Result |
| --- | --- |
| Canonical fixtures assessed | 2,916 |
| Prediction-ready fixtures | 964 |
| Blocked fixtures | 1,952 |
| Fixtures missing a kickoff clock | 737 |
| Target competitions in the source inventory | 20 |
| Registered official adapters | 5 |
| Candidate official/federation sources | 20 |
| Candidate URLs technically accessible | 20/20 |
| Competitions with a federation source but no adapter | 15 |
| Identity review queue | 182 fixtures |
| Review packets with a published official time | 18 |
| Review packets with no candidate event | 40 |
| Canonical date conflicts | 59 |
| Date conflicts that are only a timezone display difference | 0 |
| Published-but-unpromoted kickoffs | 1 |
| Promotion trace result for that kickoff | `WOULD_PROMOTE` |
| Date-only or unpublished fixtures under watch | 261 |
| Next publication check | 2026-12-18T06:00:00Z |

The important negative result is that the 59 date conflicts are not timezone
artifacts. They are genuine date disagreements or cases with insufficient
timezone evidence. None should be silently changed.

## 3. Remaining blockers

### Provider access

- DataSportsAPI returned HTTP 402 in the feature snapshot run. The provider is
  now retired and replaced by ESPN for team-level statistics. Its old collector
  code remains for audit but is blocked by provider policy and source control.
- DataSportsAPI statistics returned zero requests because the preceding
  qualification artifact had no recent target results. The replacement path
  removes that dependency: ESPN statistics come from the existing summary
  archive, not from a provider qualification artifact.
- API Ninjas and GOAL API are retired. Their adapters, collectors, probes,
  workflows and dedicated tests were removed on 16 December 2026. Historical
  rows and raw artifacts remain immutable. No network entry point remains.

### Federation adapters

The source inventory found 15 competitions with an accessible federation or
organiser publication and no registered adapter. The next implementation step
is one reusable HTML/embedded-data collector, not 15 bespoke scrapers.

Recommended order:

1. Premier League and EFL (already have official APIs and existing adapters).
2. Bundesliga and Bundesliga 2.
3. La Liga and La Liga Hypermotion.
4. Ligue 1 and Ligue 2.
5. Eredivisie and Serie B.
6. UEFA club competitions.
7. FIFA World Cup, CAF, SPFL, Saudi Pro League and TFF.

### Canonical ingestion

Provider quarantine observations still do not share one normalized contract.
The engine should enforce one observation record with:

- competition and season;
- fixture identity;
- home and away team identity;
- kickoff UTC, local clock and timezone;
- lifecycle status;
- final and half-time scores;
- statistics;
- player availability;
- source identity and source record ID;
- retrieval timestamp;
- raw evidence hash.

Until that contract is enforced, a successful provider collection is not proof
of canonical ingestion.

### Prediction readiness

Prediction readiness is blocked by missing kickoff clocks, unresolved identity,
stale canonical dates and incomplete features. A fixture must not become ready
because a row exists. It must pass identity, completeness, provenance, freshness
and pre-kickoff chronology gates.

## 4. File-by-file implementation plan

### Engine repository

| File | Work |
| --- | --- |
| `src/openfooty/official_source_discovery.py` | Keep the inventory as the single coverage report. Add adapter registration state and last successful collection time. |
| `src/openfooty/official_schedule_collection.py` | Add the reusable federation adapter for embedded JSON, HTML tables and linked fixture pages. Register each new source in `ADAPTERS`. |
| `src/openfooty/identity_review.py` | Consume the review queue and write approved identity mappings. Never approve a mapping from a single name match. |
| `src/openfooty/date_conflict_investigation.py` | Add owner-reviewed correction output. Do not write canonical dates directly. |
| `src/openfooty/kickoff_promotion_trace.py` | Add the actual promotion command behind an explicit owner-review flag. Keep dry-run as the default. |
| `src/openfooty/kickoff_publication_watcher.py` | Feed due watch items into the next scheduled collection. |
| `src/openfooty/observation_ingestion.py` | Enforce the normalized observation contract and reject incomplete provider records. |
| `src/openfooty/completeness.py` | Report completeness per field, fixture, competition, season and provider from reconciled records. |
| `src/openfooty/prediction_readiness.py` | Require identity, completeness, provenance, freshness and chronology evidence before readiness. |
| `config/source_controls.json` | Keep technical switches and explicit exclusions. Do not reintroduce licence gates. |
| `config/official_source_candidates.json` | Keep public URLs and probe state. Move a candidate to an adapter only after a bounded technical test. |
| `.github/workflows/collect-football-data.yml` | Run source discovery, identity packets, date-conflict investigation, promotion trace and publication watch on every collection. |

### Autonomous agents repository

No agent-code change is required for this repair. The agents repository should
consume the engine artifacts listed above and must not infer readiness from
provider row counts. If an agent needs a data task, it should open an engine
issue with the relevant artifact and `review_id` or `case_id`.

## 5. Tests that prove the repair

- `tests/test_source_control.py` proves restrictive publisher notices do not
  block publicly accessible sources under ADP-08.
- `tests/test_official_source_discovery.py` proves registered and unadapted
  competitions are separated and all reports are written.
- `tests/test_identity_review_packets.py` proves review packets preserve
  evidence and do not approve identity.
- `tests/test_date_conflict_investigation.py` proves a timezone-only difference
  is not a schedule change and a newer official date is queued, not applied.
- `tests/test_kickoff_promotion_watch.py` proves an unpromoted kickoff traces to
  a dry-run promotion and date-only fixtures receive deterministic checks.
- `tests/test_espn_statistics_ingestion.py` proves exact ESPN matches write
  provenance-bearing statistics, while unmatched, ambiguous, score-conflicting
  and statistic-conflicting records do not overwrite canonical data.

## 6. Acceptance condition

Every missing football field must be recovered from a reliable source,
investigated by Gemini with grounded evidence, or explicitly recorded as
unavailable. No incomplete fixture may be presented as complete.
