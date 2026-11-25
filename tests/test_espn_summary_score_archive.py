from openfooty.adapters.espn_summaries import (
    apply_observation,
    build_observation,
    load_archive_index,
)


def fixture(home_score="2", away_score="1"):
    return {
        "source_id": "espn",
        "source_event_id": "100",
        "competition_slug": "eng.1",
        "season_year": 2026,
        "season_label": "2026/27",
        "home_team_id": "1",
        "home_team": "Home Club",
        "away_team_id": "2",
        "away_team": "Away Club",
        "home_score": home_score,
        "away_score": away_score,
        "kickoff_utc": "2026-11-21T12:30:00Z",
        "status": "completed",
    }


def summary():
    def team(team_id, name, side, shots):
        return {
            "homeAway": side,
            "team": {"id": team_id, "displayName": name},
            "statistics": [
                {"name": "totalShots", "displayValue": str(shots)},
                {"name": "possessionPct", "displayValue": "55"},
            ],
        }
    return {"boxscore": {"teams": [
        team("1", "Home Club", "home", 10),
        team("2", "Away Club", "away", 5),
    ]}}


def make_observation(f, retrieved):
    return build_observation(f, summary(), b"same-summary-payload", retrieved)


def test_summary_archive_preserves_home_and_away_scores():
    obs = make_observation(fixture("3", "0"), "2026-11-22T00:00:00Z")
    assert obs["home_goals"] == 3
    assert obs["away_goals"] == 0
    assert obs["score_complete"] is True
    assert obs["record_sha256"]


def test_score_only_change_creates_append_only_revision(tmp_path):
    index = load_archive_index(tmp_path)
    original = make_observation(fixture("2", "1"), "2026-11-22T00:00:00Z")
    assert apply_observation(tmp_path, index, fixture(), original) == "new"
    base_path = tmp_path / index["observations"]["2026/27/eng.1/100"]["path"]
    original_bytes = base_path.read_bytes()

    corrected = make_observation(fixture("3", "1"), "2026-11-23T00:00:00Z")
    assert apply_observation(tmp_path, index, fixture("3", "1"), corrected) == "revision"
    assert base_path.read_bytes() == original_bytes
    assert index["observations"]["2026/27/eng.1/100"]["revision_count"] == 1
