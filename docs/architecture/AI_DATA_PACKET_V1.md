# AI Football Data Packet — v1

**Status:** Implemented packet contract for the development ingestion path  
**Owner:** OpenFooty  
**Scope:** AI research/fill → Neon → read-only prediction app

## 1. Operating rule

ChatGPT is the data researcher and packet author. It researches the requested football facts, fills this packet, and submits it to Neon. Neon stores the evidence and data, performs structural/relational checks, and makes valid canonical records available to the prediction app.

There is no provider onboarding, source allowlist, source certification, or manual source approval step. The URL is retained for attribution and traceability only. Structural validity is not a claim that a publisher is officially approved.

Unknown facts remain null or absent. A packet must never manufacture a score, kickoff, statistic, player identity, tactical observation, injury, or other fact to satisfy a required field.

## 2. Batch envelope

Every submission is one JSON object:

```json
{
  "batch_id": "UUID",
  "submitted_by": "chatgpt-research",
  "items": []
}
```

- `batch_id`: UUID generated once for this exact batch. Replaying the same ID and same content is idempotent; reusing it for changed content is rejected.
- `submitted_by`: descriptive submitter label; never a credential.
- `items`: one or more independently identifiable football facts, up to the ingestion limit.

## 3. Item envelope

```json
{
  "item_key": "unique-key-within-batch",
  "perimeter": "fixture",
  "natural_key": {},
  "payload": {},
  "evidence": {
    "source_url": "https://example.org/page",
    "source_native_id": null,
    "published_at": null,
    "observed_at": "2026-12-20T10:00:00Z",
    "retrieved_at": "2026-12-20T10:05:00Z",
    "excerpt": "Short supporting passage or compact captured text",
    "claim": {},
    "method_version": "chatgpt-research-v1",
    "classification": "provisional",
    "confidence": null
  }
}
```

- `item_key` is unique within the batch.
- `perimeter` must be one of the supported perimeter names below.
- `natural_key` identifies the real-world record; it is not a display label alone.
- `payload` contains the typed values being submitted.
- `evidence.source_url` must be an absolute HTTPS URL.
- All supplied timestamps must include a timezone and use ISO-8601.
- `published_at` and `observed_at` may be null when genuinely unavailable. `retrieved_at` is required.
- `excerpt` is a short relevant excerpt, not a copied full article.
- `claim` records the specific statement supported by that evidence.
- `classification` and `confidence` describe the claim's certainty; they do not register, approve, or disqualify a source.
- `content_sha256` is optional. If omitted, ingestion hashes the captured evidence packet. That digest is not represented as a hash of the entire remote page.

## 4. Supported perimeters and key conventions

Use stable slugs/keys for cross-references. Prefer a source-native ID when it is available and unambiguous, but retain the canonical key as well. Related records in the same batch may refer to one another by these keys; the promotion layer must resolve them in dependency order.

| Perimeter | Natural key | Core payload fields |
|---|---|---|
| `competition` | `competition_key` | `name`, `country_code`, `competition_type`, optional `gender`, `region` |
| `season` | `competition_key`, `season_key` | `display_name`, optional `start_date`, `end_date`, `timezone_name`, `status` |
| `team` | `team_key` | `canonical_name`, optional `short_name`, `country_code`, `founded_year` |
| `team_alias` | `team_key`, `alias` | optional `source_native_id`, `valid_from`, `valid_to` |
| `venue` | `venue_key` | `name`, optional `city`, `country_code`, `timezone_name`, `capacity` |
| `player` | `player_key` | `canonical_name`, optional `date_of_birth`, `nationality_code` |
| `player_team_spell` | `player_key`, `team_key` | `valid_from`, optional `valid_to`, `shirt_number`, `position_label` |
| `fixture` | `fixture_key`, `season_key`, `home_team_key`, `away_team_key`, plus `round_label` or source-native fixture ID | optional `stage_key`, `venue_key`, `neutral_venue`, `lifecycle_status` |
| `fixture_schedule` | `fixture_key` | `schedule_status`, optional `local_kickoff`, `timezone_name`, `kickoff_utc`, `valid_from`, `valid_to`; observation time comes from `evidence.observed_at` |
| `result` | `fixture_key`, `result_basis` | `home_score`, `away_score`, `status`, optional `valid_at` |
| `team_statistic` | `fixture_key`, `team_key`, `metric_key` | `numeric_value`, optional `valid_at` |
| `player_statistic` | `fixture_key`, `player_key`, `metric_key` | `numeric_value`, optional `team_key` |
| `standing_snapshot` | `season_key`, `as_of_at`, `snapshot_kind` | optional `stage_key`, `ruleset_version` |
| `tactical_assessment` | `team_key`, `dimension_key`, optional `fixture_key` | `assessment_value`, optional `confidence`, `method_version`, `assessor`, `valid_to` |
| `tactical_profile` | `team_key`, optional `season_key`, `profile_version` | `profile`, optional `confidence`, `valid_from`, `valid_to` |
| `availability` | `player_key`, `event_type` | `availability_status`, optional `team_key`, `reason`, `expected_return_from`, `expected_return_to`, `valid_to` |

These are logical packet keys. They are not permission to infer missing identities. If a cross-reference cannot be resolved uniquely, that item must remain unpromoted and report the missing/ambiguous dependency.

## 5. Core rules by perimeter

### Fixtures and schedules
- A fixture must identify one season and two distinct teams.
- A fixture key must be supplied and distinguish repeat meetings in the same season; use a stable source-native fixture ID where possible, otherwise derive a stable key from season, teams and round/stage. The same key is used by schedule and result items.
- A date-only value is not an exact kickoff. Do not synthesize a time or timezone.
- Store the originally reported local kickoff and timezone alongside normalized UTC when both are known.
- Postponed/rescheduled information is a new schedule observation, not an overwrite of history.

### Results
- Zero is a valid score.
- Scores must be non-negative integers.
- Distinguish regulation, extra-time, penalties, awarded, and other result bases.
- Do not submit a result as final if the source only reports a live score.

### Statistics
- Use stable metric keys and preserve metric semantics/units.
- Counts are not percentages; provider-defined xG/xA must retain the method/provider meaning.
- Missing metrics are null/absent, never zero.
- Team and player statistics are separate perimeters.

### Tactics
- Separate objective reported facts from analytical assessments.
- Every assessment must identify its dimension, method version, and evidence.
- Do not present an inference as a reported fact.
- Compatibility is fixture-specific and must identify both participating teams through the fixture and team key.

### Availability
- Use distinct statuses: confirmed_out, doubtful, available, returned, unknown.
- A player not appearing in a lineup is not by itself evidence of injury or unavailability.
- Unknown return dates remain null.

## 6. Validation and handoff

Neon performs basic automatic checks:
1. JSON shape, allowed perimeter, non-empty keys and payloads.
2. Timestamp parsing/timezone presence and future retrieval-time rejection.
3. Numeric/type/range checks that are intrinsic to the field.
4. Referential checks for competition, season, team, player, fixture and metric dependencies.
5. Natural-key uniqueness and duplicate/replay detection.
6. Evidence linkage and batch/item integrity.

Migration 006 contains promotion handlers for all 16 listed perimeters. The ingestion service invokes this function automatically within the submission transaction. A record is written to canonical tables only when its perimeter handler can resolve dependencies and satisfy its implemented database checks. Unresolved dependencies and conflicts remain provisional/conflicted; they are not silently filled. Promotion is not the same as prediction readiness: the prediction views apply their own input-presence checks. No human provider approval is required.

The prediction app reads only versioned prediction views through a read-only database role. It does not read provisional ingestion tables or write to Neon.

## 7. Example fixture item

```json
{
  "item_key": "epl-2026-arsenal-chelsea-md18",
  "perimeter": "fixture",
  "natural_key": {
    "season_key": "eng-premier-league:2026-27",
    "home_team_key": "arsenal",
    "away_team_key": "chelsea",
    "round_label": "Matchweek 18"
  },
  "payload": {
    "lifecycle_status": "scheduled",
    "neutral_venue": false
  },
  "evidence": {
    "source_url": "https://example.org/competition/fixtures",
    "published_at": null,
    "observed_at": "2026-12-20T10:00:00Z",
    "retrieved_at": "2026-12-20T10:05:00Z",
    "excerpt": "Fixture listing identifying the teams and matchweek.",
    "claim": {
      "home_team": "Arsenal",
      "away_team": "Chelsea",
      "round": "Matchweek 18"
    },
    "method_version": "chatgpt-research-v1",
    "classification": "provisional",
    "confidence": 0.9
  }
}
```

The example intentionally omits kickoff because it does not provide an evidenced date, time, and timezone. It is a packet-format example, not a real fixture claim.
