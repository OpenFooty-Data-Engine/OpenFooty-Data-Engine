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

`Research → evidence-backed JSON → Neon provisional record → validation/review → canonical record → prediction app`

- If the source cannot be checked, the fact is not submitted as verified.
- If identity is uncertain, keep it provisional.
- If sources disagree, record a conflict; do not choose a convenient value.
- Missing statistics are NULL/missing, never zero by assumption.
- Kickoff times require a timezone or an independently supported UTC instant.
- Statistics require a defined metric, unit, team/player, fixture, and evidence.
- Tactical assessments must be labelled as analysis, not presented as objective match facts.
- Availability and all time-sensitive facts must retain when they were valid and when they became known.

## Simple source registry

The existing `openfooty.sources` table is the registry. A source is added by an owner-controlled setup operation only after its identity and intended use have been checked.

For each source, record only:
- stable `source_key`;
- publisher/display name and source type;
- canonical homepage/base URL;
- active or inactive status.

Do not pre-populate guessed sources or mark an entire website as suitable for every data type. Source-specific scope can be added only when an actual limitation requires it. Each submitted fact still carries its exact evidence URL and captured-content SHA-256.

The AI submission role can read the registry but cannot create or activate sources. No source is registered by this change, and no collection starts automatically.

## Validation and approval

Keep one review gate between provisional submissions and canonical data:

1. Validate the JSON contract, evidence link, timestamps, hash, and registered active source.
2. Resolve the natural key against canonical identities. Never create a new team, player, or fixture just because a name looks similar.
3. Apply the domain checks:
   - fixtures: competition, season, home/away identity, schedule status and timezone;
   - results: completed/abandoned status, score and result basis;
   - statistics: metric definition, unit, entity and fixture;
   - standings: competition/season/stage and snapshot time;
   - tactics: named dimensions, evidence window and assessment label;
   - availability: player/team identity and valid-time interval.
4. Accept only evidence-supported, internally consistent records. Keep ambiguous or conflicting records out of canonical tables.
5. Write the canonical row and its evidence/change-log reference in one transaction.

Initially, promotion is a reviewed operator action. AI cannot promote records and the ingestion role cannot write canonical tables. Automation of promotion is a later decision, not a prerequisite for this simple architecture.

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
- Do not seed source rows or football records until the source and competition scope has been verified.

## Completion definition

The foundation is ready for the next controlled data-loading stage when:
- the same batch can be safely replayed;
- invalid/unregistered sources fail closed;
- provisional submissions cannot write canonical tables;
- each approved canonical fact has evidence and a change-log trail;
- the app's read-only boundary is tested;
- a small end-to-end fixture example passes on a disposable/dev database branch.

A green unit-test suite alone does not mean the football dataset is complete or prediction-ready.
