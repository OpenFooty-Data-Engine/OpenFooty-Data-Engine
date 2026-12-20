-- OpenFooty canonical football schema, migration 002.
-- Additive only. Does not alter or delete legacy public-schema operational tables.
-- Apply to the isolated rebuild-schema-dev Neon branch first.
BEGIN;

CREATE SCHEMA IF NOT EXISTS openfooty;

CREATE TABLE IF NOT EXISTS openfooty.schema_migrations (
    version TEXT PRIMARY KEY,
    description TEXT NOT NULL,
    checksum_sha256 CHAR(64) NOT NULL CHECK (checksum_sha256 ~ '^[0-9a-f]{64}$'),
    applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS openfooty.sources (
    source_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_key TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    publisher TEXT,
    source_type TEXT NOT NULL CHECK (source_type IN ('official', 'league', 'club', 'media', 'statistics', 'research', 'other')),
    source_family TEXT NOT NULL,
    base_url TEXT,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (length(trim(source_key)) > 0),
    CHECK (length(trim(display_name)) > 0)
);

CREATE TABLE IF NOT EXISTS openfooty.source_lineage (
    lineage_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id UUID NOT NULL REFERENCES openfooty.sources(source_id) ON DELETE RESTRICT,
    upstream_source_id UUID REFERENCES openfooty.sources(source_id) ON DELETE RESTRICT,
    relationship TEXT NOT NULL CHECK (relationship IN ('original', 'mirror', 'syndication', 'derived_from', 'unknown')),
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (source_id, upstream_source_id, relationship),
    CHECK (upstream_source_id IS NULL OR upstream_source_id <> source_id)
);

CREATE TABLE IF NOT EXISTS openfooty.evidence_records (
    evidence_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id UUID NOT NULL REFERENCES openfooty.sources(source_id) ON DELETE RESTRICT,
    source_url TEXT NOT NULL,
    source_native_id TEXT,
    published_at TIMESTAMPTZ,
    observed_at TIMESTAMPTZ,
    retrieved_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    excerpt TEXT,
    structured_claim JSONB NOT NULL DEFAULT '{}'::jsonb,
    content_sha256 CHAR(64) NOT NULL CHECK (content_sha256 ~ '^[0-9a-f]{64}$'),
    method_version TEXT NOT NULL,
    classification TEXT NOT NULL CHECK (classification IN ('verified', 'provisional', 'conflicted', 'rejected', 'unknown')),
    confidence NUMERIC(5,4) CHECK (confidence IS NULL OR confidence BETWEEN 0 AND 1),
    reviewer TEXT,
    reviewed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (source_id, source_url, content_sha256)
);
CREATE INDEX IF NOT EXISTS evidence_source_retrieved_idx ON openfooty.evidence_records(source_id, retrieved_at DESC);
CREATE INDEX IF NOT EXISTS evidence_classification_idx ON openfooty.evidence_records(classification, retrieved_at DESC);

CREATE TABLE IF NOT EXISTS openfooty.ingestion_batches (
    batch_id UUID PRIMARY KEY,
    contract_version TEXT NOT NULL,
    payload_sha256 CHAR(64) NOT NULL CHECK (payload_sha256 ~ '^[0-9a-f]{64}$'),
    submitted_by TEXT NOT NULL,
    submitted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    status TEXT NOT NULL CHECK (status IN ('received', 'validating', 'accepted', 'partial', 'rejected', 'conflicted', 'failed')),
    atomic_mode BOOLEAN NOT NULL DEFAULT TRUE,
    item_count INTEGER NOT NULL DEFAULT 0 CHECK (item_count >= 0),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX IF NOT EXISTS ingestion_batches_submitted_idx ON openfooty.ingestion_batches(submitted_at DESC);

CREATE TABLE IF NOT EXISTS openfooty.ingestion_batch_items (
    batch_item_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_id UUID NOT NULL REFERENCES openfooty.ingestion_batches(batch_id) ON DELETE RESTRICT,
    item_key TEXT NOT NULL,
    perimeter TEXT NOT NULL,
    natural_key JSONB NOT NULL,
    item_sha256 CHAR(64) NOT NULL CHECK (item_sha256 ~ '^[0-9a-f]{64}$'),
    status TEXT NOT NULL CHECK (status IN ('accepted', 'unchanged', 'provisional', 'rejected', 'conflicted', 'failed')),
    outcome_code TEXT,
    outcome_detail TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (batch_id, item_key)
);
CREATE INDEX IF NOT EXISTS batch_items_status_idx ON openfooty.ingestion_batch_items(batch_id, status);

CREATE TABLE IF NOT EXISTS openfooty.ingestion_conflicts (
    conflict_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_item_id UUID NOT NULL REFERENCES openfooty.ingestion_batch_items(batch_item_id) ON DELETE RESTRICT,
    perimeter TEXT NOT NULL,
    natural_key JSONB NOT NULL,
    existing_value JSONB,
    candidate_value JSONB,
    reason_code TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'resolved_accept', 'resolved_reject', 'superseded')),
    resolution_note TEXT,
    resolved_by TEXT,
    resolved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ingestion_conflicts_open_idx ON openfooty.ingestion_conflicts(status, created_at DESC);

CREATE TABLE IF NOT EXISTS openfooty.competitions (
    competition_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    slug TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    country_code CHAR(2),
    region TEXT,
    competition_type TEXT NOT NULL DEFAULT 'league' CHECK (competition_type IN ('league', 'cup', 'international', 'other')),
    gender TEXT CHECK (gender IS NULL OR gender IN ('men', 'women', 'mixed', 'unknown')),
    age_group TEXT,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (length(trim(name)) > 0)
);

CREATE TABLE IF NOT EXISTS openfooty.competition_seasons (
    season_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    competition_id UUID NOT NULL REFERENCES openfooty.competitions(competition_id) ON DELETE RESTRICT,
    season_key TEXT NOT NULL,
    display_name TEXT NOT NULL,
    start_date DATE,
    end_date DATE,
    timezone_name TEXT,
    status TEXT NOT NULL DEFAULT 'planned' CHECK (status IN ('planned', 'active', 'completed', 'cancelled', 'unknown')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (competition_id, season_key),
    CHECK (start_date IS NULL OR end_date IS NULL OR end_date >= start_date)
);

CREATE TABLE IF NOT EXISTS openfooty.competition_stages (
    stage_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    season_id UUID NOT NULL REFERENCES openfooty.competition_seasons(season_id) ON DELETE RESTRICT,
    stage_key TEXT NOT NULL,
    name TEXT NOT NULL,
    stage_type TEXT,
    sequence_no INTEGER,
    UNIQUE (season_id, stage_key)
);

CREATE TABLE IF NOT EXISTS openfooty.teams (
    team_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    canonical_name TEXT NOT NULL,
    short_name TEXT,
    country_code CHAR(2),
    founded_year SMALLINT CHECK (founded_year IS NULL OR founded_year BETWEEN 1800 AND 2100),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (length(trim(canonical_name)) > 0)
);

CREATE TABLE IF NOT EXISTS openfooty.team_aliases (
    team_alias_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID NOT NULL REFERENCES openfooty.teams(team_id) ON DELETE RESTRICT,
    source_id UUID REFERENCES openfooty.sources(source_id) ON DELETE RESTRICT,
    alias TEXT NOT NULL,
    source_native_id TEXT,
    valid_from DATE,
    valid_to DATE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (valid_from IS NULL OR valid_to IS NULL OR valid_to >= valid_from),
    CHECK (length(trim(alias)) > 0)
);
CREATE UNIQUE INDEX IF NOT EXISTS team_alias_source_native_uq ON openfooty.team_aliases(source_id, source_native_id) WHERE source_native_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS team_alias_lookup_idx ON openfooty.team_aliases(lower(alias));

CREATE TABLE IF NOT EXISTS openfooty.venues (
    venue_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    city TEXT,
    country_code CHAR(2),
    timezone_name TEXT,
    capacity INTEGER CHECK (capacity IS NULL OR capacity >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (length(trim(name)) > 0)
);

CREATE TABLE IF NOT EXISTS openfooty.team_season_memberships (
    membership_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID NOT NULL REFERENCES openfooty.teams(team_id) ON DELETE RESTRICT,
    season_id UUID NOT NULL REFERENCES openfooty.competition_seasons(season_id) ON DELETE RESTRICT,
    membership_status TEXT NOT NULL DEFAULT 'participant' CHECK (membership_status IN ('participant', 'qualified', 'withdrawn', 'disqualified', 'unknown')),
    valid_from DATE,
    valid_to DATE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (team_id, season_id),
    CHECK (valid_from IS NULL OR valid_to IS NULL OR valid_to >= valid_from)
);

CREATE TABLE IF NOT EXISTS openfooty.players (
    player_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    canonical_name TEXT NOT NULL,
    date_of_birth DATE,
    nationality_code CHAR(2),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (length(trim(canonical_name)) > 0)
);

CREATE TABLE IF NOT EXISTS openfooty.player_aliases (
    player_alias_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    player_id UUID NOT NULL REFERENCES openfooty.players(player_id) ON DELETE RESTRICT,
    source_id UUID REFERENCES openfooty.sources(source_id) ON DELETE RESTRICT,
    alias TEXT NOT NULL,
    source_native_id TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (length(trim(alias)) > 0)
);
CREATE UNIQUE INDEX IF NOT EXISTS player_alias_source_native_uq ON openfooty.player_aliases(source_id, source_native_id) WHERE source_native_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS player_alias_lookup_idx ON openfooty.player_aliases(lower(alias));

CREATE TABLE IF NOT EXISTS openfooty.player_team_spells (
    spell_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    player_id UUID NOT NULL REFERENCES openfooty.players(player_id) ON DELETE RESTRICT,
    team_id UUID NOT NULL REFERENCES openfooty.teams(team_id) ON DELETE RESTRICT,
    valid_from DATE,
    valid_to DATE,
    shirt_number SMALLINT CHECK (shirt_number IS NULL OR shirt_number BETWEEN 0 AND 99),
    position_label TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (valid_from IS NULL OR valid_to IS NULL OR valid_to >= valid_from)
);
CREATE INDEX IF NOT EXISTS player_team_spells_asof_idx ON openfooty.player_team_spells(player_id, valid_from, valid_to);

CREATE TABLE IF NOT EXISTS openfooty.fixtures (
    fixture_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    season_id UUID NOT NULL REFERENCES openfooty.competition_seasons(season_id) ON DELETE RESTRICT,
    stage_id UUID REFERENCES openfooty.competition_stages(stage_id) ON DELETE RESTRICT,
    home_team_id UUID NOT NULL REFERENCES openfooty.teams(team_id) ON DELETE RESTRICT,
    away_team_id UUID NOT NULL REFERENCES openfooty.teams(team_id) ON DELETE RESTRICT,
    venue_id UUID REFERENCES openfooty.venues(venue_id) ON DELETE RESTRICT,
    neutral_venue BOOLEAN NOT NULL DEFAULT FALSE,
    round_label TEXT,
    lifecycle_status TEXT NOT NULL DEFAULT 'unknown' CHECK (lifecycle_status IN ('scheduled', 'postponed', 'cancelled', 'abandoned', 'live', 'completed', 'unknown')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (home_team_id <> away_team_id)
);
CREATE INDEX IF NOT EXISTS fixtures_season_kickoff_idx ON openfooty.fixtures(season_id, fixture_id);
CREATE INDEX IF NOT EXISTS fixtures_home_idx ON openfooty.fixtures(home_team_id);
CREATE INDEX IF NOT EXISTS fixtures_away_idx ON openfooty.fixtures(away_team_id);

CREATE TABLE IF NOT EXISTS openfooty.fixture_external_ids (
    fixture_external_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    fixture_id UUID NOT NULL REFERENCES openfooty.fixtures(fixture_id) ON DELETE RESTRICT,
    source_id UUID NOT NULL REFERENCES openfooty.sources(source_id) ON DELETE RESTRICT,
    source_native_id TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (source_id, source_native_id)
);

CREATE TABLE IF NOT EXISTS openfooty.fixture_schedule_observations (
    schedule_observation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    fixture_id UUID NOT NULL REFERENCES openfooty.fixtures(fixture_id) ON DELETE RESTRICT,
    evidence_id UUID NOT NULL REFERENCES openfooty.evidence_records(evidence_id) ON DELETE RESTRICT,
    local_kickoff TIMESTAMP,
    timezone_name TEXT,
    kickoff_utc TIMESTAMPTZ,
    schedule_status TEXT NOT NULL CHECK (schedule_status IN ('scheduled', 'postponed', 'cancelled', 'abandoned', 'unknown')),
    observed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    valid_from TIMESTAMPTZ,
    valid_to TIMESTAMPTZ,
    is_current BOOLEAN NOT NULL DEFAULT FALSE,
    CHECK (valid_from IS NULL OR valid_to IS NULL OR valid_to >= valid_from),
    CHECK (kickoff_utc IS NULL OR (local_kickoff IS NOT NULL AND timezone_name IS NOT NULL))
);
CREATE UNIQUE INDEX IF NOT EXISTS fixture_schedule_one_current_uq ON openfooty.fixture_schedule_observations(fixture_id) WHERE is_current;
CREATE INDEX IF NOT EXISTS fixture_schedule_asof_idx ON openfooty.fixture_schedule_observations(fixture_id, observed_at DESC);

CREATE TABLE IF NOT EXISTS openfooty.fixture_results (
    result_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    fixture_id UUID NOT NULL REFERENCES openfooty.fixtures(fixture_id) ON DELETE RESTRICT,
    evidence_id UUID NOT NULL REFERENCES openfooty.evidence_records(evidence_id) ON DELETE RESTRICT,
    home_score SMALLINT NOT NULL CHECK (home_score >= 0),
    away_score SMALLINT NOT NULL CHECK (away_score >= 0),
    result_basis TEXT NOT NULL CHECK (result_basis IN ('regulation', 'extra_time', 'penalties', 'awarded', 'other')),
    status TEXT NOT NULL CHECK (status IN ('provisional', 'accepted', 'superseded', 'rejected')),
    valid_at TIMESTAMPTZ,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    superseded_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS fixture_results_fixture_idx ON openfooty.fixture_results(fixture_id, recorded_at DESC);

CREATE TABLE IF NOT EXISTS openfooty.result_periods (
    result_period_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    result_id UUID NOT NULL REFERENCES openfooty.fixture_results(result_id) ON DELETE RESTRICT,
    period_key TEXT NOT NULL CHECK (period_key IN ('half_time', 'first_half', 'second_half', 'extra_time_first', 'extra_time_second', 'penalty_shootout')),
    home_score SMALLINT NOT NULL CHECK (home_score >= 0),
    away_score SMALLINT NOT NULL CHECK (away_score >= 0),
    UNIQUE (result_id, period_key)
);

CREATE TABLE IF NOT EXISTS openfooty.statistic_definitions (
    statistic_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    metric_key TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1 CHECK (version > 0),
    display_name TEXT NOT NULL,
    scope TEXT NOT NULL CHECK (scope IN ('team', 'player')),
    value_type TEXT NOT NULL CHECK (value_type IN ('integer', 'decimal', 'percentage')),
    unit TEXT NOT NULL,
    semantics TEXT NOT NULL,
    provider_defined BOOLEAN NOT NULL DEFAULT FALSE,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (metric_key, version)
);

CREATE TABLE IF NOT EXISTS openfooty.fixture_team_statistics (
    team_stat_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    fixture_id UUID NOT NULL REFERENCES openfooty.fixtures(fixture_id) ON DELETE RESTRICT,
    team_id UUID NOT NULL REFERENCES openfooty.teams(team_id) ON DELETE RESTRICT,
    statistic_id UUID NOT NULL REFERENCES openfooty.statistic_definitions(statistic_id) ON DELETE RESTRICT,
    evidence_id UUID NOT NULL REFERENCES openfooty.evidence_records(evidence_id) ON DELETE RESTRICT,
    numeric_value NUMERIC(14,4) NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    valid_at TIMESTAMPTZ,
    status TEXT NOT NULL DEFAULT 'provisional' CHECK (status IN ('provisional', 'accepted', 'superseded', 'rejected')),
    UNIQUE (fixture_id, team_id, statistic_id, evidence_id)
);
CREATE INDEX IF NOT EXISTS team_stats_fixture_metric_idx ON openfooty.fixture_team_statistics(fixture_id, statistic_id);
CREATE INDEX IF NOT EXISTS team_stats_team_metric_idx ON openfooty.fixture_team_statistics(team_id, statistic_id);

CREATE TABLE IF NOT EXISTS openfooty.fixture_player_statistics (
    player_stat_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    fixture_id UUID NOT NULL REFERENCES openfooty.fixtures(fixture_id) ON DELETE RESTRICT,
    player_id UUID NOT NULL REFERENCES openfooty.players(player_id) ON DELETE RESTRICT,
    team_id UUID REFERENCES openfooty.teams(team_id) ON DELETE RESTRICT,
    statistic_id UUID NOT NULL REFERENCES openfooty.statistic_definitions(statistic_id) ON DELETE RESTRICT,
    evidence_id UUID NOT NULL REFERENCES openfooty.evidence_records(evidence_id) ON DELETE RESTRICT,
    numeric_value NUMERIC(14,4) NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    status TEXT NOT NULL DEFAULT 'provisional' CHECK (status IN ('provisional', 'accepted', 'superseded', 'rejected')),
    UNIQUE (fixture_id, player_id, statistic_id, evidence_id)
);
CREATE INDEX IF NOT EXISTS player_stats_fixture_metric_idx ON openfooty.fixture_player_statistics(fixture_id, statistic_id);

CREATE TABLE IF NOT EXISTS openfooty.standings_snapshots (
    snapshot_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    season_id UUID NOT NULL REFERENCES openfooty.competition_seasons(season_id) ON DELETE RESTRICT,
    stage_id UUID REFERENCES openfooty.competition_stages(stage_id) ON DELETE RESTRICT,
    as_of_at TIMESTAMPTZ NOT NULL,
    source_evidence_id UUID NOT NULL REFERENCES openfooty.evidence_records(evidence_id) ON DELETE RESTRICT,
    snapshot_kind TEXT NOT NULL CHECK (snapshot_kind IN ('official', 'reconstructed')),
    ruleset_version TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (season_id, stage_id, as_of_at, snapshot_kind)
);

CREATE TABLE IF NOT EXISTS openfooty.standing_rows (
    standing_row_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    snapshot_id UUID NOT NULL REFERENCES openfooty.standings_snapshots(snapshot_id) ON DELETE RESTRICT,
    team_id UUID NOT NULL REFERENCES openfooty.teams(team_id) ON DELETE RESTRICT,
    played SMALLINT CHECK (played IS NULL OR played >= 0),
    won SMALLINT CHECK (won IS NULL OR won >= 0),
    drawn SMALLINT CHECK (drawn IS NULL OR drawn >= 0),
    lost SMALLINT CHECK (lost IS NULL OR lost >= 0),
    goals_for SMALLINT CHECK (goals_for IS NULL OR goals_for >= 0),
    goals_against SMALLINT CHECK (goals_against IS NULL OR goals_against >= 0),
    goal_difference INTEGER,
    points NUMERIC(7,2),
    official_rank SMALLINT CHECK (official_rank IS NULL OR official_rank > 0),
    reconstructed_rank SMALLINT CHECK (reconstructed_rank IS NULL OR reconstructed_rank > 0),
    UNIQUE (snapshot_id, team_id)
);

CREATE TABLE IF NOT EXISTS openfooty.table_adjustments (
    adjustment_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    season_id UUID NOT NULL REFERENCES openfooty.competition_seasons(season_id) ON DELETE RESTRICT,
    team_id UUID NOT NULL REFERENCES openfooty.teams(team_id) ON DELETE RESTRICT,
    points_delta NUMERIC(7,2) NOT NULL,
    reason TEXT NOT NULL,
    effective_at TIMESTAMPTZ,
    evidence_id UUID NOT NULL REFERENCES openfooty.evidence_records(evidence_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS openfooty.tactical_dimensions (
    dimension_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dimension_key TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    description TEXT NOT NULL,
    value_schema JSONB NOT NULL DEFAULT '{}'::jsonb,
    active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS openfooty.tactical_assessments (
    assessment_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID NOT NULL REFERENCES openfooty.teams(team_id) ON DELETE RESTRICT,
    fixture_id UUID REFERENCES openfooty.fixtures(fixture_id) ON DELETE RESTRICT,
    dimension_id UUID NOT NULL REFERENCES openfooty.tactical_dimensions(dimension_id) ON DELETE RESTRICT,
    evidence_id UUID NOT NULL REFERENCES openfooty.evidence_records(evidence_id) ON DELETE RESTRICT,
    assessment_value JSONB NOT NULL,
    confidence NUMERIC(5,4) CHECK (confidence IS NULL OR confidence BETWEEN 0 AND 1),
    method_version TEXT NOT NULL,
    assessor TEXT NOT NULL,
    valid_from TIMESTAMPTZ,
    valid_to TIMESTAMPTZ,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    status TEXT NOT NULL DEFAULT 'provisional' CHECK (status IN ('provisional', 'accepted', 'superseded', 'rejected')),
    CHECK (valid_from IS NULL OR valid_to IS NULL OR valid_to >= valid_from)
);
CREATE INDEX IF NOT EXISTS tactical_assessments_asof_idx ON openfooty.tactical_assessments(team_id, dimension_id, recorded_at DESC);

CREATE TABLE IF NOT EXISTS openfooty.team_tactical_profiles (
    profile_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID NOT NULL REFERENCES openfooty.teams(team_id) ON DELETE RESTRICT,
    season_id UUID REFERENCES openfooty.competition_seasons(season_id) ON DELETE RESTRICT,
    profile_version TEXT NOT NULL,
    profile JSONB NOT NULL,
    evidence_id UUID NOT NULL REFERENCES openfooty.evidence_records(evidence_id) ON DELETE RESTRICT,
    confidence NUMERIC(5,4) CHECK (confidence IS NULL OR confidence BETWEEN 0 AND 1),
    valid_from TIMESTAMPTZ,
    valid_to TIMESTAMPTZ,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    status TEXT NOT NULL DEFAULT 'provisional' CHECK (status IN ('provisional', 'accepted', 'superseded', 'rejected')),
    CHECK (valid_from IS NULL OR valid_to IS NULL OR valid_to >= valid_from)
);

CREATE TABLE IF NOT EXISTS openfooty.availability_events (
    availability_event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    player_id UUID NOT NULL REFERENCES openfooty.players(player_id) ON DELETE RESTRICT,
    team_id UUID REFERENCES openfooty.teams(team_id) ON DELETE RESTRICT,
    evidence_id UUID NOT NULL REFERENCES openfooty.evidence_records(evidence_id) ON DELETE RESTRICT,
    event_type TEXT NOT NULL CHECK (event_type IN ('injury', 'suspension', 'illness', 'personal', 'selection', 'return', 'other')),
    availability_status TEXT NOT NULL CHECK (availability_status IN ('confirmed_out', 'doubtful', 'available', 'returned', 'unknown')),
    reason TEXT,
    expected_return_from DATE,
    expected_return_to DATE,
    valid_from TIMESTAMPTZ,
    valid_to TIMESTAMPTZ,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (expected_return_from IS NULL OR expected_return_to IS NULL OR expected_return_to >= expected_return_from),
    CHECK (valid_from IS NULL OR valid_to IS NULL OR valid_to >= valid_from)
);
CREATE INDEX IF NOT EXISTS availability_player_asof_idx ON openfooty.availability_events(player_id, recorded_at DESC);

CREATE TABLE IF NOT EXISTS openfooty.data_quality_issues (
    issue_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    perimeter TEXT NOT NULL,
    entity_key JSONB NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('info', 'warning', 'blocking', 'critical')),
    issue_code TEXT NOT NULL,
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'investigating', 'resolved', 'accepted_risk', 'false_positive')),
    opened_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    resolved_at TIMESTAMPTZ,
    resolution_evidence_id UUID REFERENCES openfooty.evidence_records(evidence_id) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS quality_issues_status_idx ON openfooty.data_quality_issues(status, severity, opened_at DESC);

CREATE TABLE IF NOT EXISTS openfooty.canonical_change_log (
    change_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_item_id UUID REFERENCES openfooty.ingestion_batch_items(batch_item_id) ON DELETE RESTRICT,
    perimeter TEXT NOT NULL,
    entity_key JSONB NOT NULL,
    action TEXT NOT NULL CHECK (action IN ('insert', 'update', 'supersede', 'resolve_conflict', 'manual_review')),
    prior_sha256 CHAR(64) CHECK (prior_sha256 IS NULL OR prior_sha256 ~ '^[0-9a-f]{64}$'),
    new_sha256 CHAR(64) CHECK (new_sha256 IS NULL OR new_sha256 ~ '^[0-9a-f]{64}$'),
    actor TEXT NOT NULL,
    reason TEXT,
    changed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS canonical_change_log_entity_idx ON openfooty.canonical_change_log(perimeter, changed_at DESC);

INSERT INTO openfooty.schema_migrations(version, description, checksum_sha256)
VALUES ('002', 'Initial canonical football data model', 'PENDING_CHECKSUM_REPLACE')
ON CONFLICT (version) DO NOTHING;

COMMIT;
