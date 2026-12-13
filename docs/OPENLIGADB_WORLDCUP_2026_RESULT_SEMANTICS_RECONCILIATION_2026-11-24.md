# OpenLigaDB World Cup 2026 — result semantics and kickoff reconciliation

**Reviewed:** 24 November 2026  
**Provider snapshot:** OpenLigaDB `wm26/2026`, 104 rows, captured 22 November 2026 18:04:06 UTC  
**Reference:** [OpenFootball World Cup 2026 JSON](https://github.com/openfootball/worldcup.json/blob/master/2026/worldcup.json), CC0-1.0

## Reconciliation result

- 104/104 OpenLigaDB fixtures matched an OpenFootball fixture by exact ordered home/away pairing.
- 104/104 kickoff instants matched after converting the OpenFootball local time with its explicit `UTC±offset` string.
- 104/104 regulation-time scores were available from OpenFootball's `score.ft`.
- OpenLigaDB's 99 missing `timeZoneID` values remain missing; this reference provides an explicit UTC offset and reproduces the UTC instant, not an IANA timezone identifier.

The row-level provider event ID to reference match-number mapping is in [the CSV map](../diagnostics/openligadb_worldcup_2026_match_reference_map_2026-11-24.csv). The full 104-match CC0 source snapshot, with only match-level fields retained, is in [the reference JSON](../data/reference/openfootball_worldcup_2026_cc0.json). Counts and provenance are in [the machine-readable summary](../diagnostics/openligadb_worldcup_2026_score_semantics_summary_2026-11-24.json).

## Result-kind semantics

| OpenLigaDB result kind | Rows | Cross-source interpretation |
|---|---:|---|
| `After90Minutes` | 9 | Matches OpenFootball `score.ft` |
| `AfterExtraTime` | 9 | Matches OpenFootball `score.et` (cumulative score after extra time) |
| `AfterPenalties` | 4 | Matches `score.et + score.p` (extra-time score plus penalty shootout tally) |
| `Unknown` | 104 | 95 match regulation score; five match after-extra-time score; four match post-penalty aggregate |

The 104 `Unknown` rows are therefore classified:
- 95 `REGULATION_TIME`
- 5 `AFTER_EXTRA_TIME`
- 4 `AFTER_PENALTIES`

The model must not use the raw `Unknown` result as the regulation-time score. For all 104 matched fixtures, the model-feature regulation score is OpenFootball `score.ft`; halftime uses `score.ht`. Extra-time `score.et` and penalty-shootout `score.p` are preserved separately in correction provenance. The OpenLigaDB `AfterPenalties` value is the cumulative extra-time score plus the penalty tally; it is not a normal goals score.

## Implementation

The adapter now applies a separate CC0 reference overlay to `wm26` model features:
- writes the regulation-time and halftime score into model-feature fields;
- records extra-time and penalty values, explicit UTC offset, source URL, source blob SHA and result-kind interpretation in `model_feature_correction_json`;
- adds feature-quality flags for reference reconciliation;
- leaves raw OpenLigaDB result arrays, result-kind labels, kickoff values and raw score fields unchanged.

Tests cover a regulation-only Unknown result, an extra-time result and a penalty-shootout result. The adapter's collection summary reports the number of World Cup rows reconciled and the Unknown-result semantics counts. The next post-merge collection run must confirm all 104 features are persisted.

## Source and limitations

- OpenFootball is CC0-1.0 and community-curated; it is not an official FIFA adjudication.
- Cross-source agreement supports explicit score/time semantics but does not establish official FIFA source authority.
- The OpenLigaDB raw `Unknown`, `AfterExtraTime` and `AfterPenalties` records are preserved unchanged.
- No player-level data is included in this reference file.

**Priority #115 World Cup result-semantics subtask: implementation and cross-source audit complete; post-merge persisted-output confirmation pending.**
