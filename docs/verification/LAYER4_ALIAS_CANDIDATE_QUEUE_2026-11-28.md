# Layer 4 — provider alias candidate queue (28 November 2026)

## Snapshot provenance

- Qualification workflow: [run 46106135919](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46106135919)
- Artifact ID: `15247049886`
- Artifact SHA-256: `23b378e179963ee50ff8dc9b5a1057dfcdc7c75c965caf416a395e0b6e98d5d5`
- Qualification generated: `2026-11-28T04:14:10.952016Z`
- Source commit: `ee2c2c9217193321e1a2e3a6a3208863dff0beb5`
- Future window: after 2026-11-28T04:14:10Z through 2026-12-05 (end-exclusive 2026-12-06T00:00Z)
- Configured target competitions: 20

## Candidate queue

The captured reconciliation generated **137 manual-review candidate pairs** across 11 competitions. All 137 have an exact UTC kickoff instant (zero-minute delta), but their ordered team labels differ enough to require review.

| Competition | Candidate pairs |
|---|---:|
| Premier League | 37 |
| Bundesliga | 19 |
| La Liga | 17 |
| Championship | 16 |
| Ligue 1 | 13 |
| 2. Bundesliga | 8 |
| Premiership | 8 |
| Segunda División | 8 |
| Serie A | 6 |
| Primeira Liga | 3 |
| Eredivisie | 2 |
| **Total** | **137** |

| Candidate reason | Count |
|---|---:|
| One team-name variant | 71 |
| Both team names similar | 66 |
| **Total** | **137** |

| Provider pair | Candidate pairs |
|---|---:|
| DataSportsAPI + Highlightly | 61 |
| Football-Data.org + Highlightly | 35 |
| DataSportsAPI + Football-Data.org | 41 |
| **Total** | **137** |

## What this establishes

- It gives a bounded, provenance-backed manual review queue for team-name alias investigation.
- Exact UTC kickoff agreement is a useful corroborating feature, not proof that the two provider records represent the same canonical fixture.
- The queue is a candidate list, not a set of approved aliases.
- The candidate generator's output is kept separate from exact cross-provider match counts.

## Lifecycle limitation

This qualification run used source commit `ee2c2c9217193321e1a2e3a6a3208863dff0beb5`, created before the lifecycle-aware reconciliation change was merged. Therefore its 480 selected identity/time-valid observations and 403 identity groups must **not** be interpreted as post-filter active scheduled counts. The next scheduled qualification on the updated main branch is the acceptance check for the lifecycle filter.

## Review controls

- Official fixture context has not been reviewed for these 137 candidates in this queue.
- No canonical team IDs or canonical fixture IDs are assigned.
- No fuzzy aliases are automatically approved.
- No fixtures are merged or deduplicated by this queue.
- No provider is promoted and no prediction use is authorized.
- Any accepted alias must be explicitly recorded, season-scoped, and supported by official fixture/club evidence.

## Next action

Review the candidate pairs against official competition and club fixture references. Preserve unresolved candidates as pending; absence of official evidence is not a mismatch.
