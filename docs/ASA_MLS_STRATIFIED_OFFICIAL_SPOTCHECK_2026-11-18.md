# ASA MLS conflict stratified official spot-check — 2026-11-18

## Purpose and limits

Following the aggregate-only ASA MLS reconciliation, four conflict groups were selected across 2013, 2020, 2023 and 2025 for a small independent check against official Major League Soccer publications.

This is a targeted corroboration sample, not a random or statistically representative sample. It does not resolve the other 13 score conflicts, the 422 ambiguous identities, or the 3,443 unmatched identities. Official publications are corroborating references for these selected results, not a blanket ground-truth guarantee.

## Selected cases

| Season / ASA UTC date bucket | Ordered fixture | ASA score | OpenFootball comparison score | Official corroboration |
|---|---|---:|---:|---|
| 2013 / 2013-11-07 | Sporting Kansas City vs New England Revolution | 3-1 | 3-0 | New England's official media guide records the second leg as a 1-3 away loss after extra time; its box-score section identifies the match at Sporting Park. ASA's home/away score agrees. |
| 2020 / 2020-07-29 | Columbus Crew vs Minnesota United | 1-1 | 2-1 | MLS's match recap records a 1-1 draw after regulation and Minnesota winning the shootout 5-3. ASA agrees with the regulation score. The one-day UTC/local calendar difference is material. |
| 2023 / 2023-12-02 | FC Cincinnati vs Columbus Crew | 2-3 | 3-2 | MLS's official 2025 FC Cincinnati record book records FC Cincinnati 2, Columbus Crew 3 after extra time. The MLS release also confirms Columbus won 3-2. ASA's ordered score agrees. |
| 2025 / 2025-11-29 | Inter Miami CF vs New York City FC | 5-1 | 2-2 | MLS's official conference-final release confirms Inter Miami defeated NYCFC 5-1. ASA agrees. |

## Sources

- New England Revolution official 2023 media guide, 2013 playoff results and box score: https://images.mlssoccer.com/image/upload/v1677789897/assets/ner/4_-_2023_Year-by-Year_History_s8hzdb.pdf
- MLS official 2020 match recap, Columbus Crew SC 1 (3), Minnesota United 1 (5): https://www.mlssoccer.com/news/columbus-crew-sc-1-3-minnesota-united-1-5-mls-back-tournament-match-recap
- MLS official 2023 Eastern Conference Final release: https://www.mlssoccer.com/news/columbus-crew-advance-to-host-mls-cup-presented-by-audi-on-saturday-dec-9
- FC Cincinnati official 2025 fact and record book, 2023 Eastern Conference Final box score: https://images.mlssoccer.com/image/upload/v1739543305/assets/cin/Documents/2025%20Fact%20and%20Record%20Book.pdf
- MLS official 2025 Eastern Conference Final release: https://www.mlssoccer.com/news/inter-miami-cf-to-host-vancouver-whitecaps-fc-in-2025-mls-cup-presented-by-audi

## Findings

- All four selected cases have an official source that supports the ASA score representation.
- The OpenFootball comparison score differs in all four selected cases. The 2020 case is especially important: official MLS reports 1-1 after regulation and a 5-3 penalty shootout, while the ASA score is 1-1. The OpenFootball value 2-1 is not supported by the official recap's regulation score and remains unexplained.
- The 2013 and 2020 cases demonstrate why date handling must distinguish ASA UTC timestamps from local match-day dates.
- These four checks do not establish that ASA is globally more accurate than OpenFootball. They establish only that the selected conflicts should not be “fixed” by automatically treating OpenFootball as ground truth.

## Decision

Keep all 17 conflict groups held for source-level review. Preserve both source observations and the official corroboration references. Do not rewrite ASA or OpenFootball values, infer a universal winner, promote records to canonical storage, train models, or grant prediction-ready credit.

Next: extend stratified official corroboration to additional conflict groups, then independently classify the remaining ambiguous identities. Cross-competition ASA reconciliation and Fjelstul residual identity analysis remain separate pending gates.
