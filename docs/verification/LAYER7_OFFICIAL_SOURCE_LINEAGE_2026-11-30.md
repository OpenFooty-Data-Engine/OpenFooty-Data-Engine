# Layer 7 official-source lineage review — 30 November 2026

**Decision: official-source identities are mapped where public evidence supports them; DataSportsAPI upstream identity and independence remain unresolved. No metric is approved for model use.**

## Method

Offline review of public official competition, rights-holder and provider publications, alongside the retained DataSportsAPI documentation. No provider requests or natural collection were performed. Provider attribution is limited to the competition, channel, product, season or historical contract stated by the source.

## Competition evidence

| Competition | Official provider evidence | Established | Remaining unknown |
|---|---|---|---|
| Premier League | Opta / Stats Perform | Premier League states Opta collects and analyses its official performance data | Whether DataSportsAPI uses Opta or an independent feed |
| Championship | Opta / Stats Perform | Official Football DataCo statistics partnership includes the EFL Championship | DataSportsAPI upstream and actual overlap |
| Saudi Pro League | Opta / Stats Perform | SPL says Opta feeds power its official stats hub/channels | Field-level scope and DataSportsAPI upstream |
| La Liga | Opta / Stats Perform | Official provider for LALIGA Fantasy performance metrics in 2025/26 | Whether this applies to every official match-stat field |
| LaLiga Hypermotion | Not identified | LALIGA publishes current 2026/27 team statistics | Upstream collector; do not inherit top-flight attribution |
| Serie A | Kama; Hawk-Eye; Math; Sport | Named as official data providers in a 2026/27 match report | Which provider supplies each field; DataSportsAPI overlap |
| Serie B | Not identified | Lega B publishes official season statistics | Upstream provider |
| Ligue 1 | Current provider not identified; historical Opta data documented | LFP supplies official stats; 2023/24 report says 18 seasons of Opta-produced data were retrieved ahead of contract end | Current 2026/27 provider |
| 2. Bundesliga | Base provider not identified; AWS Match Facts only | DFL identifies AWS technology for advanced Match Facts | Base match-statistics collector |

## DataSportsAPI upstream identity

The reviewed [overview](https://datasportsapi.com/docs/), [statistics endpoint](https://datasportsapi.com/docs/fixtures/statistics/) and [data reference](https://datasportsapi.com/docs/reference/) describe DataSportsAPI's API and response schema. They do not identify the upstream event-data collector in the reviewed material.

Therefore:
- DataSportsAPI upstream collector: **UNKNOWN**.
- Official-source independence: **UNRESOLVED**.
- Actual shared-feed overlap: **NOT ESTABLISHED**.
- No comparison is counted as independent corroboration solely because its publisher or URL differs.

## Next evidence required

To establish independence, obtain a DataSportsAPI statement identifying the upstream data origin/feed for each competition and relevant match-statistics fields, then compare it with the official-provider scope above. If not publicly disclosed, retain the dependency as unknown and keep affected comparisons non-independent for validation.

Metric semantics remain separately unresolved: period/group scope, units, metric-specific event rules, ratio denominators and all original conflicts remain subject to the semantic registry. All 17 metric families remain ineligible.

## Source URLs

- **Premier League:** https://www.premierleague.com/en/stats/clarification
- **Championship:** https://www.statsperform.com/insights/expanded-partnership-with-football-dataco/
- **Saudi Pro League:** https://www.spl.com.sa/en/news/spl-clubs-embrace-optaai-in-expanded-stats-perform-partnership
- **La Liga:** https://www.laliga.com/en-GB/news/laliga-fantasy-25-26-llega-cargada-de-novedades-tras-el-exito-de-la-ultima-temporada
- **LaLiga Hypermotion:** https://www.laliga.com/en-ES/stats/laliga-hypermotion/team
- **Serie A:** https://images.legaseriea.it/image/private/fl_attachment/prd/zpzoafpvojl3fj4zkd9e.pdf
- **Serie B:** https://www.legab.it/seriebkt/statistiche
- **Ligue 1:** https://www.lfp.fr/assets/25_26_Reglement_Competitions_29_07_2024_5055b664e4.pdf
- **2. Bundesliga:** https://www.bundesliga.com/en/bundesliga/news/bundesliga-match-facts-aws-match-momentum-34052
- **LFP historical Opta context:** https://www.lfp.fr/assets/20240725_Annexe_1_Rapport_Moral_2023_2024_7254278b94.pdf
- **DataSportsAPI docs:** https://datasportsapi.com/docs/ ; https://datasportsapi.com/docs/fixtures/statistics/ ; https://datasportsapi.com/docs/reference/

## Controls

- Provider requests: 0; natural collection: 0.
- Raw payloads and comparison values unchanged.
- No conflict overwrites, semantic approvals, feature activation, training, prediction or model-weight changes.

## Integration boundary

This source-lineage evidence is linked from the Layer 7 semantic registry. The existing model-readiness JSON and competition-season catalogue remain unchanged in this PR because their content-addressed pins are maintained as a separate generated-artifact chain; a future update to that summary must regenerate and repin the catalogue rather than silently editing the readiness JSON alone.
