import json

from openfooty.csv_store import CsvStore
from openfooty.sos_eligibility import build_sos_eligibility_report


def _fixture(fixture_id, season_id, home, away, date, local, status):
    return {
        "fixture_id": fixture_id,
        "competition_id": "it-serie-b",
        "season_id": season_id,
        "home_team_id": home,
        "away_team_id": away,
        "kickoff_date": date,
        "kickoff_time_local": local,
        "kickoff_timezone": "Europe/Rome",
        "status": status,
        "source_id": "openfootball_football_json",
        "source_url": "https://example.test/it.2.json",
        "retrieved_at_utc": "2025-08-01T00:00:00Z",
        "parser_version": "2",
    }


def _result(fixture_id):
    return {
        "fixture_id": fixture_id,
        "home_score": "1",
        "away_score": "0",
        "result_status": "final",
        "source_id": "openfootball_football_json",
        "source_url": "https://example.test/it.2.json",
        "retrieved_at_utc": "2025-08-01T00:00:00Z",
        "parser_version": "2",
    }


def test_sos_report_exposes_opponent_shortfalls_without_writing(tmp_path):
    store = CsvStore(tmp_path / "processed")
    fixtures = []
    results = []
    for index in range(6):
        fixture_id = f"h-{index}"
        fixtures.append(_fixture(
            fixture_id, "it-serie-b:2025-26", "of-a", "of-b",
            f"2025-09-{index + 1:02d}", "" if index == 0 else "20:30", "completed",
        ))
        results.append(_result(fixture_id))
    fixtures.append(_fixture(
        "target-1", "it-serie-b:2026-27", "official-a", "official-b",
        "2026-12-20", "20:30", "scheduled",
    ))
    target = dict(fixtures[-1])
    target["retrieved_at_utc"] = "2026-12-18T00:00:00Z"
    fixtures[-1] = target
    store.write("fixtures", fixtures)
    store.write("results", results)
    registry = {
        "registry_version": "openfooty-team-identity-registry-v1",
        "generated_at_utc": "2026-12-19T00:00:00Z",
        "source_links": [
            {"source_id": "openfootball_football_json", "source_team_id": "of-a",
             "source_competition_id": "it-serie-b", "source_season_id": "it-serie-b:2025-26",
             "canonical_team_id": "team-a", "link_status": "approved"},
            {"source_id": "openfootball_football_json", "source_team_id": "of-b",
             "source_competition_id": "it-serie-b", "source_season_id": "it-serie-b:2025-26",
             "canonical_team_id": "team-b", "link_status": "approved"},
            {"source_id": "lega-b-official", "source_team_id": "official-a",
             "source_competition_id": "it-serie-b", "source_season_id": "it-serie-b:2026-27",
             "canonical_team_id": "team-a", "link_status": "approved"},
            {"source_id": "lega-b-official", "source_team_id": "official-b",
             "source_competition_id": "it-serie-b", "source_season_id": "it-serie-b:2026-27",
             "canonical_team_id": "team-b", "link_status": "approved"},
        ],
    }
    registry_path = tmp_path / "registry.json"
    registry_path.write_text(json.dumps(registry))
    before = (tmp_path / "processed" / "fixtures.csv").read_bytes()

    report = build_sos_eligibility_report(
        store,
        team_registry_path=registry_path,
        competition_id="it-serie-b",
        season_id="it-serie-b:2026-27",
        previous_season_id="it-serie-b:2025-26",
    )

    assert report["summary"]["targets"] == 1
    assert report["summary"]["partial_targets"] == 1
    assert report["summary"]["insufficient_opponent_slots"] > 0
    assert report["summary"]["missing_opponent_kickoff_observations"] > 0
    assert report["guardrails"]["canonical_writes_performed"] == 0
    assert (tmp_path / "processed" / "fixtures.csv").read_bytes() == before
    home = report["targets"][0]["home"]
    assert home["used_match_count"] == 5
    assert home["team_history_missing_matches"] == 5
    assert all(row["minimum_met"] is False for row in home["opponents"])
