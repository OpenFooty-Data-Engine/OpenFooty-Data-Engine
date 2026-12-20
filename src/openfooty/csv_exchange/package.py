"""Deterministic batch export and hardened package reading."""

from __future__ import annotations

import csv
import io
import json
import os
import re
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import PurePosixPath
from pathlib import Path
from typing import Any, Mapping

from ..completion_queue import canonical_sha256
from .manifest import (
    CONTRACT,
    CONTRACT_VERSION,
    FORBIDDEN_COLUMNS,
    SUBMISSION_MANIFEST_COLUMNS,
    build_manifest,
    readme_text,
    submission_manifest_rows,
)
from .template_factory import (
    EVIDENCE_COLUMNS,
    TEMPLATE_COLUMNS,
    build_evidence_rows,
    build_template_rows,
    clean,
    render_csv,
    unescape_cell,
)

MAX_MEMBER_BYTES = 2_000_000
MAX_TOTAL_BYTES = 8_000_000
MAX_MEMBERS = 20
MAX_ROWS = 5_000

DATASETS = ("fixtures", "results", "team_home_venues", "availability")
RESERVED = {"manifest.json", "README.txt", "submission_manifest.csv", "evidence_bundle.csv"}
ALLOWED_MEMBERS = RESERVED | {f"{dataset}.csv" for dataset in DATASETS}
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_BATCH_ID = re.compile(r"^[A-Za-z0-9_-]{8,64}$")


class PackageError(ValueError):
    """Raised when a batch package is invalid, unsafe or tampered with."""


def _utc(value: str | None) -> str:
    if value is None:
        return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise PackageError("timestamp must be timezone-aware")
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _batch_id(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "-", value).strip("-_")
    cleaned = re.sub(r"-+", "-", cleaned)
    return cleaned or "ANDE-BATCH"


def _requested_rows(items: list[Mapping[str, Any]]) -> list[dict[str, str]]:
    rows: dict[tuple[str, str, str], dict[str, str]] = {}
    for item in items:
        dataset = clean(item.get("dataset"))
        entity_key = clean(item.get("entity_key"))
        field_name = clean(item.get("field_name"))
        if not dataset or not entity_key or not field_name:
            continue
        rows.setdefault((dataset, entity_key, field_name), {
            "dataset": dataset,
            "entity_key": entity_key,
            "field_name": field_name,
            "state": clean(item.get("state")),
            "current_value": clean(item.get("current_value")),
            "home_team_id": clean(item.get("home_team_id")),
            "away_team_id": clean(item.get("away_team_id")),
            "fixture_id": clean(item.get("fixture_id")),
            "team_id": clean(item.get("team_id")),
            "player_id": clean(item.get("player_id")),
            "player_name": clean(item.get("player_name")),
            "importance": clean(item.get("importance")),
            "starting_xi": clean(item.get("starting_xi")),
            "goalkeeper": clean(item.get("goalkeeper")),
            "reason": clean(item.get("reason")),
        })
    return [rows[key] for key in sorted(rows)]


def export_batch(
    queue: Mapping[str, Any],
    output_dir: str | Path,
    *,
    batch_id: str | None = None,
    competition_id: str = "",
    season_id: str = "",
    created_at_utc: str | None = None,
    max_items: int | None = None,
) -> dict[str, Any]:
    """Export an empty, versioned research package from a completion queue."""
    if not isinstance(queue, Mapping) or not isinstance(queue.get("items"), list):
        raise PackageError("completion queue must contain an items list")
    items = [item for item in queue["items"] if isinstance(item, Mapping)]
    if max_items is not None:
        items = items[:max_items]
    items = [
        item for item in items
        if clean(item.get("dataset")) in DATASETS
    ]
    grouped: dict[str, list[dict[str, str]]] = {}
    for dataset in DATASETS:
        rows = build_template_rows(
            [item for item in items if clean(item.get("dataset")) == dataset]
        )
        if rows:
            grouped[dataset] = rows
    template_rows = [row for dataset in sorted(grouped) for row in grouped[dataset]]
    evidence_rows = build_evidence_rows(items)
    if not template_rows:
        raise PackageError("completion queue has no exportable items")

    requested = _requested_rows(items)

    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    digest = canonical_sha256({"requested": requested, "evidence": evidence_rows})[:12]
    generated = _utc(created_at_utc)
    if batch_id is None:
        parts = [part for part in (competition_id, season_id, digest) if part]
        batch_id = _batch_id("ANDE-" + "-".join(parts))
    if not _BATCH_ID.fullmatch(batch_id):
        raise PackageError("batch_id must be 8-64 characters of letters, digits, '-' or '_'")

    files = []
    for dataset in sorted(grouped):
        text = render_csv(TEMPLATE_COLUMNS, grouped[dataset])
        files.append({
            "name": f"{dataset}.csv",
            "sha256": canonical_sha256(text),
            "rows": len(grouped[dataset]),
        })
    evidence_text = render_csv(EVIDENCE_COLUMNS, evidence_rows)
    manifest = build_manifest(
        batch_id=batch_id,
        competition_id=competition_id,
        season_id=season_id,
        perimeters=sorted(grouped),
        files=files,
        evidence_bundle_sha256=canonical_sha256(evidence_rows),
        requested=requested,
        created_at_utc=generated,
    )

    temp = directory / f".{batch_id}.tmp"
    if temp.exists():
        shutil.rmtree(temp)
    temp.mkdir(parents=True)
    try:
        (temp / "manifest.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        (temp / "README.txt").write_text(readme_text(manifest), encoding="utf-8")
        (temp / "submission_manifest.csv").write_text(
            render_csv(SUBMISSION_MANIFEST_COLUMNS, submission_manifest_rows(manifest)),
            encoding="utf-8", newline="",
        )
        (temp / "evidence_bundle.csv").write_text(evidence_text, encoding="utf-8", newline="")
        for dataset in sorted(grouped):
            (temp / f"{dataset}.csv").write_text(
                render_csv(TEMPLATE_COLUMNS, grouped[dataset]), encoding="utf-8", newline="",
            )

        members = ["manifest.json", "README.txt", "submission_manifest.csv", "evidence_bundle.csv"]
        members += [f"{dataset}.csv" for dataset in sorted(grouped)]
        target = directory / f"{batch_id}.zip"
        staged = directory / f".{batch_id}.zip.tmp"
        with zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for name in members:
                info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                archive.writestr(info, (temp / name).read_bytes())
        if target.exists():
            if target.read_bytes() != staged.read_bytes():
                raise FileExistsError(f"Refusing to overwrite a different batch package: {target}")
            staged.unlink()
        else:
            os.replace(staged, target)
    finally:
        shutil.rmtree(temp, ignore_errors=True)

    return {
        "status": "EXPORTED",
        "batch_id": batch_id,
        "package": str(directory / f"{batch_id}.zip"),
        "rows": len(template_rows),
        "evidence_rows": len(evidence_rows),
        "manifest": manifest,
    }


def _validate_manifest(manifest: Mapping[str, Any]) -> None:
    if manifest.get("contract") != CONTRACT:
        raise PackageError("unknown batch contract")
    if manifest.get("contract_version") != CONTRACT_VERSION:
        raise PackageError("unsupported batch contract version")
    if manifest.get("allow_new_records") is not False or manifest.get("allow_updates") is not False:
        raise PackageError("batch must forbid new records and direct updates")
    batch_id = clean(manifest.get("batch_id"))
    if not _BATCH_ID.fullmatch(batch_id):
        raise PackageError("invalid batch_id")
    submission = manifest.get("submission")
    if not isinstance(submission, Mapping):
        raise PackageError("missing submission block")
    if list(submission.get("allowed_columns") or []) != list(TEMPLATE_COLUMNS):
        raise PackageError("submission allowed_columns do not match the contract")
    if list(submission.get("forbidden_columns") or []) != list(FORBIDDEN_COLUMNS):
        raise PackageError("submission forbidden_columns do not match the contract")
    digest = clean(manifest.get("evidence_bundle_sha256"))
    if not _SHA256.fullmatch(digest):
        raise PackageError("invalid evidence bundle digest")
    files = manifest.get("files")
    if not isinstance(files, list) or not files:
        raise PackageError("manifest must list at least one dataset file")
    for entry in files:
        if not isinstance(entry, Mapping):
            raise PackageError("invalid manifest file entry")
        name = clean(entry.get("name"))
        if name not in {f"{dataset}.csv" for dataset in DATASETS}:
            raise PackageError(f"unexpected dataset file {name!r}")
        if not _SHA256.fullmatch(clean(entry.get("sha256"))):
            raise PackageError(f"invalid template hash for {name}")
        if not isinstance(entry.get("rows"), int) or entry["rows"] < 0:
            raise PackageError(f"invalid row count for {name}")
    requested = manifest.get("requested")
    if not isinstance(requested, list) or not requested:
        raise PackageError("manifest must list requested rows")
    for entry in requested:
        if not isinstance(entry, Mapping):
            raise PackageError("invalid requested row")
        if clean(entry.get("dataset")) not in DATASETS:
            raise PackageError("requested row has an unsupported dataset")


def _decode(archive: zipfile.ZipFile, name: str) -> str:
    try:
        return archive.read(name).decode("utf-8")
    except UnicodeDecodeError as error:
        raise PackageError(f"{name} is not UTF-8 text") from error


def _validate_submission_manifest(text: str, manifest: Mapping[str, Any]) -> None:
    reader = csv.DictReader(io.StringIO(text))
    if tuple(reader.fieldnames or ()) != SUBMISSION_MANIFEST_COLUMNS:
        raise PackageError("submission_manifest.csv does not match the contract columns")
    expected = {clean(entry.get("name")) for entry in manifest["files"]}
    for row in reader:
        batch_id = clean(row.get("batch_id"))
        if batch_id and batch_id != clean(manifest.get("batch_id")):
            raise PackageError("submission manifest batch_id does not match the package")
        file_name = clean(row.get("file_name"))
        if file_name and file_name not in expected:
            raise PackageError("submission manifest references an unexpected file")


def _parse_evidence(text: str) -> list[dict[str, str]]:
    reader = csv.DictReader(io.StringIO(text))
    if tuple(reader.fieldnames or ()) != EVIDENCE_COLUMNS:
        raise PackageError("evidence_bundle.csv does not match the contract columns")
    rows = []
    for raw in reader:
        rows.append({column: unescape_cell(raw.get(column, "")) for column in EVIDENCE_COLUMNS})
    return rows


def _parse_dataset(text: str, name: str) -> list[dict[str, str]]:
    reader = csv.DictReader(io.StringIO(text))
    fields = tuple(reader.fieldnames or ())
    if len(fields) != len(TEMPLATE_COLUMNS) or set(fields) != set(TEMPLATE_COLUMNS):
        raise PackageError(f"{name} columns were changed or extended")
    rows = []
    for raw in reader:
        rows.append({column: unescape_cell(raw.get(column, "")) for column in TEMPLATE_COLUMNS})
        if len(rows) > MAX_ROWS:
            raise PackageError(f"{name} exceeds the row limit")
    return rows


def read_package(path: str | Path) -> dict[str, Any]:
    """Read and validate a package without extracting to disk."""
    try:
        archive = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError) as error:
        raise PackageError("package is not a readable ZIP archive") from error
    with archive:
        infos = archive.infolist()
        if len(infos) > MAX_MEMBERS:
            raise PackageError("package has too many members")
        names: list[str] = []
        total = 0
        for info in infos:
            name = info.filename
            parts = PurePosixPath(name).parts
            if (
                not name
                or name.endswith("/")
                or "\\" in name
                or name.startswith("/")
                or ".." in parts
                or any(part in {"", "."} for part in parts)
            ):
                raise PackageError(f"unsafe package member {name!r}")
            if name not in ALLOWED_MEMBERS:
                raise PackageError(f"unexpected package member {name!r}")
            if info.file_size > MAX_MEMBER_BYTES:
                raise PackageError(f"package member {name!r} is too large")
            total += info.file_size
            if total > MAX_TOTAL_BYTES:
                raise PackageError("package is too large")
            names.append(name)
        if len(set(names)) != len(names):
            raise PackageError("package contains duplicate members")
        if not RESERVED.issubset(names):
            raise PackageError("package is missing required contract files")
        files = {name: _decode(archive, name) for name in names}

    try:
        manifest = json.loads(files["manifest.json"])
    except (KeyError, ValueError) as error:
        raise PackageError("manifest.json is missing or invalid") from error
    if not isinstance(manifest, Mapping):
        raise PackageError("manifest.json must be an object")
    _validate_manifest(manifest)
    _validate_submission_manifest(files["submission_manifest.csv"], manifest)

    listed = {clean(entry.get("name")) for entry in manifest["files"]}
    if not listed.issubset(names):
        raise PackageError("manifest lists a dataset file that is not present")

    evidence = _parse_evidence(files["evidence_bundle.csv"])
    if canonical_sha256(evidence) != clean(manifest.get("evidence_bundle_sha256")):
        raise PackageError("evidence bundle does not match the manifest digest")

    datasets = {}
    for entry in manifest["files"]:
        name = clean(entry.get("name"))
        datasets[name] = _parse_dataset(files[name], name)
        if len(datasets[name]) > int(entry.get("rows") or 0):
            raise PackageError(f"{name} has more rows than the batch requested")

    fingerprint = canonical_sha256({
        "batch_id": manifest.get("batch_id"),
        "manifest": manifest,
        "files": {name: canonical_sha256(files[name]) for name in sorted(files)},
    })
    return {
        "manifest": manifest,
        "files": files,
        "datasets": datasets,
        "evidence": evidence,
        "fingerprint": fingerprint,
    }
