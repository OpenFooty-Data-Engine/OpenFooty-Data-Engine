#!/usr/bin/env python3
"""Integrity and structural checks for the pinned 11footy release archive."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path

EXPECTED_SHA256 = "1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f"
EXPECTED_SIZE = 33_832_010


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect_csv(archive: zipfile.ZipFile, member: str) -> dict:
    row_count = 0
    blank_cells = Counter()
    duplicate_rows = 0
    seen_rows: set[str] = set()
    headers: list[str] = []
    date_ranges: dict[str, dict[str, str | None]] = {}

    with archive.open(member, "r") as binary_stream:
        import io

        text_stream = io.TextIOWrapper(binary_stream, encoding="utf-8-sig", newline="")
        reader = csv.DictReader(text_stream)
        headers = reader.fieldnames or []
        if not headers:
            raise ValueError(f"{member}: CSV has no header row")

        for row in reader:
            row_count += 1
            normalized = tuple((row.get(key) or "").strip() for key in headers)
            for key, value in zip(headers, normalized):
                if not value:
                    blank_cells[key] += 1

            row_hash = hashlib.sha256(
                json.dumps(normalized, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            ).hexdigest()
            if row_hash in seen_rows:
                duplicate_rows += 1
            else:
                seen_rows.add(row_hash)

            for key, value in zip(headers, normalized):
                lowered = key.lower()
                if not value or not any(token in lowered for token in ("date", "time", "kickoff", "_at", "_on", "until")):
                    continue
                parsed = None
                candidate = value.strip().replace("Z", "+00:00")
                try:
                    parsed = datetime.fromisoformat(candidate)
                except ValueError:
                    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y"):
                        try:
                            parsed = datetime.strptime(value.strip(), fmt)
                            break
                        except ValueError:
                            pass
                if parsed is not None:
                    iso_value = parsed.isoformat()
                    bounds = date_ranges.setdefault(key, {"min": iso_value, "max": iso_value})
                    bounds["min"] = min(bounds["min"], iso_value)
                    bounds["max"] = max(bounds["max"], iso_value)

    return {
        "member": member,
        "headers": headers,
        "row_count": row_count,
        "blank_cells_by_column": dict(blank_cells),
        "duplicate_rows": duplicate_rows,
        "parsed_date_ranges": date_ranges,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("--report-json", type=Path, required=True)
    parser.add_argument("--report-md", type=Path, required=True)
    args = parser.parse_args()

    archive_path = args.archive
    actual_size = archive_path.stat().st_size
    actual_hash = sha256_file(archive_path)
    size_ok = actual_size == EXPECTED_SIZE
    hash_ok = actual_hash == EXPECTED_SHA256

    report = {
        "dataset": "11footy England Premier League",
        "release_tag": "11footy-2026-11-10",
        "archive": archive_path.name,
        "retrieved_utc": datetime.now().astimezone().isoformat(),
        "expected_size_bytes": EXPECTED_SIZE,
        "actual_size_bytes": actual_size,
        "size_matches_expected": size_ok,
        "expected_sha256": EXPECTED_SHA256,
        "actual_sha256": actual_hash,
        "sha256_matches_expected": hash_ok,
        "zip_integrity": "NOT_CHECKED",
        "csv_files": [],
        "empty_csv_members": [],
        "qualification_status": "FAILED",
        "failure_reasons": [],
    }

    if not size_ok:
        report["failure_reasons"].append("Archive byte size differs from the published expected size.")
    if not hash_ok:
        report["failure_reasons"].append("SHA-256 differs from the pinned release checksum.")

    try:
        with zipfile.ZipFile(archive_path) as archive:
            bad_member = archive.testzip()
            report["zip_integrity"] = "PASS" if bad_member is None else f"FAIL: {bad_member}"
            report["zip_members"] = [
                {"name": item.filename, "uncompressed_bytes": item.file_size}
                for item in archive.infolist()
            ]
            if bad_member is not None:
                report["failure_reasons"].append(f"ZIP CRC failure in member: {bad_member}")
            csv_members = [
                item.filename for item in archive.infolist()
                if item.filename.lower().endswith(".csv") and not item.is_dir()
            ]
            if not csv_members:
                report["failure_reasons"].append("No CSV members found in the ZIP archive.")
            for member in csv_members:
                item = inspect_csv(archive, member)
                report["csv_files"].append(item)
                if item["row_count"] == 0:
                    report["empty_csv_members"].append(member)
    except (zipfile.BadZipFile, OSError, UnicodeError, csv.Error, ValueError) as exc:
        report["zip_integrity"] = f"FAIL: {type(exc).__name__}: {exc}"
        report["failure_reasons"].append(f"Archive inspection failed: {type(exc).__name__}: {exc}")

    if (
        size_ok
        and hash_ok
        and report["zip_integrity"] == "PASS"
        and report["csv_files"]
        and all(item["headers"] for item in report["csv_files"])
    ):
        report["qualification_status"] = "INTEGRITY_AND_STRUCTURE_PASS"

    args.report_json.parent.mkdir(parents=True, exist_ok=True)
    args.report_md.parent.mkdir(parents=True, exist_ok=True)
    args.report_json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        "# 11footy archive verification",
        "",
        f"- Status: **{report['qualification_status']}**",
        f"- Release: `{report['release_tag']}`",
        f"- Archive: `{report['archive']}`",
        f"- Size: {actual_size:,} bytes (expected {EXPECTED_SIZE:,}; match: {size_ok})",
        f"- SHA-256: `{actual_hash}`",
        f"- SHA-256 match: {hash_ok}",
        f"- ZIP integrity: {report['zip_integrity']}",
        "",
        f"- Header-only CSV tables (reported, not treated as corruption): {', '.join(report['empty_csv_members']) or 'None'}",
        "",
        "## CSV inspection",
        "",
    ]
    for item in report["csv_files"]:
        lines.extend([
            f"### `{item['member']}`",
            f"- Rows: {item['row_count']:,}",
            f"- Columns ({len(item['headers'])}): {', '.join(item['headers'])}",
            f"- Exact duplicate rows: {item['duplicate_rows']:,}",
            f"- Blank cells by column: `{json.dumps(item['blank_cells_by_column'], ensure_ascii=False)}`",
            f"- Parsed date ranges: `{json.dumps(item['parsed_date_ranges'], ensure_ascii=False)}`",
            "",
        ])
    if report["failure_reasons"]:
        lines.extend(["## Failure reasons", ""] + [f"- {reason}" for reason in report["failure_reasons"]])
    lines.extend([
        "",
        "> This workflow verifies the downloaded release bytes and performs structural inspection. It does not authenticate the publisher's signing-key identity or resolve upstream licensing/redistribution questions.",
        "",
    ])
    args.report_md.write_text("\n".join(lines), encoding="utf-8")

    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["qualification_status"] == "INTEGRITY_AND_STRUCTURE_PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
