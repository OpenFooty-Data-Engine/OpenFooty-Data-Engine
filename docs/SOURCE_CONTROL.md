# Manual source switches and rights gates

OpenFooty has one central control file: `config/source_controls.json`.

Every candidate source has an independent `enabled` master switch and an explicit list of permitted operations. A switch controls whether collection/qualification work may run; it does **not** grant a licence, resolve upstream provenance, remove privacy restrictions, or promote quarantined records.

## Commands

Show all switches and operation gates:

```bash
openfooty source-status
```

Turn one source off or on:

```bash
openfooty source-switch 11footy off
openfooty source-switch 11footy on
openfooty source-switch openligadb off
openfooty source-switch openligadb on
```

Check a permitted operation:

```bash
openfooty source-check openfootapi qualification
openfooty source-check statsbomb noncommercial_research
```

The switch command edits `config/source_controls.json` in the current checkout. Commit and push that file for the same setting to govern GitHub Actions. The command does not silently commit or push changes.

## Initial controls

| Source | Initial switch | Permitted operation |
|---|---:|---|
| 11footy | ON | Qualification only |
| OpenLigaDB | ON | Qualification, quarantined collection, reconciliation |
| openplay | ON | Qualification only |
| StatsBomb | ON | Qualification and non-commercial research within its terms |
| Football-Data.co.uk | ON | Qualification and permission follow-up only |
| open-matchday | ON | Qualification only |
| worldcup26.ir | ON | Qualification only |
| OpenFootAPI | ON | Public-demo qualification only |

ON means the source may perform only the listed operation. It does not mean the source is approved for production, canonical ingestion, prediction, or training.

## Safety behaviour

- OFF blocks all operations for that source, including scheduled qualification jobs.
- ON does not bypass the `allowed_operations` list.
- Rights/provenance status is displayed with each switch.
- OpenLigaDB records remain provider-native and quarantined; existing competition and match-level holds remain in force.
- 11footy remains qualification-only until signer identity, layer provenance and permitted research/model scope are independently resolved.
- OpenFootAPI remains public-demo qualification-only until live payloads and each underlying provider's terms are verified.
- Football-Data.co.uk remains blocked from daily automated collection and model training without written permission.
- open-matchday remains an aggregator qualification candidate, not an independent upstream source.
- openplay and worldcup26 remain qualification-only until their upstream lineage and reuse rights are documented.
- StatsBomb research use must stay within its non-commercial research terms and attribution requirements.
- OpenFootball's existing collection is separate and is not controlled by these eight candidate-source switches.

## Extending the controls

Before connecting another adapter or workflow, it must call `require_source_operation(source_id, operation)` or the equivalent `operation_is_allowed` check before making network requests or writing data. A source must not be enabled for a broader operation merely because its switch is ON. Update the allowed operations only after the rights and data-quality gates are evidenced.
