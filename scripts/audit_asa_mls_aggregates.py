#!/usr/bin/env python3
"""Read-only aggregate diagnostics for ASA MLS score conflicts and ambiguous identities."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

ASA_BASE = "https://app.americansocceranalysis.com/api/v1"
REPO = "openfootball/world"
PARSER_VERSION = "asa-mls-aggregate-v1.0.0"
OUT = Path("qualification-evidence/asa_mls_aggregate_diagnostics.json")


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "OpenFooty-ReadOnly-Aggregate-Audit/1.0", "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=90) as response:
        return response.read()


def normalize(value):
    import unicodedata

    value = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode("ascii").lower().replace("&", " and ")
    return " ".join(re.findall(r"[a-z0-9]+", value))


def first(row, *keys):
    for key in keys:
        if row.get(key) not in (None, ""):
            return row[key]
    return None


def parse_date(value):
    if not value:
        return None
    raw = str(value).strip().replace(" UTC", "+00:00")
    if " " in raw and "T" not in raw:
        raw = raw.replace(" ", "T", 1)
    try:
        return datetime.fromisoformat(raw).date()
    except ValueError:
        try:
            return date.fromisoformat(raw[:10])
        except ValueError:
            return None


def parse_openfootball(content, year):
    rows, current_date = [], None
    for line in content.splitlines():
        match_date = re.match(r"^\s*(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+([A-Z][a-z]{2})\s+(\d{1,2})(?:\s+(\d{4}))?\s*$", line)
        if match_date:
            month, day, explicit_year = match_date.groups()
            try:
                current_date = datetime.strptime(f"{month} {day} {int(explicit_year) if explicit_year else year}", "%b %d %Y").date()
            except ValueError:
                current_date = None
            continue
        match = re.match(r"^\s*(?:\d{1,2}:\d{2}\s+)?(.+?)\s+v\s+(.+?)\s+(\d+)-(\d+)(?:\s+\([^)]*\))?\s*$", line)
        if match and current_date:
            home, away, hg, ag = match.groups()
            rows.append({"date": current_date, "home_raw": home.strip(), "away_raw": away.strip(), "home": normalize(home), "away": normalize(away), "score": (int(hg), int(ag))})
    return rows


def ambiguity_date_relation(candidates, asa_date):
    if not asa_date:
        return "asa_date_missing"
    day_deltas = [abs((item["date"] - asa_date).days) for item in candidates]
    if 0 in day_deltas:
        return "same_calendar_day_candidate"
    if 1 in day_deltas:
        return "adjacent_calendar_day_timezone_candidate"
    return "all_candidates_more_than_one_day_away"


def classify_ambiguous(candidates, asa_date):
    signatures = [(x["date"], x["home"], x["away"], x["score"]) for x in candidates]
    if len(signatures) != len(set(signatures)):
        return "duplicate_source_rows"
    variants = defaultdict(set)
    for item in candidates:
        variants["home"].add(item["home_raw"])
        variants["away"].add(item["away_raw"])
    if any(len(values) > 1 for values in variants.values()):
        return "team_name_normalization_collision"
    if asa_date and sum(x["date"] == asa_date for x in candidates) > 1:
        return "repeated_same_day_pairings"
    if asa_date and all(abs((x["date"] - asa_date).days) > 1 for x in candidates):
        return "season_date_mismatch"
    # A one-day calendar difference may be caused by UTC/local kickoff dates.
    # Keep it unresolved instead of labelling it a proven identity mismatch.
    return "other_or_unknown"


def build_aggregate(asa_records, reference_rows, provenance):
    index = defaultdict(list)
    for item in reference_rows:
        index[(item["date"].year, item["home"], item["away"])].append(item)
    conflicts = defaultdict(lambda: {"asa": Counter(), "reference": Counter(), "count": 0})
    causes, date_relations, totals = Counter(), Counter(), Counter()
    for row in asa_records:
        if not isinstance(row, dict):
            continue
        match_date = parse_date(first(row, "date_time_utc", "date_time", "game_date", "date"))
        home_id, away_id = first(row, "home_team_id"), first(row, "away_team_id")
        home = provenance["team_names"].get(str(home_id)) if home_id is not None else None
        away = provenance["team_names"].get(str(away_id)) if away_id is not None else None
        try:
            score = (int(first(row, "home_score", "home_goals", "score_home")), int(first(row, "away_score", "away_goals", "score_away")))
        except (TypeError, ValueError):
            totals["missing_identity_or_score"] += 1
            continue
        if not match_date or not home or not away:
            totals["missing_identity_or_score"] += 1
            continue
        if not 2005 <= match_date.year <= 2025:
            continue
        totals["asa_rows_in_reference_years"] += 1
        candidates = index.get((match_date.year, home, away), [])
        if len(candidates) == 1:
            totals["unique_identity_matches"] += 1
            if candidates[0]["score"] == score:
                totals["exact_score_matches"] += 1
            else:
                totals["score_conflicts"] += 1
                key = (match_date.year, home, away, match_date.isoformat())
                group = conflicts[key]
                group["count"] += 1
                group["asa"][f"{score[0]}-{score[1]}"] += 1
                ref_score = candidates[0]["score"]
                group["reference"][f"{ref_score[0]}-{ref_score[1]}"] += 1
        elif len(candidates) > 1:
            totals["ambiguous_identities"] += 1
            causes[classify_ambiguous(candidates, match_date)] += 1
            date_relations[ambiguity_date_relation(candidates, match_date)] += 1
        else:
            totals["unmatched_identities"] += 1
    groups = []
    for (year, home, away, day), group in sorted(conflicts.items()):
        groups.append({"season_year": year, "normalized_ordered_team_pair": [home, away], "date_bucket": day, "conflict_count": group["count"], "asa_score_pair_frequencies": dict(sorted(group["asa"].items())), "reference_score_pair_frequencies": dict(sorted(group["reference"].items()))})
    unique = totals["unique_identity_matches"]
    report = {
        "schema_version": "1.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "parser_version": PARSER_VERSION,
        "mode": "read_only_aggregate_only",
        "production_writes": False,
        "canonical_ingestion": False,
        "training": False,
        "prediction_ready_credit": False,
        "raw_match_rows_written": False,
        "individual_match_identifiers_written": False,
        "provenance": provenance["public_provenance"],
        "denominators": {k: totals[k] for k in ("asa_rows_in_reference_years", "unique_identity_matches", "ambiguous_identities", "score_conflicts", "unmatched_identities", "missing_identity_or_score")},
        "results": {
            "exact_score_matches": totals["exact_score_matches"],
            "exact_score_agreement_rate_among_unique_matches": round(totals["exact_score_matches"] / unique, 6) if unique else None,
            "score_conflicts": totals["score_conflicts"],
            "ambiguous_identities": totals["ambiguous_identities"],
            "unmatched_identities": totals["unmatched_identities"],
        },
        "score_conflict_aggregate_groups": groups,
        "ambiguity_primary_cause_counts": {k: causes[k] for k in ("repeated_same_day_pairings", "duplicate_source_rows", "team_name_normalization_collision", "season_date_mismatch", "other_or_unknown")},
        "ambiguity_classification_total": sum(causes.values()),
        "ambiguity_date_relation_counts": {
            k: date_relations[k]
            for k in (
                "same_calendar_day_candidate",
                "adjacent_calendar_day_timezone_candidate",
                "all_candidates_more_than_one_day_away",
                "asa_date_missing",
            )
        },
        "conflict_date_bucket_basis": "ASA date_time_utc calendar date; may differ from Football.TXT local calendar date",
        "limitations": [
            "Cause classification is deterministic triage, not adjudication.",
            "No fuzzy or automatic identity resolution occurs.",
            "OpenFootball is a comparison reference, not ground truth or rights clearance.",
            "Official MLS match reports have not yet been sampled.",
            "No raw match rows, match IDs, or reconstructed match records are retained.",
        ],
        "decision": "research_only_hold_pending_independent_stratified_corroboration_and_rights_review",
    }
    if report["ambiguity_classification_total"] != totals["ambiguous_identities"]:
        raise AssertionError("Ambiguity cause counts do not reconcile to denominator")
    if sum(x["conflict_count"] for x in groups) != totals["score_conflicts"]:
        raise AssertionError("Conflict groups do not reconcile to denominator")
    return report


def main():
    retrieved = datetime.now(timezone.utc).isoformat()
    asa_url = f"{ASA_BASE}/mls/games"
    asa_raw = fetch(asa_url)
    asa_payload = json.loads(asa_raw)
    asa_records = asa_payload if isinstance(asa_payload, list) else asa_payload.get("data", [])
    teams_raw = fetch(f"{ASA_BASE}/mls/teams")
    teams_payload = json.loads(teams_raw)
    team_rows = teams_payload if isinstance(teams_payload, list) else teams_payload.get("data", [])
    team_names = {str(x["team_id"]): normalize(x["team_name"]) for x in team_rows if isinstance(x, dict) and x.get("team_id") and x.get("team_name")}
    remote = subprocess.run(
        ["git", "ls-remote", f"https://github.com/{REPO}.git", "refs/heads/master"],
        check=True,
        capture_output=True,
        text=True,
        timeout=60,
    )
    commit = remote.stdout.split()[0]
    reference_rows, hashes, missing_files = [], {}, []
    for year in range(2005, 2026):
        filename = f"{year}_mls.txt"
        url = f"https://raw.githubusercontent.com/{REPO}/{commit}/north-america/major-league-soccer/{filename}"
        try:
            raw = fetch(url)
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                missing_files.append(filename)
                continue
            raise
        hashes[filename] = hashlib.sha256(raw).hexdigest()
        reference_rows.extend(parse_openfootball(raw.decode("utf-8-sig"), year))
    provenance = {
        "team_names": team_names,
        "public_provenance": {
            "asa_endpoint": asa_url,
            "asa_retrieved_at_utc": retrieved,
            "asa_response_sha256": hashlib.sha256(asa_raw).hexdigest(),
            "asa_team_catalogue_sha256": hashlib.sha256(teams_raw).hexdigest(),
            "openfootball_repository": f"https://github.com/{REPO}",
            "openfootball_commit": commit,
            "openfootball_reference_files_sha256": dict(sorted(hashes.items())),
            "openfootball_missing_reference_files": missing_files,
            "parser_version": PARSER_VERSION,
        },
    }
    report = build_aggregate(asa_records, reference_rows, provenance)
    report["generated_at_utc"] = retrieved
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "denominators": report["denominators"],
        "ambiguity_primary_cause_counts": report["ambiguity_primary_cause_counts"],
        "conflict_group_count": len(report["score_conflict_aggregate_groups"]),
        "decision": report["decision"],
    }, indent=2))


if __name__ == "__main__":
    main()
