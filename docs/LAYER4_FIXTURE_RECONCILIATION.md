# Layer 4 — fail-closed fixture reconciliation utility

## Purpose

The fixture collector has to distinguish fixture identity from roster membership.
A team being on the official season roster does not prove that a particular
ordered home/away pairing or kickoff is correct. This utility provides a
repeatable offline comparison of two retained fixture snapshots.

## Contract

Callers provide explicit, season-scoped canonical keys for competition and
each team. The utility does not infer aliases or use fuzzy matching. Each
input row must retain source ID, source record ID, source URL, retrieval time,
season, competition key and ordered home/away keys.

The comparison emits one case per ordered pairing:

- `MATCH`: the ordered identity and exact timezone-aware UTC instant agree.
- `KICKOFF_CONFLICT`: identity agrees but the UTC instants differ.
- `KICKOFF_UNVERIFIABLE`: at least one kickoff is missing or lacks a timezone.
- `SOURCE_ONLY`: the ordered fixture appears in only one snapshot.
- `AMBIGUOUS_DUPLICATE_PAIRING`: either source has multiple records for the same ordered identity.

Original source values and provenance are retained in each case. A kickoff
difference is never automatically treated as a reschedule; the original and
observed values remain visible for separate evidence review. Reversed home/away
order is a different identity. Duplicate pairings are held rather than
arbitrarily joined.

## Current evidence baseline

The retained 2026/27 OpenLigaDB/OpenFootball comparison found 686/686 ordered
pairings across Premier League and Bundesliga, with 66 calendar-date differences.
The subsequent official schedule review confirmed 57 and left nine Bundesliga
Matchday 24 dates unresolved. A fresh official DFL check on 23 November 2026
confirms Matchday 24 is currently shown only as Tuesday–Thursday, 2–4 March 2027,
and the official matchday page explicitly says it has not yet been scheduled.
The DFL's 5 November announcement says the next exact scheduling round will be
published no later than the week beginning 21 December 2026. Therefore the nine
date differences remain unverified, not confirmed conflicts, and must not be
automatically resolved before that official scheduling update. The La Liga
official-calendar review confirmed
240/380 ordered pairings and held 140 provider pairings containing out-of-roster
clubs. These historical findings remain evidence snapshots; this utility does
not rewrite or retroactively promote them.

## Safety boundary

This is an offline diagnostic only. It does not fetch provider data, alter
retained observations, select a preferred source, merge records, create
canonical fixture IDs, or authorize canonical promotion or prediction use.
Source rights and independence must be qualified separately.


## Retained artifact replay

Use `scripts/reconcile_layer4_collection_artifact.py` to compare the current
season OpenFootball normalized fixture snapshot with retained OpenLigaDB
provider observations from a collection ZIP:

```bash
python scripts/reconcile_layer4_collection_artifact.py openfooty-csv.zip \\
  --output diagnostics/layer4_fixture_reconciliation.json
```

The replay uses explicit season-scoped aliases from the official roster
registers and a small explicit OpenFootball-name crosswalk. Unknown names fail
closed; no fuzzy matching is used. It emits fixture-pairing cases and reruns
OpenLigaDB roster membership against the current alias registry.

OpenFootball local kickoff values are never converted to UTC unless a source
timezone is present. A matching ordered home/away pairing therefore remains
`KICKOFF_UNVERIFIABLE` when the OpenFootball timezone is absent, even if the
OpenLigaDB record has a timezone-aware UTC instant. This is intentional: the
replay cannot verify kickoff instants from local wall-clock values alone.

The report is diagnostic only. It does not change source observations, cache
state, fixture IDs, canonical data, training data or predictions. A roster
pass and matching ordered pairings do not qualify source rights or source
independence.


## Result availability is not a fixture-state transition

The retained-artifact replay keeps three separate observations: fixture status,
result availability, and the provider's completion flag. The OpenFootball adapter
now emits `completed` only when a valid full-time score is present; otherwise its
fixture status is `unknown`. The diagnostic separately records `result_not_reported`
for rows with no score. That result-availability label is not a fixture status and
does not mean the fixture is scheduled. An OpenLigaDB finished flag is not, by
itself, independent score verification.

The replay preserves the provider's result JSON and verification status. It
reports a provider-internal inconsistency when `match_finished_flag=false` but
an `After90Minutes` score exists. All result observations marked unverified
remain unverified; the report never promotes them automatically.

The 22 November retained artifact contains one such inconsistency: OpenLigaDB
match `83243` (SV Werder Bremen vs Hamburger SV) has a 2–0 After90Minutes score
while its finished flag is false. The official Bundesliga Matchday 10 page
records a 4–0 final. This is a held score conflict, not a corrected record.


## Source-native fixture identifiers are optional when the provider has none

OpenFootball's current JSON fixture feed does not expose a provider-native fixture identifier. The normalized artifact preserves a generated fixture key and record hash, but these are not represented as source-native IDs. The reconciliation utility therefore accepts a missing `source_record_id` only when a stable `record_hash` or `fixture_id` is retained. It reports `source_record_id: null` and `source_record_id_kind: not_provided_by_source`; it never fabricates a provider identifier. A row without either a provider ID or a stable record reference is rejected.

This change only relaxes the provenance requirement where the source itself supplies no identifier. It does not relax the exact-UTC kickoff rule: a local wall-clock time without a timezone remains `KICKOFF_UNVERIFIABLE`.


## Fixture status must not be inferred from result availability

The OpenLigaDB response currently exposes `matchIsFinished`, not a full fixture-state enum. A true value supports `completed`; a false value supports only `unknown`, not `scheduled`. Both the collector and offline artifact reconciliation now preserve that mapping and separately mark `future_kickoff_candidate` when the timezone-aware UTC kickoff is after retrieval time and the match is not marked finished. This is not a confirmed scheduled state. Postponed, cancelled and live states remain unclassified unless a source explicitly supplies them. OpenFootball also uses `unknown` when no full-time score is present; its result availability is tracked separately as `result_not_reported`.


## Full Premier League ordered-pairing and date cross-check — 23 November 2026

The current OpenFootball CC0 file `openfootball/england:2026-27/1-premierleague.txt` was compared with the Premier League's official 2026/27 fixture article:

- OpenFootball file: 380 fixture rows; repository commit `9ee7a0c351805c99cc334478a9bf04b7d0432fec`.
- Official article extraction: 381 fixture rows and 380 distinct ordered home/away pairings.
- Ordered home/away pairings: 380/380 matched.
- The official article contains one duplicate ordered pairing, Liverpool vs Brighton, listed on both 24 and 25 October. This is flagged as an official-page inconsistency; no date was selected automatically.
- Excluding that ambiguous duplicate pairing, 379 date comparisons remain: 333 match and 46 differ.
- There were 67 comparisons where both sources explicitly published a kickoff time on the same date; all 67 times matched.
- The official article does not publish a kickoff time for every fixture. No default kickoff time was inferred for untimed rows.
- The 46 date differences remain unresolved observations, not automatically confirmed reschedules. The official page's duplicate pairing is separately held.

Only aggregate counts and the duplicate-pair warning are retained. No raw official-page response, fixture-row payload or row-level mismatch list is stored. This is a manual quality-control comparison, not a production feed or a permission grant.

The comparison verifies ordered fixture-pairing coverage for this EPL file, but does not complete Layer 4: date differences, the official duplicate, missing timezone identifiers and fixture-state coverage remain open.
