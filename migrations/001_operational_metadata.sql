-- OpenFooty operational metadata only. Canonical football datasets remain CSV.
CREATE TABLE IF NOT EXISTS collection_runs (
    run_id UUID PRIMARY KEY,
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at TIMESTAMPTZ,
    status TEXT NOT NULL CHECK (status IN ('running', 'succeeded', 'partial', 'failed')),
    sources JSONB NOT NULL DEFAULT '{}'::jsonb,
    metrics JSONB NOT NULL DEFAULT '{}'::jsonb,
    error_summary TEXT,
    CHECK (finished_at IS NULL OR finished_at >= started_at)
);

CREATE TABLE IF NOT EXISTS diagnostic_reports (
    report_id UUID PRIMARY KEY,
    run_id UUID REFERENCES collection_runs(run_id) ON DELETE SET NULL,
    report_type TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    payload JSONB NOT NULL,
    payload_sha256 CHAR(64) NOT NULL CHECK (payload_sha256 ~ '^[0-9a-f]{64}$'),
    storage_uri TEXT
);

CREATE INDEX IF NOT EXISTS diagnostic_reports_run_created_idx
    ON diagnostic_reports (run_id, created_at DESC);

CREATE TABLE IF NOT EXISTS backup_archives (
    archive_id UUID PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    archive_uri TEXT NOT NULL,
    archive_sha256 CHAR(64) NOT NULL CHECK (archive_sha256 ~ '^[0-9a-f]{64}$'),
    byte_size BIGINT NOT NULL CHECK (byte_size >= 0),
    status TEXT NOT NULL CHECK (status IN ('created', 'verified', 'failed')),
    manifest JSONB NOT NULL DEFAULT '{}'::jsonb,
    UNIQUE (archive_uri, archive_sha256)
);
