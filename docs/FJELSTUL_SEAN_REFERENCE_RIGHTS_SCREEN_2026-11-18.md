# Fjelstul and Sean reference provenance / rights screen — 2026-11-18

## Purpose and decision

This is a source-lineage and licence screen for using the pinned Fjelstul English Football Database and the Sean Elvidge England League Results dataset as research references during residual identity diagnostics. It is not legal advice.

**Decision: research-only reference use may continue with attribution and licence notices; neither dataset is approved as a production ingestion source, prediction/training source, or blanket independently verified ground truth.** The project must preserve the distinction between the licence a compiler grants in original contributions and rights held by upstream sources.

## Fjelstul English Football Database

- Pinned source: `jfjelstul/englishfootball`, commit `ff3c37698065476e1852243685da6b756a580b9f`.
- The pinned README identifies 208,028 match rows and states that the data are coded based on information from Wikipedia, with some cross-checking against other sources, including official sources.
- The package metadata and README identify CC BY-SA 4.0. Attribution must identify Joshua C. Fjelstul, Ph.D., the database/copyright notice, the repository, the licence, and modifications.
- The author supplies the database as-is and disclaims warranties, including accuracy and non-infringement.
- No row-level source citations are supplied in the matches CSV. The README's broad source description is not enough to certify the provenance of each individual result.

**Use decision:** retain as a research-only comparison/reference under the declared CC BY-SA 4.0 terms, subject to required attribution and ShareAlike treatment if adapted material/database is shared. Do not assume that the licence resolves any third-party rights that may apply to individual underlying content. No production promotion.

## Sean Elvidge England Football Results

- Reference: `seanelvidge/England-football-results`, current `main` snapshot retrieved by the audit; SHA-256 is recorded in each generated artifact.
- The README describes a date-bearing results dataset with Date, Season, HomeTeam, AwayTeam, Score, hGoal, aGoal, Division and Tier.
- The LICENCE states that CC BY 4.0 applies only to rights Sean Elvidge holds in the compilation, original contributions and documentation; it does not relicense third-party material.
- The LICENCE names a broad source set including RSSSF, Curley & Malmedal, wfc.net, footballcsv, OpenFootball, Wikipedia, Statto, 11v11, football-data.co.uk and BBC. It does not assign an upstream source to each row.
- RSSSF's charter says its archive data are subject to copyright. Free public access is not an open reuse licence.

**Use decision:** use only as a secondary research comparison with attribution to Sean Elvidge and preservation of CC BY 4.0 notices for the rights he holds. The third-party lineage remains unresolved at record level; do not treat the full CSV as rights-cleared or independent ground truth. No redistribution of third-party material, production ingestion, training or prediction use.

## Diagnostic methodology safeguard

The residual audit must not conflate a score conflict with an unresolved team identity.

- First count candidate fixture identities using season plus normalized ordered home/away names.
- Count score agreement/disagreement separately for unique identity candidates.
- Treat repeated identity candidates as ambiguous, not as unique matches.
- Use alias periods only to classify names for which no unique identity candidate is available.
- The pinned Fjelstul matches CSV does not contain an individual match-date field. The date in Sean's reference cannot be directly compared with a Fjelstul match date from that file; season-year overlap is not exact-date chronology.
- A candidate bridge is not independent score verification. Any future adjudication requires a dated, independently sourced and rights-compatible reference.

## Source references

- Fjelstul pinned README: https://github.com/jfjelstul/englishfootball/blob/ff3c37698065476e1852243685da6b756a580b9f/README.md
- Fjelstul package metadata: https://github.com/jfjelstul/englishfootball/blob/ff3c37698065476e1852243685da6b756a580b9f/DESCRIPTION
- Sean README: https://github.com/seanelvidge/England-football-results/blob/main/README.md
- Sean licence and source notices: https://github.com/seanelvidge/England-football-results/blob/main/LICENCE.md
- RSSSF charter: https://rsssf.org/charter.html
- Creative Commons database FAQ: https://creativecommons.org/faq/#can-i-conduct-textdata-mining-on-a-cc-licensed-database

## Operational controls

- No production writes.
- No canonical ingestion.
- No model training.
- No prediction-ready credit.
- No source superiority inference from a limited comparison.
- Keep raw source observations and hashes separate from aggregate-only audit outputs.
