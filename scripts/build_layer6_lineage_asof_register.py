"""Build a deterministic, offline Layer 6 lineage and as-of register."""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class Layer6LineageRegisterError(ValueError):
    """Retained standings evidence cannot safely produce a lineage register."""


def _utc_timestamp(value: object) -> bool:
    if not isinstance(value, str) or not value.endswith("Z"):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.utcoffset() is not None and parsed.utcoffset().total_seconds() == 0


def build_layer6_lineage_asof_register(
    manifest: Mapping[str, Any],
    *,
    generated_at_utc: str,
) -> dict[str, Any]:
    """Project every retained standings response without inferring publisher or as-of."""
    if not _utc_timestamp(generated_at_utc):
        raise Layer6LineageRegisterError("generated_at_utc must be an explicit UTC timestamp")
    if manifest.get("schema_version") != 1 or manifest.get("provider") != "datasportsapi":
        raise Layer6LineageRegisterError("unsupported Layer 6 raw manifest contract")
    artifact = manifest.get("artifact") or {}
    if artifact.get("status") != "COMPLETED":
        raise Layer6LineageRegisterError("source artifact must be completed")
    artifact_sha = str(artifact.get("sha256") or "")
    if not SHA256_RE.fullmatch(artifact_sha):
        raise Layer6LineageRegisterError("source artifact SHA-256 is invalid")
    snapshots = manifest.get("snapshots")
    if not isinstance(snapshots, list) or not snapshots:
        raise Layer6LineageRegisterError("raw manifest must contain standings snapshots")
    if (manifest.get("summary") or {}).get("upstream_source") != "UNKNOWN":
        raise Layer6LineageRegisterError("upstream lineage must remain unknown until per-record publisher evidence is retained")

    records: list[dict[str, Any]] = []
    seen_hashes: set[str] = set()
    for index, row in enumerate(snapshots):
        if not isinstance(row, Mapping):
            raise Layer6LineageRegisterError("snapshot rows must be objects")
        required = ("competition", "league_id", "season_id", "season_name", "row_count",
                    "retrieved_at_utc", "http_status", "raw_sha256", "score_unit",
                    "provider_tie_break_rule", "official_rule_equivalence")
        if any(key not in row for key in required):
            raise Layer6LineageRegisterError(f"snapshot {index} is missing required retained evidence")
        raw_sha = str(row.get("raw_sha256") or "")
        if not SHA256_RE.fullmatch(raw_sha) or raw_sha in seen_hashes:
            raise Layer6LineageRegisterError("snapshot raw hashes must be valid and unique")
        seen_hashes.add(raw_sha)
        if not _utc_timestamp(row.get("retrieved_at_utc")):
            raise Layer6LineageRegisterError("snapshot retrieval timestamps must be explicit UTC")
        if not isinstance(row.get("row_count"), int) or row["row_count"] < 0:
            raise Layer6LineageRegisterError("snapshot row_count must be a non-negative integer")
        if not isinstance(row.get("http_status"), int):
            raise Layer6LineageRegisterError("snapshot HTTP status must be an integer")
        records.append({
            "record_id": f"datasportsapi-standings-{index + 1:02d}",
            "competition_label": str(row["competition"]),
            "season_label": str(row["season_name"]),
            "provider_competition_id": str(row["league_id"]),
            "provider_season_id": str(row["season_id"]),
            "standing_row_count": row["row_count"],
            "http_status": row["http_status"],
            "retrieved_at_utc": row["retrieved_at_utc"],
            "raw_response_sha256": raw_sha,
            "lineage": {
                "provider": "datasportsapi",
                "provider_artifact_id": artifact.get("artifact_id"),
                "provider_workflow_run_id": artifact.get("workflow_run_id"),
                "provider_artifact_sha256": artifact_sha,
                "provider_meta_source_marker": None,
                "provider_meta_source_marker_status": "NOT_RETAINED_IN_MANIFEST",
                "upstream_publisher": None,
                "upstream_publisher_status": "UNKNOWN",
                "upstream_per_record_lineage_status": "UNRESOLVED",
            },
            "as_of": {
                "provider_table_as_of_utc": None,
                "official_publisher_as_of_utc": None,
                "as_of_status": "NOT_EXPOSED_IN_RETAINED_SNAPSHOT",
                "retrieved_at_is_not_as_of": True,
            },
            "provider_table_metadata": {
                "score_unit": row["score_unit"],
                "provider_tie_break_rule": row["provider_tie_break_rule"],
                "official_rule_equivalence": row["official_rule_equivalence"],
            },
        })

    total_rows = sum(row["standing_row_count"] for row in records)
    return {
        "schema_version": 1,
        "register_id": "layer6-lineage-asof-register-2026-11-30",
        "generated_at_utc": generated_at_utc,
        "source_manifest": "data/verification/layer6_provider_standings_raw_manifest_2026-11-30.json",
        "source_manifest_report_date": manifest.get("report_date"),
        "provider": "datasportsapi",
        "season_scope": "2026/27",
        "summary": {
            "snapshot_count": len(records),
            "standing_rows": total_rows,
            "unique_raw_response_hashes": len(seen_hashes),
            "http_200_snapshots": sum(row["http_status"] == 200 for row in records),
            "upstream_publisher_identified": 0,
            "upstream_lineage_unresolved": len(records),
            "official_asof_timestamps_exposed": 0,
            "asof_unknown": len(records),
            "official_rule_equivalence_verified": sum(
                row["provider_table_metadata"]["official_rule_equivalence"] == "VERIFIED"
                for row in records
            ),
        },
        "records": records,
        "decision": {
            "layer6_status": "PARTIAL",
            "lineage_status": "UNRESOLVED",
            "asof_status": "UNKNOWN",
            "source_promoted": False,
            "canonical_ingestion": False,
            "feature_activation": False,
            "training_enabled": False,
            "prediction_enabled": False,
            "model_weights_changed": False,
        },
        "guardrails": {
            "natural_collection_performed": False,
            "provider_requests_performed": 0,
            "raw_observations_modified": False,
            "retrieval_timestamp_substituted_for_asof": False,
            "generic_upstream_marker_treated_as_publisher_identity": False,
            "provider_tie_break_rule_treated_as_official_rule": False,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--generated-at-utc", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    report = build_layer6_lineage_asof_register(manifest, generated_at_utc=args.generated_at_utc)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
