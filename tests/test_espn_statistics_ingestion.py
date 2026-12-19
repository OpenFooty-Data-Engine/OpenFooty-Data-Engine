from __future__ import annotations

import json
from pathlib import Path

from openfooty.adapters import espn_summaries
from openfooty.csv_store import CsvStore
from openfooty.espn_statistics_ingestion import ingest_espn_statistics
from openfooty.espn_statistics_scope import load_scope, scope_content_hash
from openfooty.identity_registry import IDENTITY_REGISTRY_VERSION

COMPETITION_ID = "eng-pl"
SEASON_ID = f"{COMPETITION_ID}:2026-27"
TEAM_A = "11111111-1111-4111-8111-111111111111"
TEAM_B = "22222222-2222-4222-8222-222222222222"


def _store(tmp_path: Path) -> CsvStore:
    store = CsvStore(tmp_path / "data")
    store.write("seasons", [{
        "season_id": SEASON_ID,
        "competition_id": COMPETITION_ID,
        "season_name": "2026-27",
        "is_current": "true",
    }])
    store.write("teams", [
        {"team_id": "t-hull", "name": "Hull City"},
        {"team_id": "t-spurs", "name": "Tottenham Hotspur"},
    ])
    store.write("fixtures", [{
        "fixture_id": "f1",
        "competition_id": COMPETITION_ID,
        "season_id": SEASON_ID,
        "home_team_id": "t-hull",
        "away_team_id": "t-spurs",
        "kickoff_date": "2026-12-14",
        "kickoff_time_local": "20:00",
        "kickoff_timezone": "Europe/London",
        "status": "completed",
        "venue": "MKM Stadium",
        "round": "15",
    }])
    store.write("results", [{
        "fixture_id": "f1",
        "home_score": "2",
        "away_score": "0",
        "half_time_home_score": "1",
        "half_time_away_score": "0",
        "result_status": "completed",
    }])
    return store


def _fixture(*, event_id: str = "401879205", kickoff: str = "2026-12-14T20:00:00Z", home: int = 2, away: int = 0):
    return {
        "source_id": "espn",
        "source_event_id": event_id,
        "competition_slug": "eng.1",
        "season": 2026,
        "season_year": 2026,
        "season_label": "2026/27",
        "home_team_id": "349",
        "home_team": "Hull City",
        "away_team_id": "367",
        "away_team": "Tottenham Hotspur",
        "kickoff_utc": kickoff,
        "home_score": home,
        "away_score": away,
        "status": "completed",
        "status_completed": True,
        "status_type": "STATUS_FULL_TIME",
        "retrieved_at_utc": "2026-12-15T01:00:00Z",
        "source_url": "https://example.test/scoreboard",
    }


def _summary(*, home: int = 2, away: int = 0):
    def row(team_id: str, name: str, side: str, shots: str):
        values = {
            "possessionPct": "20.0" if side == "home" else "80.0",
            "totalShots": shots,
            "shotsOnTarget": "4",
            "wonCorners": "5" if side == "home" else "12",
            "foulsCommitted": "9",
        }
        return {
            "homeAway": side,
            "team": {"id": team_id, "displayName": name},
            "statistics": [
                {"name": key, "displayValue": value}
                for key, value in values.items()
            ],
        }

    return {
        "boxscore": {
            "teams": [
                row("349", "Hull City", "home", "11"),
                row("367", "Tottenham Hotspur", "away", "21"),
            ]
        }
    }


def _observation(*, event_id: str = "401879205", kickoff: str = "2026-12-14T20:00:00Z", home: int = 2, away: int = 0):
    return espn_summaries.build_observation(
        _fixture(event_id=event_id, kickoff=kickoff, home=home, away=away),
        _summary(home=home, away=away),
        b'{"raw":"provider response"}',
        "2026-12-15T01:00:00Z",
    )


def _write_export(tmp_path: Path, observations: list[dict]) -> Path:
    path = tmp_path / "espn_statistics.json"
    path.write_text(json.dumps({
        "schema_version": 1,
        "source_id": "espn",
        "observation_count": len(observations),
        "observations": observations,
    }), encoding="utf-8")
    return path


def _identity_registry(tmp_path: Path, *, include_espn: bool = True) -> Path:
    teams = []
    for team_id, name in ((TEAM_A, "Hull City"), (TEAM_B, "Tottenham Hotspur")):
        teams.append({
            "canonical_team_id": team_id,
            "canonical_name": name,
            "identity_status": "evidence_reviewed",
            "created_at_utc": "2026-12-01T00:00:00Z",
            "created_by": "test",
            "identity_evidence_refs": ["test:evidence"],
            "reviewed_at_utc": "2026-12-02T00:00:00Z",
            "reviewer_id": "test:reviewer",
        })
    links = []
    for index, (source_id, source_team_id, canonical_team_id, name) in enumerate((
        ("openfootball_football_json", "t-hull", TEAM_A, "Hull City"),
        ("openfootball_football_json", "t-spurs", TEAM_B, "Tottenham Hotspur"),
        ("espn", "349", TEAM_A, "Hull City"),
        ("espn", "367", TEAM_B, "Tottenham Hotspur"),
    )):
        if source_id == "espn" and not include_espn:
            continue
        links.append({
            "link_id": f"00000000-0000-4000-8000-00000000000{index}",
            "source_id": source_id,
            "source_team_id": source_team_id,
            "source_competition_id": COMPETITION_ID,
            "source_season_id": SEASON_ID,
            "canonical_team_id": canonical_team_id,
            "observed_team_name": name,
            "link_status": "approved",
            "decision_basis": "test",
            "evidence_refs": ["test:evidence"],
            "created_at_utc": "2026-12-01T00:00:00Z",
            "created_by": "test",
            "reviewer_id": "test:reviewer",
            "decided_at_utc": "2026-12-02T00:00:00Z",
        })
    payload = {
        "registry_version": IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": "2026-12-02T00:00:00Z",
        "canonical_teams": teams,
        "source_links": links,
        "alias_evidence": [],
        "team_competition_memberships": [],
        "identity_events": [],
    }
    path = tmp_path / "identity_registry.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _write_scope(tmp_path: Path, pairs: list[dict[str, str]] | None = None) -> tuple[Path, Path]:
    pairs = pairs or [
        {"competition_id": COMPETITION_ID, "metric": metric}
        for metric in (
            "possession_percent", "shots", "shots_on_target", "corners", "fouls",
        )
    ]
    scope_path = tmp_path / "scope.json"
    scope_path.write_text(json.dumps({
        "schema_version": "espn-statistics-canonical-scope-v1",
        "source_id": "espn",
        "period": "full_match",
        "approved_pairs": pairs,
    }), encoding="utf-8")
    scope = load_scope(scope_path)
    approval_path = tmp_path / "approval.json"
    approval_path.write_text(json.dumps({
        "schema_version": "espn-statistics-scope-approvals-v1",
        "source_id": "espn",
        "approvals": [{
            "approval_id": "test-approval",
            "approver_id": "test:owner",
            "approved_at_utc": "2026-12-19T00:00:00Z",
            "scope_sha256": scope["sha256"],
            "pairs": scope["pairs"],
        }],
    }), encoding="utf-8")
    return scope_path, approval_path


def _ingest(tmp_path: Path, store: CsvStore, export: Path, *, scope: Path | None = None, approval: Path | None = None, identity: Path | None = None):
    return ingest_espn_statistics(
        store,
        export,
        scope_path=scope or _write_scope(tmp_path)[0],
        approval_path=approval or _write_scope(tmp_path)[1],
        identity_registry_path=identity or _identity_registry(tmp_path),
    )


def test_approved_scope_and_identity_writes_canonical_metrics(tmp_path):
    store = _store(tmp_path)
    scope, approval = _write_scope(tmp_path)
    report = _ingest(
        tmp_path, store, _write_export(tmp_path, [_observation()]),
        scope=scope, approval=approval,
    )
    assert report["status"] == "INGESTED"
    assert report["rows_written"] == 10
    rows = store.read("match_statistics")
    assert {(row["team_id"], row["statistic"], row["value"]) for row in rows} == {
        ("t-hull", "possession_percent", "20"),
        ("t-hull", "shots", "11"),
        ("t-hull", "shots_on_target", "4"),
        ("t-hull", "corners", "5"),
        ("t-hull", "fouls", "9"),
        ("t-spurs", "possession_percent", "80"),
        ("t-spurs", "shots", "21"),
        ("t-spurs", "shots_on_target", "4"),
        ("t-spurs", "corners", "12"),
        ("t-spurs", "fouls", "9"),
    }
    assert all(row["source_id"] == "espn" for row in rows)
    assert all(row["parser_version"] == "espn-canonical-statistics-v2" for row in rows)
    assert all(row["source_url"].startswith("https://site.api.espn.com/") for row in rows)
    assert all(row["record_hash"] for row in rows)


def test_empty_scope_fails_closed(tmp_path):
    store = _store(tmp_path)
    empty_scope = tmp_path / "empty_scope.json"
    empty_scope.write_text(json.dumps({
        "schema_version": "espn-statistics-canonical-scope-v1",
        "source_id": "espn",
        "period": "full_match",
        "approved_pairs": [],
    }), encoding="utf-8")
    report = ingest_espn_statistics(
        store,
        _write_export(tmp_path, [_observation()]),
        scope_path=empty_scope,
        approval_path=tmp_path / "missing_approval.json",
        identity_registry_path=_identity_registry(tmp_path),
    )
    assert report["rows_written"] == 0
    assert report["status"] == "BLOCKED_SCOPE"
    assert "SCOPE_EMPTY" in report["scope_error"]
    assert store.read("match_statistics") == []


def test_scope_hash_mismatch_fails_closed(tmp_path):
    store = _store(tmp_path)
    scope, approval = _write_scope(tmp_path)
    payload = json.loads(approval.read_text(encoding="utf-8"))
    payload["approvals"][0]["scope_sha256"] = "0" * 64
    approval.write_text(json.dumps(payload), encoding="utf-8")
    report = ingest_espn_statistics(
        store,
        _write_export(tmp_path, [_observation()]),
        scope_path=scope,
        approval_path=approval,
        identity_registry_path=_identity_registry(tmp_path),
    )
    assert report["rows_written"] == 0
    assert "SCOPE_APPROVAL_MISSING" in report["scope_error"]


def test_unknown_metric_in_scope_is_rejected(tmp_path):
    store = _store(tmp_path)
    scope = tmp_path / "unknown_metric.json"
    scope.write_text(json.dumps({
        "schema_version": "espn-statistics-canonical-scope-v1",
        "source_id": "espn",
        "period": "full_match",
        "approved_pairs": [{"competition_id": COMPETITION_ID, "metric": "invented_metric"}],
    }), encoding="utf-8")
    report = ingest_espn_statistics(
        store,
        _write_export(tmp_path, [_observation()]),
        scope_path=scope,
        approval_path=tmp_path / "approval.json",
        identity_registry_path=_identity_registry(tmp_path),
    )
    assert report["rows_written"] == 0
    assert "SCOPE_UNKNOWN_METRIC" in report["scope_error"]


def test_unapproved_metric_is_quarantined_not_written(tmp_path):
    store = _store(tmp_path)
    scope, approval = _write_scope(tmp_path, [
        {"competition_id": COMPETITION_ID, "metric": "shots"},
    ])
    report = ingest_espn_statistics(
        store,
        _write_export(tmp_path, [_observation()]),
        scope_path=scope,
        approval_path=approval,
        identity_registry_path=_identity_registry(tmp_path),
    )
    assert report["rows_written"] == 2
    assert report["scope_unresolved_count"] == 8
    assert {row["statistic"] for row in store.read("match_statistics")} == {"shots"}


def test_missing_espn_identity_link_is_reported_and_not_written(tmp_path):
    store = _store(tmp_path)
    scope, approval = _write_scope(tmp_path)
    report = ingest_espn_statistics(
        store,
        _write_export(tmp_path, [_observation()]),
        scope_path=scope,
        approval_path=approval,
        identity_registry_path=_identity_registry(tmp_path, include_espn=False),
    )
    assert report["rows_written"] == 0
    assert report["identity_unresolved_count"] == 10
    assert store.read("match_statistics") == []


def test_fixture_date_mismatch_is_unmatched(tmp_path):
    store = _store(tmp_path)
    scope, approval = _write_scope(tmp_path)
    report = ingest_espn_statistics(
        store,
        _write_export(tmp_path, [_observation(kickoff="2026-12-20T20:00:00Z")]),
        scope_path=scope,
        approval_path=approval,
        identity_registry_path=_identity_registry(tmp_path),
    )
    assert report["rows_written"] == 0
    assert report["unmatched_count"] == 1


def test_score_conflict_blocks_statistics_promotion(tmp_path):
    store = _store(tmp_path)
    scope, approval = _write_scope(tmp_path)
    report = ingest_espn_statistics(
        store,
        _write_export(tmp_path, [_observation(home=3)]),
        scope_path=scope,
        approval_path=approval,
        identity_registry_path=_identity_registry(tmp_path),
    )
    assert report["rows_written"] == 0
    assert report["score_conflict_count"] == 1
    assert store.read("match_statistics") == []


def test_existing_canonical_statistic_conflict_is_not_overwritten(tmp_path):
    store = _store(tmp_path)
    store.write("match_statistics", [{
        "fixture_id": "f1", "team_id": "t-hull", "statistic": "shots",
        "value": "9", "unit": "count", "source_id": "highlightly",
        "source_url": "https://example.test", "retrieved_at_utc": "2026-12-15T00:00:00Z",
        "parser_version": "v1", "source_record_id": "x", "record_hash": "hash",
    }])
    scope, approval = _write_scope(tmp_path)
    report = ingest_espn_statistics(
        store,
        _write_export(tmp_path, [_observation()]),
        scope_path=scope,
        approval_path=approval,
        identity_registry_path=_identity_registry(tmp_path),
    )
    assert report["rows_written"] == 9
    assert report["conflict_count"] == 1
    rows = store.read("match_statistics")
    assert [
        row["value"] for row in rows
        if row["statistic"] == "shots" and row["team_id"] == "t-hull"
    ] == ["9"]


def test_period_specific_observation_is_quarantined(tmp_path):
    store = _store(tmp_path)
    observation = _observation()
    observation["period_scope"] = "FIRST_HALF"
    scope, approval = _write_scope(tmp_path)
    report = ingest_espn_statistics(
        store,
        _write_export(tmp_path, [observation]),
        scope_path=scope,
        approval_path=approval,
        identity_registry_path=_identity_registry(tmp_path),
    )
    assert report["rows_written"] == 0
    assert report["normalisation_quarantined_count"] == 1
    assert store.read("match_statistics") == []


def test_mutated_archive_observation_fails_hash_check(tmp_path):
    store = _store(tmp_path)
    observation = _observation()
    observation["teams"][0]["metrics"]["totalShots"] = 99.0
    scope, approval = _write_scope(tmp_path)
    report = ingest_espn_statistics(
        store,
        _write_export(tmp_path, [observation]),
        scope_path=scope,
        approval_path=approval,
        identity_registry_path=_identity_registry(tmp_path),
    )
    assert report["rows_written"] == 0
    assert report["normalisation_status"] == "PARTIAL"
    assert report["normalisation_quarantined_count"] == 1


def test_export_reads_latest_archived_observation(tmp_path):
    archive = tmp_path / "archive"
    fixture = {
        "source_event_id": "401879205",
        "competition_slug": "eng.1",
        "season_year": 2026,
        "season_label": "2026/27",
        "kickoff_utc": "2026-12-14T20:00:00Z",
        "home_team_id": "349",
        "home_team": "Hull City",
        "away_team_id": "367",
        "away_team": "Tottenham Hotspur",
    }
    index = espn_summaries.load_archive_index(archive)
    espn_summaries.apply_observation(archive, index, fixture, _observation())
    (archive / "archive_index.json").write_text(json.dumps(index), encoding="utf-8")
    export = espn_summaries.export_observations(archive, tmp_path / "export.json")
    assert export["observation_count"] == 1
    assert export["observations"][0]["source_event_id"] == "401879205"


def test_explicit_approval_builder_rejects_empty_scope(tmp_path):
    from openfooty.espn_statistics_scope import EspnScopeError, build_approval

    scope = load_scope(_write_scope(tmp_path)[0])
    assert scope["is_empty"] is False
    approval = build_approval(scope, approver_id="owner:test")
    assert approval["scope_sha256"] == scope["sha256"]
    assert len(approval["pairs"]) == 5
    empty = tmp_path / "empty.json"
    empty.write_text(json.dumps({
        "schema_version": "espn-statistics-canonical-scope-v1",
        "source_id": "espn",
        "period": "full_match",
        "approved_pairs": [],
    }), encoding="utf-8")
    try:
        build_approval(load_scope(empty), approver_id="owner:test")
    except EspnScopeError as error:
        assert error.code == "SCOPE_EMPTY"
    else:
        raise AssertionError("empty scope must not be approvable")


def test_proposed_scope_is_not_accepted_as_approved(tmp_path):
    from openfooty.espn_statistics_scope import EspnScopeError, load_scope

    proposed = Path("config/espn_statistics_canonical_scope.proposed.v1.json")
    try:
        load_scope(proposed)
    except EspnScopeError as error:
        assert error.code == "SCOPE_NOT_APPROVED"
    else:
        raise AssertionError("proposed scope must be rejected")


def test_approval_writer_replaces_empty_file_but_refuses_different_record(tmp_path):
    from openfooty.espn_statistics_scope import (
        EspnScopeError,
        build_approval,
        load_scope,
        write_approval,
    )

    scope = load_scope(_write_scope(tmp_path)[0])
    approval = build_approval(scope, approver_id="owner:test", approved_at_utc="2026-12-19T00:00:00Z")
    target = tmp_path / "approval.json"
    target.write_text(json.dumps({
        "schema_version": "espn-statistics-scope-approvals-v1",
        "source_id": "espn",
        "approvals": [],
    }), encoding="utf-8")
    write_approval(approval, target)
    assert json.loads(target.read_text(encoding="utf-8"))["approvals"][0]["approval_id"] == approval["approval_id"]
    other = build_approval(scope, approver_id="owner:other", approved_at_utc="2026-12-20T00:00:00Z")
    try:
        write_approval(other, target)
    except EspnScopeError as error:
        assert error.code == "APPROVAL_EXISTS"
    else:
        raise AssertionError("a different approval must not overwrite the record")
