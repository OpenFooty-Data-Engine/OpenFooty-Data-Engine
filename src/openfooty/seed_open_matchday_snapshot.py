"""Prepare a previously retained Open-matchday artifact as a diff baseline."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


EXPECTED_COMPETITIONS = {"esp-segunda", "ita-serie-b", "fra-ligue-2"}


def prepare_baseline(snapshot: object) -> dict:
    if not isinstance(snapshot, dict):
        raise ValueError("snapshot must be an object")
    if snapshot.get("source_id") != "open-matchday":
        raise ValueError("snapshot source_id must be open-matchday")
    if snapshot.get("season") not in (None, "2026/27"):
        raise ValueError("snapshot season must be 2026/27")
    rows = snapshot.get("fixtures")
    if not isinstance(rows, list) or snapshot.get("fixture_count") != len(rows):
        raise ValueError("snapshot fixture_count must match its fixtures list")
    if len(rows) != 741:
        raise ValueError("retained baseline must contain exactly 741 fixtures")
    seen: set[str] = set()
    competitions: set[str] = set()
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValueError(f"fixture {index} must be an object")
        fixture_id = row.get("fixture_id")
        if not isinstance(fixture_id, str) or not fixture_id:
            raise ValueError(f"fixture {index} requires fixture_id")
        if fixture_id in seen:
            raise ValueError(f"duplicate fixture_id {fixture_id}")
        seen.add(fixture_id)
        competitions.add(row.get("competition_id"))
        if row.get("season") != "2026/27":
            raise ValueError(f"fixture {fixture_id} has unexpected season")
        if row.get("status") != "unknown":
            raise ValueError(f"fixture {fixture_id} must preserve unknown status")
        if row.get("source_record_id") is not None:
            raise ValueError(f"fixture {fixture_id} must not invent source-native ID")
        for field in ("record_hash", "source_payload_sha256"):
            value = row.get(field)
            if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
                raise ValueError(f"fixture {fixture_id} requires valid {field}")
    if competitions != EXPECTED_COMPETITIONS:
        raise ValueError("baseline must contain exactly the three allowlisted competitions")
    result = dict(snapshot)
    result["season"] = "2026/27"
    result["baseline_seeded_from_retained_artifact"] = True
    result["baseline_seed_artifact_run_id"] = 45192774626
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    snapshot = json.loads(Path(args.input).read_text(encoding="utf-8"))
    baseline = prepare_baseline(snapshot)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(baseline, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "source_id": baseline["source_id"],
        "season": baseline["season"],
        "fixture_count": baseline["fixture_count"],
        "unique_fixture_ids": len({row["fixture_id"] for row in baseline["fixtures"]}),
        "baseline_seeded_from_retained_artifact": True,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
