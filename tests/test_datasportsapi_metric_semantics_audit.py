from __future__ import annotations

import hashlib
import json
import runpy
import zipfile
from pathlib import Path


AUDIT = runpy.run_path(
    str(Path(__file__).parents[1] / "scripts" / "audit_datasportsapi_metric_semantics.py")
)["audit_archive"]


def _fixture_archive(path: Path) -> None:
    raw = {
        "data": {
            "periods": [{
                "period": "all",
                "groups": [{
                    "key": "passes",
                    "name": "Passes",
                    "items": [
                        {
                            "key": "accurateCrosses",
                            "name": "Crosses",
                            "kind": "ratio",
                            "higherIs": "better",
                            "home": {"display": "5/10 (50%)", "value": 5, "total": 10},
                            "away": {"display": "2/8 (25%)", "value": 2, "total": 8},
                        },
                        {
                            "key": "passes",
                            "name": "Passes",
                            "kind": "value",
                            "higherIs": "better",
                            "home": {"display": "400", "value": 400, "total": None},
                            "away": {"display": "350", "value": 350, "total": None},
                        },
                    ],
                }],
            }],
        }
    }
    raw_bytes = json.dumps(raw).encode()
    raw_sha = hashlib.sha256(raw_bytes).hexdigest()
    report = {
        "raw_response_manifest": [{
            "raw_file": "raw/fixture_statistics_123.raw",
            "sha256": raw_sha,
        }]
    }
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("report.json", json.dumps(report))
        archive.writestr("raw/fixture_statistics_123.raw", raw_bytes)


def test_metric_semantics_audit_preserves_ratio_denominator_and_native_shape(tmp_path):
    archive = tmp_path / "sample.zip"
    _fixture_archive(archive)

    report = AUDIT(archive)

    assert report["summary"]["raw_payload_count"] == 1
    assert report["summary"]["raw_hashes_verified"] == 1
    assert report["summary"]["observation_count"] == 2
    assert report["summary"]["distinct_metric_key_count"] == 2

    ratio, count = report["metric_inventory"]
    assert ratio["metric_key"] == "accurateCrosses"
    assert ratio["provider_kind_values"] == ["ratio"]
    assert ratio["home_total_present_observations"] == 1
    assert ratio["away_total_present_observations"] == 1
    assert ratio["denominator_semantics"] == (
        "API_DOCS_CONFIRM_VALUE_OVER_TOTAL_RATIO_STRUCTURE; "
        "METRIC_SPECIFIC_DENOMINATOR_POPULATION_UNVERIFIED"
    )
    assert count["metric_key"] == "passes"
    assert count["home_total_present_observations"] == 0
    assert report["source"]["statistics_contract_documentation"].endswith(
        "/docs/fixtures/statistics/"
    )
    assert report["decision"]["prediction_enabled"] is False
