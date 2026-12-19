import csv

from openfooty.csv_store import CsvStore
from openfooty.serie_b_history_reconciliation import (
    crosscheck_kickoff_candidates_with_espn,
    reconcile_serie_b_history,
)


FIELDS = [
    "league", "league_name", "country", "season", "match_date", "time",
    "kickoff_utc", "home_team", "away_team", "ht_result", "ft_result",
    "home_goals", "away_goals", "total_goals", "result",
    "first_goal_time", "all_goal_times",
]


def _write_archive(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({**{field: "" for field in FIELDS}, **row})


def _fixture(fixture_id, home_id, away_id, date, local="", status="completed"):
    return {
        "fixture_id": fixture_id,
        "competition_id": "it-serie-b",
        "season_id": "it-serie-b:2025-26",
        "home_team_id": home_id,
        "away_team_id": away_id,
        "kickoff_date": date,
        "kickoff_time_local": local,
        "kickoff_timezone": "Europe/Rome",
        "status": status,
        "source_id": "openfootball_football_json",
        "source_url": "https://example.test/it.2.json",
        "retrieved_at_utc": "2026-12-19T00:00:00Z",
        "parser_version": "2",
    }


def _result(fixture_id, home, away):
    return {
        "fixture_id": fixture_id,
        "home_score": home,
        "away_score": away,
        "result_status": "final",
        "source_id": "openfootball_football_json",
        "source_url": "https://example.test/it.2.json",
        "retrieved_at_utc": "2026-12-19T00:00:00Z",
        "parser_version": "2",
    }


def _store(tmp_path):
    store = CsvStore(tmp_path / "processed")
    store.write("teams", [
        {"team_id": "t-bari", "name": "SSC Bari", "country": "Italy"},
        {"team_id": "t-palermo", "name": "Palermo FC", "country": "Italy"},
        {"team_id": "t-monza", "name": "AC Monza", "country": "Italy"},
        {"team_id": "t-mantova", "name": "Mantova 1911 SSD", "country": "Italy"},
        {"team_id": "t-entella", "name": "Virtus Entella", "country": "Italy"},
        {"team_id": "t-juve", "name": "Juve Stabia", "country": "Italy"},
    ])
    store.write("fixtures", [
        _fixture("f-eligible", "t-bari", "t-palermo", "2025-08-22", local=""),
        _fixture("f-kickoff", "t-monza", "t-mantova", "2025-08-23", local="18:00"),
        _fixture("f-score", "t-entella", "t-juve", "2025-08-24", local="20:30"),
    ])
    store.write("results", [
        _result("f-eligible", "1", "3"),
        _result("f-kickoff", "1", "0"),
        _result("f-score", "1", "1"),
    ])
    return store


def _rows():
    return [
        {
            "league": "italy2", "league_name": "Serie B", "country": "Italy",
            "season": "2025-2026", "match_date": "2025-08-22",
            "kickoff_utc": "2025-08-22T18:30:00Z", "home_team": "Bari",
            "away_team": "Palermo", "ht_result": "0:0", "ft_result": "1:3",
            "home_goals": "1", "away_goals": "3", "total_goals": "4", "result": "A",
        },
        {
            "league": "italy2", "league_name": "Serie B", "country": "Italy",
            "season": "2025-2026", "match_date": "2025-08-23",
            "kickoff_utc": "2025-08-23T19:00:00Z", "home_team": "Monza",
            "away_team": "Mantova", "ht_result": "0:0", "ft_result": "1:0",
            "home_goals": "1", "away_goals": "0", "total_goals": "1", "result": "H",
        },
        {
            "league": "italy2", "league_name": "Serie B", "country": "Italy",
            "season": "2025-2026", "match_date": "2025-08-24",
            "kickoff_utc": "2025-08-24T18:30:00Z", "home_team": "Entella",
            "away_team": "Juve Stabia", "ht_result": "0:0", "ft_result": "0:1",
            "home_goals": "0", "away_goals": "1", "total_goals": "1", "result": "A",
        },
        {
            "league": "italy2", "league_name": "Serie B", "country": "Italy",
            "season": "2025-2026", "match_date": "2026-05-12",
            "kickoff_utc": "2026-05-12T19:00:00Z", "home_team": "Bari",
            "away_team": "Palermo", "ht_result": "0:0", "ft_result": "0:0",
            "home_goals": "0", "away_goals": "0", "total_goals": "0", "result": "D",
        },
    ]


def test_reconciliation_classifies_without_writing_canonical_rows(tmp_path):
    store = _store(tmp_path)
    archive = tmp_path / "football_charts_matches.csv"
    _write_archive(archive, _rows())
    before = (tmp_path / "processed" / "fixtures.csv").read_bytes()

    report = reconcile_serie_b_history(
        store, archive, observations_dir=None, expected_sha256=None
    )

    counts = report["summary"]["classifications"]
    assert counts["ELIGIBLE_CANDIDATE"] == 1
    assert counts["KICKOFF_CONFLICT"] == 1
    assert counts["SCORE_CONFLICT"] == 1
    assert counts["UNRESOLVED"] == 1
    assert report["summary"]["canonical_writes"] == 0
    assert (tmp_path / "processed" / "fixtures.csv").read_bytes() == before
    assert report["candidate_overlay"][0]["fixture_id"] == "f-eligible"
    assert report["kickoff_correction_candidates"][0]["fixture_id"] == "f-kickoff"


def test_espn_crosscheck_marks_corroborated_kickoff_candidates(tmp_path):
    report = {
        "kickoff_correction_candidates": [{
            "home_team_name": "AC Monza",
            "away_team_name": "Mantova 1911 SSD",
            "canonical_kickoff_utc": "2025-08-23T18:00:00Z",
            "football_charts_kickoff_utc": "2025-08-23T19:00:00Z",
        }],
        "summary": {},
    }

    def fetch(date):
        assert date == "20250823"
        return {"events": [{
            "date": "2025-08-23T19:00Z",
            "name": "Mantova at Monza",
        }]}

    result = crosscheck_kickoff_candidates_with_espn(
        report, cache_dir=tmp_path / "cache", fetch=fetch, sleep_seconds=0
    )
    row = result["kickoff_correction_candidates"][0]
    assert row["espn_crosscheck_status"] == "CORROBORATED"
    assert row["espn_agrees_with_football_charts"] is True
    assert result["summary"]["espn_kickoff_crosscheck"]["corroborated_football_charts"] == 1
