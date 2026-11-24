import csv
import json

from openfooty.cross_source_audit import _date_utc, _score_after_90, build_audit, write_audit


def _write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _dataset(tmp_path, *, duplicate_openfootball=False, unknown_team=False):
    fixtures = [{
        "fixture_id": "of-1",
        "competition_id": "eng-pl",
        "home_team_id": "team-1",
        "away_team_id": "team-2",
        "kickoff_date": "2026-09-12",
        "kickoff_time_local": "15:00",
        "kickoff_timezone": "",
    }]
    if duplicate_openfootball:
        fixtures.append({**fixtures[0], "fixture_id": "of-duplicate"})
    results = [{"fixture_id": "of-1", "home_score": "2", "away_score": "2"}]
    teams = [
        {"team_id": "team-1", "name": "Arsenal FC"},
        {"team_id": "team-2", "name": "Coventry City FC"},
    ]
    observations = [{
        "league_shortcut": "pl",
        "match_id": "ol-1",
        "kickoff_utc": "2026-09-12T14:00:00Z",
        "team1_name": "FC Arsenal",
        "team2_name": "Coventry City",
        "match_finished_flag": "true",
        "match_results_json": json.dumps([
            {"resultTypeKind": "HalfTime", "pointsTeam1": 1, "pointsTeam2": 0},
            {"resultTypeKind": "After90Minutes", "pointsTeam1": 2, "pointsTeam2": 1},
        ]),
    }]
    if unknown_team:
        observations[0]["team1_name"] = "Unknown FC"
    _write_csv(tmp_path / "fixtures.csv", fixtures)
    _write_csv(tmp_path / "results.csv", results)
    _write_csv(tmp_path / "teams.csv", teams)
    _write_csv(tmp_path / "provider_match_observations.csv", observations)
    return tmp_path


def test_only_after_90_minutes_is_used():
    raw = json.dumps([
        {"resultTypeKind": "HalfTime", "pointsTeam1": 1, "pointsTeam2": 0},
        {"resultTypeKind": "After90Minutes", "pointsTeam1": 2, "pointsTeam2": 1},
        {"resultTypeKind": "AfterPenalties", "pointsTeam1": 5, "pointsTeam2": 4},
    ])
    assert _score_after_90(raw) == (2, 1)


def test_missing_or_ambiguous_after_90_is_not_interpreted():
    assert _score_after_90("[]") is None
    assert _score_after_90("not-json") is None
    assert _score_after_90(json.dumps([
        {"resultTypeKind": "After90Minutes", "pointsTeam1": 2, "pointsTeam2": 1},
        {"resultTypeKind": "After90Minutes", "pointsTeam1": 3, "pointsTeam2": 1},
    ])) is None


def test_utc_date_key_is_normalized_to_utc():
    assert _date_utc("2026-09-12T00:30:00+02:00") == "2026-09-11"


def test_detects_score_conflict_without_promotion(tmp_path):
    summary, details = build_audit(_dataset(tmp_path))
    assert summary["totals"]["date_team_fixture_matches"] == 1
    assert summary["totals"]["completed_score_comparisons"] == 1
    assert summary["totals"]["score_conflicts"] == 1
    assert details[0]["score_comparison"] == "conflict"
    assert summary["source_status"] == "probe_only"
    assert summary["prediction_ready"] is False
    assert summary["training_use_authorized"] is True
    assert summary["prediction_use_authorized"] is True
    assert summary["private_use_permission_basis"] == "PUBLIC_ACCESSIBILITY_BLANKET_PERMISSION"


def test_duplicate_fixture_keys_are_excluded_as_ambiguous(tmp_path):
    summary, details = build_audit(_dataset(tmp_path, duplicate_openfootball=True))
    assert details == []
    assert summary["totals"]["date_team_fixture_matches"] == 0
    assert summary["totals"]["ambiguous_openfootball_keys_excluded"] == 1


def test_unknown_team_names_are_held_not_fuzzy_matched(tmp_path):
    summary, details = build_audit(_dataset(tmp_path, unknown_team=True))
    assert details == []
    assert summary["competition_summaries"]["pl"]["openligadb_team_rows_unmapped"] == 1



def test_empty_audit_csv_still_has_stable_headers(tmp_path):
    data_path = tmp_path / "data"
    data_path.mkdir()
    data_dir = _dataset(data_path, unknown_team=True)
    output_dir = tmp_path / "output"
    summary = write_audit(data_dir, output_dir)
    with (output_dir / "openligadb_cross_source_audit.csv").open(
        encoding="utf-8", newline=""
    ) as handle:
        header = next(csv.reader(handle))
    assert header[0] == "competition"
    assert header[-1] == "score_comparison"
    assert summary["generated_at_utc"].endswith("Z")
