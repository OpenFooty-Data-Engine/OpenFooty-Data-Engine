# New provider discovery screen — 2026-11-18

## Scope and exclusions

This screen deliberately does not reconsider or reuse the following providers/source families from the prior qualification round:

- LiveScoreFootball / worldcup26.ir
- SportScore
- Cornerflick
- Wyscout
- OpenLigaDB
- OpenFootball / Football.TXT / football.json
- Mirrors or derivative aggregations of excluded sources, including open-matchday and AIDb pages identified as OpenFootball-derived
- Football-Data.co.uk, already excluded for its automated AI/data-training and commercial-use restrictions

No data was ingested, no canonical CSV was changed, and no candidate is promoted by this research note. The required gates remain: documented upstream lineage, permitted automated access, durable private CSV retention, derived-feature/model-training permission, commercial-use permission where relevant, stable identifiers, and measurable quality/freshness.

## New candidates found

### 1. SkillCorner Open Data — strongest new Layer 7 technical lead; rights not established

- Repository: https://github.com/SkillCorner/opendata
- Public README describes 10 broadcast-tracking matches from the 2024/25 Australian A-League, with match metadata, player/ball tracking, Dynamic Events CSV, Phases of Play CSV, and season-level Physical, Off-Ball Runs and Passing aggregates.
- The repository says the data was opened jointly by SkillCorner and PySport for researchers and the sports analytics community, and asks users to credit SkillCorner.
- The repository contains an MIT LICENSE, but that file's grant is expressly phrased as applying to the Software. The README does not provide an explicit data licence for the tracking/event/aggregate records. Do not assume the code licence covers data.
- The README reports that some tracking points are erroneous and approximately 97% of player identities are accurate. The 10-match sample is not broad season coverage and is not sufficient on its own for general competition readiness.
- Potential use: a controlled, historical Layer 7 parser/feature-engineering evaluation for phases, off-ball runs, pressure, passing, EPV and physical measures, but only after written confirmation of rights for private storage, derived features, model training and commercial outputs.
- Decision: **HOLD — data licence and intended-use permission required.** No download or ingestion authorised by this screen.
- Primary evidence: repository README and repository LICENSE.

### 2. StatsBomb Open Data — new historical event-data candidate; research scope only pending permission

- Repository: https://github.com/hudl/open-data
- The public repository provides competition/season metadata, match files, event files, lineups and selected 360 freeze-frame data as JSON. The README says certain competitions are made freely available for research projects and genuine interest in football analytics, and asks published analysis to credit StatsBomb and use its logo.
- A public 2026 source census reports 80 competition-seasons across 24 competitions and 3,961 matches; this is a secondary census, not an independently reproduced OpenFooty count.
- No repository LICENSE file was found through the repository contents endpoint. The README's research framing is not a blanket commercial licence.
- Potential use: rich historical event-derived features (passes, shots, carries, pressure, locations and selected 360 context) after an item/competition-level rights review and sample audit. It is not a current fixture or future-match source.
- Decision: **HOLD — request written permission for durable storage, derived metrics, model training and any commercial use; verify per-competition coverage and event completeness before ingestion.**
- Primary evidence: repository README. Secondary coverage evidence: https://socceranalytics.net/articles/every-free-public-soccer-data-source-ranked.html

### 3. Football Charts — broad fixtures/results lead; free terms do not fit a public app

- Official developer page: https://www.football-charts.com/developers
- Official CSV page: https://www.football-charts.com/csv-downloads
- Advertises 98 leagues, current and previous season, fixtures, results, tables, first-goal timing and model probabilities. It updates daily, not live.
- The no-key endpoint is limited to 25 requests/day per IP. A free key raises the limit to 200/day, but the free and Personal plans are for personal/research use only. The provider states that an app, site, bot or channel used by other people requires the Commercial plan (€39/month at the reviewed page). Raw-data redistribution is not permitted; attribution is required.
- Paid per-match statistics are described for some competitions (shots in about 60 leagues, xG in about 25); they are not included in the no-key free tier.
- Potential use: coverage discovery and a possible paid alternative if the project later authorises recurring costs. It is not a qualifying no-cost source for a public prediction service, and the provider's aggregate collection lineage and internal retention/model-training rights still need clarification.
- Decision: **HOLD — no free-tier ingestion into a public app; do not rely on the 25/day no-key allowance for the planned collector.** Revisit only with explicit project approval for the Commercial plan and written storage/training clarification.

### 4. TheSportsDB — no-signup API lead; coverage and lineage limitations

- Official API: https://www.thesportsdb.com/API.php
- Official API documentation: https://www.thesportsdb.com/documentation
- Official terms: https://api.thesportsdb.com/docs_terms_of_use.php
- The API documents a shared public v1 key (123) and schedule endpoints for past, present and future events. The free tier has endpoint-specific limits; the documentation shows restricted event counts on free endpoints. The terms say the free API is for development projects and that publishing apps to an app store requires a paid subscription. Paid app/service use also carries source-attribution and third-party-content conditions.
- A read-only check of the documented English Premier League next-events endpoint returned one future fixture record, not a complete season catalogue. The sample record includes an idAPIfootball cross-reference field. That field does not prove API-Football is the upstream provider, but it is a reason not to claim independent lineage without clarification.
- The terms permit copying/modifying API responses subject to third-party rights; they do not by themselves establish that all third-party match facts can be stored or used for commercial model training.
- Potential use: low-volume team/event metadata cross-check only after provider lineage and rights are clarified. It does not currently demonstrate the broad, complete fixture coverage needed by the engine.
- Decision: **HOLD — do not ingest or count coverage.** Obtain provider-by-provider lineage, exact rights for durable CSV/model use and confirmation of the relevant free-tier restrictions first.

### 5. Metrica Sports Sample Data — useful format reference, not a production source

- Repository: https://github.com/metrica-sports/sample-data
- README describes three anonymised sample games with synchronised event and tracking data. Team/player/competition identities are anonymised. It asks users to acknowledge Metrica Sports for public use but provides no explicit data licence in the repository.
- Potential use: parser and tracking-format experiments only if Metrica confirms permission. It cannot supply canonical team/competition identities or broad match coverage.
- Decision: **HOLD — no data ingestion until the data licence is clarified; not a competition-coverage source.**

### 6. Sport News Africa — AFCON 2027 reporting lead, not an approved feed

- AFCON 2027 qualifier coverage: https://sportnewsafrica.com/en/fixtures/afcon-2027-qualifiers/
- Terms: https://sportnewsafrica.com/en/terms.html
- The site publishes current AFCON 2027 qualifier fixtures, results and group tables. Its terms say sports data comes from third-party providers and may be delayed or erroneous; site content is protected and reproduction beyond sharing links requires consent.
- It does not identify the underlying match-data provider or grant automated bulk collection, durable CSV retention or model-training rights.
- Potential next step: request the identity of the upstream data supplier and a direct licensing/contact route. Do not scrape the page or treat its article as a reusable feed.
- Decision: **HOLD — provenance and written permission required.** No coverage credit.

## Cross-candidate decision

| Candidate | New data value | Key blocker | Current decision |
|---|---|---|---|
| SkillCorner Open Data | Tracking, dynamic events, phases, EPV/pressure and physical aggregates for 10 A-League matches | Data licence not established; narrow sample | HOLD |
| StatsBomb Open Data | Historical event/lineup/selected 360 JSON | Research-only framing; no explicit commercial grant located | HOLD |
| Football Charts | Broad daily fixtures/results across 98 leagues | Free tier personal/research only; public app needs paid plan; no raw redistribution | HOLD |
| TheSportsDB | Team/event metadata and schedules | Endpoint limits, incomplete sample response, third-party lineage/rights unresolved | HOLD |
| Metrica sample data | Synchronized tracking and event schema | Anonymous three-game sample; no explicit data licence | HOLD |
| Sport News Africa | AFCON 2027 qualifier coverage | Third-party upstream data, no automated reuse grant | HOLD |

## Effect on project status

- No new source is approved, activated or prediction-ready.
- No competition-coverage credit is added. Discovery coverage remains unchanged.
- Layer 7 remains **BLOCKED**. SkillCorner and StatsBomb are the most relevant new technical leads for historical event/statistics work, but their data-use permissions are not established.
- The five missing competition gaps remain unresolved. Football Charts and TheSportsDB warrant follow-up only if their restrictions can be reconciled with the project's intended public use and retention model.
- Do not scrape ESPN, FBref, Understat, FotMob, Flashscore, or other undocumented/restricted website endpoints as a workaround. A public endpoint or MIT code licence is not a football-data licence.

## References

- SkillCorner Open Data: https://github.com/SkillCorner/opendata
- StatsBomb Open Data: https://github.com/hudl/open-data
- Football Charts developer terms and coverage: https://www.football-charts.com/developers
- Football Charts downloads: https://www.football-charts.com/csv-downloads
- TheSportsDB API and terms: https://www.thesportsdb.com/API.php ; https://www.thesportsdb.com/documentation ; https://api.thesportsdb.com/docs_terms_of_use.php
- Metrica Sports sample data: https://github.com/metrica-sports/sample-data
- Sport News Africa AFCON 2027 page and terms: https://sportnewsafrica.com/en/fixtures/afcon-2027-qualifiers/ ; https://sportnewsafrica.com/en/terms.html
