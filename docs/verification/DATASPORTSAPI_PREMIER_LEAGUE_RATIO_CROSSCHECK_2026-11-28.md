# DataSportsAPI ratio metrics — official Premier League match-centre cross-check

**Decision: bounded official cross-check passed for four ratio metrics, with partial numerator-only support for two more. Layer 7 remains INCOMPLETE.**

## Scope and rights boundary

This is a one-fixture technical evaluation using a publicly accessible Premier League match-centre page. Under the revised OpenFooty Data Access & Rights Handling Guideline, the Premier League page is recorded as **TECHNICAL_TEST_ONLY** for this assessment. This does not approve bulk collection, retention of official page payloads, redistribution, training or prediction use. No official HTML/page payload was retained; this repository note preserves only the minimal comparison values, source reference, and provenance needed to explain the audit.

The Premier League's official statistics clarification page says its performance data is collected and analysed by Opta / Stats Perform. DataSportsAPI's upstream lineage for this fixture is not established, so independence of the two data pipelines is **not proven**.

## Fixture and evidence identity

- Competition: Premier League, Matchweek 12
- Fixture: Nottingham Forest 3–2 Chelsea
- Kick-off: 2026-11-27T20:00:00Z
- Official Premier League match-centre: https://www.premierleague.com/en/match/2645313/nottingham-forest-vs-chelsea/stats
- Official statistics clarification: https://www.premierleague.com/en/stats/clarification
- Official page retrieved: 2026-11-28T17:49:46Z
- DataSportsAPI event ID: 235430
- Retained provider artifact: workflow run 46112318603, artifact 15250780488
- Archive SHA-256: 0fa7c493e854216ab593587a67de3116f8f00a3e3ff6ecaab06bddf10c8f9dcf
- Raw file: raw/fixture_statistics_235430.raw
- Provider response retrieved: 2026-11-28T05:30:02.284779Z
- Raw-body SHA-256: 57788d172ef0f20ba1379e43b4cfc68e33ce6490f7d78ed80c1c8c64346d16f1

The provider archive was downloaded and inspected offline. The raw-body hash matches the retained manifest.

## Metric comparisons

| Provider key | Provider home | Provider away | Official match-centre observation | Result |
|---|---:|---:|---|---|
| accurateCrosses | 1/7 (14%) | 4/17 (24%) | Total crosses 7 (14%) / 17 (24%) | Attempts and rounded percentages match; success counts implied by rounded official percentages |
| accurateLongBalls | 27/59 (46%) | 25/60 (42%) | Long passes 59 (46%) / 60 (42%) | Attempts and rounded percentages match; successful counts implied by rounded official percentages |
| tacklesWon | 14/21 (67%) | 8/15 (53%) | Tackles won 14 (67%) / 8 (53%) | Won counts and rounded percentages match; attempt denominators are not directly published |
| successfulDribbles | 5/11 (45%) | 12/23 (52%) | Total dribbles 11 / 23; successful dribbles 5 / 12 | Exact numerator and denominator counts match |
| aerialDuelsWon | 14/23 (61%) | 9/23 (39%) | Aerial duels won 14 / 9 | Won counts match; attempt denominators are not published |
| groundDuelsWon | 35/77 (45%) | 42/77 (55%) | Total duels won 49 / 51; aerial duels won 14 / 9 | Derived ground wins 35 / 42 match if total duels partition into aerial and ground; attempt denominators are not published |
| finalThirdPhaseStatistic | 54/87 (62%) | 74/109 (68%) | No directly comparable field on this match-centre page | Not testable |

### Interpretation

1. **Crosses:** the official page publishes total crosses and completion percentage. The provider's attempts and rounded rates agree on both sides. The successful-cross numerators are implied by the displayed rounded percentages rather than separately printed as counts.
2. **Long passes:** official total attempts and rounded completion percentages agree. Successful-pass numerators are implied by those rounded percentages, not independently printed.
3. **Tackles won:** official won counts and percentages agree. The provider's attempt totals (21 and 15) are consistent with the displayed rounded rates but are not directly exposed by the official page.
4. **Dribbles:** both total and successful counts agree exactly for home and away.
5. **Aerial duels:** official won counts agree; the denominator is not shown.
6. **Ground duels:** the provider's won counts equal official total duels won minus official aerial duels won. This is a derived comparison and depends on the official aggregate being the exhaustive sum of ground and aerial duel wins; the page does not publish ground-duel attempts.
7. **Final third phase:** no direct official equivalent was located on this match-centre page. Do not relabel it as final-third accurate passes without a provider definition.

## Qualification decision

- accurateCrosses: **single-fixture corroborated**, denominator/attempt count and rounded completion rate only.
- accurateLongBalls: **single-fixture corroborated**, denominator/attempt count and rounded completion rate only.
- tacklesWon: **single-fixture partially corroborated**, won count and rounded completion rate; attempts not directly published.
- successfulDribbles: **single-fixture count match**, numerator and denominator.
- aerialDuelsWon: **single-fixture numerator corroborated**, denominator unverified.
- groundDuelsWon: **single-fixture derived numerator match**, denominator unverified and partition assumption explicit.
- finalThirdPhaseStatistic: **unqualified**.

This does not qualify any metric family for production or prediction. One match cannot establish event definitions across competitions, provider completeness, source independence, or denominator populations across the full feed. Preserve the provider-native keys and original raw evidence.

## Controls

- Official source status: TECHNICAL_TEST_ONLY.
- No bulk collection, scheduled scraping, or official-page payload retention.
- No canonical writes or source promotion.
- No metric activation, model feature construction, training, prediction, ledger writes, or model-weight changes.
- No missing values were imputed or denominators inferred as exact where the official page only displayed rounded percentages.

**Layer 7 remains INCOMPLETE.** Next gate: repeat bounded official comparisons for naturally retained samples and obtain metric-specific provider definitions, especially for ground-duel attempts and finalThirdPhaseStatistic.
