# Official completed-result audit — 27 November 2026

**Decision:** `PASS_FOR_BOUNDED_OFFICIAL_RESULT_SAMPLE_ONLY`

- Official fixtures: 30 across five competitions (six per competition).
- Provider observations: 55 (25 DataSportsAPI; 30 Highlightly).
- Exact ordered pairing and UTC kickoff: all selected provider observations matched the official event context.
- Team-name variants were reconciled with an audit-only, explicit alias normalizer; this did not create canonical links or alter the production identity register.
- Official final-score conflicts: 0.
- DataSportsAPI observations absent from this sample: 5 (recorded as missing coverage, not score disagreements).
- Highlightly observations absent from this sample: 0.
- Every provider observation is tied to a retained raw response file, request URL, retrieval timestamp and SHA-256.

## Official sources

- **Premier League — Premier League:** https://www.premierleague.com/en/matchweek/2026_11/blog/saturday?tab=reporting (Official Saturday Matchweek 11 final-score listing.)
- **Bundesliga — DFL / Bundesliga:** https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/10 (Official Matchday 10 results for 21 November 2026.)
- **Serie A — Lega Serie A:** https://en.legaseriea.it/serie-a (Official Matchday 12 final-score listing.)
- **La Liga — LALIGA:** https://www.laliga.com/en-GB/laliga-easports/results/2026-27/gameweek-13 (Official Matchday 13 final-score listing.)
- **Premiership — SPFL:** https://spfl.co.uk/league/premiership/results/1065950 (Official 21 November results: Celtic, Falkirk and Hibernian fixtures.)
- **Premiership — SPFL:** https://spfl.co.uk/league/premiership/results/754721 (Official 21 November results: Dundee and Motherwell fixtures.)
- **Premiership — SPFL:** https://spfl.co.uk/clubs/kilmarnock/results (Official Kilmarnock 2-4 Aberdeen result.)

## Limits

- This is a stratified 30-result sample across five target competitions, not a full audit of all recent provider observations or all 20 target competitions.
- DataSportsAPI supplied 25 of the 30 selected event observations; the five absent observations were not present in the retained capture window/pages and are recorded as missing, not score disagreements.
- Highlightly supplied all 30 selected event observations. The audited provider scores matched the official final scores for all observations present.
- Provider upstream independence remains unestablished; this audit validates event context and scores only.
- Raw provider rows were not modified. No source promotion, model-feature activation, training, scoring or prediction readiness is authorized by this sample alone.
