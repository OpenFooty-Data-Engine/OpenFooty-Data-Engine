# Tactical feature contract — 11footy EPL

**Feature version:** `11footy-tactical-profiles-v1`  
**Status:** feature implementation in progress  
**Source:** retained 11footy EPL release `11footy-2026-11-10`

## Scope and temporal policy

The feature layer covers four model components:
- Playing style: 6%.
- Defensive structure: 7%.
- Attacking approach: 7%.
- Tactical compatibility: 10%.

The current and immediately preceding seasons are the only active history window: 2026/27 (season ID 270) and 2025/26 (season ID 269). Target fixtures must come from a current fixture source and must belong to the current season. The shared pre-match selector supplies each team's ten most recent completed matches strictly before target kickoff, requiring both kickoff and archive retrieval timestamps to precede the target kickoff.

The latest five matches are weighted 60%; the preceding five are weighted 40%. Every metric is aggregated independently. If any of the ten required match-level values is missing, that metric remains null and its coverage count is retained. No imputation, zero-filling or older-season fallback is allowed.

## Measurement-layer boundaries

The archive contains multiple independently measured layers. They must not be silently merged:

| Table | Layer used by this feature | Kept separate / not used as fallback |
|---|---|---|
| `match_team_statistics` | `feed` | `report` |
| `match_events` | `play_by_play` | `summary` |
| `shots` | `tracked` | `commentary` |
| `match_team_sheets` | historical formation | — |

The original ZIP remains the raw evidence. The parser excludes personal-data-heavy player tables, including `player_absences`, `match_players` and player-level match tables.

## Playing style

Candidate metrics include:
- Possession percentage.
- Pass volume and pass accuracy percentage.
- Crosses per 100 passes and cross accuracy.
- Long balls per 100 passes and long-ball accuracy.

These describe observed match tendencies. They are not interpreted as a full tactical system or formation by themselves.

## Defensive structure

Candidate metrics include:
- Tackles and effective tackle rate.
- Interceptions.
- Clearances and effective clearance rate.
- Blocked shots and saves.
- Fouls.
- Defensive actions (tackles + interceptions + clearances + blocked shots).
- Defensive actions per 100 percentage points of opponent possession.

This is a measurable defensive-activity profile, not a direct measurement of pressing intensity, line height or compactness. Those require more granular event/positional evidence.

## Attacking approach

Candidate metrics include:
- Team-statistics shots and shots on target.
- Tracked-shot xG and xG per tracked shot.
- Mean tracked-shot distance.
- Shot shares by zone: penalty area, six-yard box and outside box.
- Shot shares by situation: open play, corner, set piece, direct free kick and penalty.
- Crosses and corners.

Tracked-shot xG is a third-party model output and is explicitly named as such. It is not treated as ground truth. Tracked-shot totals may differ from team-statistics shot totals; both are preserved and the mismatch is flagged. A missing tracked shot row does not become zero xG when the feed reports a positive shot count.

## Tactical compatibility

The current implementation emits:
- Home-minus-away contrasts for the playing-style, defensive and attacking metrics.
- Directional attack-versus-defence context (home attack against away defence, and vice versa).

It deliberately emits no scalar compatibility score. A single score would require a documented interaction formula, evidence of feature validity and calibration against historical outcomes. The compatibility component remains a descriptive feature group pending that work; no model weight is changed.

## Event context and formation

Play-by-play event counts (fouls, corners, offsides, cards, substitutions, goals and shot outcomes) are retained as a distinct context group. If play-by-play is missing for a match, event metrics are null for that match; summary events are not substituted.

Formation history is derived from the match team sheets for the selected ten matches. Formation frequencies and 60/40 weighted shares are descriptive and do not assert a fixed formation for the upcoming match.

## Provenance and readiness

The output includes:
- Pinned archive SHA-256 and source identity.
- Target fixture source ID, native event ID, record hash, URL and retrieval time.
- Selected history match IDs, source-native IDs, match hashes, URLs and retrieval timestamps.
- Aggregated table-row hashes and the exact layer used.
- Per-metric available-value counts, coverage flags and missing-layer counts.
- Feature version and quality flags.

The retained 11footy archive contains 380 completed 2025/26 matches and 100 completed 2026/27 matches. The current-season played slice ends on **8 November 2026**. It is stale for later targets. Exact fixture pairing/kickoff reconciliation is necessary but does not by itself promote every historical feature or target fixture to production prediction readiness.

This feature layer is research/engineering output only. It does not trigger collection, run predictions, adjust model weights or authorize redistribution. Preserve the publisher's attribution and non-commercial conditions for any external publication.
