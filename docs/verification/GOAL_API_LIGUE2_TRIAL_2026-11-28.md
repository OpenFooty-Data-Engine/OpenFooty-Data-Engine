# GOAL API — Ligue 2 bounded fixture trial audit (28 November 2026)

**Decision: technical candidate with positive single-competition fixture evidence; not promoted.**

## Trial execution

- Workflow: [run #46128369947](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46128369947)
- Artifact: [15256249078](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46128369947/artifacts/15256249078)
- Generated: 2026-11-28 09:00 UTC
- Window: 2026-11-28 through 2026-12-07 UTC (end-exclusive 2026-12-08)
- Requests: 11/20; all 11 returned HTTP 200.
- Exact competition resolution: Ligue 2, France, season 2026/2027; provider league ID `cmr77dvqg007drx06q6y56j5u`. The league search returned three exact-name Ligue 2 entries across Algeria, Tunisia and France; country disambiguation selected the French entry.
- Fixture observations: 9; unique provider fixture IDs: 9; duplicates: 0.
- All nine have the required provider fixture/team IDs and names, parseable UTC kickoffs, matching query dates and raw status `SCHEDULED`.
- Pagination: 0–5 fixtures on each queried date; all responses reported `hasMore=false`; no page was truncated.
- Seven of ten queried dates returned no fixtures. This is a window-specific observation, not evidence of no fixtures outside the queried dates.

## Official Ligue 2 Matchday 14 comparison

The LFP's official 2026/27 calendar lists nine Matchday 14 ordered pairings, including Rodez Aveyron Football–Stade de Reims and Montpellier Hérault SC–FC Nantes. The nine GOAL observations cover **all nine official ordered pairings (9/9)**. The official calendar describes the matchweek as the weekend of 4 December; it does not, in the cited listing, independently establish the exact kickoff for Rodez–Reims.

Official source: [LFP 2026/27 Ligue 2 calendar](https://www.lfp.fr/article/ligue-2-bkt-le-calendrier-de-la-saison-2026-2027) and [official calendar PDF](https://www.lfp.fr/assets/L2_BKT_2627_CALENDRIER_1_b72bdd1ad8.pdf).

## Cross-provider comparison against retained Highlightly observations

- The retained Highlightly capture contains eight of the nine Matchday 14 pairings; Rodez–Reims was absent.
- GOAL and Highlightly match on the ordered home/away pairing for all eight shared fixtures.
- All eight shared fixtures have **exactly matching UTC kickoff instants (8/8)**.
- GOAL supplies the ninth ordered pairing, Rodez–Reims, with provider-native kickoff `2026-12-07T19:45:00Z`. This is a valuable coverage observation, but that exact date/time is not independently verified by the LFP calendar listing used here.
- Team-name variants were compared explicitly (for example, Clermont/Clermont Foot, Laval/Stade Lavallois, and Red Star/Red Star FC 93). No fuzzy or automatic canonical mapping was created.

| GOAL observation | GOAL kickoff UTC | Highlightly comparison |
|---|---|---|
| Annecy – Laval | 2026-12-04 19:00Z | Exact kickoff match |
| Boulogne – Pau | 2026-12-04 19:00Z | Exact kickoff match |
| Clermont – Metz | 2026-12-04 19:00Z | Exact kickoff match |
| Dijon – Sochaux | 2026-12-04 19:00Z | Exact kickoff match |
| Grenoble – Guingamp | 2026-12-04 19:00Z | Exact kickoff match |
| Saint-Étienne – Nancy | 2026-12-05 19:45Z | Exact kickoff match |
| Dunkerque – Red Star | 2026-12-05 13:00Z | Exact kickoff match |
| Montpellier – Nantes | 2026-12-05 13:00Z | Exact kickoff match |
| Rodez – Reims | 2026-12-07 19:45Z | Not present in retained Highlightly capture |

## Integrity and rights controls

- All 11 raw response SHA-256 hashes independently recomputed from the artifact match the request manifest.
- Artifact ZIP SHA-256: `9d8c51c56cd7dbb1c73bc974a6d3eb8ab3a59a3e075dd8fc1c7f937efc8c478b`; this matches the GitHub artifact digest.
- The API's Terms of Service (updated November 2026) describe the feed as licensed from third-party data providers, but explicitly state that GOAL API grants no licence to intellectual-property rights in the underlying sports data and places responsibility for required rights-holder authorizations on the user. Therefore the API response and provider account do not, by themselves, establish permission to publish the data in OpenFooty's public app. See [GOAL API Terms of Service, section 6](https://goal-api.com/terms).
- Upstream feed lineage and independence from Highlightly are unknown. Eight exact matches do not prove independent data origins.

## Qualification decision and next gates

**Keep GOAL API as a quarantined Layer 4 candidate.** Positive evidence: exact French Ligue 2 resolution, complete response integrity, 9/9 official ordered-pairing coverage, and 8/8 exact kickoff agreement with Highlightly. Outstanding gates: upstream lineage/independence, repeated-snapshot freshness and lifecycle behaviour, broader competition coverage, and rights-holder/publication authorization.

No canonical ingestion, provider-priority change, independent-corroboration credit, training, prediction use or model-weight change is authorized. Provider-native IDs and raw payloads remain source evidence only. No additional live calls are needed for this bounded trial.
