# OpenFootball target competition coverage matrix

Reviewed: 2026-11-18

This matrix applies the 20 target competitions in `PROJECT_GUIDELINES.md`. It distinguishes an existing file, a parser candidate, a partial/archive file and no current-season file found. Repository membership is not independent-source corroboration and does not imply freshness or prediction readiness.

| # | Target competition | OpenFootball evidence found | Coverage decision |
|---:|---|---|---|
| 1 | England — Premier League | `openfootball/football.json/2026-27/en.1.json` and `openfootball/england/2026-27/1-premierleague.txt` | Existing JSON; text file is same-family duplicate |
| 2 | England — Championship | `openfootball/football.json/2026-27/en.2.json` and `openfootball/england/2026-27/2-championship.txt` | Existing JSON; text file is same-family duplicate |
| 3 | Spain — La Liga | `openfootball/football.json/2026-27/es.1.json` | Existing JSON |
| 4 | Spain — Segunda División | No 2026/27 season file found in the inspected Spain repository | Absent |
| 5 | Germany — Bundesliga | `openfootball/football.json/2026-27/de.1.json` | Existing JSON |
| 6 | Germany — 2. Bundesliga | No 2026/27 second-division file found in the inspected Germany repository | Absent |
| 7 | Italy — Serie A | `openfootball/football.json/2026-27/it.1.json` | Existing JSON |
| 8 | Italy — Serie B | No 2026/27 second-division file found in the inspected Italy repository | Absent |
| 9 | France — Ligue 1 | `openfootball/football.json/2026-27/fr.1.json`; `openfootball/europe/france/2026-27_fr1.txt` | Existing JSON; text candidate duplicate |
| 10 | France — Ligue 2 | No 2026/27 `fr2` file found; latest inspected file is 2025/26 | Absent for current season |
| 11 | Europe — UEFA Champions League | `openfootball/champions-league` contains 2025/26 `cl.txt`, but no 2026/27 directory | Historical season only |
| 12 | Europe — UEFA Europa League | No 2026/27 season file found; 2025/26 repository directory only contains `elq.txt` qualifier data | Absent for current season |
| 13 | Europe — UEFA Conference League | No 2026/27 season file found; 2025/26 repository directory only contains `confq.txt` qualifier data | Absent for current season |
| 14 | Netherlands — Eredivisie | `openfootball/football.json/2026-27/nl.1.json`; `openfootball/europe/netherlands/2026-27_nl1.txt` | Existing JSON; text candidate duplicate |
| 15 | Portugal — Primeira Liga | `openfootball/football.json/2026-27/pt.1.json`; `openfootball/europe/portugal/2026-27_pt1.txt` | Existing JSON; text candidate duplicate |
| 16 | Scotland — Premiership | `openfootball/europe/scotland/2026-27_sco1.txt` | New candidate; 198 fixtures / 42 results; file last changed 2026-10-01; latest result 2026-09-20 (stale) |
| 17 | Türkiye — Süper Lig | `openfootball/europe/turkey/2026-27_tr1.txt` | New candidate; 306 fixtures / 36 results; file last changed 2026-10-06; latest result 2026-09-07 (stale) |
| 18 | Saudi Arabia — Saudi Pro League | Only `2024-25_sa1.txt` found in the inspected Saudi Arabia folder | Historical season only |
| 19 | International — FIFA World Cup | `openfootball/worldcup/2026--canada-usa-mexico/cup.txt`, `cup_finals.txt`, `quali_playoffs.txt` | 2026 tournament archive available; not yet parser-qualified. Knockout file uses extra-time/penalty notation |
| 20 | Africa — Africa Cup of Nations | No AFCON 2027 season/tournament file found in inspected OpenFootball Africa repositories | Absent for current target |

## Summary

- **8/20** target competitions already have configured 2026/27 JSON files.
- **2 additional** target competitions have current 2026/27 Football.TXT files: Scotland and Türkiye.
- Three other Football.TXT files in the new parser catalogue (Ligue 1, Eredivisie, Primeira Liga) duplicate competitions already represented by the JSON adapter; they do not increase unique competition coverage.
- The World Cup 2026 archive is available, but group/knockout formats and extra-time/penalty semantics need separate parser qualification.
- No current 2026/27 files were found for the other eight targets (Segunda División, 2. Bundesliga, Serie B, Ligue 2, UEFA Europa League, UEFA Conference League, Saudi Pro League, AFCON 2027); UEFA Champions League and Saudi Pro League have only older-season evidence in the inspected repositories.

The current source-family candidate count is therefore **10/20 unique target competitions with current-season domestic files**, plus a historical World Cup archive awaiting parser qualification. This is not 10/20 prediction-ready competitions.

## Freshness and lineage

The 2026-11-17 live smoke found the four initially configured text files parsed 1,116/1,116 declared fixtures, but all failed freshness: file last changed 2026-10-15 14:36 UTC and latest completed result 2026-09-20. The five-file live candidate run parsed 1,422/1,422 declared fixtures and 248 results. Full Git history shows France/Netherlands/Portugal files last changed 2026-09-21, Scotland on 2026-10-01, and Türkiye on 2026-10-06. The latest completed results are 2026-09-20 in the first four files (58 days old at the 2026-11-17 run) and 2026-09-07 in Türkiye (71 days old). All five fail the 14-day source/result freshness screen. The collector now unshallows Git history before calculating path-specific file modification times; the earlier shallow-HEAD timestamp was inaccurate.

All these repositories belong to the OpenFootball project family. They can expand the candidate catalogue, but they cannot independently corroborate the existing OpenFootball JSON feed. Keep candidate data isolated and do not promote stale/incomplete observations.

## Next gaps to qualify

1. Add Türkiye to the isolated Football.TXT candidate run and record file/result freshness.
2. Investigate whether a permitted independent source can supply the eight missing current-season targets.
3. Review the World Cup archive's group/knockout parser requirements separately.
4. Keep SportScore held until written permission clarifies automated API use and private retention/model-training rights.
5. Continue OpenLigaDB's provider-native result and identity reconciliation separately; it currently exposes PL, La Liga and Bundesliga, not the other four target domestic competitions.
