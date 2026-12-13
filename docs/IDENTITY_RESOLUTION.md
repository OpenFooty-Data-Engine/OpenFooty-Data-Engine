# Layer 9 identity resolution register and unresolved queue

## Purpose

Layer 9 must match team, fixture, competition and season identities across sources while preserving the original observations. Ambiguous mappings are held; a mapping is promoted only when its evidence is recorded. The identity builder implements that rule for the retained SportsAPI Pro qualification sample.

## Offline operation

`scripts/build_identity_resolution_queue.py` consumes only:

- the private `fixture_sample_manifest.json`;
- the private `verification_records.json`, which were built from the retained public evidence packet.

It makes **zero provider requests**. It does not call a live API, fuzzy-match names, alter the frozen sample, or write to canonical production storage.

The stratified fixture audit workflow creates three private artifacts:

- `identity_resolution_register.json` — evidence-supported team, competition, country and fixture mappings;
- `unresolved_identity_queue.json` — unresolved, ambiguous, conflicting, uncertain, alias-review and missing-season-metadata items;
- `identity_resolution_summary.json` — counts by entity type and queue status.

The files are uploaded with the private stratified sample artifact. Raw provider-native IDs and original observations remain in that access-controlled artifact; they are not copied into the public evidence packet.

## Resolution rules

- Only source-native IDs are used to group observations. Names are not fuzzy-matched.
- Exact `match` and documented `alias_only` outcomes may support a mapping when all retained evidence agrees on one canonical-name candidate.
- Where official sources use a documented sponsor or registered-name variant, evidence may carry an explicit `identity_resolution` claim: `relationship` (`documented_alias` or `sponsor_alias`), `canonical_name`, `alias_names`, a written `basis`, and a supporting `basis_url`.
- An explicit alias claim is accepted only when its evidence has event context classified as `same_event` or `rescheduled_same_event`. The canonical claims must agree, and every source-native name and observed evidence value must be covered by the canonical name or the declared aliases. Uncovered or conflicting names remain `ambiguous`; missing/insufficient event context remains `held_uncertain`.
- Explicit alias metadata never overrides a `mismatch`, `uncertain` or `not_found` field outcome. It is a documented crosswalk, not fuzzy matching.
- A canonical ID is generated deterministically from entity type, country scope and the evidence-supported canonical name. It is an internal OpenFooty ID, not a provider ID.
- A fixture canonical ID is generated only when the specific fixture's home team, away team, competition, country and UTC kickoff are all supported and the required entity mappings exist.
- Conflicting names or country scopes are marked `ambiguous`; mismatches are `held_conflict`; uncertain or not-found evidence is `held_uncertain`; records without evidence remain `unverified`.
- Alias mappings remain traceable to their evidence. If different official observations provide conflicting canonical-name candidates, the mapping is held instead of guessed.
- Country identifiers use a checked ISO 3166-1 alpha-2 allowlist as the canonical key; differing country-name spellings are retained as aliases. Provider-specific codes such as `EN`, `NX`, `WA` and `XK` remain queued until an explicit subdivision/country crosswalk is supported.
- The source sample exposes `tournament_id` but no explicit `season_id` or season label. Each season-scoped tournament ID is therefore retained in the queue as `missing_season_metadata`; the builder does not infer a season.
- Fixture status verification is retained separately from fixture identity. An uncertain status does not silently change a supported team or competition mapping.

## Independence and permissions

An identity mapping does not establish that its evidence publisher is technically independent of SportsAPI Pro. The source-family independence field is retained unchanged. The SportsAPI Pro operation allowlist remains `qualification` only; no canonical ingestion, training or prediction permission is granted by this builder.

## Acceptance checks

The test suite verifies that:

1. evidence-backed mappings have canonical IDs and evidence references;
2. valid ISO country codes resolve through the code while preserving name variants, and non-standard codes remain held;
3. alias mappings are traceable and remain distinguishable from exact matches;
4. conflicting mappings are held in the unresolved queue;
5. a fixture is not promoted when any required identity field or kickoff is unresolved;
6. missing season metadata is explicitly queued;
7. original observations and their hashes are preserved;
8. the manifest and verification-record event IDs must match exactly;
9. the process reports zero provider requests;
10. explicit documented-alias claims require same-event/rescheduled-event context and cover every observed name; conflicts and insufficient context remain held.


## External official competition-season evidence

The optional `external_season_evidence` packet is a separate, manually curated input to
`build_identity_resolution_outputs`. It is not fixture-field evidence and is never
constructed from SportsAPI Pro match-detail metadata.

Packet shape:

- `schema_version: 1`
- `evidence: []`, containing one accepted record per exact source-native
  `tournament_id`
- exact `source_native_competition_id`, `source_native_competition_name`,
  `source_native_tournament_name`, and `country_alpha2` matching the frozen sample
- explicit `canonical_competition_name` plus `competition_relationship`
  (`exact_name` or `documented_alias`); aliases require a written
  `competition_alias_basis`
- explicit `season_label`
- `publisher_name` and `publisher_type` (`league`, `federation`,
  `association`, or `competition_organizer`)
- `source_family_id`, HTTPS `source_url`, and timezone-aware
  `retrieved_at_utc`
- `official_source_verified: true`, `review_status: accepted`, reviewer identity,
  timezone-aware review timestamp, and a concise evidence note

The validator rejects unknown tournament IDs, mismatched country/competition/name, duplicate tournament records, conflicting
canonical competition references for one native competition, unsupported alias claims,
non-HTTPS URLs, missing provenance, unreviewed claims, and timestamps without timezones. It hashes the complete packet for audit traceability.

A validated official claim can establish a canonical competition reference and
its competition-season entry together. The builder first checks that no retained
competition observation is a mismatch or uncertain/not-found result, that every native
competition name and country scope matches the packet, and that any retained observed
values agree with the explicit canonical/native names. A documented alias requires its
own written basis. An existing canonical competition mapping is never replaced by a
different reference.

The season entry is promoted only when that canonical competition reference is
evidence-supported in the exact country scope. The internal season key is deterministic
and scoped to that canonical competition plus the explicit season label. If the
competition parent is conflicted, uncertain, or inconsistent, its original hold is
preserved and the season evidence remains in the queue as
`source_metadata_observed_unmapped`. Non-standard provider country codes are not
promoted into canonical country identities.

External official season evidence does **not** establish upstream data independence:
`independence_status` remains `unknown`. It does not make fixture observations
prediction-ready, authorize ingestion or training, alter the frozen sample, or issue
provider requests. No season label or ID is inferred from dates or names.


### Workflow integration for external season evidence

The offline identity-queue CLI accepts the optional
`--external-season-evidence` argument. This packet is consumed by
`.github/workflows/replicated-layer9-event-context-audit.yml`, which builds the
1,001-event replicated sample and validates the packet against that exact
manifest. The workflow passes the packet alongside the validated probe state
when one is available.

The separate `.github/workflows/stratified-fixture-audit.yml` builds a
548-event single-per-stratum sample. It does not consume this packet because
the accepted tournament IDs are not all present in that different manifest.
Keeping the workflows separate prevents an evidence record from being applied
outside its frozen sample.

The packet contains nineteen manually reviewed official season records, each
matched against the native tournament ID, competition ID, native names and
country in the 1,001-event manifest:

- `179025` — TFF U17 Gelişim Ligi, 2. Grup (2026/27)
- `105646` — Isthmian South East (2026/27)
- `21602` — Bayernliga Nord (2026/27)
- `17654` — FKF Kenyan Premier League / SportPesa League (2026/27)
- `1060` — Swiss Super League / Brack Super League (2026/27)
- `54` — Scottish Premiership / William Hill Premiership (2026/27)
- `5` — Eliteserien (2026)
- `24` — Allsvenskan (2026)
- `219` — SuperLiga României (2026/27)
- `207` — Taça de Portugal (2026/27)
- `1107` — Mozzart Bet Superliga (2026/27)
- `883` — NIFL Premiership / BOYLE Sports Premiership (2026/27)
- `9949` — Ghana Premier League (2026/27)
- `11259` — Meridianbet 2. CFL (2026/27)
- `46601` — Erovnuli Liga 2 (2026)
- `38566` — Indian Super League (2026/27)
- `17034` — Liga Hondubet, Apertura (Apertura 2026)
- `4429` — Uzbekistan Super League (2026)
- `193725` — Liga A2 Amateur (2026/27)

The successful 2026-11-22 replicated audit #45028990320 confirmed all
nineteen records. The Uzbekistan and Malaysia additions resolved four queue
items in total: two competition identities and two competition-season
identities. The audit retained source independence as unknown for all nineteen
records and made zero provider requests.
None of these records proves source independence.

Evidence-packet changes do not launch a separate push-triggered audit. They are
consumed by the next successful scheduled probe-triggered audit or an explicit
manual dispatch. This avoids an extra Actions run without a current probe
lineage. The audit makes no provider requests and does not authorize ingestion,
prediction or model training.
