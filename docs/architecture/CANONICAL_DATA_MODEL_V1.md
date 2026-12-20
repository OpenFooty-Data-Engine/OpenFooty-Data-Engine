# OpenFooty Canonical Data Model — v1 Design Specification

**Status:** Design proposal; no SQL applied to Neon  
**Date:** 2026-12-20  
**Parent decision:** ADR-002

## 1. Design objective

Create one normalized, evidence-linked PostgreSQL model that can represent every required football-data perimeter without splitting the production dataset across Neon branches or projects. The model must support the prediction application's read patterns while keeping raw observations, evidence, accepted facts and analytical assessments distinct.

This specification describes logical entities and invariants. Exact SQL types, indexes, constraints, triggers and migration order belong in the migration design and automated PostgreSQL tests.

## 2. Domain boundaries

### A. Competition catalogue and season identity

**Entities:** `competitions`, `competition_seasons`, optional `competition_stages`.

Required concepts:
- Canonical competition UUID and stable slug.
- Official/display name, country/region, competition type, gender and age group where applicable.
- Season label, start/end dates, season timezone where needed, status and source-native season identifiers.
- Competition format and stage/round definitions where they affect fixture identity or standings.

Invariants:
- A season belongs to exactly one competition.
- Season labels are not assumed to be calendar years.
- Competition IDs are stable across seasons.
- A source's competition/season ID is stored as an external identity, not substituted for the canonical ID.

### B. Teams, aliases, venues and membership

**Entities:** `teams`, `team_aliases`, `team_season_memberships`, `venues`.

Required concepts:
- Stable canonical team identity.
- Source-specific team IDs and names, with validity intervals for renamed clubs and aliases.
- Season membership, competition participation, promotion/relegation context and effective dates.
- Venue identity, capacity where evidenced, and IANA timezone only where needed.

Invariants:
- Names are labels, not primary identities.
- Alias matching cannot silently merge two canonical teams.
- Membership is time-bounded and tied to competition-season scope.
- Home venue is not assumed to be a fixture venue; neutral venues are represented explicitly.

### C. Players and registration

**Entities:** `players`, `player_aliases`, `player_team_spells`.

Required concepts:
- Stable player identity, source-native identities, name variants and date of birth only when reliable and needed.
- Time-bounded club/team registration and squad membership.
- Shirt number and role/position with temporal validity.

Invariants:
- A player's current team must not overwrite historical membership.
- Two players with the same name remain separate unless identity evidence resolves them.
- Missing biographical data remains null.

### D. Fixtures and schedules

**Entities:** `fixtures`, `fixture_external_ids`, `fixture_schedule_observations`, `fixture_participants` (or explicit home/away foreign keys).

Required concepts:
- Canonical fixture UUID, competition-season, stage/round, home and away team IDs.
- Scheduled local date/time, IANA timezone and normalized UTC kickoff.
- Venue and neutral-site flag.
- Lifecycle status: scheduled, postponed, cancelled, abandoned, live, completed, unknown.
- Source-native fixture IDs and complete schedule observation history.

Invariants:
- Home and away teams must differ unless a competition format explicitly allows otherwise.
- Kickoff UTC is derived only from a valid local clock plus an explicit timezone or from a source-provided offset-aware instant.
- Date-only, time-only and timezone-unknown values are not silently promoted to exact kickoff instants.
- Postponements/reschedules create new schedule observations; prior schedule evidence remains queryable.
- Source identity collisions and ambiguous fixture matches are quarantined, not auto-merged.

### E. Results and match periods

**Entities:** `fixture_results`, `result_periods`.

Required concepts:
- Full-time home/away score, result status, result basis (regulation, extra time, penalties), completion time and evidence.
- Half-time, extra-time and penalty shootout values in a child table.
- Abandoned/void/no-contest semantics.

Invariants:
- Zero is a valid score and must never be treated as missing.
- A result belongs to one fixture and one declared result basis.
- Penalty shootout score is not confused with the match score.
- A result correction appends new evidence and an audited superseding version.

### F. Match statistics

**Entities:** `statistic_definitions`, `fixture_team_statistics`, `fixture_player_statistics`.

Each metric definition includes:
- Stable metric key and display label.
- Scope (team or player), data type, unit, valid range where meaningful.
- Definition/semantics, including whether the metric is provider-defined or derived.
- Version and active status.

Examples of team metrics:
- Possession percentage.
- Shots, shots on target, blocked shots.
- Corners, offsides, fouls, yellow/red cards.
- Passes attempted/completed and pass accuracy.
- Saves, tackles, interceptions, clearances.
- Expected goals (xG), with provider/method definition and version.
- Expected assists (xA), where definition is available.

Examples of player metrics:
- Minutes played, goals, assists, shots, key passes.
- Passes, tackles, interceptions, clearances, saves.
- Cards and position/role where recorded.

Invariants:
- Metric scope and unit must match the definition.
- Percentages and counts use appropriate numeric types and constraints.
- A missing metric is absent/null, never converted to zero.
- Provider-defined xG values with different models are not treated as directly equivalent.
- Statistics are linked to fixture, team/player and evidence, and preserve source lineage.

### G. Standings and team performance

**Entities:** `standings_snapshots`, `standing_rows`, `table_adjustments`.

Required concepts:
- Snapshot timestamp and as-of cutoff.
- Competition-season, stage and matchday.
- Team row: played, won, drawn, lost, goals for/against, goal difference, points, rank and tie-break detail.
- Points deductions, awarded matches and other table adjustments.

Invariants:
- Standings are snapshots, not mutable timeless facts.
- A table row belongs to one snapshot and one team.
- Official rank and reconstructed rank are stored distinctly.
- A reconstruction declares the ruleset/version and inputs used.

### H. Tactical intelligence

**Entities:** `tactical_dimensions`, `tactical_assessments`, `team_tactical_profiles`.

Required concepts:
- Team-level profile or fixture-specific tactical assessment.
- Defined dimensions: playing style, defensive structure, attacking approach and tactical compatibility.
- Assessment value/score, confidence, evidence references, assessor/method and algorithm version.
- Valid time interval and observed/retrieved time.

Invariants:
- Tactical analysis is explicitly an analytical assessment, not an objective event statistic.
- Every assessment declares method/version and supporting evidence.
- Subjective inference and source-reported fact are stored as different claim types.
- Tactical compatibility is fixture-specific and references both participating teams.
- Unverified assessments cannot contribute a scored prediction component.

### I. Player availability

**Entities:** `availability_events`, `player_availability_periods`.

Required concepts:
- Player, team, event type (injury, suspension, illness, personal, selection/other), status and reason where public.
- Expected return date/range if reported.
- Valid-from/valid-to and source publication/retrieval timestamps.
- Match-specific eligibility/availability assessment where evidence supports it.

Invariants:
- Availability is time-dependent and must be queried as of prediction cutoff.
- Rumour, confirmed absence, doubtful and available are distinct statuses.
- An absence cannot be inferred solely from not appearing in a lineup.
- Unknown return date remains unknown.

### J. Evidence, observations and lineage

**Entities:** `sources`, `source_lineage`, `evidence_records`, `data_observations`, `record_evidence_links`.

An evidence record includes:
- Source identity, publisher and source family/upstream lineage.
- URL, source-native record ID, publication time (if known), observed time and retrieval time.
- Verbatim supporting excerpt or compact structured claim.
- SHA-256 content hash, parser/research method version and retrieval metadata.
- Classification, confidence, reviewer and review time.

An observation records what a source said before canonicalization:
- Target perimeter and natural identity.
- Typed/normalized candidate values plus compact raw source payload when necessary.
- Evidence reference, retrieval timestamp and validation outcome.

Invariants:
- Evidence and observations are append-only.
- Multiple sources can support one canonical fact.
- Mirrors sharing upstream data are not independent corroboration.
- A canonical fact cannot be promoted without a qualifying evidence link.
- Evidence classification policy is specific to the field/perimeter; tactical analysis and official scores require different rules.
- Large raw HTML/JSON payloads are not duplicated into the 1 GiB PostgreSQL store by default.

### K. Ingestion, conflict and audit

**Entities:** `ingestion_batches`, `ingestion_batch_items`, `ingestion_conflicts`, `canonical_change_log`, `data_quality_issues`.

Required concepts:
- Stable batch ID, submitter, schema/contract version, submitted timestamp and payload hash.
- Per-item status: accepted, unchanged, provisional, rejected, conflicted or failed.
- Canonical target key, prior/new record hashes, evidence IDs and error codes.
- Conflict resolution decision, reviewer, timestamp and supersession relationship.
- Quality issue type, severity, affected entity, status and resolution evidence.

Invariants:
- Same batch ID + same payload hash is an idempotent replay.
- Same batch ID + different payload hash is rejected as a batch conflict.
- Each batch is atomic by default; partial acceptance requires an explicit contract mode and independent per-item outcomes.
- Conflicts never silently overwrite canonical facts.
- Corrections preserve previous canonical versions and audit history.
- Operational logs must not contain credentials or full sensitive connection strings.

## 3. Shared temporal and provenance columns

For mutable canonical records, use a consistent set of temporal fields where applicable:

- `valid_from` / `valid_to`: domain validity.
- `recorded_at`: when OpenFooty accepted the version.
- `superseded_at`: when a later version superseded it.
- `created_at` / `updated_at`: operational timestamps.
- Evidence links identify when the source published, observed and OpenFooty retrieved the supporting information.

Not every static catalogue table needs all fields. Temporal history should be implemented where a fact can change and where historical prediction reconstruction needs the prior state.

## 4. Prediction-facing read model

Do not expose raw ingestion tables directly to the prediction app. Provide versioned read-only views or API responses:

- `v_prediction_fixture`: fixture identity, teams, season, exact kickoff, lifecycle and schedule confidence.
- `v_prediction_results`: accepted results and match-period semantics.
- `v_prediction_team_form`: eligible prior matches and derived last-N aggregates with explicit as-of cutoff.
- `v_prediction_team_statistics`: metric definitions, values, units, freshness and evidence coverage.
- `v_prediction_standings`: latest valid standings snapshot as of requested time.
- `v_prediction_tactics`: current/as-of team tactical profiles and fixture compatibility.
- `v_prediction_availability`: player availability as of requested time.
- `v_prediction_data_readiness`: per-fixture perimeter status, missing fields, conflicts, freshness and blockers.

Every view/API response must include contract/policy version, generated time and evidence/provenance references. Prediction readiness is a separate computed assessment; the presence of a row does not automatically mean the data is prediction-ready.

## 5. Proposed initial build order

1. Database migration ledger and `openfooty` schema.
2. Sources, source lineage, evidence records and ingestion batches.
3. Competitions, seasons, teams, aliases and memberships.
4. Fixtures, external IDs, schedule observations and venues.
5. Results and result periods.
6. Statistic definitions and team/player match statistics.
7. Standings snapshots and rows.
8. Players, registration and availability.
9. Tactical dimensions, profiles and assessments.
10. Audit/conflict/quality tables and prediction read views.

This order prioritizes identity, fixture clocks and evidence before the more complex perimeters.

## 6. Requirements inherited from the existing repository

The existing repository records owner decisions for a 20-competition target inventory, a current-plus-previous-season active window, a ten-match form window with latest five weighted 60% and preceding five 40%, and fixed model weights (20/10/10/10/15/5/30 with tactical subweights 6/7/7/10). These are treated as **existing product requirements to preserve unless the owner explicitly changes them**, not as data to import. They must be revalidated against the user's clean-slate direction before model scoring or production data loading.

No prediction weights, readiness thresholds or model mathematics are changed by this data-model design.
