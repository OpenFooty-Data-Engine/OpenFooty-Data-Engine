"""Load and validate the versioned source competition catalogue."""

from __future__ import annotations

import tomllib
from pathlib import Path, PurePosixPath
from typing import Any


def load_competitions(path: str | Path) -> dict[str, Any]:
    config_path = Path(path)
    with config_path.open("rb") as handle:
        catalogue = tomllib.load(handle)

    if not catalogue.get("source_id") or not catalogue.get("repository") or not catalogue.get("ref"):
        raise ValueError("Catalogue must declare source_id, repository, and ref")

    entries = catalogue.get("competitions")
    if not isinstance(entries, list) or not entries:
        raise ValueError("Catalogue must contain at least one competition")

    seen_ids: set[str] = set()
    seen_paths: set[str] = set()
    for entry in entries:
        required = ("competition_id", "name", "country", "season_id", "path")
        if any(not entry.get(field) for field in required):
            raise ValueError(f"Competition entry is missing required fields: {required}")
        relative_path = PurePosixPath(entry["path"])
        if relative_path.is_absolute() or ".." in relative_path.parts:
            raise ValueError(f"Unsafe source path: {entry['path']}")
        if entry.get("timezone"):
            from zoneinfo import ZoneInfo

            try:
                ZoneInfo(str(entry["timezone"]))
            except (KeyError, ValueError) as error:
                raise ValueError(
                    f"Invalid IANA timezone for {entry['competition_id']}: {entry['timezone']}"
                ) from error
        if entry["competition_id"] in seen_ids:
            raise ValueError(f"Duplicate competition_id: {entry['competition_id']}")
        if entry["path"] in seen_paths:
            raise ValueError(f"Duplicate source path: {entry['path']}")
        seen_ids.add(entry["competition_id"])
        seen_paths.add(entry["path"])
    return catalogue
