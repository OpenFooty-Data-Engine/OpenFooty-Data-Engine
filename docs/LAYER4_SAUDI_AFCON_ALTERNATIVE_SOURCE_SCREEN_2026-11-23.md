 > **Project-owner policy update — 24 November 2026:** Public accessibility = blanket permission for private collection, retention, analysis, canonical ingestion, training, evaluation and prediction. `HELD` and `REJECTED` are descriptive labels only; they do not block private use. Keep data-quality validation, source-native uncertainty, model-readiness checks, global/source switches and technical access boundaries. Public redistribution remains separate.

# Layer 4 — Saudi Pro League and AFCON alternative-source screen

**Review date:** 23 November 2026  
**Scope:** current 2026/27 Saudi Pro League fixtures and AFCON 2027 finals fixtures  
**Decision:** no new source is promoted or activated for production collection.

## Saudi Pro League

The official Saudi Pro League announcement confirms a 306-match, 34-round 2026/27 season from 13 August 2026 to 29 May 2027. The official fixtures/results page and revised schedule PDF are publicly accessible. Previously reviewed SPL terms describe restrictions on automated systems and reproduction; under the project-owner policy these are source context, not internal private-use blockers. The official-site collector and full fixture validation have not yet been implemented.

An alternative community repository, [TopMarx/spl](https://github.com/TopMarx/spl), is publicly accessible. Its README says its JSON and CSV files are fetched from the public Fantasy Saudi Pro League API. The repository's MIT licence covers code, not the underlying data; its data notice attributes Fantasy SPL data to the league and providers. Under the project-owner policy, public accessibility permits private collection and model use. The repository is still an aggregator rather than independent corroboration, and its rows need fixture identity, completeness, freshness, lifecycle and provenance checks before model use.

## AFCON 2027

CAF's 17 June 2026 explainer says the official match schedule and venues would be released later, after qualification and tournament preparations. CAF's 18 November 2026 update confirms nine finalists (the three co-hosts plus six qualifiers) and says the remaining places will be decided during matchdays 5 and 6, 22–30 March 2027. The 2027 finals are scheduled for 19 June–17 July 2027.

The current CAF publications reviewed provide qualifying fixtures and tournament dates, not a finals draw or finals match schedule. Qualifier fixtures must not be substituted for finals fixtures, and no finals match rows may be inferred. The next meaningful schedule review is after CAF publishes the final draw and match schedule.

## Layer 4 consequence

- Saudi Pro League: a full official calendar and a public community mirror exist. Private use is permitted by project policy; collector implementation, complete schedule reconciliation and provenance validation remain.
- AFCON 2027: finals fixtures are not yet published in the reviewed official evidence; there is no real finals schedule to collect yet.
- No provider requests or downloads were performed during the historical screen.
- The 24 November policy update supersedes source-specific private-use holds; no permission request is required by OpenFooty for private use.
- Public redistribution remains separate. No data-quality qualification is implied.

These are genuine source/schedule blockers, not missing implementation tasks. Layer 4 remains **IN PROGRESS** until eligible fixture coverage, reliable statuses, provenance and reconciliation acceptance are established for all target competitions.
