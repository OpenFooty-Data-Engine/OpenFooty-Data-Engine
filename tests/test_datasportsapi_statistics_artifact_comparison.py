from __future__ import annotations

import hashlib
import json
import runpy
import zipfile
from pathlib import Path

COMPARE = runpy.run_path(
    str(
        Path(__file__).parents[1]
        / "scripts"
        / "compare_datasportsapi_statistics_artifacts.py"
    )
)["compare_archives"]


def write_archive(path: Path, event_id: str, keys: list[str]) -> None:
    items = [
        {
            "key": key,
            "name": key.title(),
            "kind": "value",
            "home": {"value": 1, "total": None},
            "away": {"value": 0, "total": None},
        }
        for key in keys
    ]
    raw = json.dumps(
        {
            "data": {
                "periods": [
                    {
                        "period": "all",
                        "groups": [{"key": "matchOverview", "items": items}],
                    }
                ]
            }
        }
    ).encode()
    raw_path = f"raw/fixture_statistics_{event_id}.raw"
    manifest = {
        "raw_response_manifest": [
            {"raw_file": raw_path, "sha256": hashlib.sha256(raw).hexdigest()}
        ]
    }
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("report.json", json.dumps(manifest))
        archive.writestr(raw_path, raw)


def test_later_sample_only_metric_is_not_promoted(tmp_path):
    earlier = tmp_path / "earlier.zip"
    later = tmp_path / "later.zip"
    write_archive(earlier, "100", ["passes", "shots"])
    write_archive(later, "200", ["passes", "shots", "injuries"])

    result = COMPARE(earlier, later)

    assert result["summary"]["shared_metric_keys"] == 2
    assert result["summary"]["newly_observed_keys_in_later_sample"] == ["injuries"]
    assert result["newly_observed_metric_details"]["injuries"]["observation_count"] == 1
    assert result["decision"]["feature_activation"] is False


def test_raw_hash_mismatch_is_reported(tmp_path):
    earlier = tmp_path / "earlier.zip"
    later = tmp_path / "later.zip"
    tampered = tmp_path / "tampered.zip"
    write_archive(earlier, "100", ["passes"])
    write_archive(later, "200", ["passes"])

    with zipfile.ZipFile(later) as source:
        entries = {
            name: source.read(name)
            for name in source.namelist()
            if name != "raw/fixture_statistics_200.raw"
        }
    entries["raw/fixture_statistics_200.raw"] = b"tampered"
    with zipfile.ZipFile(tampered, "w") as target:
        for name, content in entries.items():
            target.writestr(name, content)

    result = COMPARE(earlier, tampered)

    assert result["summary"]["raw_hash_failures_total"] == 1
    assert result["later"]["observation_count"] == 0
