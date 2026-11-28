"""Compare retained DataSportsAPI statistics artifact structure without provider calls."""
from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from collections import defaultdict
from pathlib import Path


def inventory_archive(path: str | Path) -> dict:
    archive_path = Path(path)
    metrics = defaultdict(
        lambda: {
            "names": set(),
            "kinds": set(),
            "groups": set(),
            "periods": set(),
            "observations": 0,
            "fixtures": set(),
        }
    )
    checks = []
    fixtures = []
    total = 0
    with zipfile.ZipFile(archive_path) as archive:
        report = json.loads(archive.read("report.json"))
        manifest = {
            row["raw_file"]: row
            for row in report.get("raw_response_manifest", [])
            if row.get("raw_file")
        }
        raw_files = sorted(
            name
            for name in archive.namelist()
            if name.startswith("raw/") and name.endswith(".raw")
        )
        for raw_file in raw_files:
            raw = archive.read(raw_file)
            actual = hashlib.sha256(raw).hexdigest()
            expected = manifest.get(raw_file, {}).get("sha256")
            verified = bool(expected) and expected == actual
            checks.append(
                {
                    "raw_file": raw_file,
                    "expected_sha256": expected,
                    "actual_sha256": actual,
                    "verified": verified,
                }
            )
            event_id = raw_file.rsplit("_", 1)[-1].removesuffix(".raw")
            count = 0
            keys = set()
            if verified:
                payload = json.loads(raw)
                for period in payload.get("data", {}).get("periods", []):
                    for group in period.get("groups", []):
                        for item in group.get("items", []):
                            key = item.get("key")
                            if not key:
                                continue
                            metric = metrics[key]
                            metric["names"].add(str(item.get("name")))
                            metric["kinds"].add(str(item.get("kind")))
                            metric["groups"].add(str(group.get("key")))
                            metric["periods"].add(str(period.get("period")))
                            metric["observations"] += 1
                            metric["fixtures"].add(event_id)
                            keys.add(key)
                            count += 1
            total += count
            fixtures.append(
                {
                    "provider_event_id": event_id,
                    "observation_count": count,
                    "distinct_metric_keys": len(keys),
                    "raw_sha256_verified": verified,
                }
            )

    inventory = {
        key: {
            "provider_metric_names": sorted(value["names"]),
            "provider_kinds": sorted(value["kinds"]),
            "groups": sorted(value["groups"]),
            "periods": sorted(value["periods"]),
            "observation_count": value["observations"],
            "fixture_count": len(value["fixtures"]),
        }
        for key, value in sorted(metrics.items())
    }
    return {
        "archive_sha256": hashlib.sha256(archive_path.read_bytes()).hexdigest(),
        "raw_payload_count": len(checks),
        "raw_hashes_verified": sum(row["verified"] for row in checks),
        "raw_hash_failures": sum(not row["verified"] for row in checks),
        "fixture_count": len(raw_files),
        "observation_count": total,
        "metric_count": len(inventory),
        "metrics": inventory,
        "fixtures": fixtures,
        "raw_hash_checks": checks,
    }


def compare_archives(earlier: str | Path, later: str | Path) -> dict:
    old = inventory_archive(earlier)
    new = inventory_archive(later)
    old_keys = set(old["metrics"])
    new_keys = set(new["metrics"])
    novel = sorted(new_keys - old_keys)
    return {
        "schema_version": 1,
        "comparison_type": "RETAINED_ARTIFACT_STRUCTURAL_COMPARISON",
        "earlier": old,
        "later": new,
        "summary": {
            "shared_metric_keys": len(old_keys & new_keys),
            "newly_observed_keys_in_later_sample": novel,
            "keys_absent_from_later_sample": sorted(old_keys - new_keys),
            "observation_delta": new["observation_count"] - old["observation_count"],
            "raw_hashes_verified_total": (
                old["raw_hashes_verified"] + new["raw_hashes_verified"]
            ),
            "raw_hash_failures_total": (
                old["raw_hash_failures"] + new["raw_hash_failures"]
            ),
        },
        "newly_observed_metric_details": {
            key: new["metrics"][key] for key in novel
        },
        "limitations": [
            "Artifacts are separate samples, not paired observations of the same fixtures.",
            "A key observed only in the later sample is not proven to be newly introduced by the provider.",
            "Provider-native labels do not establish metric definitions or cross-provider equivalence.",
            "No canonical writes, provider calls, feature activation, training or prediction are performed.",
        ],
        "decision": {
            "layer7_status": "INCOMPLETE",
            "feature_activation": False,
            "prediction_use": False,
            "training_use": False,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("earlier", type=Path)
    parser.add_argument("later", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare_archives(args.earlier, args.later)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return 2 if result["summary"]["raw_hash_failures_total"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
