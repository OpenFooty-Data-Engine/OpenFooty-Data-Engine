# FIFA World Cup 2026 and AFCON PAMOJA 2027 official-source status

**Audit date:** 24 November 2026  
**Scope:** Close the international competition coverage gap using official FIFA and CAF publications.

## FIFA World Cup 2026

<badge color="success">Official schedule source identified</badge> <badge color="success">104/104 official reconciliation complete</badge> <badge color="warning">Regulation-time semantics caveat</badge>

FIFA's official one-page schedule PDF, `FWC26 Match Schedule_v31_16072026_EN`, contains 104 numbered match slots, team codes, venues and kickoff times. The PDF states that all kickoff times are in Eastern Time (ET). It is dated 16 July 2026.

- [Official FIFA schedule/results page](https://www.fifa.com/en/articles/match-schedule-fixtures-results-teams-stadiums)
- [Official FIFA 104-match schedule PDF](https://digitalhub.fifa.com/asset/4b5d4417-3343-4732-9cdf-14b6662af407/FWC26-Match-Schedule_English.pdf)
- [FIFA official knockout results](https://www.fifa.com/en/tournaments/mens/worldcup/2026/articles/knockout-stage-match-schedule-bracket)

FIFA's results publication confirms the tournament ran from 11 June to 19 July 2026, with 48 teams and 104 matches. Spain beat Argentina 1–0 after extra time in the final on 19 July. The retained official reconciliation maps all 104 FIFA match numbers (1–104) to 104 unique provider match IDs and confirms 104/104 ordered fixture pairings and 104/104 final outcomes.

### Existing OpenFooty coverage

Issue #115 already records:
- 104 OpenLigaDB World Cup rows;
- 104 OpenFootball CC0 reference rows;
- 104/104 ordered fixture and kickoff UTC matches against OpenFootball;
- 104 regulation-time feature rows in the model-feature overlay.

This means the World Cup is not an empty competition gap in the existing data. The direct official FIFA reconciliation is **complete**; no second import is required.

The retained comparison report records 104/104 fixture pairings and final outcomes, 100 direct final-score matches, and four cumulative-after-penalties matches. All nine after-extra-time scores and all four penalty tallies agree after normalization. FIFA result types are 95 REGULATION, 5 AET and 4 PSO. The comparison artifact SHA-256 is `d82369ce81d9d781d5875a64bb9be753505424bf58666492ae54d1d7bd28c895`.

**Result semantics caveat:** OpenLigaDB's `Unknown` numeric value matches FIFA's cumulative final outcome for all 104 matches, but it must not be relabelled as a regulation-time score. 95 rows lack explicit `After90Minutes` values and remain unverified for regulation-time semantics. Keep FIFA's REGULATION/AET/PSO result types separate and preserve extra-time and penalty shootout values.

**Time handling:** retain the source's ET time basis. Do not treat ET as each venue's local time. If converting to UTC, use the verified `America/New_York` time zone for the 2026 dates and preserve the original ET value.

## AFCON PAMOJA 2027

<badge color="success">Tournament dates confirmed</badge> <badge color="warning">Final fixtures not yet published in reviewed sources</badge>

CAF's official publications establish:

- Opening match: **19 June 2027**
- Final: **17 July 2027**
- 24 teams expected at the finals.
- Nine finalists confirmed after Matchday 4 on 18 November 2026:
  - Automatic co-hosts: Kenya, Tanzania and Uganda.
  - Qualified after Matchday 4: Benin, Burkina Faso, Cameroon, Mali, Morocco and Senegal.
- Qualifying Matchdays 5 and 6: 22–30 March 2027.

Official evidence:
- [CAF tournament dates and qualifying calendar — 2 May 2026](https://www.cafonline.com/afcon2025/news/road-to-east-africa-caf-announces-kick-off-final-and-qualifiers-dates-for-the-totalenergies-caf-africa-cup-of-nations-pamoja-2027/)
- [CAF nine confirmed finalists — 18 November 2026](https://www.cafonline.com/afcon/news/six-nations-book-totalenergies-caf-afcon-pamoja-2027-places-as-matchday-4-concludes/)
- [CAF official AFCON news page](https://www.cafonline.com/afcon/news/)

The reviewed CAF pages do not provide the final tournament's match-by-match fixture list, final draw, kickoff times or venue allocation. Qualifier fixtures must remain separate from finals fixtures.

## Permission and data-use state

Under the project-owner rule, private collection, retention, analysis, canonical ingestion, training, evaluation and prediction are permitted for publicly accessible material. That permission does not mean these records have already been extracted or validated. Record-level quality gates remain mandatory. Public redistribution remains a separate decision.

## Acceptance work remaining

1. Normalize FIFA's 104 official schedule slots into a structured source snapshot.
2. Extract official FIFA results and reconcile all 104 pairings, dates, ET kickoffs, venues and final scores against the existing OpenLigaDB/OpenFootball records.
3. Keep regulation-time, extra-time and penalty shootout values separate.
4. Continue monitoring CAF for the final draw and full AFCON 2027 finals schedule.
5. Do not fabricate any AFCON finals fixtures from the qualifying groups or tournament dates.

**Current decision:** FIFA World Cup 2026 official fixture and final-outcome reconciliation is complete at 104/104, with the 95-row regulation-time caveat preserved. AFCON 2027 tournament dates and qualifiers are known, but the final tournament fixture list remains an external publication dependency.
