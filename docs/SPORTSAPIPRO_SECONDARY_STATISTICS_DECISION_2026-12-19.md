# SportsAPI Pro secondary statistics decision — 19 December 2026

## Decision

The project owner superseded the earlier no-contact hold and authorized
SportsAPI Pro as OpenFooty's **secondary** statistics source.

Authorization is limited to bounded, zero-cost qualification and quarantine
collection with the existing free entitlement. PitchAPI remains the primary
statistics source. No paid requests, subscriptions or upgrades are authorized.

Canonical ingestion is **not** authorized by this decision. It remains excluded
in `config/source_controls.json` and requires the existing ST-06 scoped
approval.

## Implementation

- Collector: `src/openfooty/adapters/sportsapipro.py`
- Competition map: `config/sportsapipro_competitions.json` (18 targets)
- Workflow: `.github/workflows/collect-sportsapipro-statistics.yml` (manual only)
- Output: `data/quarantine/sportsapipro_statistics/`
- Archive: `sportsapipro-statistics-archive` branch, append-only
- Provider policy: `config/provider_policy.json`
- Decision record: `data/source_activity_decisions_2026-12-19_sportsapipro.json`

## Bounds

- Documented free tier: 100 requests per UTC day, 10 requests per minute.
- Default run cap: 80 requests, 40 matches, 7 UTC days, one schedule page per
  day.
- The collector can skip fixtures already covered by PitchAPI using
  `--skip-covered-by pitchapi`.

## Required metric qualification

The report counts observations containing:

- shots (`totalShotsOnGoal`)
- shots on target (`shotsOnGoal`)
- possession (`ballPossession`)
- corners (`cornerKicks`)
- fouls (`fouls`)

It also records every available metric family, including passing, duels,
defending, goalkeeping and physical metrics.

## Provenance

SportsAPI Pro documents itself as an aggregator of public information, original
processing and licensed third-party data. Per-record upstream lineage is not
established. When a PitchAPI artifact is available, the collector compares
overlapping values and records whether the observed overlap looks like a common
upstream or repackaged feed.

Value overlap is evidence of similarity, not proof of dependence. Different
values are not proof of independence. `independent_from_pitchapi` remains
`NOT_ESTABLISHED` until row-level lineage is demonstrated.

## Promotion gate

No SportsAPI Pro observation may enter canonical `match_statistics` without:

1. ST-06 scoped approval;
2. exact competition, season, date and team-pair identity;
3. score agreement;
4. provenance and freshness checks;
5. the existing quarantine-first validation path.

## Live qualification evidence

Workflow run [50466629393](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/50466629393)
collected 8 finished-match observations across 6 competitions with 10 requests
and 0 errors. All 8 observations contained all five requested metrics. Seven
fixtures overlapped PitchAPI: 181 exact, 22 near and 19 different values out of
222 compared (82.3% exact). Assessment: `PARTIAL_VALUE_OVERLAP`.

The run also confirmed that quarantine-only output is enforced and that no
canonical rows were written. Full report:
`docs/verification/SPORTSAPIPRO_LIVE_QUALIFICATION_2026-12-19.md`.
