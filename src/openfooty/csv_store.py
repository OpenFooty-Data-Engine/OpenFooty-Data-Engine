"""Safe, deterministic CSV persistence with recoverable multi-dataset transactions."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import shutil
import tempfile
import uuid
from collections.abc import Iterable, Mapping
from pathlib import Path

from .schemas import SCHEMAS

# Headers a previous schema version wrote for a dataset that still exists.
# Each entry lists the columns that version did not persist; the reader widens
# the file in place with empty values, which is the same "unknown" state the
# completion machinery exists to fill. A header that is not one of these exact
# legacy shapes is still a hard error, so drift cannot pass silently.
_LEGACY_HEADERS: dict[str, tuple[tuple[str, ...], ...]] = {
    # Schema v5 did not persist model_feature_kickoff_utc.
    "model_feature_match_observations": (("model_feature_kickoff_utc",),),
    # The venue columns were added after the canonical snapshots of
    # 2026-12-19; every producer before that wrote the shorter header.
    "fixtures": (
        (
            "venue_id", "venue_name", "venue_classification",
            "venue_owner_team_id", "is_neutral_venue", "venue_source_id",
            "venue_verification_status",
        ),
    ),
}


def legacy_missing_columns(dataset: str, fieldnames: list[str] | None) -> tuple[str, ...] | None:
    """Return the columns a recognised legacy header omits, or None if unknown."""
    if fieldnames is None:
        return None
    for missing in _LEGACY_HEADERS.get(dataset, ()):
        if list(fieldnames) == [column for column in SCHEMAS[dataset] if column not in missing]:
            return missing
    return None


class CsvStore:
    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.transaction_root = self.root / ".transactions"
        self.recover_transactions()

    def path_for(self, dataset: str) -> Path:
        if dataset not in SCHEMAS:
            raise ValueError(f"Unknown dataset: {dataset}")
        return self.root / f"{dataset}.csv"

    @staticmethod
    def record_hash(record: Mapping[str, object], columns: tuple[str, ...]) -> str:
        stable = "|".join(str(record.get(column, "") or "") for column in columns)
        return hashlib.sha256(stable.encode("utf-8")).hexdigest()

    def recover_transactions(self) -> None:
        """Roll back any interrupted, uncommitted multi-file replacement."""
        if not self.transaction_root.exists():
            return
        for transaction in sorted(self.transaction_root.iterdir()):
            if not transaction.is_dir():
                continue
            manifest_path = transaction / "manifest.json"
            if not manifest_path.exists():
                shutil.rmtree(transaction, ignore_errors=True)
                continue
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if manifest.get("state") == "committed":
                shutil.rmtree(transaction, ignore_errors=True)
                continue
            for dataset, existed in manifest["datasets"].items():
                target = self.path_for(dataset)
                backup = transaction / "backup" / f"{dataset}.csv"
                if existed:
                    if not backup.exists():
                        raise RuntimeError(
                            f"Cannot recover transaction {transaction.name}: "
                            f"backup missing for {dataset}"
                        )
                    self._replace_bytes(target, backup.read_bytes())
                else:
                    target.unlink(missing_ok=True)
            shutil.rmtree(transaction, ignore_errors=True)

    @staticmethod
    def _replace_bytes(path: Path, content: bytes) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary_name = tempfile.mkstemp(
            prefix=f".{path.name}.", suffix=".restore", dir=path.parent
        )
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary_name, path)
        except Exception:
            Path(temporary_name).unlink(missing_ok=True)
            raise

    def read(self, dataset: str) -> list[dict[str, str]]:
        self.recover_transactions()
        path = self.path_for(dataset)
        if not path.exists():
            return []
        migration_rows = None
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            expected = list(SCHEMAS[dataset])
            if reader.fieldnames != expected:
                missing = legacy_missing_columns(dataset, reader.fieldnames)
                if missing is None:
                    raise ValueError(
                        f"Invalid header in {path}: expected {expected}, got {reader.fieldnames}"
                    )
                migration_columns = missing
                migration_rows = list(reader)
            else:
                return list(reader)

        # Close the old file before atomically replacing it. This also works
        # on platforms that do not permit replacing an open file.
        for row in migration_rows:
            for column in migration_columns:
                row[column] = ""
            row["record_hash"] = ""
        self.write(dataset, migration_rows)
        return self.read(dataset)

    @staticmethod
    def _serialize_records(
        dataset: str, records: Iterable[Mapping[str, object]]
    ) -> bytes:
        columns = SCHEMAS[dataset]
        unique: dict[str, dict[str, str]] = {}
        for record in records:
            row = {
                column: str(record.get(column, "") if record.get(column) is not None else "")
                for column in columns
            }
            if "record_hash" in columns and not row["record_hash"]:
                row["record_hash"] = CsvStore.record_hash(
                    row, tuple(column for column in columns if column != "record_hash")
                )
            key = row.get("record_hash") or CsvStore.record_hash(row, columns)
            unique[key] = row
        output = io.StringIO(newline="")
        writer = csv.DictWriter(output, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(unique.values())
        return output.getvalue().encode("utf-8")

    def write(self, dataset: str, records: Iterable[Mapping[str, object]]) -> int:
        """Atomically replace one dataset."""
        path = self.path_for(dataset)
        content = self._serialize_records(dataset, records)
        self._replace_bytes(path, content)
        return max(0, sum(1 for _ in content.decode("utf-8").splitlines()) - 1)

    def write_many_atomic(
        self, datasets: Mapping[str, Iterable[Mapping[str, object]]]
    ) -> dict[str, int]:
        """Replace several CSV datasets as one recoverable transaction.

        An interrupted transaction is rolled back on the next store read/open.
        The filesystem does not provide simultaneous visibility of several files
        to concurrent readers; use a transactional database for that guarantee.
        """
        if not datasets:
            raise ValueError("Cannot commit an empty dataset transaction")
        self.recover_transactions()
        serialized = {
            dataset: self._serialize_records(dataset, records)
            for dataset, records in datasets.items()
        }
        transaction_id = uuid.uuid4().hex
        transaction = self.transaction_root / transaction_id
        staged = transaction / "staged"
        backup = transaction / "backup"
        staged.mkdir(parents=True)
        backup.mkdir(parents=True)
        manifest = {
            "transaction_id": transaction_id,
            "state": "prepared",
            "datasets": {},
        }
        counts: dict[str, int] = {}
        try:
            for dataset, content in serialized.items():
                target = self.path_for(dataset)
                staged_path = staged / f"{dataset}.csv"
                self._write_fsynced(staged_path, content)
                existed = target.exists()
                manifest["datasets"][dataset] = existed
                if existed:
                    self._write_fsynced(backup / f"{dataset}.csv", target.read_bytes())
                counts[dataset] = max(
                    0, sum(1 for _ in content.decode("utf-8").splitlines()) - 1
                )
            self._write_manifest(transaction, manifest)
            for dataset in serialized:
                os.replace(staged / f"{dataset}.csv", self.path_for(dataset))
            manifest["state"] = "committed"
            self._write_manifest(transaction, manifest)
        except Exception:
            self.recover_transactions()
            raise
        shutil.rmtree(transaction, ignore_errors=True)
        return counts

    @staticmethod
    def _write_fsynced(path: Path, content: bytes) -> None:
        with path.open("wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())

    @classmethod
    def _write_manifest(cls, transaction: Path, manifest: dict[str, object]) -> None:
        temporary = transaction / "manifest.tmp"
        cls._write_fsynced(
            temporary, (json.dumps(manifest, sort_keys=True) + "\n").encode("utf-8")
        )
        os.replace(temporary, transaction / "manifest.json")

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
