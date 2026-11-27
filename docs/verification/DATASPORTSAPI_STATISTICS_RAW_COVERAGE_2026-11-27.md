# DataSportsAPI raw match-statistics coverage audit — 27 November 2026

## Result

**Pass for raw schema and coverage accounting only.** Re-parsing the 11 retained raw response bodies using the corrected nested `periods[].groups[].items[]` structure yields:

- 11 completed fixtures across 11 target competitions
- 11/11 HTTP 200 responses and 11/11 raw SHA-256 checks verified
- Three periods per fixture: full match, first half and second half
- 21 groups per fixture
- 1,433 metric items and 50 distinct source-native metric keys
- 1,433 home-side and 1,433 away-side values present

The old qualification report summary recorded zero statistic entries because it predated the parser correction in [PR #804](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/pull/804). The old report is preserved; this audit is a separate accounting overlay and does not rewrite raw evidence.

## Per-fixture coverage

| Competition | Fixture | Metric items | Unique keys |
|---|---|---:|---:|
| 2. Bundesliga | FC St. Pauli – VfL Bochum 1848 | 135 | 47 |
| Bundesliga | FC Schalke 04 – VfB Stuttgart | 129 | 45 |
| Championship | Bolton Wanderers – Portsmouth | 129 | 45 |
| La Liga | Real Madrid – Celta Vigo | 128 | 44 |
| Ligue 1 | RC Lens – Toulouse | 133 | 47 |
| Premier League | Newcastle United – Arsenal | 140 | 48 |
| Premiership | Motherwell – Rangers | 129 | 45 |
| Saudi Pro League | Al-Ahli – Al-Nassr | 134 | 46 |
| Segunda División | CD Tenerife – Mallorca | 118 | 40 |
| Serie A | SSC Napoli – Torino | 133 | 47 |
| Serie B | Empoli – Pisa | 125 | 43 |
| **Total** | **11 fixtures / 11 competitions** | **1,433** | **50 across the union** |

## Common field coverage

All 11 fixtures contain: possession, expected goals, big chances, total shots, saves, corners, fouls, passes, tackles, free kicks, yellow cards, shots on target/off target/blocked/inside/outside box, accurate passes, final-third entries, long balls, crosses, duels, dribbles, interceptions, recoveries, clearances, goal kicks, throw-ins and touches in the penalty area.

Fields with lower observed coverage include:
- Errors leading to goal: 4/11
- Through balls: 5/11
- Punches: 6/11
- Big chances scored, errors leading to shot and hit woodwork: 7/11 each
- Distance covered by outfield players: 8/11
- High claims: 8/11
- Sprints and big saves: 9/11 each
- Expected goals on target, offsides and goals prevented: 10/11 each

The machine-readable audit contains the complete 50-key coverage table, per-fixture provider IDs, UTC kickoffs, retrieval timestamps, raw filenames and hashes.

## Provenance

- Statistics collection run: [#45956895120](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45956895120)
- Artifact: `15178948035`, SHA-256 `ab82c084cabbb1930b29e19f0c7481c6223fe60c7c3f2ab885357d0b3b7eba`
- Qualification source: [#45939359065](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45939359065)
- Raw responses: `raw/fixture_statistics_{event_id}.raw` in the Actions artifact

## Limitations and decision

This is not an official-statistics accuracy audit. Only Newcastle United–Arsenal has the separate official field-level comparison currently recorded (12/12 scalar comparisons for total shots and shots on target across three periods). Other fixtures and fields still require official corroboration. No field is made prediction-ready by its presence.

No canonical ingestion, model activation, training, prediction or weight change is authorized by this audit.
