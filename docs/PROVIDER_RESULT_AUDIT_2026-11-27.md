# DataSportsAPI and Highlightly official result validation — 27 November 2026

## Result

<badge>30-result sample target met</badge>

The 27 November scheduled qualification now supports a **30-fixture stratified official completed-result sample** for each provider:

- DataSportsAPI: 30 observations, 30/30 official score agreement.
- Highlightly: 30 observations, 30/30 official score agreement.
- Combined: 60 provider observations, zero score conflicts, across nine target competitions.

The initial 24-fixture audit is preserved in the scheduled-run artifact [#45939359065](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45939359065), artifact ID `15172465291`. This repository contains the six-fixture expansion at [`official_result_audit_expansion_datasports_highlightly_2026-11-27.json`](../data/verification/official_result_audit_expansion_datasports_highlightly_2026-11-27.json).

## Six additional official results

| Competition | Fixture | Official score | Kickoff UTC |
|---|---|---:|---|
| Bundesliga | Union Berlin – RB Leipzig | 1–5 | 21 Nov 14:30 |
| Bundesliga | Schalke – VfB Stuttgart | 0–0 | 21 Nov 17:30 |
| Bundesliga | Bayer Leverkusen – SC Paderborn | 4–0 | 21 Nov 14:30 |
| La Liga | Deportivo Alavés – RC Deportivo | 3–1 | 21 Nov 13:00 |
| La Liga | Sevilla – Real Betis | 1–1 | 21 Nov 17:30 |
| La Liga | Real Madrid – Celta | 2–1 | 21 Nov 20:00 |

Each fixture has one DataSportsAPI and one Highlightly observation. Both provider records carried explicit final lifecycle states and exactly agreed with the official final score.

## Official evidence

- [DFL: Union Berlin 1–5 RB Leipzig](https://www.bundesliga.com/en/bundesliga/news/union-berlin-rb-leipzig-match-report-highlights-matchday-10-gruda-nusa-40080)
- [DFL: Schalke 0–0 VfB Stuttgart](https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/10/fc-schalke-04-vs-vfb-stuttgart/liveticker/)
- [DFL: Leverkusen 4–0 Paderborn](https://www.bundesliga.com/de/bundesliga/news/bayer-04-leverkusen-sc-paderborn-07-spieltag-10-spielbericht-highlights-40074)
- [DFL official fixture export](https://products.bundesliga.com/fixtures), which publishes CET and UTC kickoff columns
- [LALIGA Matchday 13 results](https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-13); Spain-local kickoff times were converted using Europe/Madrid

## Provenance and limits

The six-fixture expansion preserves provider-native event and team IDs, lifecycle evidence, response URLs, retrieval timestamps, response SHA-256 hashes and per-record SHA-256 hashes. It adds no new provider calls; all observations came from the scheduled run.

This is a stratified sample, not a complete provider accuracy audit. It does not establish provider independence or upstream lineage, and it does not qualify rights for retention, redistribution, training or prediction. Provider observations remain quarantined; no source promotion, canonical ingestion, model training, prediction activation or weight change is authorized.
