# ChatGPT Direct Data Deployment and Connection Guide

**Status:** Local service implemented; remote hosting is operator-provided
**Date:** 2026-12-19

## 1. Prerequisites

- Python 3.11 or newer.
- The repository checked out on the machine that owns the canonical data.
- A long random bearer token, for example:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Do not commit the token. Do not use `OPENFOOTY_DATABASE_URL` as this token.

## 2. Install

```bash
python -m pip install -e .
```

The direct interface uses only the Python standard library and the repository's
existing dependencies. No paid service is required.

## 3. Configure the token

```bash
export OPENFOOTY_CHATGPT_DATA_TOKEN='<long-random-token>'
```

The service fails closed when the token is absent. The CLI and HTTP API both
require it.

## 4. Run locally

```bash
PYTHONPATH=src python -m openfooty.cli chatgpt-data serve \
  --data-dir data/processed \
  --host 127.0.0.1 \
  --port 8765
```

Health check:

```bash
curl -s http://127.0.0.1:8765/health
```

Expected:

```json
{"api_version": "v1", "status": "ok"}
```

## 5. Read and missing-data checks

```bash
export OPENFOOTY_CHATGPT_DATA_TOKEN='<token>'

PYTHONPATH=src python -m openfooty.cli chatgpt-data missing \
  --data-dir data/processed \
  --competition-id es-laliga \
  --season-id es-laliga:2026-27

PYTHONPATH=src python -m openfooty.cli chatgpt-data read \
  --data-dir data/processed \
  --dataset fixtures \
  --filters '{"competition_id":"es-laliga"}' \
  --limit 5
```

## 6. Submit a batch

Create `batch.json` using the contract in
`docs/CHATGPT_DATA_CONTRACT.md`, then:

```bash
PYTHONPATH=src python -m openfooty.cli chatgpt-data reconcile \
  --data-dir data/processed \
  --file batch.json

PYTHONPATH=src python -m openfooty.cli chatgpt-data submit \
  --data-dir data/processed \
  --file batch.json

PYTHONPATH=src python -m openfooty.cli chatgpt-data verify \
  --data-dir data/processed \
  --batch-id CHATGPT-SERIEA-2026-27-MD12-001
```

## 7. Connect ChatGPT

ChatGPT cannot reach `127.0.0.1` on your machine. Use one of these supported
operator patterns:

### A. HTTPS reverse proxy on existing infrastructure

Put the service behind an HTTPS reverse proxy (Caddy, nginx, a managed tunnel or
an existing web host). Forward only the `/health`, `/v1/read`, `/v1/missing`,
`/v1/submit`, `/v1/reconcile`, `/v1/batches/*` and `/v1/datasets` paths.

Do not expose plain HTTP to the public internet. Do not expose the PostgreSQL
port.

### B. ChatGPT Custom GPT Action

Import `contracts/chatgpt-direct-data.openapi.json` as a GPT Action. Replace the
placeholder server URL with your HTTPS host. Configure the bearer token as the
Action's authentication secret.

The Action exposes only the documented operations. It cannot execute SQL or read
files.

### C. Manual API calls

If you do not use a Custom GPT Action, ChatGPT can produce the JSON batch and the
operator can run the CLI or `curl` commands. The operator remains responsible for
the final submission.

## 8. Example HTTPS request

```bash
curl -sS -X POST "$OPENFOOTY_DATA_HOST/v1/submit" \
  -H "Authorization: Bearer $OPENFOOTY_CHATGPT_DATA_TOKEN" \
  -H "Content-Type: application/json" \
  --data @batch.json
```

## 9. Security checklist

- [ ] Token is at least 32 random characters.
- [ ] Token is stored in the host's secret manager, not in git.
- [ ] HTTPS is terminated by a trusted certificate.
- [ ] The service runs as a non-root user with write access only to the data
      directory.
- [ ] `OPENFOOTY_DATABASE_URL` is not present in the service environment.
- [ ] The service is not exposed on a public port without authentication.
- [ ] Logs contain method and path only, not request bodies.
- [ ] Backups of `data/processed/` exist before the first production submission.
- [ ] The operator reviews `chatgpt_data_audit.csv` after each batch.

## 10. Token rotation

1. Generate a new token.
2. Update the host secret and the ChatGPT Action secret.
3. Restart the service.
4. Confirm `/health` and one authenticated `/v1/datasets` call.
5. Retire the old token.

## 11. Troubleshooting

| Symptom | Cause | Action |
|---|---|---|
| `UNAUTHORIZED` | Token missing or mismatched | Check the host secret and the Action header |
| `UNSUPPORTED_DATASET` | Dataset has no canonical schema | Use a supported dataset or add a schema in a separate change |
| `EVIDENCE_REQUIRED` | Missing or non-HTTPS evidence | Supply a source URL and quoted evidence |
| `EVIDENCE_AFTER_CUTOFF` | Historical submission uses later evidence | Use evidence available at the cutoff |
| `EXPECTED_CURRENT_REQUIRED` | Update without current values | Read the row and supply `expected_current` |
| `CONFLICT` | Existing value differs | Read the row, verify the source, then update with the correct expected value |
| `BATCH_CONFLICT` | Batch ID reused with a different payload | Use a new batch ID |
| `INTERNAL_ERROR` | Storage or unexpected failure | Check service logs; no partial write should be visible |

## 12. What is not deployed by this repository

The repository does not provision a public host, TLS certificate or paid AI
service. The operator supplies existing hosting. The acceptance test for a
remote ChatGPT connection requires that host to be reachable over HTTPS.
