# Stored prediction data adapter v1

## Scope

`src/openfooty/prediction_data_adapter.py` builds the engine-owned `openfooty-prediction-data-v1` response from a supplied `data/processed` CSV snapshot. It is read-only: it does not call providers, write canonical CSVs, change source controls, mutate observations, or run the prediction model.

## Exact fixture resolution

The request is validated by the existing six-field prediction request contract. Team names must resolve exactly once in `teams.csv`; fixture matching then requires exact competition ID, season ID, ordered canonical home/away team IDs and kickoff date. Missing matches return `FIXTURE_NOT_FOUND`; duplicate exact rows return `FIXTURE_AMBIGUOUS`. The adapter does not use fuzzy matching or silently select a candidate.

## Kickoff handling

UTC is derived only when `kickoff_date`, `kickoff_time_local` and an explicit IANA `kickoff_timezone` are all present and valid. Ambiguous and nonexistent daylight-saving local times are rejected. Offset-bearing source clock strings are rejected because the canonical field is explicitly a local clock. No fixed CET offset, country guess, browser timezone or server timezone is used. If UTC cannot be established, the response is `DATA_INCOMPLETE`, the fixture object is withheld, and the exact missing/invalid reason is returned.

## Historical profile construction

The adapter joins canonical `fixtures.csv` and `results.csv` by canonical fixture ID, includes only matches with a result and a valid UTC kickoff strictly before the selected fixture, sorts by UTC instant, and returns the latest ten per team. It adds `match_statistics.csv` values where present. Opponent strength, player availability and tactical evidence remain explicitly missing; these must be supplied by separately validated engine datasets before the prediction app can pass its strict readiness gate.

## Provenance semantics

Canonical row source ID, source URL, source retrieval timestamp, parser version and source-native record ID are preserved where present. A canonical row hash is not relabelled as a raw-payload SHA-256. The adapter marks the canonical-store acceptance state as `accepted`; this is not a claim of independent official schedule verification. Raw evidence references and upstream update timestamps remain null when the CSV schema does not contain them.

## Status semantics

- `DATA_AVAILABLE` means a unique UTC-resolved stored fixture and both team profile envelopes were returned. It does not mean model readiness.
- `DATA_INCOMPLETE` means an exact candidate exists but required fixture time/status or provenance evidence is not sufficient for a safe envelope.
- `FIXTURE_NOT_FOUND` and `FIXTURE_AMBIGUOUS` fail closed.

The stored-fixture request workflow invokes this adapter against the latest successful canonical CSV artifact. If no fresh artifact is available, the CLI emits a structured `ERROR` response with the snapshot failure reason; it does not fail before publishing the response. `DATA_INCOMPLETE`, `FIXTURE_NOT_FOUND`, `FIXTURE_AMBIGUOUS` and `ERROR` are structured data outcomes, not successful predictions. The consumer must continue to apply freshness validation, provenance filtering and the strict component-readiness gate. Prediction execution, on-demand collection and ledger writes remain disabled.

## Tests

Offline tests cover exact identity, ambiguity, missing timezone, DST gaps, response-schema conformance and proof that the source CSV files are unchanged after reads.
