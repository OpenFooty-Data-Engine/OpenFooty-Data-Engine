-- OpenFooty migration 003: evidence-bound AI ingestion observations.
-- Additive only; provisional observations are not prediction-canonical data.
BEGIN;

CREATE TABLE IF NOT EXISTS openfooty.ingestion_item_observations (
    observation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_item_id UUID NOT NULL UNIQUE REFERENCES openfooty.ingestion_batch_items(batch_item_id) ON DELETE RESTRICT,
    evidence_id UUID NOT NULL REFERENCES openfooty.evidence_records(evidence_id) ON DELETE RESTRICT,
    perimeter TEXT NOT NULL CHECK (perimeter IN (
        'competition', 'season', 'team', 'team_alias', 'venue', 'player',
        'player_team_spell', 'fixture', 'fixture_schedule', 'result',
        'team_statistic', 'player_statistic', 'standing_snapshot',
        'tactical_assessment', 'tactical_profile', 'availability'
    )),
    natural_key JSONB NOT NULL CHECK (jsonb_typeof(natural_key) = 'object' AND natural_key <> '{}'::jsonb),
    candidate_payload JSONB NOT NULL CHECK (jsonb_typeof(candidate_payload) = 'object'),
    payload_sha256 CHAR(64) NOT NULL CHECK (payload_sha256 ~ '^[0-9a-f]{64}$'),
    promotion_status TEXT NOT NULL DEFAULT 'provisional'
        CHECK (promotion_status IN ('provisional', 'eligible_for_review', 'promoted', 'rejected', 'conflicted')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    reviewed_at TIMESTAMPTZ,
    reviewed_by TEXT,
    review_note TEXT
);
CREATE INDEX IF NOT EXISTS ingestion_observations_perimeter_idx
    ON openfooty.ingestion_item_observations(perimeter, promotion_status, created_at DESC);
CREATE INDEX IF NOT EXISTS ingestion_observations_evidence_idx
    ON openfooty.ingestion_item_observations(evidence_id);

ALTER TABLE openfooty.evidence_records
    ADD CONSTRAINT evidence_source_url_https_ck CHECK (source_url ~ '^https://');

ALTER TABLE openfooty.ingestion_batches
    ADD CONSTRAINT ingestion_batch_idempotency_payload_ck
    CHECK (payload_sha256 ~ '^[0-9a-f]{64}$');

INSERT INTO openfooty.schema_migrations(version, description)
VALUES ('003', 'Evidence-bound AI ingestion observations')
ON CONFLICT (version) DO NOTHING;

COMMIT;
