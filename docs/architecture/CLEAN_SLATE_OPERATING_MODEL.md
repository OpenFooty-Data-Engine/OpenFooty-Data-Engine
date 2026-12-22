# Clean-slate operating model

## Only active flow

```text
ChatGPT
  │ researches, prepares and populates football data
  ▼
Neon — Official Storage
  │ canonical records, evidence, corrections and prediction views
  ▼
Football Prediction App
  reads through a read-only connection
```

## ChatGPT

ChatGPT is the research and data-entry operator. It researches actual match facts, prepares structured records and populates Neon. Source URLs, excerpts and observation times are retained as provenance where available.

There is no separate provider approval or source eligibility workflow. ChatGPT's research is the verification step. If a fact cannot be established, it remains missing or provisional; it is not guessed.

## Neon

Neon is the only official store. It holds the football data and its evidence/correction history. Existing tables, ingestion functions and prediction views are the implementation. Do not add separate operational metadata stores, source approval tables, provider qualification layers, CSV canonical stores or additional collection services.

Unresolved conflicts are retained. Conflicting statistic values are withheld from prediction-qualified statistics rather than averaged or arbitrarily selected. Provisional, rejected and superseded results are not exposed as accepted prediction results.

## Prediction App

The app reads the existing `openfooty.v_prediction_*` views using read-only credentials. It does not collect data, decide which providers are eligible, or write back to Neon.

## Operating constraints

- Current season and immediately preceding season are the active data scope.
- No fabricated values or silent imputation.
- Preserve useful source evidence and original records.
- Keep the data path simple; make changes inside the existing Neon store rather than adding new services.
