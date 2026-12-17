"""Load the multi-repository candidate catalogue for Football.TXT sources."""

from __future__ import annotations

import tomllib
from pathlib import Path

from .adapters.openfootball_text_git import OpenFootballTextGitSource


def load_text_competitions(path: str | Path) -> dict:
    with Path(path).open("rb") as handle:
        catalogue = tomllib.load(handle)

    if catalogue.get("source_family_id") != "openfootball":
        raise ValueError("Football.TXT catalogue must identify the openfootball source family")
    if catalogue.get("source_id") != "openfootball_football_txt":
        raise ValueError("Unexpected Football.TXT source_id")
    if not catalogue.get("ref"):
        raise ValueError("Football.TXT catalogue must declare a Git ref")

    if not isinstance(catalogue.get("freshness_max_age_days"), int) or catalogue["freshness_max_age_days"] < 1:
        raise ValueError("freshness_max_age_days must be a positive integer")

    entries = catalogue.get("competitions")
    if not isinstance(entries, list) or not entries:
        raise ValueError("Football.TXT catalogue must contain competitions")

    seen_ids: set[str] = set()
    seen_paths: set[tuple[str, str]] = set()
    for entry in entries:
        required = (
            "competition_id", "name", "country", "season_id", "season_start_year",
            "repository", "path", "licence", "status", "expected_match_count",
        )
        if any(entry.get(field) in (None, "") for field in required):
            raise ValueError(f"Football.TXT entry missing required fields: {required}")
        OpenFootballTextGitSource.validate_repository(entry["repository"])
        OpenFootballTextGitSource.validate_path(entry["path"])
        # Licence metadata is retained as provenance under ADP-08. It is not a
        # collection or downstream-use veto for publicly accessible entries.
        if entry["status"] != "candidate":
            raise ValueError("New Football.TXT entries must remain candidate until qualified")
        if not isinstance(entry["season_start_year"], int):
            raise ValueError("season_start_year must be an integer")
        if not isinstance(entry["expected_match_count"], int) or entry["expected_match_count"] < 1:
            raise ValueError("expected_match_count must be a positive integer")
        if entry["competition_id"] in seen_ids:
            raise ValueError(f"Duplicate competition_id: {entry['competition_id']}")
        source_path = (entry["repository"], entry["path"])
        if source_path in seen_paths:
            raise ValueError(f"Duplicate repository path: {source_path}")
        seen_ids.add(entry["competition_id"])
        seen_paths.add(source_path)

    return catalogue
