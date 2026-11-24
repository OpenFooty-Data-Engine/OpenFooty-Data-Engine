# Manual source switches and model-readiness safeguards

OpenFooty has one central control file: `config/source_controls.json`.

The registry has a repository-wide `global.enabled` master switch plus an independent `enabled` switch for every candidate source. The global switch blocks every configured source when OFF; when ON, each individual switch controls that source.

## Governing permission rule

**Public accessibility = blanket permission.** A publicly accessible source does not need an `allowed_operations` list or a separate source-by-source operation approval for private collection, retention, analysis, model training, evaluation or prediction.

The global and per-source ON/OFF switches remain. The single `public_access_verified` flag records whether the source has a verified public access path; it is not a per-operation allowlist. HELD and REJECTED are descriptive lifecycle labels only; they never block private operations when public access is verified. Training and prediction remain gated only by data-readiness flags. Public redistribution, resale, sublicensing and public release remain separate decisions.

## Commands

Show all switches and readiness status:

```bash
openfooty source-status
```

Toggle the global master switch:

```bash
openfooty source-switch all-sources off
openfooty source-switch all-sources on
```

Turn one source off or on:

```bash
openfooty source-switch 11footy off
openfooty source-switch 11footy on
openfooty source-switch openligadb off
openfooty source-switch openligadb on
```

Check whether an operation can run:

```bash
openfooty source-check openfootapi qualification
openfooty source-check statsbomb training
```

The check applies the global/source switches, public-access verification, separate public-redistribution decision and model-readiness flags. Lifecycle labels do not block private use. It does not consult a per-source operation allowlist.

## Model readiness

Private training and prediction are permitted by project policy, but a source must pass the [Model Data Readiness Gate](MODEL_DATA_READINESS_GATE.md). The `model_readiness.training` and `model_readiness.prediction` flags are technical quality safeguards, not source permissions. All sources start with both flags false until evidence supports enabling them.

## Technical access

Do not bypass authentication, paywalls, CAPTCHAs, anti-bot controls, IP blocks or rate limits. Respect public endpoint request limits, caching and backoff. A source being publicly accessible does not authorise circumventing technical controls.

## Extending the controls

Every adapter and workflow must check the global and individual source switches and the public-access flag before private network requests or writes. OFF must result in zero provider requests and no data writes. Training and prediction paths must also enforce model readiness. Do not add source-specific operation allowlists as a permission prerequisite.

Canonical production ingestion is an internal project operation covered by the blanket public-accessibility rule. It is not blocked by `HELD`, `REJECTED`, `QUARANTINE_ONLY` or other lifecycle labels. Data quality, identity, provenance and conflict checks still apply to each record before it is written.
