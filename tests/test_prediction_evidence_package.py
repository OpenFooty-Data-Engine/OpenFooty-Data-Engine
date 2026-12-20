"""Tests for the single-fixture prediction evidence package."""
from __future__ import annotations

import csv
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from openfooty.canonical_fixture_identity import FIXTURE_IDENTITY_REGISTRY_VERSION
from openfooty.fixture_readiness_evidence import SCHEDULE_EVIDENCE_REGISTRY_VERSION
from openfooty.identity_registry import IDENTITY_REGISTRY_VERSION
from openfooty.prediction_evidence_package import (
    PACKAGE_VERSION,
    build_prediction_evidence_package,
)

NOW = "2026-11-30T10:00:00Z"
SOURCE = "openfootball_football_json"
TARGET_KICKOFF = "2026-12-07T19:45:00Z"
TARGET_FIXTURE = "20000000-0000-4000-8000-000000000001"
TEAM_COUNT = 20


def _team_id(index: int) -> str:
    return f"10000000-0000-4000-8000-{index:012d}"


def _team(index: int) -> dict:
    return {
        "canonical_team_id": _team_id(index),
        "canonical_name": f"Team {index:02d}",
        "identity_status": "evidence_reviewed",
        "created_at_utc": NOW,
        "created_by": "test",
        "identity_evidence_refs": ["evidence:team"],
        "reviewed_at_utc": NOW,
        "reviewer_id": "reviewer",
        "country_alpha2": "GB",
        "association_scope": "England",
        "gender": "unknown",
        "age_group": "senior",
        "team_scope": "first_team",
        "canonical_club_id": None,
    }


def _link(index: int) -> dict:
    return {
        "link_id": f"30000000-0000-4000-8000-{index:012d}",
        "source_id": SOURCE,
        "source_team_id": f"t{index:02d}",
        "source_competition_id": "eng-pl",
        "source_season_id": "eng-pl:2026-27",
        "canonical_team_id": _team_id(index),
        "observed_team_name": f"Team {index:02d}",
        "link_status": "approved",
        "decision_basis": "reviewed exact source identity",
        "evidence_refs": ["evidence:link"],
        "created_at_utc": NOW,
        "created_by": "test",
        "reviewer_id": "reviewer",
        "decided_at_utc": NOW,
    }


def _team_registry() -> dict:
    return {
        "registry_version": IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": NOW,
        "canonical_teams": [_team(index) for index in range(TEAM_COUNT)],
        "source_links": [_link(index) for index in range(TEAM_COUNT)],
        "alias_evidence": [],
        "team_competition_memberships": [],
        "identity_events": [],
    }


def _fixture_registry() -> dict:
    return {
        "registry_version": FIXTURE_IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": NOW,
        "canonical_fixtures": [{
            "canonical_fixture_id": TARGET_FIXTURE,
            "source_id": SOURCE,
            "source_fixture_id": "target-1",
            "source_record_hash": "a" * 64,
            "competition_id": "eng-pl",
            "season_id": "eng-pl:2026-27",
            "home_canonical_team_id": _team_id(0),
            "away_canonical_team_id": _team_id(1),
            "identity_status": "evidence_reviewed",
            "evidence_refs": ["evidence:fixture"],
            "created_at_utc": NOW,
            "created_by": "test",
            "reviewer_id": "reviewer",
            "reviewed_at_utc": NOW,
        }],
    }


def _schedule_registry(**changes) -> dict:
    record = {
        "source_id": SOURCE,
        "source_fixture_id": "target-1",
        "source_record_hash": "a" * 64,
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "lifecycle_status": "scheduled",
        "confirmation_status": "confirmed",
        "evidence_refs": ["official:fixture"],
        "source_publisher": "Competition organiser",
        "source_url": "https://official.example/fixture",
        "retrieved_at_utc": NOW,
        "payload_sha256": "b" * 64,
        "retained_artifact_ref": "artifact:official-schedule:5678",
        "kickoff_date": "2026-12-07",
        "kickoff_time_local": "19:45",
        "kickoff_timezone": "Europe/London",
        "kickoff_at_utc": None,
        "reviewer_id": "reviewer",
        "reviewed_at_utc": NOW,
    }
    return {
        "registry_version": SCHEDULE_EVIDENCE_REGISTRY_VERSION,
        "generated_at_utc": NOW,
        "schedule_evidence": [{**record, **changes}],
    }


def _rounds() -> list[list[tuple[int, int]]]:
    teams = list(range(TEAM_COUNT))
    rounds = []
    for _ in range(TEAM_COUNT - 1):
        rounds.append([
            (teams[index], teams[TEAM_COUNT - 1 - index])
            for index in range(TEAM_COUNT // 2)
        ])
        teams = [teams[0], teams[-1], *teams[1:-1]]
    # A 20th round keeps every team at 20 completed matches.
    rounds.append([(away, home) for home, away in rounds[0]])
    return rounds


def _write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _snapshot(tmp_path: Path) -> tuple[Path, dict[str, Path]]:
    data = tmp_path / "processed"
    data.mkdir()
    fixture_fields = [
        "source_id", "fixture_id", "record_hash", "source_record_id",
        "competition_id", "season_id", "home_team_id", "away_team_id",
        "kickoff_date", "kickoff_time_local", "kickoff_timezone", "status",
        "source_url", "retrieved_at_utc", "parser_version",
    ]
    result_fields = [
        "source_id", "fixture_id", "home_score", "away_score", "result_status",
        "source_url", "retrieved_at_utc", "parser_version", "source_record_id",
        "record_hash",
    ]
    statistic_fields = [
        "source_id", "fixture_id", "team_id", "statistic", "value",
        "source_url", "retrieved_at_utc", "parser_version", "source_record_id",
        "record_hash",
    ]
    fixtures = [{
        "source_id": SOURCE,
        "fixture_id": "target-1",
        "record_hash": "a" * 64,
        "source_record_id": "target-source-record",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": "t00",
        "away_team_id": "t01",
        "kickoff_date": "2026-12-07",
        "kickoff_time_local": "19:45",
        "kickoff_timezone": "Europe/London",
        "status": "scheduled",
        "source_url": "https://example.org/fixture/target-1",
        "retrieved_at_utc": NOW,
        "parser_version": "1.0",
    }]
    results: list[dict] = []
    statistics: list[dict] = []
    start = datetime(2026, 8, 15, 15, 0, tzinfo=timezone.utc)
    for round_index, pairs in enumerate(_rounds()):
        kickoff = start + timedelta(days=3 * round_index)
        retrieved = (kickoff - timedelta(hours=2)).isoformat(timespec="seconds").replace("+00:00", "Z")
        for home, away in pairs:
            fixture_id = f"past-{round_index:02d}-{home:02d}-{away:02d}"
            record_hash = f"{round_index * 1000 + home * 10 + away + 1:064x}"
            fixtures.append({
                "source_id": SOURCE,
                "fixture_id": fixture_id,
                "record_hash": record_hash,
                "source_record_id": f"source-{fixture_id}",
                "competition_id": "eng-pl",
                "season_id": "eng-pl:2026-27",
                "home_team_id": f"t{home:02d}",
                "away_team_id": f"t{away:02d}",
                "kickoff_date": kickoff.date().isoformat(),
                "kickoff_time_local": "15:00",
                "kickoff_timezone": "Europe/London",
                "status": "finished",
                "source_url": f"https://example.org/fixture/{fixture_id}",
                "retrieved_at_utc": retrieved,
                "parser_version": "1.0",
            })
            results.append({
                "source_id": SOURCE,
                "fixture_id": fixture_id,
                "home_score": str((home + round_index) % 4),
                "away_score": str((away + round_index) % 3),
                "result_status": "final",
                "source_url": f"https://example.org/result/{fixture_id}",
                "retrieved_at_utc": retrieved,
                "parser_version": "1.0",
                "source_record_id": f"result-{fixture_id}",
                "record_hash": f"{round_index * 1000 + home * 10 + away + 5001:064x}",
            })
            for team_index in (home, away):
                for stat_index, (name, value) in enumerate((
                    ("possession_percent", 50 + (team_index + round_index) % 20),
                    ("pass_accuracy_percent", 75 + (team_index + round_index) % 15),
                    ("shots", 10 + (team_index + round_index) % 8),
                    ("shots_on_target", 3 + (team_index + round_index) % 4),
                    ("tackles", 15 + (team_index + round_index) % 10),
                    ("interceptions", 8 + (team_index + round_index) % 6),
                    ("shots_blocked", 2 + (team_index + round_index) % 4),
                    ("corners", 4 + (team_index + round_index) % 5),
                )):
                    statistics.append({
                        "source_id": SOURCE,
                        "fixture_id": fixture_id,
                        "team_id": f"t{team_index:02d}",
                        "statistic": name,
                        "value": str(value),
                        "source_url": f"https://example.org/stats/{fixture_id}",
                        "retrieved_at_utc": retrieved,
                        "parser_version": "1.0",
                        "source_record_id": f"stat-{fixture_id}-{team_index}-{stat_index}",
                        "record_hash": f"{round_index * 10000 + home * 100 + away * 10 + stat_index + 9001:064x}",
                    })
    _write_csv(data / "fixtures.csv", fixtures, fixture_fields)
    _write_csv(data / "results.csv", results, result_fields)
    _write_csv(data / "match_statistics.csv", statistics, statistic_fields)
    _write_csv(
        data / "teams.csv",
        [{"team_id": f"t{index:02d}", "name": f"Team {index:02d}"} for index in range(TEAM_COUNT)],
        ["team_id", "name"],
    )
    _write_csv(
        data / "seasons.csv",
        [
            {"competition_id": "eng-pl", "season_id": "2025-26", "start_date": "2025-08-01", "end_date": "2026-05-31"},
            {"competition_id": "eng-pl", "season_id": "eng-pl:2026-27", "start_date": "2026-08-01", "end_date": "2027-05-31"},
        ],
        ["competition_id", "season_id", "start_date", "end_date"],
    )
    paths = {
        "team": tmp_path / "team-registry.json",
        "fixture": tmp_path / "fixture-registry.json",
        "schedule": tmp_path / "schedule-evidence.json",
    }
    paths["team"].write_text(json.dumps(_team_registry()), encoding="utf-8")
    paths["fixture"].write_text(json.dumps(_fixture_registry()), encoding="utf-8")
    paths["schedule"].write_text(json.dumps(_schedule_registry()), encoding="utf-8")
    return data, paths


def _request() -> dict:
    return {
        "request_id": "request:openfooty:e2e:0001",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team": "Team 00",
        "away_team": "Team 01",
        "kickoff_date": "2026-12-07",
    }


def _build(data: Path, paths: dict[str, Path], **kwargs) -> dict:
    return build_prediction_evidence_package(
        _request(),
        data_dir=data,
        team_registry_path=paths["team"],
        fixture_registry_path=paths["fixture"],
        schedule_evidence_path=paths["schedule"],
        freshness_limit_hours=24,
        now=datetime.fromisoformat(NOW.replace("Z", "+00:00")),
        **kwargs,
    )


def test_package_assembles_full_evidence_and_reports_limited_availability(tmp_path):
    data, paths = _snapshot(tmp_path)
    package = _build(data, paths)

    assert package["contract_version"] == PACKAGE_VERSION
    assert package["response_status"] == "DATA_AVAILABLE"
    assert package["fixture"]["identity_status"] == "evidence_reviewed"
    assert package["fixture"]["kickoff_at_utc"] == TARGET_KICKOFF
    assert package["strength_of_schedule"] is not None
    assert package["strength_of_schedule"]["home_team"]["opponent_ratings_complete"] is True
    assert package["strength_of_schedule"]["away_team"]["opponent_ratings_complete"] is True
    assert package["strength_of_schedule"]["home_team"]["weighted_strength_of_schedule"] is not None
    for side in ("home", "away"):
        coverage = package["coverage"][side]
        assert coverage["recent_matches"] == 10
        assert coverage["rated_opponents"] == 10
        assert coverage["full_rated_opponents"] == 10
        assert coverage["tactical_matches"] >= 3
        assert coverage["tactical_status"] == "rule_scored"
        tactics = package["response_v2"]["team_profiles"][side]["tactics"]
        assert tactics["assessment_basis"] == "rule_scored"
        assert tactics["matches_reviewed"] == coverage["tactical_matches"]
        for name in (
            "playing_style", "defensive_structure", "attacking_approach",
            "tactical_compatibility",
        ):
            assert 0 <= tactics[name] <= 100
        assert coverage["availability_status"] == "unknown"
        assert coverage["missing_results"] == 0
    assert package["readiness"]["status"] == "LIMITED"
    assert "home:availability_unknown" in package["readiness"]["flags"]
    assert package["package_sha256"]

    from jsonschema import Draft202012Validator, FormatChecker

    sos_schema = json.loads(
        (Path(__file__).resolve().parents[1] / "contracts" / "strength-of-schedule-feature.v1.schema.json")
        .read_text(encoding="utf-8")
    )
    Draft202012Validator(sos_schema, format_checker=FormatChecker()).validate(
        package["strength_of_schedule"]
    )
    package_schema = json.loads(
        (Path(__file__).resolve().parents[1] / "contracts" / "prediction-evidence-package.v1.schema.json")
        .read_text(encoding="utf-8")
    )
    Draft202012Validator(package_schema, format_checker=FormatChecker()).validate(package)


def test_package_is_deterministic_for_a_fixed_assessment_time(tmp_path):
    data, paths = _snapshot(tmp_path)
    first = _build(data, paths)
    second = _build(data, paths)
    assert first["package_sha256"] == second["package_sha256"]


def test_missing_completed_score_blocks_the_package(tmp_path):
    data, paths = _snapshot(tmp_path)
    result_path = data / "results.csv"
    rows = list(csv.DictReader(result_path.open(encoding="utf-8")))
    dropped = next(row for row in rows if row["fixture_id"].startswith("past-"))
    rows = [row for row in rows if row["fixture_id"] != dropped["fixture_id"]]
    _write_csv(result_path, rows, list(dropped.keys()))

    package = _build(data, paths)

    assert package["readiness"]["status"] == "BLOCKED"
    assert any(flag.endswith("missing_results") for flag in package["readiness"]["blockers"])


def test_postponed_fixture_is_blocked(tmp_path):
    data, paths = _snapshot(tmp_path)
    paths["schedule"].write_text(
        json.dumps(_schedule_registry(lifecycle_status="postponed")), encoding="utf-8"
    )

    package = _build(data, paths)

    assert package["readiness"]["status"] == "BLOCKED"
    assert "fixture_postponed" in package["readiness"]["blockers"]


def test_history_retrieved_after_the_target_is_never_used(tmp_path):
    data, paths = _snapshot(tmp_path)
    results_path = data / "results.csv"
    rows = list(csv.DictReader(results_path.open(encoding="utf-8")))
    for row in rows:
        row["retrieved_at_utc"] = "2026-12-07T20:00:00Z"
    _write_csv(results_path, rows, list(rows[0].keys()))

    package = _build(data, paths)

    assert package["readiness"]["status"] == "BLOCKED"
    assert any("retrieved_after" in field for field in package["missing_fields"])


def test_identity_conflict_blocks_the_package(tmp_path):
    data, paths = _snapshot(tmp_path)
    fixtures_path = data / "fixtures.csv"
    rows = list(csv.DictReader(fixtures_path.open(encoding="utf-8")))
    for row in rows:
        if row["fixture_id"] == "target-1":
            row["record_hash"] = "c" * 64
    _write_csv(fixtures_path, rows, list(rows[0].keys()))

    package = _build(data, paths)

    assert package["fixture"]["fixture_id"] is None
    assert package["fixture"]["identity_status"] == "identity_conflict"
    assert package["readiness"]["status"] == "BLOCKED"


def test_unknown_kickoff_timezone_blocks_the_package(tmp_path):
    data, paths = _snapshot(tmp_path)
    paths["schedule"].write_text(
        json.dumps(_schedule_registry(kickoff_timezone=None)), encoding="utf-8"
    )

    package = _build(data, paths)

    assert package["fixture"]["kickoff_at_utc"] is None
    assert package["readiness"]["status"] == "BLOCKED"


def test_rule_scored_tactics_exclude_statistics_retrieved_after_as_of(tmp_path):
    data, paths = _snapshot(tmp_path)
    statistics_path = data / "match_statistics.csv"
    rows = list(csv.DictReader(statistics_path.open(encoding="utf-8")))
    for row in rows:
        row["retrieved_at_utc"] = "2026-12-02T00:00:00Z"
    _write_csv(statistics_path, rows, list(rows[0].keys()))

    package = _build(data, paths, as_of_utc="2026-12-01T00:00:00Z")

    for side in ("home", "away"):
        assert "tactics" not in package["response_v2"]["team_profiles"][side]
        assert package["coverage"][side]["tactical_status"] != "rule_scored"


def test_as_of_excludes_results_retrieved_after_the_forecast(tmp_path):
    data, paths = _snapshot(tmp_path)
    fixtures_path = data / "fixtures.csv"
    rows = list(csv.DictReader(fixtures_path.open(encoding="utf-8")))
    for row in rows:
        if row["fixture_id"].startswith("past-"):
            row["retrieved_at_utc"] = "2026-11-01T00:00:00Z"
    _write_csv(fixtures_path, rows, list(rows[0].keys()))

    results_path = data / "results.csv"
    rows = list(csv.DictReader(results_path.open(encoding="utf-8")))
    for row in rows:
        row["retrieved_at_utc"] = "2026-12-02T00:00:00Z"
    _write_csv(results_path, rows, list(rows[0].keys()))

    package = _build(data, paths, as_of_utc="2026-12-01T00:00:00Z")

    assert package["strength_of_schedule"]["as_of_kickoff_utc"] == "2026-12-01T00:00:00Z"
    assert package["coverage"]["home"]["recent_matches"] == 0
    assert package["readiness"]["status"] == "BLOCKED"
