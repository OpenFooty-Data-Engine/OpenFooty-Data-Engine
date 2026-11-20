"""Build a private, pre-populated verification-record template from a sample manifest."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from openfooty.fixture_verification import FIELD_NAMES, PROVIDER_VALUE_KEYS


def build_verification_template(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    sample = manifest.get("sample")
    if not isinstance(sample, list) or not sample:
        raise ValueError("Manifest must contain a non-empty sample list")

    seen = set()
    records = []
    for row in sample:
        if not isinstance(row, dict):
            raise ValueError("Each manifest sample row must be an object")
        event_id = str(row.get("event_id", ""))
        if not event_id or event_id in seen:
            raise ValueError("Manifest contains a missing or duplicate event_id")
        seen.add(event_id)
        field_results = {}
        for field_name in FIELD_NAMES:
            field_results[field_name] = {
                "provider_value": {
                    key: row.get(key) for key in PROVIDER_VALUE_KEYS[field_name]
                },
                "outcome": "not_checked",
                "evidence": [],
            }
        records.append({"event_id": event_id, "field_results": field_results})
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    records = build_verification_template(manifest)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(records, indent=2, ensure_ascii=False) + "\\n",
        encoding="utf-8",
    )
    print(json.dumps({"fixture_count": len(records), "output": str(args.output)}))


if __name__ == "__main__":
    main()
