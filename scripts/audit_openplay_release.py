#!/usr/bin/env python3
"""Bounded OpenPlay v0.1.0 release integrity audit.

Downloads only the match index and small metadata tables. It does not retrieve
event, player, lineup, or multiyear bulk data.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

RELEASE_API = "https://api.github.com/repos/nlbair/openplay/releases/tags/data-v0.1.0"
DOWNLOAD_NAMES = (
    "matches.parquet", "coverage.csv", "known_gaps.csv",
    "data_issues.csv", "checksums.json", "SHA256SUMS.txt",
)
EXPECTED = {
    "matches": {"rows": 26547, "in_scope": 26536, "out_of_scope": 11},
    "coverage": {"rows": 165, "in_scope_rows": 119, "matches_played": 26575,
                 "matches_with_events": 26536, "gaps": 39},
    "known_gaps": {"rows": 1606, "in_scope_rows": 39},
    "data_issues": {"rows": 69, "unique_matches": 58,
                    "issue_counts": {"lineup_incomplete": 43,
                                     "score_differs_from_events": 12,
                                     "few_events": 14}},
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_sha256sums(text: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in text.splitlines():
        parts = line.strip().split()
        if len(parts) >= 2 and re.fullmatch(r"[0-9a-fA-F]{64}", parts[0]):
            result[parts[-1].lstrip("*")] = parts[0].lower()
    return result


def truthy(value: Any) -> bool:
    return str(value).strip().lower() in {"true", "1", "yes", "y"}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def integer(row: dict[str, str], key: str) -> int:
    return int(float(row[key]))


def summarize_coverage(rows: list[dict[str, str]]) -> dict[str, Any]:
    scoped = [row for row in rows if truthy(row.get("in_v1_scope", ""))]
    played = sum(integer(row, "matches_played") for row in scoped)
    events = sum(integer(row, "matches_with_events") for row in scoped)
    gaps = sum(integer(row, "gaps") for row in scoped)
    return {
        "rows": len(rows), "in_scope_rows": len(scoped),
        "matches_played": played, "matches_with_events": events, "gaps": gaps,
        "weighted_event_coverage_pct": round(events / played * 100, 3) if played else None,
    }


def summarize_known_gaps(rows: list[dict[str, str]]) -> dict[str, int]:
    return {"rows": len(rows),
            "in_scope_rows": sum(truthy(row.get("in_v1_scope", "")) for row in rows)}


def summarize_data_issues(rows: list[dict[str, str]]) -> dict[str, Any]:
    counts: dict[str, int] = {}
    for row in rows:
        issue = row.get("issue", "")
        counts[issue] = counts.get(issue, 0) + 1
    return {"rows": len(rows),
            "unique_matches": len({row.get("match_id", "") for row in rows}),
            "issue_counts": counts}


def request_bytes(url: str, accept: str = "*/*") -> bytes:
    request = urllib.request.Request(
        url, headers={"User-Agent": "OpenFooty-OpenPlay-Qualification/1.0",
                      "Accept": accept}
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def download_verified(
    name: str,
    asset: dict[str, Any],
    manifest: dict[str, str],
    directory: Path,
    checksums: dict[str, Any] | None = None,
    require_sha256sums: bool = True,
) -> dict[str, Any]:
    api_digest = str(asset.get("digest") or "")
    if not api_digest.startswith("sha256:"):
        raise RuntimeError(f"Missing GitHub API SHA-256 digest for {name}")
    payload = request_bytes(asset["browser_download_url"])
    actual = sha256_bytes(payload)
    if len(payload) != int(asset["size"]):
        raise RuntimeError(
            f"Size mismatch for {name}: downloaded {len(payload)}, API {asset['size']}"
        )
    if actual != api_digest.split(":", 1)[1].lower():
        raise RuntimeError(f"GitHub API digest mismatch for {name}")

    manifest_match = None
    if name != "SHA256SUMS.txt" and require_sha256sums:
        expected = manifest.get(name)
        if expected is None:
            raise RuntimeError(f"{name} is absent from SHA256SUMS.txt")
        if actual != expected:
            raise RuntimeError(f"SHA256SUMS.txt digest mismatch for {name}")
        manifest_match = True

    checksums_json_match = None
    if checksums is not None:
        checksum_entry = checksums.get(name)
        if not isinstance(checksum_entry, dict):
            raise RuntimeError(f"{name} is absent from checksums.json")
        expected_json_digest = str(checksum_entry.get("sha256") or "").lower()
        if not expected_json_digest:
            raise RuntimeError(f"checksums.json has no SHA-256 value for {name}")
        if actual != expected_json_digest:
            raise RuntimeError(f"checksums.json digest mismatch for {name}")
        checksums_json_match = True

    (directory / name).write_bytes(payload)
    return {
        "name": name,
        "size_bytes": len(payload),
        "sha256": actual,
        "github_api_digest_match": True,
        "sha256sums_match": manifest_match,
        "checksums_json_match": checksums_json_match,
    }


def write_reports(report: dict[str, Any], directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "openplay_release_integrity_2026-11-25.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    lines = [
        "# OpenPlay v0.1.0 release integrity audit", "",
        f"- Audit time (UTC): {report['audited_at_utc']}",
        f"- Release tag: {report['release_tag']}",
        f"- Overall pass: {report['overall_pass']}", "",
        "## Download and hash verification", "",
    ]
    for asset in report.get("assets", []):
        lines.append(
            f"- {asset['name']}: {asset['size_bytes']} bytes; SHA-256 {asset['sha256']}; "
            f"GitHub API verified; SHA256SUMS match: {asset['sha256sums_match']}; "
            f"checksums.json match: {asset.get('checksums_json_match')}"
        )
    lines.extend(["", "## Match table scope counts", ""])
    for key, value in report.get("match_counts", {}).items():
        lines.append(f"- {key}: {value}")
    for section in ("coverage", "known_gaps", "data_issues"):
        if section in report:
            lines.extend(["", f"## {section.replace('_', ' ').title()}", ""])
            for key, value in report[section].items():
                lines.append(f"- {key}: {value}")
    if report.get("checks"):
        lines.extend(["", "## Acceptance checks", ""])
        lines.extend(f"- {key}: {value}" for key, value in report["checks"].items())
    if report.get("errors"):
        lines.extend(["", "## Errors", ""])
        lines.extend(f"- {error}" for error in report["errors"])
    lines.extend([
        "", "## Boundary", "",
        "This first-stage audit downloads only the match index and small metadata tables. "
        "It does not download event, player, lineup or multiyear bulk assets. "
        "A pass verifies these files and aggregate metadata only; it does not qualify "
        "OpenPlay for canonical ingestion, model training or prediction.", "",
    ])
    (directory / "openplay_release_integrity_2026-11-25.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )


def run(output_dir: Path) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {
        "schema_version": "openplay-release-integrity-v1",
        "audited_at_utc": datetime.now(timezone.utc).isoformat(),
        "release_tag": "data-v0.1.0",
        "release_url": "https://github.com/nlbair/openplay/releases/tag/data-v0.1.0",
        "assets": [], "errors": [], "overall_pass": False,
    }
    try:
        release = json.loads(request_bytes(RELEASE_API, "application/vnd.github+json"))
        report["release_published_at"] = release.get("published_at")
        report["prerelease"] = release.get("prerelease")
        assets = {item["name"]: item for item in release.get("assets", [])}
        missing = [name for name in DOWNLOAD_NAMES if name not in assets]
        if missing:
            raise RuntimeError("Missing release assets: " + ", ".join(missing))

        sums_asset = assets["SHA256SUMS.txt"]
        sums_bytes = request_bytes(sums_asset["browser_download_url"])
        sums_hash = sha256_bytes(sums_bytes)
        if len(sums_bytes) != int(sums_asset["size"]):
            raise RuntimeError("SHA256SUMS.txt size differs from GitHub release API")
        if sums_hash != sums_asset["digest"].split(":", 1)[1].lower():
            raise RuntimeError("SHA256SUMS.txt digest differs from GitHub release API")
        manifest = parse_sha256sums(sums_bytes.decode("utf-8"))
        (output_dir / "SHA256SUMS.txt").write_bytes(sums_bytes)
        report["assets"].append({
            "name": "SHA256SUMS.txt", "size_bytes": len(sums_bytes),
            "sha256": sums_hash, "github_api_digest_match": True,
            "sha256sums_match": None,
        })

        report["assets"].append(
            download_verified(
                "checksums.json",
                assets["checksums.json"],
                manifest,
                output_dir,
                require_sha256sums=False,
            )
        )
        checksums = json.loads(
            (output_dir / "checksums.json").read_text(encoding="utf-8")
        )
        report["checksums_json_valid"] = (
            isinstance(checksums, dict)
            and all(
                isinstance(value, dict) and isinstance(value.get("sha256"), str)
                for value in checksums.values()
            )
        )
        if not report["checksums_json_valid"]:
            raise RuntimeError("checksums.json has an unexpected schema")

        for name in DOWNLOAD_NAMES:
            if name not in {"SHA256SUMS.txt", "checksums.json"}:
                report["assets"].append(
                    download_verified(
                        name, assets[name], manifest, output_dir, checksums
                    )
                )

        import duckdb
        connection = duckdb.connect(database=":memory:")
        row = connection.execute(
            """
            SELECT COUNT(*), COUNT(DISTINCT match_id),
                   COUNT(*) FILTER (WHERE CAST(in_v1_scope AS BOOLEAN)),
                   COUNT(*) FILTER (WHERE NOT CAST(in_v1_scope AS BOOLEAN))
            FROM read_parquet(?)
            """,
            [(output_dir / "matches.parquet").as_posix()],
        ).fetchone()
        connection.close()
        report["match_counts"] = {
            "total_rows": row[0], "unique_match_ids": row[1],
            "in_scope_rows": row[2], "out_of_scope_rows": row[3],
            "duplicate_match_id_rows": row[0] - row[1],
        }
        report["coverage"] = summarize_coverage(read_csv(output_dir / "coverage.csv"))
        report["known_gaps"] = summarize_known_gaps(read_csv(output_dir / "known_gaps.csv"))
        report["data_issues"] = summarize_data_issues(read_csv(output_dir / "data_issues.csv"))

        checks = {
            "release_is_prerelease": bool(report["prerelease"]),
            "checksums_json_valid": report["checksums_json_valid"],
            "match_rows": report["match_counts"]["total_rows"] == EXPECTED["matches"]["rows"],
            "match_ids_unique": report["match_counts"]["duplicate_match_id_rows"] == 0,
            "match_scope": (
                report["match_counts"]["in_scope_rows"] == EXPECTED["matches"]["in_scope"]
                and report["match_counts"]["out_of_scope_rows"] == EXPECTED["matches"]["out_of_scope"]
            ),
            "coverage_rows": report["coverage"]["rows"] == EXPECTED["coverage"]["rows"],
            "coverage_scope_rows": report["coverage"]["in_scope_rows"] == EXPECTED["coverage"]["in_scope_rows"],
            "coverage_totals": (
                report["coverage"]["matches_played"] == EXPECTED["coverage"]["matches_played"]
                and report["coverage"]["matches_with_events"] == EXPECTED["coverage"]["matches_with_events"]
                and report["coverage"]["gaps"] == EXPECTED["coverage"]["gaps"]
            ),
            "coverage_percentage": report["coverage"]["weighted_event_coverage_pct"] == 99.853,
            "known_gaps": (
                report["known_gaps"]["rows"] == EXPECTED["known_gaps"]["rows"]
                and report["known_gaps"]["in_scope_rows"] == EXPECTED["known_gaps"]["in_scope_rows"]
            ),
            "data_issues": (
                report["data_issues"]["rows"] == EXPECTED["data_issues"]["rows"]
                and report["data_issues"]["unique_matches"] == EXPECTED["data_issues"]["unique_matches"]
                and report["data_issues"]["issue_counts"] == EXPECTED["data_issues"]["issue_counts"]
            ),
        }
        report["checks"] = checks
        report["overall_pass"] = all(checks.values())
        if not report["overall_pass"]:
            report["errors"].append("One or more aggregate checks differ from the published baseline.")
    except Exception as exc:
        report["errors"].append(f"{type(exc).__name__}: {exc}")
        report["overall_pass"] = False
    write_reports(report, output_dir)
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="diagnostics")
    args = parser.parse_args()
    report = run(Path(args.output_dir))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["overall_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
