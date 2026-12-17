# AI data completion pipeline

The engine can find incomplete provider records, investigate public evidence, and
write **separate completion candidates**. It never mutates raw observations and
never writes canonical `fixtures` or `results`.

## Invariants

- Missing values are never imputed. A missing timezone, status, venue, or score
  stays missing unless a cited source supports the value.
- Raw provider observations and canonical datasets are read-only inputs.
- Every candidate is appended to the additive `completion_candidates` dataset
  (schema v7). Existing datasets keep their exact v6 columns and order.
- Promotion into canonical data is a separate, explicitly approved step. The
  pipeline does not promote anything.
- Candidates are content-addressed and append-only. A different payload for an
  existing candidate ID is refused rather than rewritten.

## Queue

`openfooty completion-queue` builds a deterministic, field-level queue from the
current canonical snapshot:

| State | Meaning |
| --- | --- |
| `MISSING` | The canonical field is empty in this snapshot. |
| `UNVERIFIED` | A value is present but the row has no `source_url`; the candidate must either confirm or correct it with cited evidence. |
| `CONFLICTING` | Provider observations disagree; an accepted candidate needs an adjudication with at least two sources. |

Each item also carries `abstain_reason` when a field cannot be safely inferred
from the available local evidence. Those items are recorded as `ABSTAIN`, not
filled with a guess. The queue is written as
`completion_queue_<sha256-prefix>.json`.

Fields are limited to the completion allowlist: `kickoff_utc`,
`kickoff_time_local`, `kickoff_timezone`, `venue`, `status`, `result_status`,
`home_score`, `away_score`, `half_time_home_score`, `half_time_away_score`, and
`round`. The queue never asks for a value it cannot validate.

## Official fixture bootstrap

Newly qualified competitions can have complete official observations and still
have zero canonical fixtures. `openfooty bootstrap-official-fixtures` closes that
specific gap without opening a general canonical writer.

The bootstrap is opt-in per source profile (`bootstrap_enabled: true`), only runs
for profiles that are `IDENTITY_QUALIFIED` and collection-enabled, and refuses
any competition that already has a canonical fixture. It requires a provider
record ID, both team names, a resolvable kickoff clock and timezone, and a known
lifecycle status. It writes deterministic `official:fixture:*` and
`official:team:*` IDs, records provider team IDs in `team_aliases`, and writes
`OFFICIAL` field-level provenance for every fixture field it creates. It never
imputes a missing value.

```bash
# Report only; writes nothing.
openfooty bootstrap-official-fixtures --data-dir data/processed --output-dir data/processed

# Apply the same deterministic records after reviewing the report.
openfooty bootstrap-official-fixtures --data-dir data/processed --output-dir data/processed --apply
```

The nightly collection workflow always runs the dry-run report after official
schedule collection. It writes canonical records only when the repository
variable `BOOTSTRAP_OFFICIAL_FIXTURES_APPLY=true` is set; the report then shows
the applied counts. Set `BOOTSTRAP_OFFICIAL_FIXTURES=false` to disable both
steps. Gemini completion remains a separate gate and is not used here.

## Evidence contract

A candidate is accepted only when all of these hold:

- `source_url` is HTTPS and its host is on the allowlist in
  `config/completion_evidence_hosts.json`.
- Aggregator mirrors (Flashscore, SofaScore, LiveScore, and similar) are not
  independent evidence.
- `quoted_evidence` is non-empty and contains the proposed value (for a
  timezone, the quote must contain a UTC offset instead).
- `retrieved_at_utc` is an ISO-8601 timestamp with a timezone.
- `confidence` is a number between 0 and 1.
- A `CONFLICTING` item includes an adjudication with at least two HTTPS sources
  and a reason.

Field-specific rules add IANA timezone validation, ISO-8601 UTC and local
kickoff-time checks, score range checks (ASCII digits only), status enumeration
checks, value length limits, and a rejection of kickoff times or statuses taken
from a date-only source. A URL on a non-allowlisted host, an aggregator mirror, a
value with no supporting quote, or a candidate whose identity was never queued
is `REJECT`; an unavailable model or a hard local abstention is `ABSTAIN`.

The offline validator checks the URL's scheme and host and the quote's content.
It does not fetch the page. `openfooty evidence-verify` performs the live check:
it fetches the cited page, stores the raw bytes by SHA-256 and confirms that the
quoted passage appears in the visible text. A candidate whose evidence is not
`VERIFIED` is not promotable.

Promotion is a separate, field-specific controller. See
[`DATA_PIPELINE_RECOVERY.md`](DATA_PIPELINE_RECOVERY.md) for the provider-state
ledger, evidence retrieval, promotion stages, atomic write and rollback.

## Commands

```bash
openfooty completion-queue --data-dir data/processed --output data/processed
openfooty completion-validate candidates.json \
  --queue data/processed/completion_queue_*.json --output data/processed
openfooty evidence-verify data/processed/completion_candidates_*.json \
  --output data/processed/evidence
openfooty completion-report --queue data/processed/completion_queue_*.json \
  --candidates data/processed/completion_candidates_*.json --output data/processed
```

`completion-validate` requires `--queue` so every candidate is bound to a queued
entity/field; a candidate for an unqueued identity is recorded as `REJECT`.
It writes the append-only `completion_candidates.csv` overlay and a
content-addressed `completion_candidates_<sha256-prefix>.json` audit artifact.
`completion-report` writes both a content-addressed JSON report and a Markdown
summary (`completion_report_<sha256-prefix>.md`). It records the completeness
delta without changing canonical data and never labels a candidate as promoted.

## Scheduled investigation

`.github/workflows/complete-football-data.yml` runs daily:

1. Build the field-level queue from the committed canonical snapshot.
2. Send each item to the Gemini `completion_investigation` route with Google
   Search grounding and a strict JSON response schema.
3. Re-validate locally, then re-validate with the engine contract.
4. Upload the queue, candidates, and completeness report as artifacts.
5. Publish candidates on a dedicated branch and PR only when the narrowly scoped
   `COMPLETION_CANDIDATES_TOKEN` secret is enabled.

The workflow holds a read-only worker token and never holds the autonomous
repository's publisher token. The investigation worker performs no git operation.
The worker checkout uses `vars.COMPLETION_WORKER_REF` when set; point it at a
full commit SHA to freeze the worker source instead of tracking `main`.

## On-demand Gemini Live acceptance (operator only)

The Live route is optional and is never scheduled. Use it to compare one item's
grounded Live response with the scheduled generateContent route:

```bash
python -m openfooty_agents.execution.completion_live_cli item.json --output result.json
```

`item.json` is one queue item, not a whole queue. The adapter requires
`GEMINI_ZERO_COST_CONFIRMED=true`, an approved Live model in
`GEMINI_FREE_MODELS`, and `GEMINI_API_KEY`. It enables Google Search grounding,
requests text output, and allows exactly one corrective retry for malformed
JSON. Refusal, timeout, 429, and empty responses fail closed with the matching
cooldown.

Inspect the result for: one valid JSON object, an allowlisted HTTPS source, a
verbatim quote that contains the value, a timezone on `retrieved_at_utc`, and a
grounding/tool trace. Record the acceptance result manually. Do not commit the
Live candidate automatically.

If Live validation is not performed, record that explicitly in the handoff. A
successful scheduled generateContent run does not imply Live acceptance.

## Prediction identity overlay

The prediction-critical queue consumes the committed identity registry at
`data/identity/openfootball_seed_2026-11-29/identity_registry.v1.snapshot.json`.
Only source links marked `approved` whose canonical team is `evidence_reviewed`
become `APPROVED` for the queue. `source_seeded_unreviewed`, `disputed`,
`retired`, and conflicting duplicate links remain blocked. The overlay is
reported in the queue as `identity_overlay`, so an increase in investigable
items is always traceable to a registry decision.

The overlay does not review identities and does not change canonical team rows.

## Prediction-critical queue fields

The prediction queue reads canonical column names, not speculative aliases:

- `teams`: `name`, `country`
- `fixtures`: `status`, `kickoff_time_local`, `kickoff_timezone`

Only fixtures whose `kickoff_date` is on or after the queue generation date are
included. A canonical `status` of `unknown` is treated as missing. Fixture items
are blocked when either team identity is not approved. Long-format
`match_statistics` rows are excluded from this queue because the completion
worker cannot investigate a single metric column; typed statistics are validated
separately by `completion_typed_evidence`.

## Prediction readiness v2

`openfooty prediction-readiness` now reports three separate capability levels
instead of one pass/fail result:

| Level | Meaning |
| --- | --- |
| `SCHEDULE_CONFIRMED` | Identity, schedule fields, provenance and freshness pass. |
| `OUTCOME_PREDICTION_READY` | Schedule is confirmed, the fixture is still in the future, and both teams have the minimum history. Exact kickoff time and timezone may still be missing. |
| `EXACT_TIME_READY` | Outcome prediction is ready and kickoff local time, IANA timezone, exact UTC kickoff and pre-kickoff chronology all pass. |

`prediction_ready` remains the strict exact-time result for existing consumers.
`outcome_prediction_ready` is the level that a missing timezone alone must not
block. `capability_blockers` records which gate each blocker belongs to, so a
report never implies that an unresolved kickoff time is the same problem as an
unresolved team identity.
