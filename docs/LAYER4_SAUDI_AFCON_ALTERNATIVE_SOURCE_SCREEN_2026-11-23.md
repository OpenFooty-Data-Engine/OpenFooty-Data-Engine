> **Project-owner policy update — 24 November 2026:** Public accessibility = blanket permission for private collection, retention, analysis, canonical ingestion, training, evaluation and prediction. Source lifecycle labels such as `HELD` and `REJECTED`, and earlier source-specific private-use holds, are historical metadata only; they do not block use. The sources previously listed as held have been re-enabled where their source switch was OFF. Keep data-quality validation, source-native uncertainty, model-readiness flags, global/source switches and technical access boundaries. Public redistribution remains separate.

# Layer 4 — Saudi Pro League and AFCON alternative-source screen

**Review date:** 23 November 2026  
**Scope:** current 2026/27 Saudi Pro League fixtures and AFCON 2027 finals fixtures  
**Decision:** no new source is promoted or activated for production collection.

## Saudi Pro League

The official Saudi Pro League announcement confirms a 306-match, 34-round 2026/27 season from 13 August 2026 to 29 May 2027. The official fixtures/results page is a public reference, but the previously reviewed SPL terms restrict automated systems and reproduction/reuse without prior written authorization. The source remains held and no official-site automated request or schedule extraction was performed.

An alternative community repository, [TopMarx/spl](https://github.com/TopMarx/spl), was discovered. Its README says its JSON and CSV files are fetched from the public Fantasy Saudi Pro League API. The repository's MIT licence is explicitly limited to its code, scripts and tooling. Its data notice says all Fantasy SPL data remains the property of the Saudi Pro League and its data providers and that use is subject to the league API terms. Therefore the repository's MIT code licence does not license the underlying fixture data. It is a source lead for further assessment, not an approved substitute or an independent source. No repository data was downloaded or collected by OpenFooty.

## AFCON 2027

CAF's 17 June 2026 explainer says the official match schedule and venues would be released later, after qualification and tournament preparations. CAF's 18 November 2026 update confirms nine finalists (the three co-hosts plus six qualifiers) and says the remaining places will be decided during matchdays 5 and 6, 22–30 March 2027. The 2027 finals are scheduled for 19 June–17 July 2027.

The current CAF publications reviewed provide qualifying fixtures and tournament dates, not a finals draw or finals match schedule. Qualifier fixtures must not be substituted for finals fixtures, and no finals match rows may be inferred. The next meaningful schedule review is after CAF publishes the final draw and match schedule.

## Layer 4 consequence

- Saudi Pro League: a full official calendar exists, but the available official and community alternatives do not establish an approved automated collection and downstream-use path.
- AFCON 2027: finals fixtures are not yet published in the reviewed official evidence; there is no real finals schedule to collect yet.
- No requests were sent to rights holders.
- No restricted official endpoint was queried, no community repository data was downloaded, and no source switch was changed.
- No canonical data, prediction, training or redistribution permission is added.

These are genuine source/schedule blockers, not missing implementation tasks. Layer 4 remains **IN PROGRESS** until eligible fixture coverage, reliable statuses, provenance and reconciliation acceptance are established for all target competitions.
