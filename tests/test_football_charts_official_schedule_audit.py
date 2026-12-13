from __future__ import annotations

import json
from pathlib import Path

from openfooty.football_charts_official_schedule_audit import (
    audit_official_schedule,
    render_markdown,
)


def _write_inputs(
    tmp_path: Path,
    fixtures: list[dict],
    official_records: list[dict],
) -> tuple[Path, Path, Path]:
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    by_league: dict[str, list[dict]] = {}
    for fixture in fixtures:
        by_league.setdefault(fixture["league"], []).append(
            {key: value for key, value in fixture.items() if key != "league"}
        )
    for league, matches in by_league.items():
        (raw_dir / f"{league}.json").write_text(
            json.dumps({"league": league, "matches": matches}),
            encoding="utf-8",
        )
    overlay = tmp_path / "official_overlay.json"
    overlay.write_text(
        json.dumps(
            {
                "publisher_commit": "official-pinned-commit",
                "window": {"start": "2026-11-27", "end": "2026-11-29"},
                "records": official_records,
            }
        ),
        encoding="utf-8",
    )
    probe = tmp_path / "probe_report.json"
    probe.write_text(
        json.dumps(
            {
                "run_id": "test-run",
                "source": {"request_count": len(by_league)},
            }
        ),
        encoding="utf-8",
    )
    return raw_dir, overlay, probe


def _official(
    home: str,
    away: str,
    kickoff_utc: str,
    *,
    competition_id: str = "eng-premier-league",
) -> dict:
    return {
        "competition_id": competition_id,
        "source_date": kickoff_utc[:10],
        "home_team": home,
        "away_team": away,
        "kickoff_utc": kickoff_utc,
        "official_home_away_match": True,
        "validation_status": "official_schedule_pairing_and_kickoff_verified",
        "official_source_url": "https://official.example/match",
    }


def test_official_schedule_audit_matches_aliases_and_excludes_provider_predictions(
    tmp_path: Path,
) -> None:
    raw_dir, overlay, probe = _write_inputs(
        tmp_path,
        [
            {
                "league": "premier",
                "match_date": "2026-11-27",
                "time": "20:00",
                "home_team": "Nottingham",
                "away_team": "Chelsea",
                "status": "scheduled",
                "slug": "nottingham-chelsea",
                "model_predictions": {"home": 0.99, "away": 0.01},
            },
            {
                "league": "premier",
                "match_date": "2026-11-28",
                "time": "15:00",
                "home_team": "Manchester Utd",
                "away_team": "Brentford",
                "status": "scheduled",
                "slug": "man-utd-brentford",
            },
        ],
        [
            _official("Nott'm Forest", "Chelsea", "2026-11-27T20:00:00Z"),
            _official("Man Utd", "Brentford", "2026-11-28T15:00:00Z"),
            _official("Tottenham", "Everton", "2026-11-29T14:05:00Z"),
        ],
    )

    report = audit_official_schedule(raw_dir, overlay, probe)

    assert report["summary"]["official_fixtures"] == 3
    assert report["summary"]["matched_fixtures"] == 2
    assert report["summary"]["missing_fixtures"] == 1
    assert report["summary"]["matched_kickoff_instants"] == 2
    assert report["summary"]["kickoff_mismatches"] == 0
    assert report["time_semantics"]["api_openapi_explicitly_documents_timezone"] is True
    assert report["time_semantics"]["sample_status"] == "SAMPLE_CONFIRMED_UTC"
    assert report["football_charts_probe"]["provider_model_prediction_rows_excluded"] == 1
    assert all(not row["provider_model_predictions_used"] for row in report["comparisons"])
    assert "0.99" not in json.dumps(report)
    assert "CANDIDATE_ONLY" in render_markdown(report)


def test_official_schedule_audit_flags_ambiguous_raw_fixture_identity(
    tmp_path: Path,
) -> None:
    fixture = {
        "league": "premier",
        "match_date": "2026-11-27",
        "time": "20:00",
        "home_team": "Nottingham",
        "away_team": "Chelsea",
        "status": "scheduled",
        "slug": "nottingham-chelsea",
    }
    duplicate = {**fixture, "slug": "nottingham-chelsea-duplicate"}
    raw_dir, overlay, probe = _write_inputs(
        tmp_path,
        [fixture, duplicate],
        [_official("Nott'm Forest", "Chelsea", "2026-11-27T20:00:00Z")],
    )

    report = audit_official_schedule(raw_dir, overlay, probe)

    assert report["summary"]["matched_fixtures"] == 0
    assert report["summary"]["ambiguous_fixtures"] == 1
    assert report["comparisons"][0]["pairing_status"] == "AMBIGUOUS"


def test_official_schedule_audit_preserves_unknown_competition_as_unmapped(
    tmp_path: Path,
) -> None:
    raw_dir, overlay, probe = _write_inputs(
        tmp_path,
        [],
        [
            _official(
                "Team A",
                "Team B",
                "2026-11-27T20:00:00Z",
                competition_id="unmapped-competition",
            )
        ],
    )

    report = audit_official_schedule(raw_dir, overlay, probe)

    assert report["comparisons"][0]["pairing_status"] == "UNMAPPED_COMPETITION"
    assert report["summary"]["missing_fixtures"] == 0
    assert report["summary"]["ambiguous_fixtures"] == 0
