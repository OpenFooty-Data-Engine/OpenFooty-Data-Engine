# Provider discovery cycle 2 — 2026-11-18

## Scope

This is a new-source research pass. Do not revisit or reuse the previously excluded providers: LiveScoreFootball/worldcup26.ir, SportScore, Cornerflick, Wyscout, OpenLigaDB, and OpenFootball. Also do not repackage mirrors or derivative aggregations of those sources.

No data is approved for production ingestion by this document. Public availability, an API key, or a repository software licence is not sufficient on its own. Qualification still requires documented upstream lineage, automated-access permission, durable CSV retention, derived-feature/model-training rights, commercial-use compatibility where relevant, stable IDs, freshness, and measured quality.

## New leads

### 1. schochastics/football-data — broad historical results dataset

- Repository: https://github.com/schochastics/football-data
- Repository states that it is published under the Open Data Commons Attribution License.
- The results Parquet dataset reports 1,237,935 matches across 207 top-tier domestic leagues and 20 international tournaments, from 1888 through 2023.
- Fields include home/away teams, date, goals, competition, team identifiers, country and continent fields. Additional folders contain formations/lineups and goal-time details for selected competitions.
- The maintainer says the dataset was assembled over ten years and links it to World Club Ratings. Older historical records may contain errors, and team mergers/splits/dissolutions are not consistently resolved.
- Value: potentially strong, broad historical results base for historical form, strength-of-schedule and backtesting features. It is not a current fixture feed and does not provide broad match-level statistics.
- Required checks before ingestion: pin the exact ODC licence version and preserve attribution; inspect source methodology and a representative sample of recent seasons; validate team identity continuity and duplicate/conflicting results against independently documented sources; quantify competition-season coverage and date freshness.
- Decision: **CANDIDATE — historical results only; not production-qualified yet.**

### 2. DFL / German Sport University Cologne integrated event-and-tracking dataset

- Paper: https://www.nature.com/articles/s41597-025-04505-y
- Dataset access: https://figshare.com (linked from the paper's Data Records section).
- The paper states that the DFL supplied the official data and gave permission to publish it under CC BY 4.0.
- Seven matches are included: two Bundesliga 2022/23 and five 2. Bundesliga 2022/23. Data includes match metadata, formations, lineups, event timestamps/actions and x/y player-and-ball tracking; the paper reports 11,137 events and over one million tracking frames.
- Value: strongest rights-documented technical benchmark found in this cycle for validating event parsers, tactical feature extraction, coordinate transformations and tracking-derived metrics.
- Limitation: seven matches are far too few for broad training or competition coverage. It is a historical benchmark, not a current collection source.
- Decision: **BENCHMARK CANDIDATE — CC BY 4.0 is explicitly documented; use only for a separately scoped benchmark after preserving attribution and validating the actual Figshare files/metadata. Do not count as a prediction-ready competition source.**

### 3. Afriskaut — Dynasty Scouting League 2024 open event data

- Repository: https://github.com/Afriskaut/dynasty-scouting-league-2024-open-data
- The repository says the dataset itself is released under Apache 2.0 and requests credit to Afriskaut.
- The README describes event data in JSONL, match metadata and lineups in JSON, a summary CSV, event definitions and pitch-coordinate documentation. It says the data was collected using Afriskaut's proprietary event-tracking system.
- Afriskaut's public announcement identifies the Dynasty Scouting League as a Nigerian pre-professional youth competition for players aged 16–19 and says Afriskaut was the competition's data partner.
- Value: relevant African event-data schema for parser tests, event taxonomy mapping, passing networks and spatial feature experiments.
- Limitations: youth/pre-professional competition, not senior top-flight football; player-level information concerns minors; no broad competition coverage. Its event taxonomy and coordinate system are custom and require careful mapping. Do not import player identities into the production model.
- Required checks: inspect the dataset inventory and match count, validate event definitions and match metadata, and confirm that all data files—not only repository code—are covered by the stated licence.
- Decision: **BENCHMARK CANDIDATE ONLY — no production player-level ingestion; no senior-competition coverage credit.**

### 4. SportAPI.ai — broad API candidate

- Official pages: https://sportapi.ai/football-api ; https://sportapi.ai/coverage ; https://sportapi.ai/docs ; https://sportapi.ai/terms ; https://sportapi.ai/pricing
- Advertises fixtures by date, results, standings, events, lineups, team match statistics and player statistics. Team stats listed include shots, shots on target, fouls, passes, pass accuracy, tackles, saves and cards. It states that it does not provide xG or possession.
- Advertised free tier: 1,000 requests/day and up to 7,000/month (pricing page says the monthly cap takes effect from December 2026; limits must be rechecked at test time).
- Advertises 117 leagues/cups in 41 countries on its coverage and football API pages, while its landing page also displays a 147-league figure. This count discrepancy must be resolved from the live /leagues response and a competition-by-competition audit.
- The API uses a key, so it does not meet the original no-key preference; however, it may be considered as an explicitly separate key-based candidate if project policy permits.
- Material blockers: current evidence does not establish upstream supplier identities, a data licence for durable CSV storage and model training, or commercial-use permission. Coverage counts and per-competition stat depth are vendor claims, not verified OpenFooty measurements.
- Required checks: obtain written answers on upstream lineage, collection/redistribution rights, retention, derived metrics, model training and commercial outputs; test future fixture completeness and historical match-stat depth for each target competition; measure missingness and update latency.
- Decision: **HOLD — promising API feature set and free test quota, but not rights/provenance qualified.**

### 5. SportStatsAPI — broad API with explicit storage/model terms, but paid for commercial use

- Official pages: https://sportstatsapi.com/coverage/?sport=soccer ; https://sportstatsapi.com/legal/terms/ ; https://sportstatsapi.com/docs/api/soccer-matches/
- Terms expressly allow building predictions, statistical models, dashboards and analytical systems. They permit caching and retaining factual sports records in a historical database for use in the user's own applications and products, subject to underlying rights and licence notices.
- Free API plan is limited to non-commercial use and 100 requests/day; commercial use requires a paid plan. Published prices start at $9/month per league, with higher tiers and broader plans.
- Responses/documentation expose source and attribution metadata; the terms say data is aggregated from licensed data partners, leagues/federations, public sources and open datasets. However, commercial supplier identities and supplier agreements are confidential. Source-level licence obligations still apply.
- Value: its terms are unusually explicit about model use and long-term factual-record storage; source metadata may support field-level audit trails.
- Blockers: not free for commercial use; confidential upstream suppliers prevent full independent lineage verification; the specific football competitions, data depth and actual source metadata must be tested. Its free plan cannot be used for a commercial product.
- Required checks: test the required competition endpoints and inspect real match responses, including meta.sources, field-level sources and licence notices; obtain written clarification on model training and derivative outputs from each relevant source/licence; compare cost against the no-startup-cost requirement.
- Decision: **HOLD — strongest API terms for model/storage use, but paid commercial access and confidential upstream lineage prevent qualification at present.**

### 6. IMPECT Open Data — Bundesliga 2023/24 event dataset

- Repository: https://github.com/ImpectAPI/open-data
- Published dataset covers all 306 Bundesliga 2023/24 matches, with event data, lineups, substitutions and player/team match KPIs, including packing metrics.
- The repository's terms are non-commercial analytical/research use only and prohibit redistribution or alteration; attribution is required.
- Value: technically relevant to Layer 7 tactical/event feature design.
- Limitation: the non-commercial restriction is incompatible with a potentially monetized prediction product, and the data cannot be redistributed or modified under the stated terms.
- Decision: **REJECT FOR PRODUCTION — research-only reference if project owner separately approves a non-commercial isolated experiment. No ingestion into canonical CSVs or commercial model training.**

## Decision summary

| Lead | Main value | Rights/provenance position | Decision |
|---|---|---|---|
| schochastics results | 1.24m historical results, 207 leagues | ODC Attribution stated; source methodology and data quality need audit | Candidate |
| DFL/IDSSE | Official events + tracking, 7 matches | DFL permission and CC BY 4.0 documented in paper | Benchmark candidate |
| Afriskaut | African youth event data, JSONL + coordinates | Repository states Apache 2.0; confirm coverage of all data files | Benchmark only |
| SportAPI.ai | Fixtures, events, lineups, team stats, 117/147 advertised competitions | Data lineage and reuse terms not established | Hold |
| SportStatsAPI | Broad API; model/storage rights in terms | Commercial paid plan; upstream suppliers confidential | Hold |
| IMPECT | Full 2023/24 Bundesliga event data | Non-commercial, no redistribution/alteration | Reject for production |

## Effect on project status

- No source has been activated or promoted to production.
- No new competition is prediction-ready as a result of this research.
- Layer 7 remains blocked for production collection.
- DFL/IDSSE and Afriskaut may support isolated parser/feature benchmark work after a scoped approval; they do not solve broad senior-competition coverage.
- schochastics is the best new historical results candidate, pending a sample-level provenance and quality audit.
- SportAPI.ai and SportStatsAPI are the most relevant new API leads, but neither currently meets all project constraints.
- No API key was created, no paid plan was started, no external dataset was downloaded, and no canonical CSV or prediction model was changed.

## Sources

- https://github.com/schochastics/football-data
- https://www.nature.com/articles/s41597-025-04505-y
- https://github.com/Afriskaut/dynasty-scouting-league-2024-open-data
- https://sportapi.ai/football-api
- https://sportapi.ai/coverage
- https://sportapi.ai/docs
- https://sportapi.ai/terms
- https://sportapi.ai/pricing
- https://sportstatsapi.com/coverage/?sport=soccer
- https://sportstatsapi.com/legal/terms/
- https://sportstatsapi.com/docs/api/soccer-matches/
- https://github.com/ImpectAPI/open-data
