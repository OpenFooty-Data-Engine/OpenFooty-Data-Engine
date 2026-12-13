# Real ESPN T-7 end-to-end evidence run — 2026-12-13

This audit records one real-fixture run of the engine-to-app evidence path. The
fixture, results and statistics were retrieved from ESPN's public API on
2026-12-13. No fixture, score or statistic in this run was fabricated.

## Target fixture

| Field | Value |
| --- | --- |
| Competition | English Premier League (`eng-pl`) |
| Season | `eng-pl:2026-27` |
| Source | ESPN event `401878739` |
| Canonical fixture | `bf80449c-1eed-54f6-98d4-25daec13ccfe` |
| Home | Brighton & Hove Albion |
| Away | Ipswich Town |
| Kickoff | 2026-12-20T14:00:00Z |
| Forecast time | 2026-12-13T22:00:00Z (T-7) |
| Schedule status | `scheduled`, `confirmed` |
| Kickoff evidence | exact, timezone `UTC` |
| Freshness | fresh (0.02 h at build time) |

## Snapshot

The verification helper `scripts/build_espn_snapshot.py` fetched scoreboards
from 2025-08-01 to 2026-12-20 and team summaries for the 149 completed
2026-27 matches.

| Item | Count |
| --- | --- |
| Events | 539 |
| Completed matches | 529 (two seasons) |
| Scheduled matches | 10 |
| Team-summary requests | 149 |
| Summary failures | 0 |
| Team-statistic rows | 6,556 |

The snapshot is a retrospective verification snapshot. Each completed result
carries a reconstructed availability time of `kickoff + 3h`; the snapshot
report records `result_retrieval_basis = reconstructed_kickoff_plus_3h`. This
lets the leakage checks use the time a result became available instead of the
time the snapshot was downloaded.

## Engine readiness

Package SHA-256:
`03606d70e2961c0b9ce9d34046e72cbe86fa56795b70fca8e0b30a7b9c822468`

Status: **LIMITED** (no blockers).

| Input | Home | Away |
| --- | --- | --- |
| Recent matches | 10 | 10 |
| Venue matches | 4 | 5 |
| Rated opponents | 10 | 9 |
| Tactical matches | 10 | 10 |
| Tactical status | provisional | provisional |
| Availability | unknown | unknown |
| Missing results | 0 | 0 |

Flags: `home:availability_unknown`, `home:few_venue_matches`,
`home:tactics_provisional`, `away:availability_unknown`,
`away:few_rated_opponents`, `away:tactics_provisional`.

Strength of schedule:

| Side | Complete | Weighted SOS |
| --- | --- | --- |
| Home | yes (10/10) | 0.464533 |
| Away | no (9/10) | null |

The away side is inside the proposed 6-9 limited band, so the package is
LIMITED rather than BLOCKED. The weighted SOS value remains null; no partial
weighting is invented.

## App consumption

The app consumed the package with the frozen T-7 stage request.

| Field | Value |
| --- | --- |
| Status | `SCORES_ONLY` |
| Evidence level | `limited` |
| Blockers | none |
| Probabilities | null |
| Mapping version | null |
| Component difference | 24.66038612836439 |
| Weight total used | 0.95 |
| Weights redistributed | false |
| Missing components | `player_availability` |

Home component scores: form 52.0, goals scored 37.14, goals conceded 77.14,
home 75.0, SOS 46.46, tactical 56.47.

Away component scores: form 17.33, goals scored 35.71, goals conceded 27.14,
away 6.7, SOS 46.61, tactical 37.21.

The app correctly refused to present the composite difference as a
probability. The score-to-probability mapping layer exists
(`probability_mapping.py`, PR #992), but no production mapping is fitted yet.

## Engine fixes found by this run

1. **Forecast leakage boundary.** History rows now compare the result's
   retrieval time with the target kickoff, not the historical match's own
   kickoff. The old check excluded every result downloaded after its match.
2. **Result availability provenance.** History rows use the result row's
   retrieval time and source URL. The fixture row's retrieval time describes
   when the fixture was listed, not when the score became available.
3. **Partial opponent ratings.** The SOS feature now reports
   `rated_opponent_count` and `opponent_rating_coverage`. A 6-9 count is
   LIMITED evidence; the weighted SOS value stays null until all ten
   opponents are rated.
4. **Schema.** `contracts/strength-of-schedule-feature.v1.schema.json` allows
   the two new optional fields.

## Remaining gap

The run stops at `SCORES_ONLY` because no mapping has been fitted on real
historical component differences. Fitting one requires a retrospective
component-difference dataset built from pre-match team profiles, not from the
final score alone. Until that dataset exists, the app must not label the
composite score or a league-rate baseline as a V1/V2 probability.

## Reproduction

```bash
cd OpenFooty-Data-Engine
PYTHONPATH=src python scripts/build_espn_snapshot.py \
  --start-date 2025-08-01 --end-date 2026-12-20 \
  --target-date 2026-12-20 --max-summaries 149 \
  --output-dir /tmp/espn_snapshot
PYTHONPATH=src python -m openfooty.prediction_evidence_package \
  --request /tmp/espn_snapshot/request.json \
  --data-dir /tmp/espn_snapshot/processed \
  --team-registry /tmp/espn_snapshot/team-registry.json \
  --fixture-registry /tmp/espn_snapshot/fixture-registry.json \
  --schedule-evidence /tmp/espn_snapshot/schedule-evidence.json \
  --freshness-limit-hours 24 \
  --output /tmp/espn_snapshot/evidence-package.json
```

The thresholds used here are the proposed `pdf-minimum-v1` values. They remain
proposals until explicitly approved.
