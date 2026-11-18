#!/usr/bin/env python3
"""Read-only aggregate classification of unresolved Fjelstul team aliases."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import pathlib
import re
import unicodedata
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone

COMMIT = "ff3c37698065476e1852243685da6b756a580b9f"
MATCHES_URL = f"https://raw.githubusercontent.com/jfjelstul/englishfootball/{COMMIT}/data-csv/matches.csv"
SEAN_URL = "https://raw.githubusercontent.com/seanelvidge/England-football-results/main/EnglandLeagueResults.csv"
ALIASES_URL = "https://raw.githubusercontent.com/seanelvidge/England-football-results/main/EnglishTeamNamePeriods.csv"
OUT = pathlib.Path(os.environ.get("REPORT_DIR", "qualification-evidence")) / "fjelstul_residual_identity_diagnostics.json"
PARSER_VERSION = "fjelstul-residual-identity-v1.0.2"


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
    active = [
        row for row in rows
        if row["start"] is not None
        and row["start"] <= season
        and not row["end_invalid"]
        and (row["end"] is None or season <= row["end"])
    ]
    active_teams = {row["team"] for row in active}
    if len(active_teams) > 1:
        return "multiple_club_identities"
    if len(active) > 1:
        return "overlapping_name_periods"
    if not active:
        if any(row["end_invalid"] and row["start"] is not None and row["start"] <= season for row in rows):
            return "absent_or_invalid_end_boundary"
        return "season_outside_published_alias_period"
    return "resolved_by_published_alias"


def build_report(match_rows: list[dict], sean_rows: list[dict], alias_rows: list[dict], provenance: dict) -> dict:
    aliases: dict[str, list[dict]] = defaultdict(list)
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
        aliases[name].append({
            "team": team,
            "start": start,
            "end": end,
            "end_invalid": bool(row.get("EndDate")) and end is None,
        })

    # Match identity and score agreement are separate dimensions.
    sean_score_keys = Counter()
    sean_identity_rows: dict[tuple[int, str, str], list[tuple[int, int, str]]] = defaultdict(list)
    for row in sean_rows:
        season = year_of(row.get("Season"))
        home, away = normalize(row.get("HomeTeam")), normalize(row.get("AwayTeam"))
        try:
            hg, ag = int(row.get("hGoal")), int(row.get("aGoal"))
        except (TypeError, ValueError):
            continue
        if season and home and away:
            sean_score_keys[(season, home, away, hg, ag)] += 1
            sean_identity_rows[(season, home, away)].append((hg, ag, str(row.get("Date") or "")))

    occurrences, unique_side_keys = Counter(), set()
    resolved_occurrences = 0
    missing_key_rows = 0
    exact_unique_score_bridge_rows = 0
    exact_ambiguous_score_key_rows = 0
    unique_identity_candidate_rows = 0
    score_agreement_rows = 0
    score_disagreement_rows = 0
    ambiguous_identity_candidate_rows = 0
    no_identity_candidate_rows = 0

    for row in match_rows:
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
        if season is None:
            no_identity_candidate_rows += 1
            for side in (home, away):
                occurrences["season_evidence_missing"] += 1
                unique_side_keys.add((None, side, "season_evidence_missing"))
            continue

        score_key_count = sean_score_keys[(season, home, away, hg, ag)]
        if score_key_count == 1:
            exact_unique_score_bridge_rows += 1
        elif score_key_count > 1:
            exact_ambiguous_score_key_rows += 1

        identity_candidates = sean_identity_rows.get((season, home, away), [])
        if len(identity_candidates) == 1:
            unique_identity_candidate_rows += 1
            if identity_candidates[0][0:2] == (hg, ag):
                score_agreement_rows += 1
            else:
                score_disagreement_rows += 1
            continue
        if len(identity_candidates) > 1:
            ambiguous_identity_candidate_rows += 1
            for side in (home, away):
                occurrences["ambiguous_reference_identity"] += 1
                unique_side_keys.add((season, side, "ambiguous_reference_identity"))
            continue

        no_identity_candidate_rows += 1
        for side in (home, away):
            cause = classify_side(side, season, aliases)
            if cause == "resolved_by_published_alias":
                resolved_occurrences += 1
                continue
            occurrences[cause] += 1
            unique_side_keys.add((season, side, cause))

    unique_counts = Counter(cause for _, _, cause in unique_side_keys)
    categories = (
        "missing_alias",
        "absent_or_invalid_start_boundary",
        "absent_or_invalid_end_boundary",
        "overlapping_name_periods",
        "multiple_club_identities",
        "season_evidence_missing",
        "season_outside_published_alias_period",
        "ambiguous_reference_identity",
    )
    return {
        "schema_version": "1.1",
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
            "fjelstul_match_rows_examined": len(match_rows),
            "exact_unique_sean_score_bridge_rows": exact_unique_score_bridge_rows,
            "exact_ambiguous_sean_score_key_rows": exact_ambiguous_score_key_rows,
            "unique_season_ordered_team_identity_candidates": unique_identity_candidate_rows,
            "score_agreements_on_unique_identity_candidates": score_agreement_rows,
            "score_disagreements_on_unique_identity_candidates": score_disagreement_rows,
            "ambiguous_identity_candidate_rows": ambiguous_identity_candidate_rows,
            "no_identity_candidate_rows": no_identity_candidate_rows,
            "unresolved_team_side_occurrences": sum(occurrences.values()),
            "unresolved_unique_season_name_sides": len(unique_side_keys),
            "resolved_by_published_alias_side_occurrences": resolved_occurrences,
            "rows_missing_required_key_fields": missing_key_rows,
        },
        "unresolved_occurrence_counts_by_primary_cause": {key: occurrences[key] for key in categories},
        "unresolved_unique_side_counts_by_primary_cause": {key: unique_counts[key] for key in categories},
        "alias_table_diagnostics": dict(alias_counters),
        "chronology": {
            "status": "not_testable_from_pinned_matches_csv",
            "reason": "The pinned Fjelstul matches.csv has no individual match-date field. Sean supplies dates, but they cannot be compared to a Fjelstul match date from this file; season overlap is not exact-date chronology.",
        },
        "limitations": [
            "A unique season-and-ordered-team candidate is provisional identity evidence; score agreement is counted separately and does not independently prove the fixture.",
            "Sean exact-key matches are candidate bridges, not independent score validation or ground truth.",
            "Sean name-period mappings are a secondary mapping aid from the same repository, not independent validation.",
            "Open-ended alias periods are treated as open-ended; they are not automatically classified as missing end dates.",
            "Overlapping periods and multiple club identities remain unresolved; no alias is guessed.",
            "Counts classify causes for triage only and do not adjudicate fixture identity or score accuracy.",
            "The Sean licence covers only rights held in original contributions; third-party upstream rights remain uncleared.",
        ],
        "decision": "research_only_hold_pending_independent_dated_reference_and_upstream_rights_review",
    }


def main() -> None:
    match_raw, sean_raw, alias_raw = fetch(MATCHES_URL), fetch(SEAN_URL), fetch(ALIASES_URL)
    matches = list(csv.DictReader(match_raw.decode("utf-8-sig").splitlines()))
    sean = list(csv.DictReader(sean_raw.decode("utf-8-sig").splitlines()))
    aliases = list(csv.DictReader(alias_raw.decode("utf-8-sig").splitlines()))
    report = build_report(matches, sean, aliases, {
        "fjelstul_repository": "https://github.com/jfjelstul/englishfootball",
        "fjelstul_commit": COMMIT,
        "fjelstul_matches_sha256": hashlib.sha256(match_raw).hexdigest(),
        "sean_reference": SEAN_URL,
        "sean_reference_sha256": hashlib.sha256(sean_raw).hexdigest(),
        "alias_reference": ALIASES_URL,
        "alias_reference_sha256": hashlib.sha256(alias_raw).hexdigest(),
    })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "denominators": report["denominators"],
        "causes": report["unresolved_unique_side_counts_by_primary_cause"],
        "decision": report["decision"],
    }, indent=2))


if __name__ == "__main__":
    main()
