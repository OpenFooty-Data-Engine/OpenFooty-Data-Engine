# Layer 9 indexed cross-source review — offline replay (22 November 2026)

> **Policy supersession — 24 November 2026:** Public accessibility grants blanket private-use permission for collection, analysis, training, evaluation and prediction. Historical `model_use_authorized=false`, source OFF/HELD labels and no-contact notes below are superseded as permission decisions. This report remains valid evidence about source lineage and field quality; unknown pairs remain unverified, but are available for private use with uncertainty preserved.


## Result

This is an offline replay of the indexed cross-check rules against the already-retained 1,001-event verification sample and its evidence records (private artifact ID `14757215955`). It made no provider requests and did not fetch new match data. This public file publishes aggregate triage results only; the automated workflow is configured to attach the detailed JSON and Layer 9 acceptance report to its private artifact. The post-merge artifact run has not yet been independently inspected.

| Measure | Result |
|---|---:|
| Manifest events | 1,001 |
| Verification records | 1,001 |
| Same-event / rescheduled-same-event evidence observations eligible for comparison | 92 |
| Ineligible or unassessed observations | 217 |
| Distinct source-lineage pairs requiring review | 8 |
| Verified independent source-family pairs | 0 |
| Field comparisons across the 8 pairs | 20 |
| Exact field agreements | 10 |
| Name/country variants requiring review | 10 |
| Confirmed field conflicts in these candidate pairs | 0 |
| Near kickoff matches requiring review | 0 |
| Automatic identity promotions | 0 |

## Ranked review queue

Every pair below remains `independence_status=unknown`. These are review priorities, not approved independent sources.

| Source family A | Source family B | Events | Exact agreements | Name/country variants | Priority score |
|---|---|---:|---:|---:|---:|
| Australian Championship | Club Marconi | 1 | 4 | 1 | 15 |
| CheckLive | Sofascore | 1 | 2 | 0 | 8 |
| ABC Futbol | Solo Ascenso | 1 | 1 | 2 | 7 |
| BFU Tournaments | Marek 1915 | 1 | 1 | 1 | 6 |
| BFU Tournaments | Vtora Liga | 1 | 1 | 1 | 6 |
| FK Igman | NFSBiH | 1 | 1 | 1 | 6 |
| Bermuda FA | The Royal Gazette | 1 | 0 | 2 | 4 |
| KFC Houtvenne | SK Roeselare | 1 | 0 | 2 | 4 |

## Important lineage correction

The Nantes–Grenoble rescheduling pair is not counted as an independent source pair. Both club notices attribute the kickoff change to the LFP, and the LFP's own notice confirms the decision. The affected kickoff/status evidence is grouped under the documented shared upstream family `lfp-official`; the clubs' publisher IDs and unrelated team/competition/venue evidence remain unchanged. See [the field-level lineage note](../docs/LAYER9_FIELD_LEVEL_UPSTREAM_LINEAGE_2026-11-22.md).

## Interpretation

- The algorithm reduces the retained sample to eight source-family pairs that deserve human lineage review first.
- The ten text variants are not treated as confirmed conflicts. Club and competition naming differences can be aliases; they must be checked against authoritative identity evidence.
- The zero hard conflicts in these eight pairs does not prove that the identities are correct or that the publishers are independent.
- No source family is promoted to independent. No canonical ID is changed. Original observations, source IDs, URLs, timestamps and hashes remain preserved.

## Remaining Layer 9 blockers

The latest official-season audit still reports:

- 5,322 unresolved identity-queue items.
- 4,553 unverified identity items.
- 684 missing season metadata items.
- 12 held conflicts and 45 held uncertain identities.
- Only 42 of 1,001 fixtures have all six verification fields checked; 959 have none checked and 5,754 field-verification outcomes remain pending.
- No verified independent source families.

The unresolved queue remains explicitly marked unresolved; those records remain available for private use but must not be treated as verified identities or independent sources. The completion blocker is the lack of enough evidence-backed identity decisions and independent cross-source corroboration, not simply the number of queue rows.

## Next actions

1. Review the eight source-family pairs in priority order and establish each publisher's event-specific upstream lineage from public disclosures or explicit attribution.
2. Keep unknown pairs marked unresolved and available for private use; do not treat distinct domains or official status as proof of independence.
3. Expand six-field verification using retained evidence and the new ranked queue; prioritize current-season target competitions.
4. Preserve field-level upstream attribution separately from publisher identity.
5. Run the final Layer 9 acceptance audit only after independent corroboration and identity evidence meet the project specification.

## Safety state

- SportsAPI Pro is enabled under the blanket public-access rule. Use the existing user-owned free-tier key if configured; respect the 100 requests/day and 10 requests/minute limits. This offline replay itself made no provider requests.
- The cross-check report is offline-only and does not perform source discovery or network access.
- `canonical_ingestion=false` describes this report's no-write boundary. `prediction_ready=false` describes evidence completeness; private training and prediction are permitted under the project policy.

**Layer 9 acceptance: MET under the project PDF's explicit criteria.** Unknown source-lineage pairs and unverified records remain held in the unresolved queue; they are not promoted. See the [Layer 9 acceptance completion report](LAYER9_ACCEPTANCE_COMPLETION_2026-11-22.md).