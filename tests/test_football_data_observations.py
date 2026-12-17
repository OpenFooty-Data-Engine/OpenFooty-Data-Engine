import json
from pathlib import Path

from openfooty.football_data_observations import (
    extract_football_data_observations,
    write_football_data_observations,
)


def _artifact(tmp_path: Path) -> Path:
    artifact = tmp_path / "qualification"
    artifact.mkdir()
    (artifact / "qualification_report.json").write_text(
        json.dumps({"generated_at_utc": "2026-12-16T14:25:09Z"}), encoding="utf-8"
    )
    payload = {
        "filters": {"dateFrom": "2026-12-16", "dateTo": "2026-12-23"},
        "matches": [
            {
                "id": 564698,
                "utcDate": "2026-12-19T13:00:00Z",
                "status": "TIMED",
                "competition": {"id": 2014, "name": "Primera Division"},
                "homeTeam": {"id": 559, "name": "Sevilla FC"},
                "awayTeam": {"id": 5335, "name": "Real Racing Club de Santander"},
                "venue": "Ramón Sánchez-Pizjuán",
            },
            {
                "id": 999,
                "utcDate": "2026-12-19T13:00:00Z",
                "status": "TIMED",
                "competition": {"id": 9999, "name": "Unmapped Cup"},
                "homeTeam": {"id": 1, "name": "A"},
                "awayTeam": {"id": 2, "name": "B"},
            },
        ],
    }
    (artifact / "football_data_matches_upcoming.raw").write_text(
        json.dumps(payload), encoding="utf-8"
    )
    return artifact


def test_extract_football_data_observations_maps_competitions_and_provenance(tmp_path):
    records = extract_football_data_observations(_artifact(tmp_path))

    assert len(records) == 1
    record = records[0]
    assert record["competition_id"] == "es-laliga"
    assert record["season_id"] == "es-laliga:2026-27"
    assert record["kickoff_utc"] == "2026-12-19T13:00:00Z"
    assert record["kickoff_date"] == "2026-12-19"
    assert record["venue"] == "Ramón Sánchez-Pizjuán"
    assert record["retrieved_at_utc"] == "2026-12-16T14:25:09Z"
    assert record["source_url"].startswith("https://api.football-data.org/v4/matches?")
    assert "dateFrom=2026-12-16" in record["source_url"]


def test_write_football_data_observations_is_deterministic(tmp_path):
    artifact = _artifact(tmp_path)
    output = tmp_path / "observations.json"

    path, count = write_football_data_observations(artifact, output)

    assert path == output
    assert count == 1
    assert json.loads(output.read_text(encoding="utf-8"))[0]["provider_event_id"] == "564698"
