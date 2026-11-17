"""Safe, deterministic CSV persistence with atomic replacement."""

from __future__ import annotations

import csv
import hashlib
import os
import tempfile
from collections.abc import Iterable, Mapping
from pathlib import Path

from .schemas import SCHEMAS


class CsvStore:
    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def path_for(self, dataset: str) -> Path:
        if dataset not in SCHEMAS:
            raise ValueError(f"Unknown dataset: {dataset}")
        return self.root / f"{dataset}.csv"

    @staticmethod
    def record_hash(record: Mapping[str, object], columns: tuple[str, ...]) -> str:
        stable = "|".join(str(record.get(column, "") or "") for column in columns)
        return hashlib.sha256(stable.encode("utf-8")).hexdigest()

    def read(self, dataset: str) -> list[dict[str, str]]:
        path = self.path_for(dataset)
        if not path.exists():
            return []
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            expected = list(SCHEMAS[dataset])
            if reader.fieldnames != expected:
                raise ValueError(
                    f"Invalid header in {path}: expected {expected}, got {reader.fieldnames}"
                )
            return list(reader)

    def write(self, dataset: str, records: Iterable[Mapping[str, object]]) -> int:
        """Atomically replace a dataset; duplicate record hashes are discarded."""
        path = self.path_for(dataset)
        columns = SCHEMAS[dataset]
        unique: dict[str, dict[str, str]] = {}
        for record in records:
            row = {
                column: str(record.get(column, "") if record.get(column) is not None else "")
                for column in columns
            }
            if "record_hash" in columns and not row["record_hash"]:
                row["record_hash"] = self.record_hash(row, columns[:-1])
            key = row.get("record_hash") or self.record_hash(row, columns)
            unique[key] = row

        fd, temporary_name = tempfile.mkstemp(
            prefix=f".{path.name}.", suffix=".tmp", dir=self.root
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
                writer.writeheader()
                writer.writerows(unique.values())
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary_name, path)
        except Exception:
            try:
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass
            raise
        return len(unique)

    def append(self, dataset: str, records: Iterable[Mapping[str, object]]) -> int:
        """Append observations without discarding prior rows; identical rows are deduplicated."""
        return self.write(dataset, [*self.read(dataset), *records])

    def upsert(
        self,
        dataset: str,
        records: Iterable[Mapping[str, object]],
        key_fields: tuple[str, ...],
    ) -> int:
        """Merge current-state rows by a declared natural key, then atomically write."""
        merged = {
            tuple(row.get(field, "") for field in key_fields): row
            for row in self.read(dataset)
        }
        for record in records:
            key = tuple(str(record.get(field, "") or "") for field in key_fields)
            if any(not part for part in key):
                raise ValueError(f"Missing natural key field(s) {key_fields} for {dataset}")
            updated = {**merged.get(key, {}), **record}
            if "record_hash" in SCHEMAS[dataset]:
                updated.pop("record_hash", None)
            merged[key] = updated
        return self.write(dataset, merged.values())
