# OpenFootball identity seed-candidate audit — 29 November 2026

**Tracking issue:** #960  
**Retained artifact:** GitHub Actions artifact `15293800014` from run `46219666784`  
**Artifact SHA-256:** `06074761efd9c22bd2f5d5779460e55372bdc41d21966b2983daa51d3a9938f0`  
**Run commit:** `ed93a14cdff2eaa5c273f6d608fed216520a5504`  
**Run finished:** `2026-11-29T03:17:33.884552+00:00`

## 1. Decision

The retained OpenFootball team rows are eligible for an **offline source-seeded candidate inventory**, but not for automatic cross-provider identity approval.

This report does not mint canonical UUIDs, create source links, approve aliases, confirm competition membership, or write to the registry. The 156 records remain `source_seeded_unreviewed_candidate`. The detailed row-level candidate report is generated as `openfootball_identity_seed_candidates_2026-11-29.json` by the companion builder script.

## 2. Artifact integrity and collection result

The artifact ZIP SHA-256 matches the retained artifact digest. The run manifest's SHA-256 values for `teams.csv` and `fixtures.csv` were independently recomputed and matched.

| Measure | Result |
|---|---:|
| Team rows | 156 |
| Unique legacy team IDs | 156 |
| Fixture rows / unique fixture IDs | 2,916 / 2,916 |
| Competitions / season contexts | 8 / 8 |
| Distinct fixture team references | 5,832 |
| Teams with at least one fixture appearance | 156 |
| Teams with missing or multiple fixture contexts | 0 |
| Fixture references absent from teams.csv | 0 |
| Same-team home/away fixtures | 0 |
| Duplicate exact team names | 0 |
| Duplicate country + exact team names | 0 |

The team IDs all match the current `openfootball:team:<20 lowercase hex>` legacy pattern. All team record hashes are valid SHA-256 digests.

### Competition coverage observed from fixture participation

| Competition | Season | Team count | Fixture appearances per team |
|---|---|---:|---:|
| English Premier League | 2026/27 | 20 | 38 |
| English Championship | 2026/27 | 24 | 46 |
| Bundesliga | 2026/27 | 18 | 34 |
| La Liga | 2026/27 | 20 | 38 |
| Serie A | 2026/27 | 20 | 38 |
| Ligue 1 | 2026/27 | 18 | 34 |
| Eredivisie | 2026/27 | 18 | 34 |
| Primeira Liga | 2026/27 | 18 | 34 |
| **Total** | | **156** | **5,832 appearances** |

These contexts are derived from fixture-side participation in this source snapshot. They are not a substitute for official roster/competition-membership evidence; each membership remains a candidate.

## 3. Identity and provenance limitations

All 156 team rows have:

- `source_id = openfootball_football_json`;
- parser version `2`;
- one source URL among the eight retained competition payloads;
- a non-empty exact source team name, source country string, retrieval timestamp and 64-character record hash.

All 156 rows have blank `gender`, blank `age_group`, and blank `source_record_id`. These fields must remain unknown/blank; do not infer gender, age category, association scope or a source-native team identifier.

All team candidates are from one source family. There is no independent provider corroboration in this artifact. The existing IDs are name-derived legacy IDs, so spelling or naming changes may create a different legacy ID. They must not be reinterpreted as canonical UUIDs.

The OpenFootball fixture change report compares the current snapshot with the 27 November snapshot: 2,916 fixture identities unchanged, zero payload hash changes, and no reported fixture changes. Retrieval is fresh, but the upstream competition payloads were unchanged from that baseline.

## 4. Existing canonical promotion recorded by the natural run

The retained artifact's `openfootball_promotion_report.json` reports:

- `validated = true`;
- `promotion_authorized = true`;
- `write_performed = true`;
- `record_count = 3529`;
- source ID `openfootball`.

This was the result already recorded by the scheduled natural collection run. The present audit only downloaded and inspected the retained artifact; it did not perform that promotion or any new database/CSV write. The 3,529-record run-level promotion result must not be confused with creation of the new provider-neutral UUID registry.

## 5. Seed-candidate disposition

For each of the 156 retained team rows, the generated candidate report preserves:

- the exact legacy team ID and team name;
- exact source country, source ID, source URL, retrieval time and parser version;
- source row record hash;
- observed fixture competition/season context and fixture appearance count;
- blank gender/age/source-record-ID values as received.

Every candidate has:

- `canonical_team_id = null`;
- `canonical_uuid_minted = false`;
- `source_link_status = not_created`;
- `membership_status = candidate_fixture_participation_only`;
- `alias_decision = not_created`.

No canonical IDs, source links, aliases or confirmed memberships are approved by this audit. The 54 API Ninjas Batch A candidates remain unlinked and were not compared or modified in this report.

## 6. Reproduction

The companion script `scripts/build_identity_seed_candidate_report.py` reads an extracted `processed/` directory from the retained artifact, verifies the run manifest's team/fixture file hashes, checks ID uniqueness and fixture referential integrity, and writes a row-level JSON candidate report.

It requires the artifact ID, artifact ZIP SHA-256 and a UTC report timestamp. It performs no provider request and no database/CSV/registry write.

Example:

```bash
python scripts/build_identity_seed_candidate_report.py \
  --snapshot-dir processed \
  --artifact-id 15293800014 \
  --artifact-sha256 06074761efd9c22bd2f5d5779460e55372bdc41d21966b2983daa51d3a9938f0 \
  --generated-at-utc 2026-11-29T12:05:00Z \
  --output openfootball_identity_seed_candidates_2026-11-29.json
```

## 7. Actions not performed

- No canonical UUIDs minted.
- No registry snapshot written.
- No provider crosswalks or aliases created.
- No API Ninjas requests or identity decisions.
- No fixture/team ID rewrite.
- No app database or OpenFooty v1 contract changes.
- No model, prediction, ledger, or production routing changes.
