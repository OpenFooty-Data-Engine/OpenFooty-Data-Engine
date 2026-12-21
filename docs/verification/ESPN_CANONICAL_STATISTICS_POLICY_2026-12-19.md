# ESPN canonical statistics policy

Recorded 2026-12-19 under the owner's execution authorization. This document
grants no permission by itself. It fixes the rules that later code and approval
records must enforce.

## Scope

ESPN team-summary statistics may become canonical only for an explicitly
approved `(competition, metric)` pair. Approval is separate from collection,
normalisation, identity resolution and promotion validation. Passing any of
those steps does not imply approval.

An approved pair is limited to:

- full-match team statistics;
- competitions with verified canonical fixture identity and source coverage;
- metrics that pass the published metric registry and typed validation;
- records with a source URL, retrieval time, parser version and revision history;
- a scope file whose canonical content hash matches an immutable owner decision.

The canonical scope currently contains 55 owner-approved
(competition, metric) pairs. The immutable approval register contains two
owner decisions; the latest decision is dated 2026-12-19 and its SHA-256 must
match the canonical scope file. A missing file, malformed file, unreadable file,
unknown competition or unknown metric fails closed. Editing the scope invalidates
the recorded hash until a new owner decision is recorded.

This is a canonical-ingestion scope only. It does not authorize model training
or prediction. The ESPN entry in `config/source_controls.json` explicitly
excludes both operations and keeps `model_readiness.training` and
`model_readiness.prediction` false. No ESPN record may enter
`source_model_eligibility` unless a separate, explicit model-use decision
changes those controls.

The approved list includes competitions beyond the seven currently qualified
ESPN collection slugs. Such pairs remain blocked until the adapter's
competition qualification and source-coverage gates pass; scope approval does
not qualify an endpoint or expand the collector's request budget.

## Period

Only full-match statistics are in scope. The canonical `match_statistics`
schema deliberately has no `period` column. A period-specific or ambiguous
record is quarantined as `PERIOD_NOT_FULL_MATCH`. Adding period support later
requires a deliberate schema and validation change, not an inferred value.

## Single-source acceptance

A validated single-source ESPN observation may be promoted inside the approved
scope. This is allowed only where ESPN is the sole legitimate source for that
competition and metric. It is not independent corroboration of any upstream
provider, including when ESPN itself is the transport for another feed.

## Source status

The per-source status field is not a scope grant. ESPN's source status can be
downstream-approved while the statistics scope remains empty. Promotion code
must therefore enforce the scope allowlist in addition to the source activity
gate.

## Superseding the blanket empty-table instruction

The earlier `SOURCE_REGISTER.md` instruction to keep `match_statistics.csv`
empty is superseded. ESPN is an undocumented endpoint with no schema or
stability commitment. Record-level validation, exact identity binding,
full-match confirmation, provenance checks, revision handling and an explicit
scope approval replace the earlier blanket prohibition.

## DataSportsAPI

DataSportsAPI remains retired from active collection. Its adapter, collectors,
workflows, scripts and dedicated tests were removed on 16 December 2026. Raw
artifacts and comparison files remain as inactive historical evidence, and
offline audit utilities that read them remain available. Its provider-policy
entry stays `ENTITLEMENT_BLOCKED`.

## Implementation status at 2026-12-19

| Layer | Status | Evidence |
|---|---|---|
| Qualified collection | Implemented | `QUALIFIED_LEAGUES` has 7 competitions; `config/espn_qualified_competitions.v1.json` records the qualification boundary |
| Archive and revision handling | Implemented | Raw responses are SHA-256 checked; revisions are retained; latest valid observation wins |
| Normalisation | Implemented | `espn_match_statistics.py` emits long-format rows, keeps zero values and quarantines unmapped or invalid metrics |
| Identity binding | Implemented | Exact approved ESPN team link -> canonical UUID -> OpenFootball fixture; no fuzzy or name-only fallback |
| Full-match gate | Implemented | Only `FULL_MATCH` observations enter normalisation |
| Canonical scope | Owner-approved, 55 pairs | `config/espn_statistics_canonical_scope.v1.json` hash matches the latest immutable approval record; qualified-competition gates still apply |
| Owner approval | Recorded | Two immutable owner approvals are present; latest approval is 2026-12-19 |
| Canonical writes | Conditional | Only fully qualified, identity-bound, full-match records within the approved scope may be written |
| Completeness measurement | Implemented | Statistics cells report priority, unit, conflicts, full-match confirmation and scope status |
| Prediction use | Blocked | ESPN source controls explicitly exclude training and prediction; no prediction eligibility is granted by scope approval |

## Qualified and unsupported competitions

Qualified for quarantine collection at the recorded 2026-12-19
qualification boundary: `eng-pl`, `de-bundesliga`, `fr-ligue-1`,
`pt-primeira-liga`, `esp-segunda-division`, `it-serie-b` and
`uefa-champions-league`.

The owner-approved 55-pair canonical scope also lists
`eng-championship`, `es-laliga`, `it-serie-a` and `nl-eredivisie`.
These are not thereby qualified: do not collect or promote them until the
current adapter slug map, official fixture sample and source-coverage evidence
are updated and pass the qualification gate. Other unsupported competitions
include `de-2-bundesliga`, `fr-ligue-2`, `uefa-europa-league`,
`uefa-conference-league`, `sco-premiership`, `tr-super-lig`,
`saudi-pro-league`, `fifa-world-cup` and `afcon`. A missing ESPN mapping is
not evidence that a competition has no statistics; it means this adapter
cannot currently collect them.

## Proposed, not approved, scope

`config/espn_statistics_canonical_scope.proposed.v1.json` remains a
separate proposal with `status: PROPOSED_NOT_APPROVED`; it is not loaded by
ingestion and grants no write permission. The canonical scope file, not the
proposal, is the approved allowlist.

## Promotion gate

A normalised ESPN row reaches `match_statistics.csv` only when all of these are
true:

1. ESPN source activity permits canonical ingestion;
2. the `(competition, metric)` pair is in the approved scope;
3. the scope canonical hash matches an immutable approval record;
4. the ESPN team link is approved and points to an evidence-reviewed canonical
   team;
5. exactly one canonical fixture agrees on competition, season, local date and
   both teams;
6. the observation is full-match;
7. the observation hash chain is intact;
8. any canonical result agrees on the final score;
9. no different canonical value already exists for the same fixture, team and
   metric.

Failure at any step is reported. It is never converted into a successful empty
write.

## Known limits

- ESPN is an undocumented endpoint with no schema or stability commitment.
- The archive stores team summary statistics, not event-level tactical data.
- The registry contains no expected-goals metric, so xG is not collected.
- Period-specific statistics are quarantined because the canonical schema has
  no period column.
- Canonical statistics may be ingested only inside the approved scope and all record-level gates. Prediction use remains separately blocked.
- A zero-row ingestion report is not evidence that a competition has no
  statistics.
