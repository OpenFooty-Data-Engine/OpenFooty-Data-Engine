from __future__ import annotations

import hashlib
import json
import runpy
import zipfile
from pathlib import Path

AUDIT = runpy.run_path(
    str(Path(__file__).parents[1] / "scripts" / "audit_datasportsapi_ratio_integrity.py")
)["audit_archive"]


def _fixture_archive(path: Path, *, invalid: bool = False) -> None:
    periods = []
    values = {"all": (3, 6), "period1": (1, 2), "period2": (2, 4)}
    for period, (value, total) in values.items():
        if invalid and period == "all":
            value, total = 7, 6
        periods.append({
            "period": period,
            "groups": [{
                "key": "passes",
                "name": "Passes",
                "items": [{
                    "key": "accurateCrosses",
                    "name": "Crosses",
                    "kind": "ratio",
                    "home": {
                        "display": f"{value}/{total} ({round(100 * value / total)}%)",
                        "value": value,
                        "total": total,
                    },
                    "away": {"display": "0/0 (0%)", "value": 0, "total": 0},
                }],
            }],
        })
    raw_bytes = json.dumps({"data": {"periods": periods}}).encode()
    raw_sha = hashlib.sha256(raw_bytes).hexdigest()
    report = {
        "generated_at_utc": "2026-11-28T05:29:30Z",
        "selected_fixtures": [{
            "provider_event_id": "123",
            "competition": "Test League",
            "home_team": "Home",
            "away_team": "Away",
            "kickoff_utc": "2026-11-27T12:00:00Z",
        }],
        "raw_response_manifest": [{
            "raw_file": "raw/fixture_statistics_123.raw",
            "sha256": raw_sha,
        }],
    }
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("report.json", json.dumps(report))
        archive.writestr("raw/fixture_statistics_123.raw", raw_bytes)


def test_ratio_audit_checks_hashes_bounds_percentages_and_period_additivity(tmp_path):
    archive = tmp_path / "sample.zip"
    _fixture_archive(archive)

    result = AUDIT(archive)
    summary = result["summary"]

    assert summary["raw_hashes_verified"] == 1
    assert summary["raw_hash_failures"] == 0
    assert summary["ratio_observation_count"] == 3
    assert summary["home_away_side_value_count"] == 6
    assert summary["ratio_value_total_invariant_failures"] == 0
    assert summary["percentage_display_count"] == 6
    assert summary["zero_denominator_sides"] == 3
    assert summary["period_additivity_checks"] == 2
    assert summary["period_additivity_failures"] == 0
    assert result["decision"]["metric_semantics_qualification"] == "INCOMPLETE"


def test_ratio_audit_flags_numerator_bounds_and_period_additivity_failures(tmp_path):
    archive = tmp_path / "invalid.zip"
    _fixture_archive(archive, invalid=True)

    result = AUDIT(archive)

    assert result["summary"]["ratio_value_total_invariant_failures"] == 1
    assert result["summary"]["period_additivity_failures"] == 1
    assert result["decision"]["ratio_arithmetic_integrity"] == "REVIEW_REQUIRED"
    assert result["decision"]["period_additivity"] == "REVIEW_REQUIRED"
