#!/usr/bin/env python3
"""Build a minimal, faithful read-model schema for the permission checks.

The repository cannot assemble the full canonical schema by itself because
migrations 021-030 are applied-and-recorded but their .sql files are not in
origin/main (see docs/remediation/phase1/MIGRATION_RECONCILIATION.md). This
fixture therefore creates the exact object surface the app uses -- the 13
v_prediction_* views over the 19 base tables (security-invoker, the same
semantics as PostgreSQL 18+/19), a few SECURITY DEFINER functions to prove the
EXECUTE revocation, an unrelated ingestion_batches table, and the legacy
co-located public.prediction_ledger/prediction_stages -- so that
verify_least_privilege.py exercises real grant semantics in CI and local
labs. It is an operator-side scaffold, NOT the canonical migrations.
"""
from __future__ import annotations

import argparse

import psycopg

TABLES = {
    "fixtures": "fixture_id uuid PRIMARY KEY, season_id uuid, home_team_id uuid, away_team_id uuid, lifecycle_status text",
    "fixture_results": "fixture_id uuid PRIMARY KEY, status text, superseded_at timestamptz, home_score int, away_score int",
    "fixture_team_statistics": "fixture_id uuid, team_id uuid, statistic_definition_id uuid, numeric_value numeric",
    "fixture_player_statistics": "fixture_id uuid, player_id uuid, team_id uuid, metric_id uuid, numeric_value numeric",
    "teams": "team_id uuid PRIMARY KEY, canonical_name text",
    "players": "player_id uuid PRIMARY KEY, canonical_name text",
    "competitions": "competition_id uuid PRIMARY KEY, name text",
    "competition_seasons": "season_id uuid PRIMARY KEY, competition_id uuid, season_key text",
    "availability_events": "season_id uuid, status text, recorded_at timestamptz",
    "evidence_records": "evidence_id uuid PRIMARY KEY, fixture_id uuid, captured_at timestamptz",
    "fixture_schedule_observations": "fixture_id uuid, schedule_status text",
    "sources": "source_id uuid PRIMARY KEY, name text",
    "standing_rows": "season_id uuid, rank int",
    "standings_snapshots": "snapshot_id uuid PRIMARY KEY, season_id uuid",
    "statistic_definitions": "statistic_definition_id uuid PRIMARY KEY, name text",
    "tactical_assessments": "fixture_id uuid, tactical_dimension_id uuid, value numeric",
    "tactical_dimensions": "tactical_dimension_id uuid PRIMARY KEY, name text",
    "team_identity_merges": "source_team_id uuid, target_team_id uuid",
    "team_tactical_profiles": "team_id uuid, profile jsonb",
}

VIEWS = {
    "v_prediction_fixtures": "SELECT f.* FROM openfooty.fixtures f",
    "v_prediction_results": "SELECT r.* FROM openfooty.fixture_results r",
    "v_prediction_team_statistics": "SELECT * FROM openfooty.fixture_team_statistics",
    "v_prediction_player_statistics": "SELECT * FROM openfooty.fixture_player_statistics",
    "v_prediction_availability": "SELECT * FROM openfooty.availability_events",
    "v_prediction_tactical_assessments": "SELECT * FROM openfooty.tactical_assessments",
    "v_prediction_tactical_profiles": "SELECT * FROM openfooty.team_tactical_profiles",
    "v_prediction_standings": "SELECT s.* FROM openfooty.standing_rows s JOIN openfooty.standings_snapshots snap USING (season_id)",
    "v_prediction_qualified_team_statistics": "SELECT * FROM openfooty.fixture_team_statistics WHERE numeric_value IS NOT NULL",
    "v_prediction_team_statistics_conflicts": "SELECT * FROM openfooty.fixture_team_statistics WHERE numeric_value < 0",
    "v_prediction_data_readiness": "SELECT s.season_id, s.season_key FROM openfooty.competition_seasons s",
    "v_prediction_data_readiness_diagnostics": "SELECT f.fixture_id, f.lifecycle_status FROM openfooty.fixtures f",
    "v_prediction_data_readiness_evidence": "SELECT e.evidence_id FROM openfooty.evidence_records e",
}

# SECURITY DEFINER writers the runtime role must never be able to EXECUTE.
FUNCTIONS = [
    (
        "openfooty.promote_ingestion_batch(p_batch_id uuid)",
        "CREATE OR REPLACE FUNCTION openfooty.promote_ingestion_batch(p_batch_id uuid) "
        "RETURNS int LANGUAGE plpgsql SECURITY DEFINER SET search_path TO pg_catalog, openfooty "
        "AS $$ BEGIN RETURN 0; END $$",
    ),
    (
        "openfooty.save_worker_discovery_batch(p_batch_id uuid, p_items jsonb)",
        "CREATE OR REPLACE FUNCTION openfooty.save_worker_discovery_batch(p_batch_id uuid, p_items jsonb) "
        "RETURNS int LANGUAGE plpgsql SECURITY DEFINER SET search_path TO pg_catalog, openfooty "
        "AS $$ BEGIN RETURN 0; END $$",
    ),
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--admin-url", required=True, help="superuser/owner URL for the fixture database")
    args = parser.parse_args()

    conn = psycopg.connect(args.admin_url)
    conn.autocommit = True

    conn.execute("CREATE SCHEMA IF NOT EXISTS openfooty")
    for table, definition in TABLES.items():
        conn.execute(f'CREATE TABLE IF NOT EXISTS openfooty."{table}" ({definition})')
    for view, statement in VIEWS.items():
        conn.execute(f'CREATE OR REPLACE VIEW openfooty."{view}" AS {statement}')
    for _label, statement in FUNCTIONS:
        conn.execute(statement)
    # Unrelated object the runtime role must not read.
    conn.execute(
        'CREATE TABLE IF NOT EXISTS openfooty."ingestion_batches" '
        "(batch_id uuid PRIMARY KEY, status text)"
    )
    # Legacy co-located Lab tables (empty, no grants) for the negative test.
    conn.execute(
        "CREATE TABLE IF NOT EXISTS public.prediction_ledger "
        "(record_id text PRIMARY KEY, payload jsonb, created_at timestamptz)"
    )
    conn.execute("CREATE TABLE IF NOT EXISTS public.prediction_stages (id bigserial PRIMARY KEY)")
    conn.close()
    print(f"permission fixture ready: {len(TABLES)} base tables, {len(VIEWS)} views, "
          f"{len(FUNCTIONS)} SECURITY DEFINER functions, unrelated + legacy tables")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())