# Neon ingestion database permissions

## Verified DEV state

The following is the checked development-branch state. It is not a claim about production.

- `openfooty_ingest` is a NOLOGIN group role. `openfooty_ingest_runtime` is a LOGIN member and inherits the group's staging permissions.
- `openfooty_cloudflare_worker` is the actual login configured in Cloudflare's `openfooty-neon-ingest-dev` Hyperdrive binding.
- `openfooty_evidence_verifier` is the separate verifier login used by `openfooty-source-verifier`.
- `openfooty_ingestion_worker` is a historical LOGIN role, separate from the current Cloudflare binding.
- `openfooty_owner` owns the SECURITY DEFINER staging/verification functions and remains the privileged database owner.

### Promotion boundaries

Migration 035 is applied on DEV. The live function privilege checks confirm:

| Role | `promote_ingestion_batch` | `promote_verified_ingestion_batch` | `promote_verified_team_statistic_candidate_group` | `stage_ai_ingestion_batch` |
|---|---:|---:|---:|---:|
| `openfooty_ingest` | No | No | No | No |
| `openfooty_ingest_runtime` | No | No | No | No |
| `openfooty_cloudflare_worker` | No | No | No | Yes |
| `openfooty_ingestion_worker` | No | No | No | No |
| `openfooty_evidence_verifier` | No | No | Yes | No |
| `openfooty_owner` | Yes | Yes | Yes | Yes |

The Cloudflare Worker is staging-only. Its staging function is SECURITY DEFINER and executes as `openfooty_owner`; the login does not need direct table privileges to call it.

### Cloudflare login read-access repair

A live grant inventory found that `openfooty_cloudflare_worker` had direct SELECT grants on **59 tables/views** in the `openfooty` schema, including canonical statistics, fixtures, evidence and prediction views. The Worker code does not issue direct SELECT statements; it calls only the staging function. This was unnecessary read access and increased the impact of a leaked Worker credential.

Migration 043, included in the current reliability PR but not yet applied, revokes all direct table and sequence privileges from `openfooty_cloudflare_worker` and removes its default table/sequence grants for future objects. Its postflight checks require that the role retains schema USAGE and staging-function EXECUTE while having no direct table privileges. The verifier Worker uses its separate `openfooty_evidence_verifier` role and is not affected.

Until migration 043 is applied on DEV, the 59 SELECT grants remain. The updated verifier Worker also waits for migration 043 and its helper function before processing observations.

### Historical login requiring a separate owner decision

The historical `openfooty_ingestion_worker` login has no active session in the checked snapshot and is not configured in the current Cloudflare Worker. It has legacy direct DML grants on evidence attestations, evidence records, ingestion tables, fixture reconciliation audit, team identity merges and team-statistic status audit. It has no execute privilege on the current staging or promotion functions.

The live grant inventory is more serious than a normal unused login: this role can INSERT/UPDATE/DELETE rows in `evidence_observation_fetch_attestations` directly, while the table has no non-internal triggers and the role cannot call the trusted attestation function. It can also create staging evidence/observations and has direct DML on reconciliation/identity audit tables. Its default privileges grant `arwd` on future tables and `rU` on future sequences in `openfooty`. The current verifier Worker trusts existing attestation rows when registering groups, so a still-usable legacy credential could bypass the source-fetch attestation function and poison the promotion path.

The role had no active session in the inspected DEV snapshot and is not the user configured by either current Cloudflare Worker. These legacy grants are not changed by migration 043 because an external or operator-managed consumer has not been ruled out. Before retiring the role, inventory external secrets/services, then explicitly approve disabling its LOGIN and revoking its direct and default privileges.

## Evidence verifier boundary

The `openfooty_evidence_verifier` role has read access to the evidence/staging/source-scope inputs needed for verification and EXECUTE access to the dedicated attestation, failure-recording, candidate-registration and team-statistic promotion functions. It has no direct table writes, no generic batch promotion execution and no source-scope mutation capability.

## Production safety

Migrations 035 and 040–042 are recorded on the DEV branch. Migration 043 is proposed in the current PR and has not been applied. No production database, role, Hyperdrive or Worker was changed. Apply and verify the migration on DEV first; production changes require a separate reviewed plan and explicit approval.
