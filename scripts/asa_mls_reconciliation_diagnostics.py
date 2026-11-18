#!/usr/bin/env python3
"""Aggregate-only ASA MLS score/identity diagnostics.

Fetches ASA MLS games and the OpenFootball MLS reference, compares strict
calendar-year/team-pair identities, and emits only grouped counts/frequencies.
No match-level rows, names, scores, dates, or canonical data are written.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

VERSION = "1.0.0"
ASA_BASE = "https://app.americansocceranalysis.com/api/v1"
ASA_GAMES = f"{ASA_BASE}/mls/games"
ASA_TEAMS = f"{ASA_BASE}/mls/teams"
OF_API = "https://api.github.com/repos/openfootball/world"
OF_DIR = "north-america/major-league-soccer"
OUT = Path("qualification-evidence")
USER_AGENT = "OpenFooty-ASA-Aggregate-Audit/1.0"

def fetch(url: str, params: dict | None = None):
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as response:
        raw = response.read()
    return raw

def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()

def records(payload):
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("data", "games", "results", "items"):
            if isinstance(payload.get(key), list):
                return payload[key]
    return []

def norm(value: object) -> str:
    import unicodedata
    value = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.findall(r"[a-z0-9]+", value))

def parse_day(value: object) -> date | None:
    if not value:
        return None
    raw = str(value).strip().replace(" UTC", "+00:00")
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return parsed.date()
    except ValueError:
        try:
            return date.fromisoformat(raw[:10])
        except ValueError:
            return None

def parse_reference_text(text: str, year: int):
    """Return parsed records in memory; callers never serialize these records."""
    current_day = None
    parsed = []
    failures = 0
    for line in text.splitlines():
        dm = re.match(r"^\s*(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+([A-Z][a-z]{2})\s+(\d{1,2})(?:\s+(\d{4}))?\s*$", line)
        if dm:
            month, day_num, explicit_year = dm.groups()
            try:
                current_day = datetime.strptime(f"{month} {day_num} {explicit_year or year}", "%b %d %Y").date()
            except ValueError:
                current_day = None
            continue
        mm = re.match(r"^\s*(?:\d{1,2}:\d{2}\s+)?(.+?)\s+v\s+(.+?)\s+(\d+)-(\d+)(?:\s+\([^)]*\))?\s*$", line)
        if mm and current_day:
            home, away, hg, ag = mm.groups()
            parsed.append({
                "year": current_day.year,
                "day": current_day,
                "home": norm(home),
                "away": norm(away),
                "raw_home": home,
                "raw_away": away,
                "score": (int(hg), int(ag)),
            })
        elif " v " in line and re.search(r"\d+-\d+", line):
            failures += 1
    return parsed, failures

def classify_ambiguous(asa_day: date | None, candidates: list[dict], raw_name_collisions: set[str]) -> str:
    if not candidates:
        return "other_unknown"
    signatures = [(c["day"], c["score"]) for c in candidates]
    if len(signatures) != len(set(signatures)):
        return "duplicate_source_rows"
    candidate_days = [c["day"] for c in candidates]
    if asa_day and any(day == asa_day for day in candidate_days):
        same_day = [c for c in candidates if c["day"] == asa_day]
        if len(same_day) > 1:
            return "repeated_same_day_pairings"
    if any(c["home"] in raw_name_collisions or c["away"] in raw_name_collisions for c in candidates):
        return "team_name_normalization_collision"
    if asa_day and all(abs((day - asa_day).days) > 30 for day in candidate_days):
        return "season_date_mismatch"
    return "other_unknown"

def aggregate_conflicts(conflicts: list[dict]) -> list[dict]:
    groups = defaultdict(Counter)
    for row in conflicts:
        key = (row["season"], row["home"], row["away"], row["date_bucket"])
        groups[key][f'{row["asa_home"]}-{row["asa_away"]}'] += 1
    output = []
    for key, score_counts in sorted(groups.items()):
        season, home, away, bucket = key
        output.append({
            "season": season,
            "normalized_ordered_team_pair_sha256": hashlib.sha256(f"{home}|{away}".encode()).hexdigest(),
            "date_bucket_month": bucket,
            "conflict_count": sum(score_counts.values()),
            "asa_score_pair_frequencies": dict(sorted(score_counts.items())),
        })
    return output

def main():
    generated = datetime.now(timezone.utc).isoformat()
    provenance = {
        "generated_at_utc": generated,
        "parser_version": VERSION,
        "asa_games_url": ASA_GAMES,
        "asa_teams_url": ASA_TEAMS,
        "openfootball_repository": "openfootball/world",
        "openfootball_directory": OF_DIR,
        "reference_years": [2005, 2025],
        "production_writes": False,
        "canonical_database_writes": False,
        "training": False,
        "prediction_ready_credit": False,
    }

    asa_raw = fetch(ASA_GAMES)
    teams_raw = fetch(ASA_TEAMS)
    asa_rows = records(json.loads(asa_raw))
    team_rows = records(json.loads(teams_raw))
    team_names = {
        str(t.get("team_id")): norm(t.get("team_name"))
        for t in team_rows if isinstance(t, dict) and t.get("team_id") is not None and t.get("team_name")
    }

    commit_raw = fetch(f"{OF_API}/commits/master")
    commit = json.loads(commit_raw).get("sha")
    listing_raw = fetch(f"{OF_API}/contents/{OF_DIR}", {"ref": "master"})
    listing = json.loads(listing_raw)
    year_files = {
        int(m.group(1)): entry["download_url"]
        for entry in listing if isinstance(entry, dict)
        if (m := re.fullmatch(r"(20\d{2})_mls\.txt", str(entry.get("name", ""))))
        and 2005 <= int(m.group(1)) <= 2025
    }

    reference = defaultdict(list)
    raw_names_by_normalized = defaultdict(set)
    parse_failures = 0
    file_hashes = {}
    for year, url in sorted(year_files.items()):
        raw = fetch(url)
        file_hashes[str(year)] = digest(raw)
        parsed, failures = parse_reference_text(raw.decode("utf-8-sig"), year)
        parse_failures += failures
        for row in parsed:
            key = (row["year"], row["home"], row["away"])
            reference[key].append(row)
            raw_names_by_normalized[row["home"]].add(row["raw_home"])
            raw_names_by_normalized[row["away"]].add(row["raw_away"])

    collisions = {key for key, values in raw_names_by_normalized.items() if len(values) > 1}
    conflicts = []
    ambiguity_causes = Counter()
    denominators = Counter()
    for row in asa_rows:
        if not isinstance(row, dict):
            continue
        day = parse_day(row.get("date_time_utc") or row.get("date_time") or row.get("game_date") or row.get("date"))
        if not day or not 2005 <= day.year <= 2025:
            continue
        home = team_names.get(str(row.get("home_team_id")))
        away = team_names.get(str(row.get("away_team_id")))
        try:
            asa_score = (int(row.get("home_score")), int(row.get("away_score")))
        except (TypeError, ValueError):
            continue
        if not home or not away:
            continue
        denominators[str(day.year)] += 1
        candidates = reference.get((day.year, home, away), [])
        if len(candidates) == 1:
            ref_score = candidates[0]["score"]
            if asa_score != ref_score:
                conflicts.append({
                    "season": str(day.year), "home": home, "away": away,
                    "date_bucket": day.strftime("%Y-%m"),
                    "asa_home": asa_score[0], "asa_away": asa_score[1],
                })
        elif len(candidates) > 1:
            cause = classify_ambiguous(day, candidates, collisions)
            ambiguity_causes[cause] += 1

    conflict_groups = aggregate_conflicts(conflicts)
    ambiguity_total = sum(ambiguity_causes.values())
    report = {
        "provenance": {
            **provenance,
            "asa_games_response_sha256": digest(asa_raw),
            "asa_teams_response_sha256": digest(teams_raw),
            "openfootball_commit": commit,
            "openfootball_commit_response_sha256": digest(commit_raw),
            "openfootball_listing_response_sha256": digest(listing_raw),
            "openfootball_file_sha256_by_year": file_hashes,
            "asa_game_rows_retrieved": len(asa_rows),
            "asa_team_rows_retrieved": len(team_rows),
            "openfootball_files_retrieved": len(file_hashes),
            "openfootball_rows_parsed": sum(len(v) for v in reference.values()),
            "openfootball_parse_failures": parse_failures,
        },
        "scope": {
            "reference_calendar_years": "2005-2025",
            "asa_rows_by_calendar_year": dict(sorted(denominators.items())),
            "conflicts_denominator": len(conflicts),
            "ambiguous_identity_denominator": ambiguity_total,
            "ambiguity_classification_counts": dict(sorted(ambiguity_causes.items())),
        },
        "score_conflict_groups": conflict_groups,
        "limitations": [
            "This audit reproduces strict calendar-year and ordered normalized team-pair matching; it does not infer or correct scores.",
            "Conflict groups expose only season, a hashed ordered team-pair key, month bucket and score-pair frequencies; no raw match rows are emitted.",
            "Ambiguity causes are heuristic diagnostic categories, not adjudications. Unknown remains explicit.",
            "OpenFootball's repository licence declaration does not independently clear third-party rights.",
            "No official MLS match-report corroboration is performed in this aggregate-only phase.",
            "Only ASA rows with parseable dates, mapped team IDs and integer scores in 2005-2025 are included.",
        ],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "asa_mls_reconciliation_diagnostics.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with (OUT / "asa_mls_score_conflict_groups.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["season", "normalized_ordered_team_pair_sha256", "date_bucket_month", "conflict_count", "asa_score_pair_frequencies"])
        writer.writeheader()
        for group in conflict_groups:
            writer.writerow({**group, "asa_score_pair_frequencies": json.dumps(group["asa_score_pair_frequencies"], sort_keys=True)})
    print(json.dumps({"conflict_count": len(conflicts), "conflict_groups": len(conflict_groups), "ambiguous_identity_count": ambiguity_total, "ambiguity_causes": dict(ambiguity_causes)}, sort_keys=True))

if __name__ == "__main__":
    main()
