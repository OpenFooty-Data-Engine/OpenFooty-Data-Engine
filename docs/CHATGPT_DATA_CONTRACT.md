# ChatGPT Direct Data Contract

**Version:** `chatgpt-direct-data-v1`
**Transport:** HTTPS JSON
**Authentication:** `Authorization: Bearer <OPENFOOTY_CHATGPT_DATA_TOKEN>`

## 1. Supported datasets

The interface accepts these canonical datasets:

| Dataset | Natural key |
|---|---|
| `competitions` | `competition_id` |
| `seasons` | `season_id` |
| `teams` | `team_id` |
| `team_aliases` | `team_id`, `source_team_id`, `alias` |
| `players` | `player_id` |
| `team_home_venues` | `team_home_venue_id` |
| `fixtures` | `fixture_id` |
| `results` | `fixture_id` |
| `standings` | `competition_id`, `season_id`, `team_id` |
| `team_performance` | `competition_id`, `season_id`, `team_id` |
| `match_statistics` | `fixture_id`, `team_id`, `statistic` |
| `availability` | `fixture_id`, `player_id` |

Unsupported perimeters such as tactical profiles, formations, transfers and
player-level match statistics are rejected with `UNSUPPORTED_DATASET`. They need
new canonical schemas and prediction-consumer review before they can be written.

## 2. Submission envelope

```json
{
  "batch_id": "CHATGPT-SERIEA-2026-27-MD12-001",
  "submitted_by": "chatgpt",
  "prediction_cutoff_utc": "2026-12-13T12:00:00Z",
  "records": [
    {
      "dataset": "results",
      "operation": "insert",
      "values": {
        "fixture_id": "it-serie-a:2026-27:fixture-123",
        "home_score": 2,
        "away_score": 1,
        "half_time_home_score": 1,
        "half_time_away_score": 0,
        "result_status": "completed"
      },
      "evidence": {
        "source_name": "Official competition website",
        "source_url": "https://example.com/match-report",
        "source_publication_date": "2026-12-12",
        "retrieved_at_utc": "2026-12-12T22:30:00Z",
        "observed_at_utc": "2026-12-12T21:55:00Z",
        "quoted_evidence": "Full-time: Example FC 2-1 Example United.",
        "classification": "VERIFIED",
        "confidence": "high"
      }
    }
  ]
}
```

`prediction_cutoff_utc` may be supplied once for the whole batch or on an
individual record. It is optional for live submissions and required for
historical corrections.

## 3. Record fields

| Field | Required | Meaning |
|---|---|---|
| `dataset` | Yes | One of the supported canonical datasets |
| `operation` | Yes | `insert` or `update` |
| `values` | Yes | Canonical column values; must include the natural key |
| `expected_current` | For `update` | Field values the caller believes are currently stored |
| `evidence` | Yes | Evidence object described below |
| `prediction_cutoff_utc` | No | Per-record historical cutoff |

Caller-supplied provenance columns (`source_id`, `source_url`,
`retrieved_at_utc`, `parser_version`, `source_record_id`, `record_hash`) are not
trusted. The interface derives them from the evidence object and the batch.

## 4. Evidence object

| Field | Required | Meaning |
|---|---|---|
| `source_name` | Yes | Human-readable source identity |
| `source_url` | Yes | HTTPS URL supporting the value |
| `retrieved_at_utc` | Yes | When the source was retrieved |
| `quoted_evidence` | Yes | Exact excerpt or extracted value supporting the field |
| `classification` | Yes | `VERIFIED`, `PROVISIONAL`, `CONFLICTED`, `REJECTED` or `UNKNOWN` |
| `source_publication_date` | No | Publication date where available |
| `observed_at_utc` | No | When the fact applied; defaults to retrieval time |
| `confidence` | No | `high`, `medium` or `low` |
| `source_record_id` | No | Source-side identifier |

### Classification handling

| Classification | Canonical write | Evidence write | Audit outcome |
|---|---|---|---|
| `VERIFIED` | Yes, after all checks pass | Yes | `INSERTED`, `UPDATED` or `UNCHANGED` |
| `PROVISIONAL` | No | Yes | `PROVISIONAL_RECORDED` |
| `CONFLICTED` | No | Yes | `CONFLICT` |
| `REJECTED` | No | Yes | `REJECTED` |
| `UNKNOWN` | No | Yes | `REJECTED` |
| missing | No | No | `REJECTED` |

A provisional value must never be read as a verified fact. It is retained for
review and for a later verified submission.

## 5. Operations

### `POST /v1/submit`

Writes a batch. Response:

```json
{
  "batch_id": "CHATGPT-SERIEA-2026-27-MD12-001",
  "status": "PARTIAL",
  "idempotent": false,
  "payload_sha256": "…",
  "counts": {
    "total": 2,
    "inserted": 1,
    "updated": 0,
    "unchanged": 0,
    "provisional": 1,
    "conflicts": 0,
    "rejected": 0
  },
  "records": [
    {
      "index": 0,
      "dataset": "results",
      "key": {"fixture_id": "it-serie-a:2026-27:fixture-123"},
      "outcome": "INSERTED",
      "evidence_id": "EVID-…",
      "record_hash": "…",
      "reason": null
    }
  ]
}
```

Batch status:

- `ACCEPTED`: every record was written or unchanged.
- `PARTIAL`: at least one record was written and at least one was rejected,
  conflicted or provisional.
- `REJECTED`: no record reached canonical data.
- `DUPLICATE`: the same batch and payload were replayed.

### `POST /v1/read`

```json
{
  "dataset": "fixtures",
  "filters": {"competition_id": "es-laliga"},
  "as_of_utc": "2026-12-01T00:00:00Z",
  "limit": 100,
  "offset": 0
}
```

`as_of_utc` excludes rows whose retrieval timestamp is later than the cutoff.
This is the historical-leakage guard.

### `POST /v1/missing`

```json
{"competition_id": "es-laliga", "season_id": "es-laliga:2026-27"}
```

Returns per-perimeter totals, present counts, missing counts, coverage
percentages and missing fixture IDs.

### `GET /v1/batches/{batch_id}`

Reads the stored batch and verifies each written record and its evidence.
Returns `verified`, `failed` and per-record details.

### `POST /v1/reconcile`

Accepts the same envelope as `submit` but writes nothing. Returns what would be
inserted, updated, unchanged, provisional, conflicted or rejected.

### `GET /v1/datasets`

Returns the supported datasets, natural keys and schema version.

### `GET /health`

Returns `{"status":"ok"}` without authentication.

## 6. Error codes

| HTTP | Code | Meaning |
|---:|---|---|
| 400 | `INVALID_JSON` | Body is not valid JSON |
| 400 | `INVALID_REQUEST` | Envelope or record shape is invalid |
| 400 | `UNSUPPORTED_DATASET` | Dataset is not writable through this interface |
| 401 | `UNAUTHORIZED` | Missing or invalid bearer token |
| 404 | `BATCH_NOT_FOUND` | Batch ID is unknown |
| 409 | `BATCH_CONFLICT` | Batch ID reused with a different payload |
| 413 | `PAYLOAD_TOO_LARGE` | Body exceeds the configured limit |
| 422 | `EVIDENCE_REQUIRED` | A record has no usable evidence |
| 422 | `EVIDENCE_AFTER_CUTOFF` | Evidence was retrieved after the prediction cutoff |
| 422 | `EXPECTED_CURRENT_REQUIRED` | Update lacks expected current values |
| 422 | `CONFLICT` | Existing canonical value differs from the request |
| 500 | `INTERNAL_ERROR` | Unhandled server error; no secret is returned |

## 7. Temporal rules

- `retrieved_at_utc` must be timezone-aware and must not be in the future.
- If a cutoff is supplied, `retrieved_at_utc` must be at or before the cutoff.
- `observed_at_utc`, when supplied, must also be at or before the cutoff.
- Reads with `as_of_utc` exclude canonical rows retrieved after that instant.
- Corrections append evidence and audit rows; they do not delete earlier
  evidence.

## 8. Security rules

- The bearer token is the only credential sent to the service.
- The service never accepts SQL, Python, shell commands or file paths.
- The service never returns database URLs, tokens or environment values.
- The service limits body size and record count.
- The service uses parameter-free CSV operations and schema allowlists.
- Deploy behind HTTPS. Do not expose plain HTTP to the public internet.
