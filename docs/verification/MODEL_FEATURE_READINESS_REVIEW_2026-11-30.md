# Model-feature readiness review — 30 November 2026

**Decision: NOT PREDICTION READY.** Weighted scoring, training and prediction remain disabled.

This is an offline review of retained reports and current feature contracts. It is not a new prediction run, a model-performance evaluation or a request for fresh provider data.

## Model contract — unchanged

| Component | Weight |
|---|---:|
| Recent form | 20% |
| Goals scored | 10% |
| Goals conceded | 10% |
| Home/away | 10% |
| Strength of schedule | 15% |
| Player availability | 5% |
| Tactical analysis | 30% |
| Playing style / defensive structure / attacking approach / tactical compatibility | 6% / 7% / 7% / 10% |

The history window remains exactly ten completed matches: latest five weighted 60%, preceding five weighted 40%. Missing components are not imputed and remaining weights are not renormalized.

## Component readiness

| Component | Implementation/evidence state | Production readiness |
|---|---|---|
| Recent form, goals for/against, home/away | Temporal feature builder exists; exact pre-kickoff ten-match rules are specified and tested | Not ready until fixture identity, lifecycle, freshness and provenance gates pass |
| Strength of schedule | Calculation and strict v1 contract implemented | Not ready; as-of standings and canonical identity evidence remain incomplete |
| Player availability | FPL and DataSportsAPI observations retained | Not ready; no validated player-to-team impact score |
| Playing style, defensive structure, attacking approach | Historical tactical feature builder exists | Partial; archive ends 8 November and is one competition with unresolved upstream lineage |
| Tactical compatibility | Candidate interaction formula tested offline | Not approved; evidence does not establish stable incremental value |

## Retained evidence status

### Layer 6 — standings and team performance

- 42 same-date official rows: 42 exact, zero conflicts.
- 52-row official expansion: 49 direct exact and three later adjudicated.
- Additional evidence sets remain separately scoped: 18 SPFL/Saudi rows, 20 Europa League rows / 180 fields, and 20 Premier League rows / 80 fields.
- Layer 6 remains partial because per-record lineage, tie-break metadata, deductions, postponed-match semantics and source as-of timestamps are incomplete.

Source: `data/verification/layer6_standings_validation_update_2026-11-29.json`.

### Layer 7 — match statistics

- 11 completed fixtures across nine competitions.
- 17 observed metric families.
- 75 comparison records: 63 exact, four rounded, eight conflicts.
- 145 scalar values: 124 exact, eight rounded, 13 conflicts.
- xG remains excluded where methodology equivalence is not established. Ratio, period and metric-definition gaps remain.

Source: `data/verification/datasportsapi_official_statistics_consolidated_2026-11-28.json`.

### Layer 8 — player availability

FPL:
- Four archived snapshots; 674 players across 20 Premier League teams.
- 277/674 missing news timestamps and next-round chance values; 280/674 missing current-round chance values.
- Nine of 20 teams had latest available news older than seven days at the 29 November retrieval.
- 97 records changed between the two adjacent snapshots reviewed; changes are provider feed observations, not proof of fitness, selection or impact.

DataSportsAPI:
- Four fixtures across four competitions; 118 squad records.
- 17 records had an injury object; 101 did not. Null injury objects remain unknown.
- Zero suspension entries does not establish suspension completeness.

Layer 8 remains partial; no player-impact score is validated.

Sources: `docs/verification/FPL_AVAILABILITY_2026-11-29_TECHNICAL_AUDIT.md` and `data/verification/layer8_prematch_availability_aggregate_2026-11-29.json`.

## Tactical compatibility — not approved

The candidate formula used 280 training matches and 72 holdout matches. The form-plus-interaction MAE was 1.324 versus 1.353 for the form-only baseline, but the paired 95% bootstrap interval for the MAE change was −0.086 to +0.030 and includes zero. The experiment used one competition and one source, whose upstream per-record lineage remains unresolved.

No compatibility score was generated; the 10% component remains null/not-ready.

Source: `data/verification/tactical_compatibility_validation_2026-11-27.json`.

## Unified feature and model state

- Weighted scoring is not implemented/enabled.
- No prediction score or probabilities are emitted.
- Training and prediction remain disabled.
- The original weights and ten-match 60/40 history policy are unchanged.
- No missing-value imputation or missing-component weight renormalization is allowed.

## Next gates

1. Complete competition, season and team identity review before cross-provider feature joins.
2. Obtain fresh current-season completed-match history with exact kickoff, explicit final lifecycle, provenance and hashes.
3. Complete standings as-of, tie-break, deductions and postponed-match validation.
4. Expand official match-statistics field validation and retain unresolved metric conflicts.
5. Continue natural FPL snapshots and validate freshness and player-role impact; preserve unknowns.
6. Repeat tactical compatibility validation only with broader multi-competition, multi-source chronological evidence.
7. Connect feature completeness and provenance to the app-facing contract without enabling weighted scoring until all components are ready.

Machine-readable report: `diagnostics/model_feature_readiness_review_2026-11-30.json`.


## Revision 2 — retained evidence refresh, 30 November 2026

This update incorporates the completed Layer 6 raw standings manifest, full Layer 7 metric-to-raw lineage, the fifth FPL availability snapshot and the 18-team Bundesliga official-profile identity review. The production-readiness decision is unchanged: **NOT PREDICTION READY**.

### Layer 6 — standings provenance

- Thirteen retained standings responses contain 282 rows. All 13 HTTP responses were 200 and all raw hashes verify.
- Provider-native tieBreakRule and scoreUnit are preserved.
- Upstream source identity remains unknown and official publisher as-of timestamps are not exposed.
- The RFEF Circular 84 index was located, but the primary PDF content and official tie-break rules have not been verified. Deductions, postponed-match timing and split/group-table semantics remain open.

### Layer 7 — full metric-to-raw lineage

- All 75 comparison scalar records across 11 fixtures now have retained source-level detail.
- 73 metric-family/period link rows: 51 unique raw-item links and 22 explicit ambiguous multi-period/group matches.
- All 11 raw fixture hashes verify; zero raw fixtures are missing and zero comparison records remain without detail.
- Eight comparison fixtures show the historical snapshot-summary/raw count discrepancy documented in the raw replay sidecar.
- Raw correspondence is not official semantic equivalence. Metric definitions, units, periods, denominators and upstream-source independence remain unapproved; xG remains excluded.

### Layer 8 — availability timeline

- Five retained FPL snapshots cover 20 Premier League teams and 675 unique players in the latest snapshot.
- Latest snapshot: 275 missing news timestamps, zero future timestamps, zero missing minutes and zero missing starts.
- The 29–30 November adjacent comparison has 25 status changes, 25 next-round chance changes, 12 news timestamp changes, 187 minutes changes and 132 starts changes; one player was added.
- These are observations only. No player-to-team impact method has passed prospective validation; the 5% component remains inactive.

### Team identity

- 156 canonical teams and 156 confirmed 2026/27 memberships remain in the registry.
- Eighty-one sporting-club identities are now evidence-reviewed; 75 remain unreviewed.
- One hundred and sixty-two source links are approved (81 exact OpenFootball rows plus 81 official profile links); 81 official display aliases are accepted.
- No API provider crosswalk is approved. 34 teams still lack a matched official profile reference.
- The 63 decisions keep sporting-club identities separate from SAD/corporate legal entities, leave association_scope null, and do not claim upstream independence.

### Readiness and next gates

The unified feature record remains fail-closed: weighted scoring is not implemented, prediction-ready is false, and no score or probabilities are emitted. Original weights and the ten-match history policy are unchanged; no imputation, missing-component renormalization, training, prediction, feature activation or production writes occurred.

The read-only engine-to-app readiness bridge is now pinned and merged. Remaining non-collection work is exact app-to-engine competition-season crosswalk review, the 111 pending team identity candidates, Layer 6 publisher/as-of and provider-rule qualification, Layer 7 semantic equivalence, and prospective Layer 8 impact validation. The app's legacy readiness matrix remains seven NOT_READY, zero PARTIALLY_READY and zero PREDICTION_READY until the engine-backed matrix is joined.


## Revision 3 — completed offline contracts, 30 November 2026

The production decision remains **NOT PREDICTION READY**. This revision reconciles the latest merged identity, Layer 6, Layer 7 and Layer 8 evidence. It does not activate scoring, training or prediction.

### Team identity

- 156 canonical teams and 156 confirmed memberships.
- Eight sporting-club identities evidence-reviewed; 148 remain unreviewed.
- 164 source links, 16 approved at sporting-club identity scope, and eight accepted official display aliases.
- Zero provider API links approved; 53 official profile references remain unmatched.
- AFC Bournemouth was reviewed as a sporting-club identity and official display alias only. Country/association scope and legal-entity identity remain unresolved.

### Layer 6 — per-snapshot lineage and as-of

- The offline register covers 13 retained standings snapshots and 282 standing rows, with 13 unique verified raw hashes and 13 HTTP 200 responses.
- Upstream publisher identity remains unresolved for all 13 records.
- Provider-table and official-publisher as-of timestamps are not exposed in the retained manifest.
- Official rule text is now verified for four current-season scopes and partially/final-classification verified for two more. Provider equivalence remains conditional or incomplete, and no canonical rule use is approved; Layer 6 remains PARTIAL.

Source: `data/verification/layer6_lineage_asof_register_2026-11-30.json`.

### Layer 7 — metric semantic and raw-link registry

- Seventeen metric families, 73 raw-item links, 51 unique links and 22 ambiguous links.
- 75 comparison records include eight preserved conflicts; 145 scalar values include 13 preserved conflicts.
- Zero semantic equivalence approvals and zero model-eligible metrics.
- xG and tackles-won ratios remain excluded; upstream lineage and official-source independence remain unresolved.

Source: `data/verification/layer7_metric_semantic_registry_2026-11-30.json`.

### Layer 8 — player-impact readiness

- Five name-free timeline snapshots, 675 unique players and 3,371 player records.
- The latest snapshot has 275 missing news timestamps; the retained timeline does not report a missing-chance count.
- Four selected squad audits contain 118 records: 17 with injury objects and 101 without. Null injury objects remain unknown.
- The new impact contract confirms no validated role/importance method, no replacement-adjusted impact and no prospective player-to-team outcome evaluation. The 5% availability component remains inactive.

Source: `data/verification/layer8_player_impact_readiness_2026-11-30.json`.

### Tactical compatibility — still inconclusive

The candidate formula's form-plus-interaction MAE is lower than the form-only baseline in the retained 72-match holdout, but the paired 95% bootstrap interval for the MAE change crosses zero. The interaction-only sign accuracy is below the form-only baseline. The experiment remains one competition / one source, with unresolved upstream lineage. No compatibility score is generated and the 10% component remains inactive.

### Overall gate

The engine's competition-season catalogue still contains zero prediction-ready rows. Global feature evidence is not yet scoped to exact competition-season identities. The app's read-only bridge has a pinned crosswalk, but the current app legacy Premier League row still lacks an exact canonical season identity. The model weights and ten-match 60/40 history policy remain unchanged. Missing values are not imputed and missing component weights are not renormalized.

All work in this revision was offline. No provider requests, natural collection, fixture promotion, database writes, prediction-ledger writes, training or production scoring occurred.


## Revision 4 — reconcile official Layer 6 rules adjudication, 30 November 2026

The readiness report now consumes the dedicated 13-snapshot official-rule adjudication register. This corrects the previous summary, which understated the retained official-rule work.

### Official rule evidence coverage

Across the 13 DataSportsAPI 2026/27 standings snapshots:

- Four current-season rule scopes have verified official text: Bundesliga, 2. Bundesliga, UEFA Europa League and UEFA Conference League.
- Two more scopes are partial or final-classification only: Serie A and Segunda División.
- One scope has prior-season-only evidence (Ligue 1).
- Two current-season official documents are located but their clauses were not retrieved (Premier League and Championship).
- Three competitions remain unverified (Premiership, Saudi Pro League and Serie B).
- The La Liga / Primera scope remains unextracted; the retained RFEF transcription is Segunda-specific.
- **Zero of 13** snapshots are approved for canonical rule use.

### Why verified text does not activate canonical standings

- DFL provider metadata lists goal difference and goals scored only. Those criteria are conditionally equivalent before both direct-comparison fixtures have been played; after both, official head-to-head criteria also apply.
- UEFA league-phase Article 18 contains ten ranking criteria; the provider summary includes only the first five. The final ranking sequence applies after the league phase, not to an unfinished mid-phase table.
- Serie A and Segunda rule evidence is limited to the documented final-classification scope; it does not establish all live in-season tie states.
- Points-award, withdrawal, suspension and postponement provisions are competition-specific. They are not generalized into a common points-deduction or lifecycle rule.
- Provider zone labels are not treated as official split-table rules.

### Lineage remains unresolved

All 13 snapshots retain raw hashes and provider retrieval timestamps, but the upstream publisher is unknown and official publisher as-of timestamps are not exposed. Rule text is global adjudication evidence and is not joined to the eight canonical engine competition-season rows by name or season label.

Source: `data/verification/layer6_official_rules_adjudication_2026-11-30.json`.

The model readiness decision remains **NOT PREDICTION READY**. No canonical standings promotion, feature activation, training, prediction, imputation, or model-weight change occurred.


## Revision 5 — Premier League sporting-club profile review, 30 November 2026

Twelve additional Premier League 2026/27 clubs now have individually reviewed official club-profile evidence: Arsenal, Aston Villa, Brentford, Brighton & Hove Albion, Chelsea, Coventry City, Crystal Palace, Everton, Fulham, Hull City, Ipswich Town and Leeds United.

The 12 decisions approve only men's senior first-team sporting-club identity and the official display alias. They use each club's exact already-confirmed Premier League membership, the corresponding official Premier League profile and the club's official website. They do not infer legal-entity identity, national-association scope or upstream provider independence.

The resulting registry contains 20 reviewed identities, 40 approved source links, 20 accepted aliases and 136 remaining unreviewed candidates. The Premier League competition-season row has 13 reviewed and seven unreviewed identities. No provider API links were approved; the competition-season catalogue still has zero prediction-ready rows.

Source: `data/identity/openfootball_seed_2026-11-29/official_club_profile_decisions.v1.json`.


## Revision 6 — complete Premier League identity review, 30 November 2026

The remaining seven Premier League clubs now have individual official profile and club-website references: Liverpool, Manchester City, Manchester United, Newcastle United, Nottingham Forest, Sunderland and Tottenham Hotspur. Combined with the prior 13 Premier League reviews, all 20 men's senior first-team clubs in the 2026/27 Premier League membership roster are now identity-reviewed.

The overall identity ledger now contains 27 reviewed teams across four competitions, 54 approved source links and 27 accepted official display aliases. There are 129 unreviewed identities and 34 still missing official profile references. The Premier League identity review queue is empty.

The decisions remain limited to sporting-club identity and display aliases. No legal-entity identity, national-association scope or upstream provider independence is inferred. Provider API crosswalk approvals remain zero, and no competition-season row is prediction-ready.


## Revision 7 — Bundesliga sporting-club profile review, 30 November 2026

Eighteen Bundesliga 2026/27 sporting-club identities now have individually reviewed official profile evidence. The official membership decisions confirm 18/18 memberships, with 15 exact name matches and three explicit one-to-one variants. The retained official Bundesliga profile index provides one unique profile reference per team, and the corresponding official club websites are linked from those profiles.

The identity registry now records 45 evidence-reviewed teams across five competition scopes, 90 approved source links and 45 accepted official display aliases. There are 111 unreviewed identities, including 34 teams still lacking a matched official profile reference. The Bundesliga queue is empty; six other competition-season scopes retain 111 candidates.

These approvals are limited to sporting-club identity and official display aliases. Country/association scope, legal-entity relationships and upstream provider independence remain unresolved. No API provider crosswalk links were approved. The competition-season catalogue remains at zero prediction-ready rows, and no model, prediction or ledger behaviour was changed.

Source evidence: `data/identity/openfootball_seed_2026-11-29/official_club_profile_decisions.v1.json`, `official_club_profile_reference_index.v1.json`, `official_membership_decisions.v1.json`, and the exact official Bundesliga profile and club-site URLs recorded in the identity registry.


## Revision 8 — Ligue 1 sporting-club profile review, 30 November 2026

Eighteen Ligue 1 2026/27 sporting-club identities now have individually reviewed official profile evidence. The official membership ledger confirms 18/18 memberships: nine exact name matches and nine explicit one-to-one variants. The retained official profile index records unique extracted profiles for all 18 clubs. Direct manual retrieval returned page titles for 16; Strasbourg and Troyes profile endpoints were unavailable during this check, so their retained extracted references and official-list names remain the basis of review.

The identity registry now records 63 evidence-reviewed teams across six competition scopes, 126 approved source links and 63 accepted official display aliases. There are 93 unreviewed identities, including 34 teams still lacking a matched official profile reference. The Ligue 1 queue is empty; five other competition-season scopes retain 93 candidates.

These approvals are limited to sporting-club identity and official display aliases. Country/association scope, legal-entity relationships and upstream provider independence remain unresolved. No API provider crosswalk links were approved. The competition-season catalogue remains at zero prediction-ready rows, and no model, prediction or ledger behaviour was changed.

Source evidence: `data/identity/openfootball_seed_2026-11-29/official_club_profile_decisions.v1.json`, `official_club_profile_reference_index.v1.json`, `official_membership_decisions.v1.json`, and the official Ligue 1 profile URLs recorded in the identity registry.


## Revision 9 — Eredivisie sporting-club profile review, 30 November 2026

Eighteen Eredivisie 2026/27 sporting-club identities now have individually reviewed official profile evidence. The official membership ledger confirms 18/18 memberships: nine exact name matches and nine explicit one-to-one variants. The retained official profile index records successful extraction for all 18, and direct manual retrieval returned the official profile title for each club.

The identity registry now records 81 evidence-reviewed teams across seven competition scopes, 162 approved source links and 81 accepted official display aliases. There are 75 unreviewed identities, including 34 teams still lacking a matched official profile reference. The Eredivisie queue is empty; four other competition-season scopes retain 75 candidates.

These approvals are limited to sporting-club identity and official display aliases. Country/association scope, legal-entity relationships and upstream provider independence remain unresolved. No API provider crosswalk links were approved. The competition-season catalogue remains at zero prediction-ready rows, and no model, prediction or ledger behaviour was changed.

Source evidence: `data/identity/openfootball_seed_2026-11-29/official_club_profile_decisions.v1.json`, `official_club_profile_reference_index.v1.json`, `official_membership_decisions.v1.json`, and the official Eredivisie profile URLs recorded in the identity registry.
