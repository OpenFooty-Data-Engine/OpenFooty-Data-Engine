# DataSportsAPI standings and squad snapshots

- Status: COMPLETED
- Requests: 54/54
- Standings observed: 13/13 mapped leagues
- Squad teams observed: 28/28 sampled teams
- Players observed: 851
- Players with a listed injury: 54
- Suspension entries: 11
- Stop reason: none

A null injury field means no injury is listed by the provider; it is not a fitness clearance.
An empty suspension list is not proof that no suspension exists outside provider coverage.
These are provider snapshots. No canonical ingestion, impact score, model activation or prediction is performed.

## Standings

- 2. Bundesliga: OBSERVED; rows=18; source=upstream; overall=True; score_unit=goals; tie_break_rule=In the event that two (or more) teams have an equal number of points, the following rules break the tie: | 1. Goal difference | 2. Goals scored
- Bundesliga: OBSERVED; rows=18; source=upstream; overall=True; score_unit=goals; tie_break_rule=In the event that two (or more) teams have an equal number of points, the following rules break the tie: | 1. Goal difference | 2. Goals scored
- Championship: OBSERVED; rows=24; source=upstream; overall=True; score_unit=goals; tie_break_rule=In the event that two (or more) teams finish with an equal number of points, the following rules break the tie: 1. Goal difference 2. Goals scored 3. Head-to-head
- La Liga: OBSERVED; rows=20; source=upstream; overall=True; score_unit=goals; tie_break_rule=In the event that two (or more) teams have an equal number of points, the following rules break the tie: | 1. Head-to-head if all tied teams have paired matches | 2. Goal difference | 3. Goals scored
- Ligue 1: OBSERVED; rows=18; source=upstream; overall=True; score_unit=goals; tie_break_rule=In the event that two (or more) teams have an equal number of points, the following rules break the tie: | 1. Goal difference | 2. H2H (Points, Goal difference) - applied if both matches between the clubs have been played | 3. Goals scored
- Premier League: OBSERVED; rows=20; source=upstream; overall=True; score_unit=goals; tie_break_rule=In the event that two (or more) teams have an equal number of points, the following rules break the tie: | 1. Goal difference | 2. Goals scored | 3. H2H
- Premiership: OBSERVED; rows=12; source=upstream; overall=True; score_unit=goals; tie_break_rule=In the event that two (or more) teams finish with an equal number of points, the following rules break the tie: | 1. Goal difference | 2. Goals scored | 3. Head-to-head
- Saudi Pro League: OBSERVED; rows=18; source=upstream; overall=True; score_unit=goals; tie_break_rule=In the event that two (or more) teams have an equal number of points, the following rules break the tie: | 1. Head-to-Head (points, goal difference) | 2. Goal difference | 3. Goals scored
- Segunda División: OBSERVED; rows=22; source=upstream; overall=True; score_unit=goals; tie_break_rule=In the event that two (or more) teams have an equal number of points, the following rules break the tie: | 1. Head-to-head if all tied teams have paired matches | 2. Goal difference | 3. Goals scored
- Serie A: OBSERVED; rows=20; source=upstream; overall=True; score_unit=goals; tie_break_rule=In the event that two (or more) teams have an equal number of points, the following rules break the tie: | 1. Head-to-head if all tied teams have paired matches | 2. Goal difference | 3. Goals scored
- Serie B: OBSERVED; rows=20; source=upstream; overall=True; score_unit=goals; tie_break_rule=In the event that two (or more) teams have an equal number of points, the following rules break the tie: | 1. Head-to-head if all tied teams have paired matches | 2. Goal difference | 3. Goals scored
- UEFA Conference League: OBSERVED; rows=36; source=upstream; overall=True; score_unit=goals; tie_break_rule=In the event that two (or more) teams have an equal number of points, the following rules break the tie: | 1. Goal difference | 2. Goals scored | 3. Goals scored away | 4. Number of victories | 5. Number of away victories
- UEFA Europa League: OBSERVED; rows=36; source=upstream; overall=True; score_unit=goals; tie_break_rule=In the event that two (or more) teams have an equal number of points, the following rules break the tie: | 1. Goal difference | 2. Goals scored | 3. Goals scored away | 4. Number of victories | 5. Number of away victories

## Sampled squads

- 2. Bundesliga — 1. FC Heidenheim (provider team 168263): OBSERVED; players=29; listed injuries=2; suspensions=0
- 2. Bundesliga — 1. FC Nürnberg (provider team 168265): OBSERVED; players=30; listed injuries=1; suspensions=0
- Bundesliga — SV Elversberg (provider team 133279): OBSERVED; players=27; listed injuries=1; suspensions=0
- Bundesliga — Borussia Mönchengladbach (provider team 169937): OBSERVED; players=31; listed injuries=5; suspensions=1
- Championship — Bristol City (provider team 169918): OBSERVED; players=27; listed injuries=2; suspensions=1
- Championship — Wolverhampton Wanderers (provider team 201967): OBSERVED; players=30; listed injuries=2; suspensions=0
- La Liga — Atlético de Madrid (provider team 4419): OBSERVED; players=29; listed injuries=2; suspensions=4
- La Liga — Elche CF (provider team 4439): OBSERVED; players=30; listed injuries=3; suspensions=0
- Ligue 1 — Paris FC (provider team 17016): OBSERVED; players=25; listed injuries=1; suspensions=0
- Ligue 1 — Stade Brestois 29 (provider team 38211): OBSERVED; players=25; listed injuries=1; suspensions=0
- Premier League — AFC Bournemouth (provider team 133287): OBSERVED; players=30; listed injuries=2; suspensions=2
- Premier League — Liverpool (provider team 57363): OBSERVED; players=35; listed injuries=3; suspensions=0
- Premiership — Aberdeen (provider team 130241): OBSERVED; players=29; listed injuries=7; suspensions=0
- Premiership — Dundee FC (provider team 16881): OBSERVED; players=32; listed injuries=4; suspensions=0
- Saudi Pro League — Al-Khaleej (provider team 224377): OBSERVED; players=36; listed injuries=0; suspensions=0
- Saudi Pro League — Al-Kholood (provider team 231369): OBSERVED; players=27; listed injuries=0; suspensions=0
- Segunda División — CE Sabadell (provider team 255393): OBSERVED; players=29; listed injuries=1; suspensions=0
- Segunda División — CD Leganés (provider team 73342): OBSERVED; players=29; listed injuries=0; suspensions=0
- Serie A — Napoli (provider team 38209): OBSERVED; players=32; listed injuries=5; suspensions=0
- Serie A — Monza (provider team 49176): OBSERVED; players=32; listed injuries=2; suspensions=0
- Serie B — Ascoli (provider team 132995): OBSERVED; players=29; listed injuries=1; suspensions=2
- Serie B — Carrarese (provider team 172694): OBSERVED; players=32; listed injuries=0; suspensions=0
- Süper Lig — Corendon Alanyaspor (provider team 172689): OBSERVED; players=36; listed injuries=0; suspensions=0
- Süper Lig — Kasımpaşa A.Ş. (provider team 250301): OBSERVED; players=38; listed injuries=2; suspensions=1
- UEFA Conference League — CSKA Sofia (provider team 177656): OBSERVED; players=25; listed injuries=0; suspensions=0
- UEFA Conference League — Atalanta (provider team 195273): OBSERVED; players=33; listed injuries=3; suspensions=0
- UEFA Europa League — AC Sparta Praha (provider team 112235): OBSERVED; players=32; listed injuries=0; suspensions=0
- UEFA Europa League — AZ Alkmaar (provider team 133215): OBSERVED; players=32; listed injuries=4; suspensions=0
