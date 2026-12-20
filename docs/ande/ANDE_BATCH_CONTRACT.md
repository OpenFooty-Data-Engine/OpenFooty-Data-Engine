# ANDE Batch Contract v1.0.0

**Status:** Implemented in `src/openfooty/csv_exchange/` (contract v1.0.0).
**Date:** 2026-12-19
**Applies to:** the manual CSV exchange layer (gap G1) over the existing queue → evidence → verification → promotion pipeline.

This contract defines how a batch is exported, populated by an AI provider, and imported. It is deliberately narrow: it reuses the existing completion allowlist and evidence envelope, and it cannot write canonical data directly.

---

## 1. Principles

1. **A batch is a request, not an approval.** Importing a batch produces completion candidates, never canonical rows.
2. **The AI selects evidence; it does not author it.** A submission may reference an engine-supplied `evidence_id`. It may not supply `source_url` or `quoted_evidence`.
3. **Blank means unknown.** A blank cell is never zero and never permission to overwrite.
4. **Partial is valid.** Completed, partial, failed and unresolved rows are reported separately.
5. **Idempotent.** Re-importing the same `batch_id` with the same content hash is a no-op.
6. **Untrusted input.** All imported values pass `completion_evidence.validate_candidate`, and external submissions are re-validated at promotion.

---

## 2. Package layout

```
ANDE_<COMPETITION>_<SEASON>_<BATCH_ID>/
  manifest.json                 # batch identity, scope, hashes, requested rows
  README.txt                    # provider instructions
  submission_manifest.csv       # provider declaration of outcomes
  evidence_bundle.csv           # engine-supplied evidence_id -> url + quote
  fixtures.csv                  # empty template for the requested perimeter(s)
  results.csv                   # empty template, if requested
  team_home_venues.csv          # registered PRIMARY/SECONDARY grounds, if requested
  ...                           # one CSV per requested perimeter
```

The ZIP is the unit of work. Its identity is `batch_id` plus a SHA-256 over the ordered member list.

---

## 3. Template columns

Every exported template contains exactly these columns:

| Column | Written by | Rule |
| --- | --- | --- |
| `entity_key` | Engine | Pre-filled. The AI must not change it. |
| `field_name` | Engine | Pre-filled. The AI must not change it. |
| `proposed_value` | AI | The value, or blank if unknown. |
| `evidence_id` | AI | Must be one of the engine-supplied IDs for this row. |
| `abstain_reason` | AI | Required when `proposed_value` is blank and the field is inferable-but-unsupported. |
| `notes` | AI | Free text; ignored by validation. |

**Forbidden columns** (rejected on import): `source_url`, `quoted_evidence`, `validator_outcome`, `evidence_verification`, `confidence`, `candidate_id`, `model_id`, `prompt_sha256`, `response_sha256`, `submission_source`.

The importer resolves `evidence_id` to the URL and quote from the engine evidence bundle (`evidence_bundle.csv`, digest-bound in the manifest), then constructs the envelope. This preserves the existing rule that the model cannot return its own URL or quote.

`manifest.json` also lists `requested`: the exact `(dataset, entity_key, field_name)` rows in scope. The importer rejects any returned identity that is not in that list.

---

## 3.1 Venue classification

A venue is not owned by a fixture. The exchange distinguishes HOME, AWAY and
SECONDARY, and keeps venue identity separate from kickoff timezone.

| Fixture field | Rule |
| --- | --- |
| `venue_id` | Stable venue identity. Quote may not contain it; the evidence still has to exist. |
| `venue_name` | Must appear in the quoted evidence. |
| `venue_classification` | `HOME`, `AWAY` or `SECONDARY`. |
| `venue_owner_team_id` | The team whose registered ground it is. Required for `HOME`/`AWAY`. |
| `is_neutral_venue` | `true` or `false`; independent of `SECONDARY`. |
| `venue_source_id` | Engine-set; not an AI field. |
| `venue_verification_status` | Engine-set; not an AI field. |

Fixture venue rows carry `home_team_id` and `away_team_id` in `manifest.json`'s
`requested` entries. The AI must use those canonical IDs for
`venue_owner_team_id`; it must not invent a team identity.

`team_home_venues.csv` records each team's registered grounds:

| Field | Rule |
| --- | --- |
| `team_home_venue_id` | Record identity. |
| `team_id`, `season_id` | Must reference the canonical team and season. |
| `venue_id`, `venue_name` | Venue identity; `venue_name` must appear in the quote. |
| `ground_type` | `PRIMARY` or `SECONDARY`. |
| `valid_from`, `valid_to` | ISO dates; `valid_to` must not precede `valid_from`. |

Classification rules:

- `HOME` requires the owner to equal the home team; `AWAY` requires the away team.
- `SECONDARY` requires an owner or `is_neutral_venue = true`.
- `is_neutral_venue = true` requires `SECONDARY`; `SECONDARY` does not imply neutral.
- An unknown venue stays unresolved; it is never assumed to be the home ground or secondary.
- Two teams claiming the same PRIMARY ground in one season is reported in
  `team_home_venue_conflicts` for verification, not silently assigned to one team.
- The importer reports contradictions in `venue_conflicts` instead of rewriting them.

Venue classification never establishes `kickoff_timezone`. A venue with a
verified owner can still have an unknown timezone, and the timezone remains
unresolved until an offset-bearing source supports it.

## 4. Submission manifest

`submission_manifest.csv` header:

```csv
batch_id,file_name,rows_completed,rows_partial,rows_failed,rows_unresolved,content_sha256
```

A provider must declare every original file, including files with no completed rows. A missing file is `rows_unresolved` and is not treated as proof that data does not exist.

---

## 5. Batch lifecycle

| State | Meaning |
| --- | --- |
| `GENERATED` | Empty package created |
| `EXPORTED` | Package ready for the provider |
| `AWAITING_AI` | Uploaded to an AI provider |
| `SUBMITTED` | Completed package returned |
| `VALIDATING` | Structural and evidence checks running |
| `PARTIALLY_ACCEPTED` | Some rows accepted |
| `ACCEPTED` | All requested rows resolved |
| `REJECTED` | Package rejected (structure or tamper) |
| `CLOSED` | Archived |

A batch can be `PARTIALLY_ACCEPTED`; it is never partially *promoted*. Promotion is per candidate and per gate.

---

## 6. Import rules

1. Reject unexpected ZIP members, path traversal, executables and oversized files.
2. Verify `manifest.json` against `ande_batch_manifest.v1.schema.json`.
3. Reject unknown or forbidden columns.
4. Reject changed `entity_key`, `field_name` or `batch_id`.
5. Reject duplicate `(entity_key, field_name)` rows within a batch.
6. Resolve every `evidence_id` against the bundle hash in the manifest; reject unknown IDs.
7. Build the envelope and set `submission_source = "external_csv"`.
8. Run `validate_candidate`; write ACCEPT/REJECT/ABSTAIN to `completion_candidates`.
9. Recompute and compare the content hash; identical re-import is a no-op.
10. Never write `fixtures`, `results` or any canonical dataset.

---

## 7. Versioning

- **Major:** breaking change (column removal, semantic change).
- **Minor:** additive optional column.
- **Patch:** clarification only.

The manifest declares `contract_version`. The importer supports the declared version and fails closed on unknown majors.

---

## 8. Machine-readable artifacts

- `contracts/ande_batch_manifest.v1.schema.json` — manifest JSON Schema.
- `contracts/ande_submission_manifest.v1.csv` — submission manifest template.
