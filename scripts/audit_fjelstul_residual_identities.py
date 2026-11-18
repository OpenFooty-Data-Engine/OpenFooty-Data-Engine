#!/usr/bin/env python3
"""Read-only aggregate classification of unresolved Fjelstul team aliases.

No match rows, team names, scores, or reconstructed dates are written to output.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import pathlib
import re
import unicodedata
import urllib.request
from collections import Counter
from datetime import datetime, timezone

COMMIT = "ff3c37698065476e1852243685da6b756a580b9f"
MATCHES_URL = f"https://raw.githubusercontent.com/jfjelstul/englishfootball/{COMMIT}/data-csv/matches.csv"
ALIASES_URL = "https://raw.githubusercontent.com/seanelvidge/England-football-results/main/EnglishTeamNamePeriods.csv"
OUT = pathlib.Path(os.environ.get("REPORT_DIR", "qualification-evidence")) / "fjelstul_residual_identity_diagnostics.json"
PARSER_VERSION = "fjelstul-residual-identity-v1.0.0"


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "OpenFooty-ReadOnly-Audit/1.0"})
    with urllib.request.urlopen(request, timeout=180) as response:
        return response.read()


def normalize(value: object) -> str:
    value = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode("ascii").lower()
    return " ".join(re.findall(r"[a-z0-9]+", value))


def year_of(value: object) -> int | None:
    match = re.search(r"(18|19|20)\d{2}", str(value or ""))
    return int(match.group()) if match else None


def classify_side(name: str, season: int | None, aliases: dict[str, list[dict]]) -> str:
    if season is None:
        return "season_evidence_missing"
    rows = aliases.get(name, [])
    if not rows:
        return "missing_alias"
    if all(row["start"] is None for row in rows):
        return "absent_or_invalid_start_boundary"
    active = [row for row in rows if row["start"] is not None and row["start"] <= season and (row["end"] is None or season <= row["end"])]
    active_teams = {row["team"] for row in active}
    if len(active_teams) > 1:
        return "multiple_club_identities"
    if len(active) > 1:
        return "overlapping_name_periods"
    if not active:
        if any(row["end"] is None for row in rows):
            return "absent_or_invalid_end_boundary"
        return "season_outside_published_alias_period"
    return "resolved_by_published_alias"


def build_report(matches: list[dict], alias_rows: list[dict], provenance: dict) -> dict:
    aliases: dict[str, list[dict]] = {}
    alias_counters = Counter()
    for row in alias_rows:
        name, team = normalize(row.get("Name")), normalize(row.get("Team"))
        if not name or not team:
            alias_counters["rows_missing_name_or_team"] += 1
            continue
        start, end = year_of(row.get("StartDate")), year_of(row.get("EndDate"))
        if start is None:
            alias_counters["rows_missing_start_year"] += 1
        if row.get("EndDate") and end is None:
            alias_counters["rows_invalid_end_year"] += 1
        if not row.get("EndDate"):
            alias_counters["rows_open_ended"] += 1
        aliases.setdefault(name, []).append({"team": team, "start": start, "end": end})

    # Exact unique-key bridge only. This does not treat the Sean source as ground truth.
    bridge = set()
    for row in matches:
        season = year_of(row.get("season"))
        home, away = normalize(row.get("home_team_name")), normalize(row.get("away_team_name"))
        try:
            hg, ag = int(row.get("home_team_score")), int(row.get("away_team_score"))
        except (TypeError, ValueError):
            continue
        if season and home and away:
            bridge.add((season, home, away, hg, ag))

    unresolved_occurrences = Counter()
    unresolved_unique_sides = Counter()
    resolved_sides = 0
    missing_key_rows = 0
    unresolved_side_keys = set()
    fixture_rows_examined = 0
    for row in matches:
        fixture_rows_examined += 1
        season = year_of(row.get("season"))
        home, away = normalize(row.get("home_team_name")), normalize(row.get("away_team_name"))
        try:
            hg, ag = int(row.get("home_team_score")), int(row.get("away_team_score"))
        except (TypeError, ValueError):
            missing_key_rows += 1
            continue
        if not home or not away:
            missing_key_rows += 1
            continue
        if season and (season, home, away, hg, ag) in bridge:
            continue
        for side in (home, away):
            category = classify_side(side, season, aliases)
            if category == "resolved_by_published_alias":
                resolved_sides += 1
                continue
            unresolved_occurrences[category] += 1
            unresolved_side_keys.add((season, side, category))
            unresolved_unique_sides[category] += 1

    # Unique side denominator is computed from a set so repeated fixtures do not inflate it.
    unique_counts = Counter(category for _, _, category in unresolved_side_keys)
    category_keys = (
        "missing_alias",
        "absent_or_invalid_start_boundary",
        "absent_or_invalid_end_boundary",
        "overlapping_name_periods",
        "multiple_club_identities",
        "season_evidence_missing",
        "season_outside_published_alias_period",
    )
    return {
        "schema_version": "1.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "parser_version": PARSER_VERSION,
        "mode": "read_only_aggregate_only",
        "production_writes": False,
        "canonical_ingestion": False,
        "training": False,
        "prediction_ready_credit": False,
        "raw_match_rows_written": False,
        "team_names_written": False,
        "scores_written": False,
        "match_dates_written": False,
        "provenance": provenance,
        "denominators": {
            "fjelstul_match_rows_examined": fixture_rows_examined,
            "unresolved_team_side_occurrences": sum(unresolved_occurrences.values()),
            "unresolved_unique_season_name_sides": len(unresolved_side_keys),
            "resolved_by_published_alias_side_occurrences": resolved_sides,
            "rows_missing_required_key_fields": missing_key_rows,
        },
        "unresolved_occurrence_counts_by_primary_cause": {key: unresolved_occurrences[key] for key in category_keys},
        "unresolved_unique_side_counts_by_primary_cause": {key: unique_counts[key] for key in category_keys},
        "alias_table_diagnostics": dict(alias_counters),
        "chronology": {
            "status": "not_testable_from_pinned_matches_csv",
            "reason": "The pinned Fjelstul matches.csv has no individual match-date field; season-year overlap is not exact-date chronology.",
        },
        "limitations": [
            "Sean Elvidge name-period mappings are a secondary mapping aid from the same repository as the comparison bridge, not independent validation.",
            "Open-ended alias periods are treated as open-ended, not as proof of a missing end date.",
            "Overlapping periods and multiple club identities remain unresolved; no alias is guessed.",
            "Counts classify causes for triage only and do not adjudicate fixture identity or score accuracy.",
            "The Sean licence covers only rights held in original contributions; third-party upstream rights remain uncleared.",
        ],
        "decision": "research_only_hold_pending_independent_dated_reference_and_upstream_rights_review",
    }


def main() -> None:
    matches_raw, aliases_raw = fetch(MATCHES_URL), fetch(ALIASES_URL)
    matches = list(csv.DictReader(matches_raw.decode("utf-8-sig").splitlines()))
    aliases = list(csv.DictReader(aliases_raw.decode("utf-8-sig").splitlines()))
    report = build_report(matches, aliases, {
        "fjelstul_repository": "https://github.com/jfjelstul/englishfootball",
        "fjelstul_commit": COMMIT,
        "fjelstul_matches_sha256": hashlib.sha256(matches_raw).hexdigest(),
        "alias_reference": ALIASES_URL,
        "alias_reference_sha256": hashlib.sha256(aliases_raw).hexdigest(),
    })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"denominators": report["denominators"], "causes": report["unresolved_unique_side_counts_by_primary_cause"], "decision": report["decision"]}, indent=2))


if __name__ == "__main__":
    main()
