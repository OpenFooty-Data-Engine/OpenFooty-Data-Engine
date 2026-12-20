# Neon AI ingestion contract v1

## Purpose

This is the new clean-slate AI submission path. It is intentionally separate from the legacy `chatgpt-data` interface, which still writes CSV. This contract writes only to the Neon provisional observation layer.

## Transport and trust boundary

- The Python service runs server-side and reads `OPENFOOTY_CANONICAL_DATABASE_URL` from its environment.
- The AI caller receives no database URL, database password, arbitrary SQL capability, or direct database role.
- Callers submit JSON only. All SQL is parameterized and table/column names are fixed in reviewed code.
- The database connection must use a least-privilege ingestion role when one is provisioned; until then, development testing uses the branch-scoped owner connection. Do not deploy this owner connection to an externally reachable service.
- Only registered, active `source_key` values may be used. Source registration is a controlled setup task, not an arbitrary AI write.
- HTTPS evidence URL, source identity, retrieval/observation times, structured claim, method version and a caller-supplied SHA-256 of the captured source content/evidence snapshot are mandatory. The service does not invent a source-content digest from the claim text.
- The evidence URL is recorded, not fetched by this service. Fetching/research is a separate agent action and must comply with the project's access policy.
- Unknown, provisional or conflicted facts remain provisional. No AI submission is automatically promoted into canonical typed domain tables.

## Request

```json
{
  "batch_id": "UUID",
  "submitted_by": "ai-research-agent",
  "items": [{
    "item_key": "unique-within-batch",
    "perimeter": "fixture",
    "natural_key": {
      "competition": "example-league",
      "season": "2026",
      "home": "Home FC",
      "away": "Away FC"
    },
    "payload": {
      "kickoff_utc": "2026-12-21T15:00:00Z",
      "status": "scheduled"
    },
    "evidence": {
      "source_key": "league-official",
      "source_url": "https://example.org/fixtures/123",
      "retrieved_at": "2026-12-20T11:00:00Z",
      "observed_at": "2026-12-20T10:00:00Z",
      "published_at": null,
      "claim": {"home": "Home FC", "away": "Away FC"},
      "excerpt": "Short supporting excerpt",
      "method_version": "official-page-parser-v1",
      "classification": "provisional",
      "confidence": 0.8,
      "content_sha256": "required SHA-256 of the captured source content or normalized evidence snapshot"
    }
  }]
}
```

Supported perimeters: competition, season, team, team_alias, venue, player, player_team_spell, fixture, fixture_schedule, result, team_statistic, player_statistic, standing_snapshot, tactical_assessment, tactical_profile and availability.

## Idempotency and atomicity

- `batch_id` is a UUID and the payload digest is deterministic over normalized JSON.
- Repeating the same batch ID and same payload returns the original accepted batch as a replay.
- Reusing the same batch ID with a different digest raises `BatchConflict`.
- A batch is inserted in one PostgreSQL transaction. Any invalid/unregistered source or SQL failure rolls back the entire batch.
- Each batch item is unique within the batch; each item creates one evidence-bound provisional observation.
- Evidence content is deduplicated by source, URL and content hash.

## Status semantics

`ingestion_batches.status = accepted` means the submission was accepted into the ingestion ledger, not that the facts are prediction-ready or canonical. Each item remains `provisional`; each observation remains `promotion_status = provisional`. Promotion requires a separate reviewed workflow with domain-specific identity checks, evidence rules and change-log entries.

## Current limitations

- This first service version stores typed candidate payloads in JSONB; it does not promote them into typed domain tables.
- Cross-source agreement, alias resolution, participant membership, fixture timeline reconciliation, statistic scope/unit checks, and prediction-cutoff checks must be implemented in the promotion/review stage.
- Source registry bootstrap is not included; no sources have been seeded into the clean-slate database.
- The service has no public HTTP endpoint yet. Do not expose it until authentication, rate limiting, request logging/redaction, role permissions and deployment controls are completed.
