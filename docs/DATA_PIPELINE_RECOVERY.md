# Data pipeline recovery design

This document connects the four blockers that currently prevent complete,
prediction-ready football data:

1. reliable evidence acquisition;
2. permission to access and use the evidence;
3. independent validation of the evidence;
4. a controlled route from validated evidence into canonical data.

The engine owns the contracts, validation, promotion and audit trail. Provider
adapters and the investigation worker remain replaceable.

## One pipeline, four gates

```text
provider request
  -> durable provider state (READY / RATE_LIMITED / ENTITLEMENT_BLOCKED / ...)
  -> raw observation + content hash
  -> completion queue (canonical + provider observations)
  -> investigator (Gemini, or another implementation of the same prompt contract)
  -> offline contract validation
  -> independent evidence retrieval + quote verification
  -> field-specific promotion policy
  -> expected-previous-value check
  -> atomic canonical write + immutable audit + rollback record
```

A failure at any gate is recorded. It is never converted into an empty successful
report.

The provider-neutral observation contract is fail-closed. Ingestion rejects
missing or non-HTTPS source URLs, timezone-free timestamps, malformed record
hashes, impossible scores, one-sided score pairs, unknown lifecycle values and
invalid IANA timezones. The completion queue reports observation-load failures
and missing provenance instead of silently dropping them.

## Gate 1: reliable evidence acquisition

`openfooty.provider_state` is the append-only request ledger. Every request
records the provider, operation, endpoint, HTTP status, provider error code,
retry decision and cooldown. States are:

`READY`, `MISSING_CREDENTIAL`, `ENTITLEMENT_BLOCKED`, `QUOTA_EXHAUSTED`,
`RATE_LIMITED`, `TEMPORARILY_UNAVAILABLE`, `DISABLED_BY_POLICY`,
`QUALITY_QUARANTINED`, `FAILED`.

`ENTITLEMENT_BLOCKED`, `MISSING_CREDENTIAL` and `DISABLED_BY_POLICY` are
permanent until an operator records a state change. Rate limits and outages carry
a cooldown deadline. The DataSportsAPI collectors accept `--state-path` and stop
before the network when the durable state is blocked.

Inspect the ledger:

```bash
openfooty provider-state --state-path data/provider_state/datasportsapi.jsonl
```

The DataSportsAPI workflows restore and save this path with the Actions cache, so
an HTTP 402 is not retried on every scheduled run. Rate limits without a
`Retry-After` header still receive a bounded local cooldown; quota errors are
distinguished from short rate limits.

The statistics collector accepts lifecycle synonyms (`FT`, `Full Time`,
`Match Finished`, `Completed`) and string scores, so a valid recent result is not
dropped merely because the provider changed its status spelling.

## Gate 2: technical access and authorization

`config/source_controls.json` remains the authoritative operational registry.
Under ADP-08, public accessibility is project-owner authorization for all
intended uses, including collection, canonical ingestion, prediction,
redistribution and commercial use. `rights_status`, `approved_use_scope`,
`activity_permissions` and publisher notices are provenance metadata, not
additional permission gates.

A source still needs a technical path: the source switch must be ON, credentials
must be configured where required, and explicit technical exclusions, rate
limits, authentication, paywalls, CAPTCHAs and anti-bot controls must be
respected. A working API key is evidence of technical access, not a separate
legal review step.

## Gate 3: validation of evidence

`openfooty.completion_evidence` validates the candidate envelope offline.
`openfooty.evidence_retrieval` adds the missing live check:

- HTTPS only;
- allowlisted host only;
- aggregator mirrors rejected;
- response size and content-type limits;
- raw bytes stored by SHA-256;
- visible text extracted from HTML/XML;
- redirects may only target allowlisted HTTPS hosts;
- the quoted passage must appear in the retrieved content;
- retrieval timestamp and final URL recorded.

Run it on a candidate batch:

```bash
openfooty evidence-verify data/processed/completion_candidates.json \
  --output data/processed/evidence
```

The result is `VERIFIED`, `QUOTE_NOT_FOUND`, `HTTP_ERROR`, `UNREACHABLE`,
`UNSUPPORTED_CONTENT`, `CONTENT_TOO_LARGE` or `INVALID_CITATION`. One malformed
citation is recorded without aborting the rest of the batch. A candidate without
`VERIFIED` evidence is not promotable.

## Gate 4: controlled canonical promotion

`openfooty.completion_promotion_controller` adds the missing writer. It never
promotes a candidate that is merely present in an artifact.

Stages:

`DISCOVERED -> INVESTIGATED -> VALIDATED -> CORROBORATED -> PROMOTION_READY -> PROMOTED`

with terminal `REJECTED`, `ABSTAINED` and `NEEDS_REVIEW`.

Before a write, the controller checks:

- the decision is `PROMOTABLE`;
- the candidate hash still matches the decision;
- the field has a canonical column and a field-specific policy;
- evidence is independently `VERIFIED`;
- confidence meets the field threshold;
- score changes have independent corroboration;
- the canonical row still contains the expected previous value.

The write is one atomic dataset transaction. The audit record contains the before
and after values, evidence hash, decision hash, policy and a rollback target.
Repeated application is idempotent. Rollback only succeeds while the canonical
value is still the promoted value.

```bash
openfooty promotion-decide candidate.json \
  --cutoff-utc 2026-12-20T00:00:00Z \
  --evidence-verification data/processed/evidence/evidence_verification_*.json \
  --output data/processed/promotions

openfooty promotion-apply decision.json candidate.json \
  --data-dir data/processed \
  --promotion-dir data/promotions \
  --expected-previous ""

openfooty promotion-rollback data/promotions/completion_promotion_<id>.json \
  --data-dir data/processed
```

Promotion is not wired to the scheduled workflow. It remains an explicit operator
step until the evidence and decision artifacts have been reviewed.

## Field policy

| Field | Canonical column | Automatic | Notes |
| --- | --- | --- | --- |
| `kickoff_timezone` | `fixtures.kickoff_timezone` | yes | IANA zone + UTC offset in evidence |
| `kickoff_time_local` | `fixtures.kickoff_time_local` | yes | local time + timezone |
| `venue` | `fixtures.venue` | yes | quote must contain the value |
| `round` | `fixtures.round` | yes | quote must contain the value |
| `status` | `fixtures.status` | yes | enumerated value |
| `result_status` | `results.result_status` | yes | explicit result evidence |
| full-time and half-time scores | `results.*` | yes | independent corroboration |
| `kickoff_utc` | none | no | the canonical schema has no UTC column; held for review |

## Provider portfolio

The current free-tier qualification path remains the first choice for
fixture/result observations. Additional candidates are evaluated behind the same
contract rather than wired directly into canonical data:

| Candidate | Intended use | Gate |
| --- | --- | --- |
| PitchAPI | fixtures, results, lineups | free-tier scope and written permission |
| StrikerAPI | fixtures, results, statistics | existing adapter; free-tier quota |
| KickoffAPI | fixtures, results | terms and coverage qualification |
| TheSportsDB | metadata, badges, identities | non-commercial licence check |
| StatsBomb open data | historical event data | static archive, not current fixtures |
| American Soccer Analysis | historical MLS events | static archive, not current fixtures |
| ClubElo | historical team strength | attribution and rate limits |

A candidate is only promoted into the collection portfolio after a bounded probe
records: HTTP status, response hash, record count, identity fields, time fields,
score fields, quota headers and permission status. A provider that fails a gate is
recorded as blocked, not treated as an empty result.

## Live Gemini route

The operator-only Live route is separate from the scheduled `generateContent`
route. Live models accept audio output only; text is read from
`output_audio_transcription`. A live probe on 2026-12-16 showed:

- ungrounded Live text-in/audio-out with transcription succeeds;
- grounded Live requests return HTTP 1011 quota exhaustion on the same project;
- grounded `generateContent` requests return HTTP 429.

The Live route therefore does not bypass the current grounding quota. It remains
disabled for scheduled use until the project has grounded quota.

## Failure semantics

| Situation | Result |
| --- | --- |
| HTTP 402/401/403 | permanent provider state; no retry |
| HTTP 429/5xx | cooldown; other providers continue |
| no eligible fixtures | explicit target-selection counts, not a silent zero |
| candidate rejected | recorded with fixed reasons |
| candidate abstained | recorded as `ABSTAINED`, never filled |
| evidence unreachable | recorded as `UNREACHABLE`/`HTTP_ERROR`, not verified |
| stale expected value | promotion refused |
| malformed observation | rejected with contract reasons; not written |
| citation malformed | `INVALID_CITATION`; other candidates continue |
| canonical write interrupted | `CsvStore` transaction rollback |
