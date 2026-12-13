# Layer 6 — Premier League 2026/27 rule-evidence retrieval audit

**Audit date:** 1 December 2026  
**Competition/season:** Premier League, 2026/27  
**Scope:** First-party publication discovery and rule-text evidence classification only. No standings or fixture data was collected.

## Official 2026/27 handbook located

The Premier League's official publications page lists **Premier League Handbook 2026/27**, published **31 July 2026**, with a 14.6 MB PDF download.

- Official publication index: https://www.premierleague.com/en/media/publications
- Official 2026/27 handbook PDF: https://resources.premierleague.pulselive.com/premierleague/document/2026/07/31/8a890ff9-176c-4364-a8ff-e08f995e2c86/TM2040_PL-Handbook-and-Collateral-2026-27_Digital_31.07.pdf

The handbook is the correct primary source for 2026/27. The current adjudication previously recorded it as located but not extracted. That remains the correct status after this audit: the connected document retrieval path rejected the 14,574,917-byte PDF as too large, and the connected Firecrawl request could not run because the Firecrawl account had insufficient credits. Neither failure is evidence about the handbook's rule contents.

## Supporting first-party rule evidence — historical versions only

The following official Premier League materials provide useful context but **do not replace clause-level inspection of the 2026/27 handbook**:

1. The Premier League's 4 December 2024 explainer quotes Rules C.4–C.7 from the handbook then in force. It states that in-season positions are ordered by points, goal difference and goals scored; if all three are equal, clubs occupy the same position, subject to C.17. It also explains the separate end-of-season procedure under C.17.
   - https://www.premierleague.com/en/news/4183163
   - The article is dated 4 December 2024 and is not evidence that the wording is unchanged in the 2026/27 handbook.
2. The Premier League's 18 May 2026 explainer states that Rule C.17 of the then-current handbook resolves an undecided championship using, in order: goal difference, goals scored, points in head-to-head matches, away goals in head-to-head matches, and a playoff.
   - https://www.premierleague.com/en/news/4638196/could-the-premier-league-title-be-won-on-goal-difference
   - This is first-party explanatory evidence for the 2025/26 season, not direct extraction of the 2026/27 handbook.

## Technical interpretation for the retained DataSportsAPI snapshot

The retained 2026/27 DataSportsAPI Premier League snapshot was retrieved at `2026-11-27T07:01:22.763491Z`. Its provider-native tie-break string is:

- Goal difference
- Goals scored
- Head-to-head

The retained provider string is not enough to decide how a live table should display teams tied on points, goal difference and goals scored. The first-party historical rule text indicates joint positions during the season at that point; C.17 is a conditional final-classification procedure, not a generic in-season fourth sorting key. The 2026/27 clause-level status therefore remains **NOT VERIFIED** until the current handbook text is inspected.

Do not:
- promote the provider string to an official rule;
- apply head-to-head as an automatic live-table ordering key;
- infer alphabetical or other display ordering as sporting rank;
- assume the 2026/27 wording is unchanged from 2024/25 or 2025/26;
- approve canonical rule use based on this audit.

## Updated evidence classification

| Evidence item | Status |
|---|---|
| Official 2026/27 handbook publication exists | VERIFIED |
| Official publication date shown on publication page | 31 July 2026 |
| 2026/27 handbook clause C.4–C.7 extracted | NOT RETRIEVED |
| 2026/27 handbook clause C.17 extracted | NOT RETRIEVED |
| 2025/26 C.17 official explainer | VERIFIED AS 2025/26 CONTEXT |
| 2024/25 C.4–C.7 official explainer | VERIFIED AS 2024/25 CONTEXT |
| Current 2026/27 in-season rule semantics | NOT VERIFIED |
| Current 2026/27 final-classification rule semantics | NOT VERIFIED |
| DataSportsAPI provider-rule equivalence | NOT VERIFIED CURRENT SEASON |
| Canonical rule eligibility | FALSE |

## Decision

This bounded retrieval audit is complete. It improves source provenance and prevents historical rule text from being mislabelled as current-season evidence. It does **not** close the Premier League rule blocker, alter the 13-competition adjudication, or change Layer 6's **PARTIAL** status.

No provider calls, natural collection, raw-data edits, standings corrections, canonical writes, feature activation, training, prediction, imputation or model-weight changes occurred.
