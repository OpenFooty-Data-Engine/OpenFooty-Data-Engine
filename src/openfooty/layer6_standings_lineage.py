"""Build a deterministic, offline row-level lineage index for DataSportsAPI standings archives.

This module never makes network requests. It links each provider row to the immutable
raw response file, its SHA-256, request timestamp, season identifiers and row index.
The upstream feed beneath DataSportsAPI remains explicitly unknown.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return value


def build_standings_record_lineage(
    artifact_dir: str | Path,
    *,
    artifact_id: int | None = None,
) -> dict[str, Any]:
    """Build per-team row references from an extracted provider artifact directory."""
    root = Path(artifact_dir)
    report = _read_json(root / "report.json")
    snapshots = _read_json(root / "snapshots.json")

    manifest_rows = report.get("raw_response_manifest", [])
    manifest_by_name: dict[str, dict[str, Any]] = {}
    for item in manifest_rows:
        raw_file = item.get("raw_file")
        if raw_file:
            manifest_by_name[Path(raw_file).name] = item

    snapshot_by_season = {
        str(item.get("season_id")): item
        for item in snapshots.get("standings_snapshots", [])
        if item.get("season_id") is not None
    }

    records: list[dict[str, Any]] = []
    snapshot_manifest: list[dict[str, Any]] = []
    issues: list[str] = []

    for raw_path in sorted((root / "raw").glob("standings_*.raw")):
        manifest = manifest_by_name.get(raw_path.name)
        if manifest is None:
            issues.append(f"missing_raw_manifest:{raw_path.name}")
            continue

        payload = _read_json(raw_path)
        data_items = payload.get("data")
        if not isinstance(data_items, list) or len(data_items) != 1:
            issues.append(f"unexpected_standings_data_shape:{raw_path.name}")
            continue

        table = data_items[0]
        # The season ID is the final underscore-delimited token in the raw filename.
        season_id = raw_path.stem.rsplit("_", 1)[-1]
        snapshot = snapshot_by_season.get(season_id)
        if snapshot is None:
            issues.append(f"missing_snapshot_metadata:{raw_path.name}")
            continue

        raw_sha256 = str(manifest.get("sha256") or "")
        if len(raw_sha256) != 64:
            issues.append(f"invalid_raw_sha256:{raw_path.name}")
            continue

        retrieved_at_utc = manifest.get("retrieved_at_utc")
        http_status = manifest.get("http_status")
        snapshot_id = f"datasportsapi:{season_id}:{raw_sha256}"
        rows = table.get("rows") or []
        snapshot_manifest.append(
            {
                "snapshot_id": snapshot_id,
                "competition": snapshot.get("competition"),
                "league_id": str(snapshot.get("league_id")),
                "season_id": season_id,
                "season_name": table.get("name"),
                "raw_file": str(Path("raw") / raw_path.name),
                "raw_sha256": raw_sha256,
                "retrieved_at_utc": retrieved_at_utc,
                "http_status": http_status,
                "row_count": len(rows),
                "tie_break_rule": table.get("tieBreakRule"),
                "score_unit": table.get("scoreUnit"),
            }
        )

        for row_index, row in enumerate(rows):
            team = row.get("team") or {}
            provider_team_id = team.get("id")
            if provider_team_id is None:
                issues.append(f"missing_provider_team_id:{raw_path.name}:{row_index}")
                continue

            identity = f"{snapshot_id}:{row_index}:{provider_team_id}"
            record_id = hashlib.sha256(identity.encode("utf-8")).hexdigest()
            records.append(
                {
                    "record_id": record_id,
                    "snapshot_id": snapshot_id,
                    "provider": "datasportsapi",
                    "competition": snapshot.get("competition"),
                    "league_id": str(snapshot.get("league_id")),
                    "season_id": season_id,
                    "provider_team_id": str(provider_team_id),
                    "provider_team_name": team.get("name"),
                    "row_index": row_index,
                    "provider_position": row.get("position"),
                    "played": row.get("played"),
                    "wins": row.get("wins"),
                    "draws": row.get("draws"),
                    "losses": row.get("losses"),
                    "scores_for": row.get("scoresFor"),
                    "scores_against": row.get("scoresAgainst"),
                    "score_difference": row.get("scoreDifference"),
                    "points": row.get("points"),
                    "raw_file": str(Path("raw") / raw_path.name),
                    "raw_sha256": raw_sha256,
                    "retrieved_at_utc": retrieved_at_utc,
                    "http_status": http_status,
                    "upstream_source": None,
                    "upstream_lineage_status": "UNKNOWN",
                    "official_as_of_timestamp": None,
                }
            )

    snapshot_manifest.sort(key=lambda item: (item["competition"] or "", item["season_id"]))
    records.sort(
        key=lambda item: (
            item["competition"] or "",
            item["season_id"],
            item["row_index"],
        )
    )
    return {
        "schema_version": 1,
        "artifact_id": artifact_id,
        "provider": "datasportsapi",
        "generated_from": "retained_raw_artifact",
        "network_requests_made": 0,
        "snapshot_count": len(snapshot_manifest),
        "record_count": len(records),
        "snapshots": snapshot_manifest,
        "records": records,
        "unresolved_issues": sorted(issues),
        "lineage_boundary": {
            "provider_snapshot_lineage": "RECOVERED",
            "upstream_source_lineage": "UNKNOWN",
            "official_publisher_as_of": "NOT_EXPOSED",
            "note": (
                "Every row points to an immutable provider response, raw hash, "
                "retrieval timestamp, competition/season, provider team ID and row "
                "index. This does not identify the upstream data feed used by "
                "DataSportsAPI or the official publisher's as-of instant."
            ),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--artifact-id", type=int)
    args = parser.parse_args()

    result = build_standings_record_lineage(
        args.artifact_dir,
        artifact_id=args.artifact_id,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "snapshot_count": result["snapshot_count"],
                "record_count": result["record_count"],
                "unresolved_issue_count": len(result["unresolved_issues"]),
                "network_requests_made": 0,
                "output": str(args.output),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
