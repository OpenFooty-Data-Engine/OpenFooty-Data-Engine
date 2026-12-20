# Clean-Slate Operating Model

**Status:** implementation contract for the rebuild  
**Applies to:** the new Neon-canonical system only

## The whole system

OpenFooty has three parts. Keep it this way unless a demonstrated requirement forces a change.

1. **AI data provider** researches a requested football fact, captures the source evidence, and submits a small JSON batch. AI is the research and preparation layer, not the database administrator.
2. **Neon** is the only canonical football database. It stores source evidence and provisional submissions, validates them, and holds approved facts in typed tables.
3. **Football Prediction App** reads approved records from Neon. It has no write access.

There is no separate data-provider platform, queue platform, MCP server, agent swarm, or second canonical store in this design. A scheduled job may call the same ingestion service later; it is not a fourth system.

## One record's path

`Research → evidence-backed JSON → Neon staging → automatic structural/relational promotion → prediction views → prediction app`

- If the source cannot be checked, the fact is not submitted as verified.
- If identity is uncertain, keep it provisional.
- If sources disagree, record a conflict; do not choose a convenient value.
- Missing statistics are NULL/missing, never zero by assumption.
- Kickoff times require a timezone or an independently supported UTC instant.
- Statistics require a defined metric, unit, team/player, fixture, and evidence.
- Tactical assessments must be labelled as analysis, not presented as objective match facts.
- Availability and all time-sensitive facts must retain when they were valid and when they became known.

## Source attribution (no provider approval)

There is no pre-approved provider list, source qualification, or manual source onboarding. For each researched fact, the AI supplies the exact HTTPS page URL and a short supporting excerpt/claim. Neon automatically records the URL's host as lightweight attribution metadata. This does not approve, certify, or restrict that website; it simply records where the research came from. The evidence-packet digest is generated automatically from the captured URL, excerpt, claim, and timestamps.

## Validation and promotion

The ingestion service validates the packet shape, HTTPS evidence URL, timestamps, field types and perimeter-specific requirements. It then stages each item and calls the controlled `openfooty.promote_ingestion_batch(UUID)` function in the same database transaction.

The promotion function processes the 16 supported perimeters in dependency order. It resolves natural keys, checks implemented relational/domain constraints, and writes valid rows to canonical tables. Missing dependencies and conflicting identities remain provisional/conflicted with machine-readable outcomes. The ingestion login can execute the function but cannot directly write canonical domain tables.

This is automatic structural and relational promotion, not an independent fact-checking or prediction-readiness guarantee. AI research must still avoid fabrication; prediction views and readiness checks determine whether data is usable downstream.

## Prediction app boundary

The app receives a read-only database identity and reads only approved prediction-facing views. It must not:
- insert, update, or delete football data;
- read provisional ingestion payloads as prediction facts;
- treat a missing value as zero;
- use facts that were not known at the prediction cutoff.

Keep the existing model formula and weights unchanged during the data-store rebuild. Revalidate the feature contract separately before enabling live predictions.

## Clean-slate rules

- Do not import previously collected CSVs, old provider queues, old readiness totals, or old backtest corpora as new canonical data.
- Preserve legacy files and operational tables; do not mass-delete them as part of this work.
- Build and test on the Neon child development branch.
- Do not create production credentials, expose a public endpoint, or change the main Neon branch without a separate explicit approval.
- No provider registry setup is required. Competition and entity identities still need basic consistency checks before data is used for predictions.

## Completion definition

The foundation is ready for the next controlled data-loading stage when:
- the same batch can be safely replayed;
- malformed data packets fail closed;
- provisional submissions cannot write canonical tables;
- each approved canonical fact has evidence and a change-log trail;
- the app's read-only boundary is tested;
- a small end-to-end fixture example passes on a disposable/dev database branch.

A green unit-test suite alone does not mean the football dataset is complete or prediction-ready.
