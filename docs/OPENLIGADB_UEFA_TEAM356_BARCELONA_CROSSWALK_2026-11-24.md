# OpenLigaDB UCL team ID 356 — UEFA Barcelona fixture crosswalk

**Audit date:** 24 November 2026  
**Scope:** Eight retained OpenLigaDB 2026/27 UCL match-detail observations carrying team ID `356`; at the latest live recheck, six still show the nested name `Excelsior Rotterdam` and two show `FC Barcelona`.  
**Disposition:** Fixture-level crosswalk evidence only. All eight provider observations remain identity-quarantined.

## Official reference

UEFA's official team-by-team 2026/27 Champions League league-phase schedule and results:

- https://www.uefa.com/uefachampionsleague/news/02a8-2176fa83582b-d99f0b27f405-1000--champions-league-league-phase-fixtures-and-results/
- https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--2026-27-champions-league-all-the-league-phase-fixtures-a/

The current OpenLigaDB Eredivisie team catalogue still records team ID 356 as Excelsior Rotterdam. The eight UCL match-detail payloads now show mixed nested team names: six Excelsior Rotterdam and two FC Barcelona. UEFA's UCL participant list includes Barcelona and does not include Excelsior Rotterdam.

## Eight-fixture crosswalk

| OpenLigaDB match ID | Date | Provider fixture (team 356 shown as Excelsior) | Official UEFA Barcelona fixture | Cross-check |
|---:|---|---|---|---|
| 87394 | 2026-09-09 | Excelsior Rotterdam – Feyenoord | Barcelona – Feyenoord | 5–1; opponent, home/away position and score agree |
| 87409 | 2026-10-13 | Galatasaray – Excelsior Rotterdam | Galatasaray – Barcelona | 1–4; opponent, home/away position and score agree |
| 87432 | 2026-10-20 | Paris Saint-Germain – Excelsior Rotterdam | Paris Saint-Germain – Barcelona | 4–2; opponent, home/away position and score agree |
| 87445 | 2026-11-03 | **FC Barcelona** – Aston Villa (team ID 356; nested name updated) | Barcelona – Aston Villa | 3–0; opponent, home/away position and score agree |
| 87469 | 2026-11-25 | Sabah – Excelsior Rotterdam | Sabah – Barcelona | Upcoming; opponent and home/away position agree |
| 87480 | 2026-12-08 | **FC Barcelona** – Manchester City (team ID 356; nested name updated) | Barcelona – Manchester City | Upcoming; opponent and home/away position agree |
| 87508 | 2027-01-20 | Sporting CP – Excelsior Rotterdam | Sporting CP – Barcelona | Upcoming; opponent and home/away position agree |
| 87517 | 2027-01-27 | Excelsior Rotterdam – Como 1907 | Barcelona – Como | Upcoming; opponent and home/away position agree |

## Interpretation

All eight provider rows align with Barcelona's official UEFA fixture sequence by date, opponent and home/away position. The four completed rows also agree with UEFA's published scores. At the latest live API recheck, two nested team names (87445 and 87480) had changed to FC Barcelona while six still said Excelsior Rotterdam.

This is strong fixture-level evidence that the affected UCL match observations correspond to Barcelona fixtures. The mixed nested team names and the current Eredivisie roster's Excelsior assignment show that the provider's use of team ID 356 remains inconsistent across records. Event 87394 also continues to assign Barcelona-player goal scorers to `scoringTeamId=356` while the nested team object says Excelsior.

It does **not** establish why OpenLigaDB attached that team ID, whether the defect is caused by an internal cross-competition mapping, or whether the two changed nested names are a complete correction. The same ID remains assigned to Excelsior in the Eredivisie catalogue. Therefore, this evidence does not authorize a global team-ID remap.

## Required handling

- Keep all eight UCL rows identity-quarantined.
- Keep the six affected La Liga rows identity-quarantined.
- Preserve provider-native team IDs, names, raw payloads, scores and result arrays.
- Do not promote the crosswalk as a canonical provider identity or use these rows for production predictions.
- Reconsider only after direct maintainer clarification or independently reproducible provider-side correction history.

The technical clarification request to `info@openligadb.de` was sent by the project owner on 18 November 2026. Dispatch is confirmed; no response is assumed. A fresh live API recheck on 24 November 2026 found two of eight UCL nested team-name fields changed to FC Barcelona; the remaining six still show Excelsior. The Eredivisie roster still lists ID 356 as Excelsior.
