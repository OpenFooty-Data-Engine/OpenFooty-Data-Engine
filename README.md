# OpenFooty Data Engine

**The only active architecture is: ChatGPT → Neon Official Storage → Prediction App.**

ChatGPT researches football information, prepares accurate records and writes them to Neon. Neon is the single official store. The Football Prediction App reads the stored data; it does not collect or reconcile data independently.

## The three responsibilities

1. **ChatGPT — research and populate.** Research fixtures, results, statistics, standings, tactical information and availability. Record the supporting source URL and observation context when available. Do not invent missing facts.
2. **Neon — official storage.** Store canonical football data, evidence and corrections. Keep unresolved observations and genuine conflicts visible for review without forcing a winner.
3. **Prediction App — consume.** Read the existing `openfooty.v_prediction_*` views through its read-only connection. It does not write to the canonical store.

## Data handling

- Neon is the source of truth; CSV is not a parallel canonical database.
- Only accepted, non-superseded results are exposed through the prediction results view.
- Unresolved or provisional results remain stored but are not prediction inputs.
- Duplicate identical statistics are deduplicated. Conflicting statistic values remain withheld from the qualified prediction view until the facts are reconciled.
- Preserve original evidence and superseded records. Do not delete useful history to make counts look cleaner.
- The active collection scope is the current season and immediately preceding season.
- Missing values stay missing. Never fill a blank with zero or a guess.

## Explicitly out of scope

Do not rebuild or introduce:
- provider eligibility, source approval, source qualification or source allowlist frameworks;
- separate operational metadata databases, collection-run registries or report stores;
- CSV as a second source of truth;
- provider orchestration, scheduled collection farms or extra agent layers;
- paid sports APIs or paid upgrades.

Public sources are research material, not providers that need an approval workflow. Respect technical access boundaries and applicable law; record provenance for traceability, not as a separate approval gate.

## Neon working location

- Project: `red-pond-93820022`
- Active data branch: `rebuild-schema-dev`
- Schema: `openfooty`

Do not silently switch the active branch or change the default/production branch. Never commit database credentials, passwords or tokens.

## Development

Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,database]"
python -m pytest -q
PYTHONPATH=src python -m openfooty.cli --help
```

Use the existing Neon ingestion contract and prediction views. Make the smallest change that supports the three-part flow. Do not add another architecture layer.
