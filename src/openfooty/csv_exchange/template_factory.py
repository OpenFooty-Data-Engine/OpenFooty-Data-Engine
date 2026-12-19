"""Empty CSV templates and the engine evidence bundle for an ANDE batch."""

from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Any, Iterable, Mapping

TEMPLATE_COLUMNS = (
    "entity_key",
    "field_name",
    "proposed_value",
    "evidence_id",
    "abstain_reason",
    "notes",
)

EVIDENCE_COLUMNS = (
    "evidence_id",
    "dataset",
    "entity_key",
    "field_name",
    "source_id",
    "source_name",
    "url",
    "quote",
    "retrieved_at_utc",
)

# Cells that a spreadsheet may execute. Escaping is reversible so evidence
# quotes survive the round trip and still match the original page text.
_FORMULA_PREFIX = ("=", "+", "-", "@", "\t", "\r")


def clean(value: object) -> str:
    return str(value or "").strip()


def escape_cell(value: object) -> str:
    text = str(value)
    return "'" + text if text[:1] in _FORMULA_PREFIX else text


def unescape_cell(value: object) -> str:
    text = str(value)
    if text[:1] == "'" and text[1:2] in _FORMULA_PREFIX:
        return text[1:]
    return text


def formula_unsafe(value: str) -> bool:
    if value[:1] in {"=", "+", "@", "\t", "\r"}:
        return True
    return value[:1] == "-" and not value[1:].replace(".", "", 1).isdigit()


def build_template_rows(items: Iterable[Mapping[str, Any]]) -> list[dict[str, str]]:
    rows: dict[tuple[str, str, str], dict[str, str]] = {}
    for item in items:
        dataset = clean(item.get("dataset"))
        entity_key = clean(item.get("entity_key"))
        field_name = clean(item.get("field_name"))
        if not dataset or not entity_key or not field_name:
            continue
        rows.setdefault((dataset, entity_key, field_name), {
            "entity_key": entity_key,
            "field_name": field_name,
            "proposed_value": "",
            "evidence_id": "",
            "abstain_reason": "",
            "notes": "",
        })
    return [rows[key] for key in sorted(rows)]


def build_evidence_rows(items: Iterable[Mapping[str, Any]]) -> list[dict[str, str]]:
    rows: dict[tuple[str, str, str, str], dict[str, str]] = {}
    for item in items:
        dataset = clean(item.get("dataset"))
        entity_key = clean(item.get("entity_key"))
        field_name = clean(item.get("field_name"))
        for evidence in item.get("evidence") or []:
            if not isinstance(evidence, Mapping):
                continue
            evidence_id = clean(evidence.get("evidence_id"))
            url = clean(evidence.get("url"))
            quote = clean(evidence.get("quote"))
            if not dataset or not entity_key or not field_name or not evidence_id or not url or not quote:
                continue
            rows.setdefault((dataset, entity_key, field_name, evidence_id), {
                "evidence_id": evidence_id,
                "dataset": dataset,
                "entity_key": entity_key,
                "field_name": field_name,
                "source_id": clean(evidence.get("source_id")),
                "source_name": clean(evidence.get("source_name")),
                "url": url,
                "quote": quote,
                "retrieved_at_utc": clean(evidence.get("retrieved_at_utc")),
            })
    return [rows[key] for key in sorted(rows)]


def render_csv(columns: Iterable[str], rows: Iterable[Mapping[str, Any]]) -> str:
    columns = list(columns)
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(columns)
    for row in rows:
        writer.writerow([escape_cell(row.get(column, "")) for column in columns])
    return stream.getvalue()


def write_csv(path: str | Path, columns: Iterable[str], rows: Iterable[Mapping[str, Any]]) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_csv(columns, rows), encoding="utf-8", newline="")
    return target
