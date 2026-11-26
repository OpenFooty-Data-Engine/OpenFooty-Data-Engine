"""Audit the pinned Football Charts historical results snapshot without promoting it."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SOURCE_REVISION = "58fb2c95c88635843e68639cad13d20d6f4b315d"
SOURCE_FILE_URL = (
    "https://huggingface.co/datasets/Damir81/football-charts-results-goal-timing/"
    f"resolve/{SOURCE_REVISION}/football_charts_matches.csv"
)
REQUIRED_COLUMNS = {
    "league", "league_name", "country", "season", "match_date", "time",
    "kickoff_utc", "home_team", "away_team", "ht_result", "ft_result",
    "home_goals", "away_goals", "total_goals", "result",
    "first_goal_time", "all_goal_times",
}

TARGETS: dict[str, dict[str, list[str]]] = {
    "Premier League": {"countries": ["england"], "leagues": ["premier league"]},
    "Championship": {"countries": ["england"], "leagues": ["championship"]},
    "La Liga": {"countries": ["spain"], "leagues": ["la liga", "laliga"]},
    "Segunda División": {"countries": ["spain"], "leagues": ["segunda division", "laliga2", "la liga 2"]},
    "Bundesliga": {"countries": ["germany"], "leagues": ["bundesliga"]},
    "2. Bundesliga": {"countries": ["germany"], "leagues": ["2 bundesliga"]},
    "Serie A": {"countries": ["italy"], "leagues": ["serie a"]},
    "Serie B": {"countries": ["italy"], "leagues": ["serie b"]},
    "Ligue 1": {"countries": ["france"], "leagues": ["ligue 1"]},
    "Ligue 2": {"countries": ["france"], "leagues": ["ligue 2"]},
    "UEFA Champions League": {"countries": ["europe", "uefa", "international"], "leagues": ["champions league", "uefa champions league"]},
    "UEFA Europa League": {"countries": ["europe", "uefa", "international"], "leagues": ["europa league", "uefa europa league"]},
    "UEFA Conference League": {"countries": ["europe", "uefa", "international"], "leagues": ["conference league", "uefa conference league"]},
    "Eredivisie": {"countries": ["netherlands"], "leagues": ["eredivisie"]},
    "Primeira Liga": {"countries": ["portugal"], "leagues": ["primeira liga", "liga portugal"]},
    "Premiership": {"countries": ["scotland"], "leagues": ["premiership", "scottish premiership"]},
    "Süper Lig": {"countries": ["turkey", "turkiye"], "leagues": ["super lig", "süper lig"]},
    "Saudi Pro League": {"countries": ["saudi arabia"], "leagues": ["saudi pro league", "saudi professional league"]},
    "FIFA World Cup": {"countries": ["international", "world", "fifa"], "leagues": ["world cup", "fifa world cup"]},
    "Africa Cup of Nations": {"countries": ["africa", "international"], "leagues": ["africa cup of nations", "afcon"]},
}

PUBLISHED_CARD_CLAIMS = {
    "rows_with_goal_times": 71149,
    "goal_time_count_mismatch_rows": 83,
    "league_count_intro_text": 93,
    "league_count_contents_text": 92,
}


def _normalise(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value or "")
    without_marks = "".join(char for char in decomposed if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", without_marks.casefold()).strip()


def _integer(value: str) -> int | None:
    if value is None or str(value).strip() == "":
        return None
    try:
        return int(float(str(value).strip()))
    except (TypeError, ValueError):
        return None


def _score(value: str) -> tuple[int, int] | None:
    if value is None:
        return None
    match = re.fullmatch(r"\s*(\d+)\s*:\s*(\d+)\s*", str(value))
    if not match:
        return None
    return int(match.group(1)), int(match.group(2))


def _goal_times(value: str) -> tuple[list[int], bool, bool]:
    raw = str(value or "").strip()
    if not raw:
        return [], False, False
    if raw.casefold() in {"not found", "n/a", "na", "none", "null"}:
        return [], False, True
    values: list[int] = []
    for token in raw.split(","):
        parsed = _integer(token)
        if parsed is None or parsed < 1 or parsed > 130:
            return values, True, False
        values.append(parsed)
    return values, False, False


def _target_for(country: str, league_name: str) -> str | None:
    country_key = _normalise(country)
    league_key = _normalise(league_name)
    for target, aliases in TARGETS.items():
        if (
            country_key in {_normalise(item) for item in aliases["countries"]}
            and league_key in {_normalise(item) for item in aliases["leagues"]}
        ):
            return target
    return None


def audit_archive(
    csv_path: str | Path,
    *,
    source_revision: str = SOURCE_REVISION,
    run_id: str | None = None,
    retrieved_at_utc: str | None = None,
    source_readme_path: str | Path | None = None,
) -> dict[str, Any]:
    path = Path(csv_path)
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    source_readme = None
    if source_readme_path is not None:
        readme_path = Path(source_readme_path)
        readme_bytes = readme_path.read_bytes()
        source_readme = {
            "name": readme_path.name,
            "size_bytes": len(readme_bytes),
            "sha256": hashlib.sha256(readme_bytes).hexdigest(),
            "url": (
                "https://huggingface.co/datasets/Damir81/football-charts-results-goal-timing/"
                f"resolve/{source_revision}/README.md"
            ),
        }
    retrieved_at = retrieved_at_utc or datetime.now(timezone.utc).isoformat()

    row_count = 0
    league_counts: Counter[tuple[str, str, str]] = Counter()
    season_counts: Counter[str] = Counter()
    target_counts: Counter[str] = Counter()
    target_seasons: dict[str, set[str]] = {target: set() for target in TARGETS}
    target_quality: dict[str, Counter[str]] = {target: Counter() for target in TARGETS}

    seen_matches: dict[tuple[str, ...], dict[str, Any]] = {}
    duplicate_groups: dict[tuple[str, ...], list[dict[str, Any]]] = {}
    score_conflicts: list[dict[str, Any]] = []
    score_conflict_count = 0
    target_score_conflict_count = 0

    kickoff_date_mismatches: list[dict[str, Any]] = []
    malformed_goal_times: list[dict[str, Any]] = []
    not_found_goal_time_examples: list[dict[str, Any]] = []
    goal_time_mismatch_examples: list[dict[str, Any]] = []
    first_goal_mismatch_examples: list[dict[str, Any]] = []

    blank_goal_time_rows = 0
    blank_goal_time_rows_with_goals = 0
    not_found_goal_time_rows = 0
    not_found_goal_time_rows_with_goals = 0
    valid_goal_time_list_rows = 0
    goal_time_mismatches = 0
    first_goal_time_missing_count = 0
    first_goal_mismatches = 0
    kickoff_missing = 0
    kickoff_date_mismatch_count = 0
    missing_half_time_scores = 0
    malformed_goal_time_count = 0
    date_values: list[str] = []
    countries: set[str] = set()
    seasons: set[str] = set()

    fingerprint_fields = sorted(REQUIRED_COLUMNS)
    score_fingerprint_fields = ("home_goals", "away_goals", "total_goals", "ft_result", "result")

    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        headers = set(reader.fieldnames or [])
        missing_headers = sorted(REQUIRED_COLUMNS - headers)
        if missing_headers:
            raise ValueError(f"CSV is missing required columns: {missing_headers}")

        for line_number, row in enumerate(reader, start=2):
            row_count += 1
            league = (row.get("league") or "").strip()
            league_name = (row.get("league_name") or "").strip()
            country = (row.get("country") or "").strip()
            season = (row.get("season") or "").strip()
            match_date = (row.get("match_date") or "").strip()
            time_value = (row.get("time") or "").strip()
            kickoff_utc = (row.get("kickoff_utc") or "").strip()
            home = (row.get("home_team") or "").strip()
            away = (row.get("away_team") or "").strip()
            target = _target_for(country, league_name)

            countries.add(country)
            seasons.add(season)
            if match_date:
                date_values.append(match_date)
            league_counts[(league, league_name, country)] += 1
            season_counts[season] += 1

            if target:
                target_counts[target] += 1
                target_seasons[target].add(season)
                target_quality[target]["rows"] += 1

            if not kickoff_utc:
                kickoff_missing += 1
                if target:
                    target_quality[target]["missing_kickoff_utc_rows"] += 1
            else:
                try:
                    parsed_kickoff = datetime.fromisoformat(kickoff_utc.replace("Z", "+00:00"))
                    if match_date and parsed_kickoff.date().isoformat() != match_date:
                        kickoff_date_mismatch_count += 1
                        if target:
                            target_quality[target]["kickoff_date_mismatch_rows"] += 1
                        if len(kickoff_date_mismatches) < 20:
                            kickoff_date_mismatches.append(
                                {"line": line_number, "match_date": match_date, "kickoff_utc": kickoff_utc}
                            )
                except ValueError:
                    kickoff_missing += 1
                    if target:
                        target_quality[target]["missing_kickoff_utc_rows"] += 1

            identity_time = kickoff_utc or f"{match_date}T{time_value}"
            key = (_normalise(league), season, identity_time, _normalise(home), _normalise(away))
            if all(key):
                duplicate_record = {
                    "line": line_number,
                    "league": league,
                    "league_name": league_name,
                    "country": country,
                    "season": season,
                    "home": home,
                    "away": away,
                    "target_competition": target,
                    "ft_result": (row.get("ft_result") or "").strip(),
                    "ht_result": (row.get("ht_result") or "").strip(),
                    "home_goals": (row.get("home_goals") or "").strip(),
                    "away_goals": (row.get("away_goals") or "").strip(),
                    "total_goals": (row.get("total_goals") or "").strip(),
                    "result": (row.get("result") or "").strip(),
                    "first_goal_time": (row.get("first_goal_time") or "").strip(),
                    "all_goal_times": (row.get("all_goal_times") or "").strip(),
                    "fingerprint": tuple((field, (row.get(field) or "").strip()) for field in fingerprint_fields),
                    "score_fingerprint": tuple((row.get(field) or "").strip() for field in score_fingerprint_fields),
                }
                if key in seen_matches:
                    duplicate_groups.setdefault(key, [seen_matches[key]]).append(duplicate_record)
                else:
                    seen_matches[key] = duplicate_record

            home_goals = _integer(row.get("home_goals", ""))
            away_goals = _integer(row.get("away_goals", ""))
            total_goals = _integer(row.get("total_goals", ""))
            full_time = _score(row.get("ft_result", ""))
            result = (row.get("result") or "").strip().upper()
            reasons: list[str] = []
            if home_goals is None or away_goals is None or total_goals is None:
                reasons.append("missing_or_invalid_numeric_score")
            else:
                if total_goals != home_goals + away_goals:
                    reasons.append("total_goals_disagrees")
                if full_time != (home_goals, away_goals):
                    reasons.append("ft_result_disagrees")
                expected_result = "H" if home_goals > away_goals else "A" if away_goals > home_goals else "D"
                if result != expected_result:
                    reasons.append("result_code_disagrees")

            if not (row.get("ht_result") or "").strip():
                missing_half_time_scores += 1
                if target:
                    target_quality[target]["missing_half_time_score_rows"] += 1
            elif _score(row.get("ht_result", "")) is None:
                reasons.append("malformed_half_time_score")

            if reasons:
                score_conflict_count += 1
                if target:
                    target_score_conflict_count += 1
                    target_quality[target]["score_conflict_rows"] += 1
                if len(score_conflicts) < 30:
                    score_conflicts.append(
                        {
                            "line": line_number,
                            "league": league,
                            "season": season,
                            "home": home,
                            "away": away,
                            "target_competition": target,
                            "reasons": reasons,
                        }
                    )

            raw_goal_times = (row.get("all_goal_times") or "").strip()
            goal_times, malformed, not_found = _goal_times(raw_goal_times)
            if not raw_goal_times:
                blank_goal_time_rows += 1
                if target:
                    target_quality[target]["blank_goal_time_rows"] += 1
                if total_goals is not None and total_goals > 0:
                    blank_goal_time_rows_with_goals += 1
                    if target:
                        target_quality[target]["blank_goal_time_rows_with_goals"] += 1
            elif not_found:
                not_found_goal_time_rows += 1
                if target:
                    target_quality[target]["not_found_goal_time_rows"] += 1
                if total_goals is not None and total_goals > 0:
                    not_found_goal_time_rows_with_goals += 1
                    if target:
                        target_quality[target]["not_found_goal_time_rows_with_goals"] += 1
                if len(not_found_goal_time_examples) < 20:
                    not_found_goal_time_examples.append(
                        {"line": line_number, "league": league, "home": home, "away": away, "total_goals": total_goals}
                    )
            elif malformed:
                malformed_goal_time_count += 1
                if target:
                    target_quality[target]["malformed_goal_time_rows"] += 1
                if len(malformed_goal_times) < 20:
                    malformed_goal_times.append({"line": line_number, "value": raw_goal_times})
            else:
                valid_goal_time_list_rows += 1
                if target:
                    target_quality[target]["valid_goal_time_list_rows"] += 1
                if total_goals is not None and len(goal_times) != total_goals:
                    goal_time_mismatches += 1
                    if target:
                        target_quality[target]["goal_time_count_mismatch_rows"] += 1
                    if len(goal_time_mismatch_examples) < 20:
                        goal_time_mismatch_examples.append(
                            {
                                "line": line_number,
                                "league": league,
                                "home": home,
                                "away": away,
                                "target_competition": target,
                                "total_goals": total_goals,
                                "goal_time_count": len(goal_times),
                            }
                        )

                first_goal = _integer(row.get("first_goal_time", ""))
                if goal_times and first_goal is None:
                    first_goal_time_missing_count += 1
                    if target:
                        target_quality[target]["first_goal_time_missing_rows"] += 1
                elif goal_times and first_goal != min(goal_times):
                    first_goal_mismatches += 1
                    if target:
                        target_quality[target]["first_goal_time_mismatch_rows"] += 1
                    if len(first_goal_mismatch_examples) < 20:
                        first_goal_mismatch_examples.append(
                            {
                                "line": line_number,
                                "league": league,
                                "home": home,
                                "away": away,
                                "target_competition": target,
                                "first_goal_time": first_goal,
                                "minimum_goal_time": min(goal_times),
                            }
                        )

    duplicate_reports = []
    duplicate_row_count = 0
    exact_duplicate_group_count = 0
    conflicting_duplicate_group_count = 0
    score_conflict_duplicate_group_count = 0
    target_duplicate_group_count = 0
    target_duplicate_row_count = 0
    target_score_conflict_duplicate_group_count = 0

    for group in duplicate_groups.values():
        duplicate_row_count += len(group) - 1
        exact = len({record["fingerprint"] for record in group}) == 1
        score_conflict = len({record["score_fingerprint"] for record in group}) > 1
        target_names = {record["target_competition"] for record in group if record["target_competition"]}
        target = next(iter(target_names)) if len(target_names) == 1 else None

        if exact:
            exact_duplicate_group_count += 1
            classification = "EXACT_DUPLICATE"
        else:
            conflicting_duplicate_group_count += 1
            classification = "CONFLICTING_DUPLICATE"
        if score_conflict:
            score_conflict_duplicate_group_count += 1
        if target:
            target_duplicate_group_count += 1
            target_duplicate_row_count += len(group) - 1
            target_quality[target]["duplicate_groups"] += 1
            target_quality[target]["duplicate_rows"] += len(group) - 1
            if score_conflict:
                target_score_conflict_duplicate_group_count += 1
                target_quality[target]["score_conflict_duplicate_groups"] += 1

        score_variants = []
        for record in group:
            variant = {
                "ft_result": record["ft_result"],
                "home_goals": record["home_goals"],
                "away_goals": record["away_goals"],
                "total_goals": record["total_goals"],
                "result": record["result"],
            }
            if variant not in score_variants:
                score_variants.append(variant)
        first = group[0]
        duplicate_reports.append(
            {
                "league_code": first["league"],
                "league_name": first["league_name"],
                "country": first["country"],
                "season": first["season"],
                "home": first["home"],
                "away": first["away"],
                "target_competition": target,
                "row_lines": [record["line"] for record in group],
                "classification": classification,
                "score_conflict": score_conflict,
                "score_variants": score_variants,
            }
        )

    duplicate_group_count = len(duplicate_groups)
    score_integrity = duplicate_group_count == 0 and score_conflict_count == 0
    target_score_integrity = (
        target_duplicate_group_count == 0
        and target_score_conflict_count == 0
        and target_score_conflict_duplicate_group_count == 0
    )

    targets = {
        target: {
            "covered": target_counts[target] > 0,
            "rows": target_counts[target],
            "seasons": sorted(target_seasons[target]),
            "quality": dict(sorted(target_quality[target].items())),
        }
        for target in TARGETS
    }
    target_match_rows = sum(target_counts.values())
    target_covered_count = sum(1 for value in targets.values() if value["covered"])

    report = {
        "schema_version": 2,
        "report_type": "football_charts_historical_results_archive_audit",
        "retrieved_at_utc": retrieved_at,
        "run_id": run_id,
        "source": {
            "source_id": "football-charts-historical-results",
            "publisher": "Football Charts / Damir Devetak",
            "dataset": "Football Match Results and Goal Timing",
            "dataset_release": "2026.10",
            "revision": source_revision,
            "url": SOURCE_FILE_URL,
            "dataset_card": (
                "https://huggingface.co/datasets/Damir81/football-charts-results-goal-timing/"
                f"blob/{source_revision}/README.md"
            ),
            "source_card_file": source_readme,
            "doi": "10.5281/zenodo.22295583",
            "license": "CC BY 4.0",
            "attribution": "Data by football-charts.com",
            "published_card_claims": PUBLISHED_CARD_CLAIMS,
            "lineage_note": (
                "Publisher describes an independent daily results pipeline compiled from public match reports "
                "and daily score-agreement checks; exact upstream source for every row is not supplied."
            ),
        },
        "file": {"name": path.name, "size_bytes": len(raw), "sha256": digest},
        "summary": {
            "rows": row_count,
            "league_count": len(league_counts),
            "country_count": len([country for country in countries if country]),
            "season_count": len([season for season in seasons if season]),
            "first_match_date": min(date_values) if date_values else None,
            "last_match_date": max(date_values) if date_values else None,
            "target_competition_count": target_covered_count,
            "target_competition_total": len(TARGETS),
            "target_match_rows": target_match_rows,
            "league_rows": [
                {"league_code": code, "league_name": name, "country": country, "rows": count}
                for (code, name, country), count in sorted(league_counts.items())
            ],
            "season_rows": dict(sorted(season_counts.items())),
        },
        "integrity": {
            "duplicate_match_keys": duplicate_row_count,
            "duplicate_key_group_count": duplicate_group_count,
            "duplicate_row_count": duplicate_row_count,
            "exact_duplicate_group_count": exact_duplicate_group_count,
            "conflicting_duplicate_group_count": conflicting_duplicate_group_count,
            "score_conflict_duplicate_group_count": score_conflict_duplicate_group_count,
            "target_duplicate_group_count": target_duplicate_group_count,
            "target_duplicate_row_count": target_duplicate_row_count,
            "target_score_conflict_duplicate_group_count": target_score_conflict_duplicate_group_count,
            "score_conflict_count": score_conflict_count,
            "target_score_conflict_count": target_score_conflict_count,
            "kickoff_missing_or_invalid_count": kickoff_missing,
            "kickoff_utc_date_mismatch_count": kickoff_date_mismatch_count,
            "kickoff_utc_date_mismatch_examples": kickoff_date_mismatches,
            "missing_half_time_score_count": missing_half_time_scores,
            "score_integrity_pass": score_integrity,
            "target_score_integrity_pass": target_score_integrity,
            "score_conflicts": score_conflicts,
            "duplicate_examples": duplicate_reports,
        },
        "goal_time_quality": {
            "blank_goal_time_rows": blank_goal_time_rows,
            "blank_goal_time_rows_with_goals": blank_goal_time_rows_with_goals,
            "not_found_goal_time_rows": not_found_goal_time_rows,
            "not_found_goal_time_rows_with_goals": not_found_goal_time_rows_with_goals,
            "valid_goal_time_list_rows": valid_goal_time_list_rows,
            "goal_time_count_mismatch_rows": goal_time_mismatches,
            "published_card_goal_time_rows": PUBLISHED_CARD_CLAIMS["rows_with_goal_times"],
            "published_card_count_mismatch_rows": PUBLISHED_CARD_CLAIMS["goal_time_count_mismatch_rows"],
            "valid_list_count_delta_vs_published": valid_goal_time_list_rows - PUBLISHED_CARD_CLAIMS["rows_with_goal_times"],
            "count_mismatch_delta_vs_published": goal_time_mismatches - PUBLISHED_CARD_CLAIMS["goal_time_count_mismatch_rows"],
            "count_mismatches_plus_not_found_rows": goal_time_mismatches + not_found_goal_time_rows,
            "malformed_goal_time_rows": malformed_goal_time_count,
            "first_goal_time_missing_rows": first_goal_time_missing_count,
            "first_goal_time_mismatch_rows": first_goal_mismatches,
            "goal_time_mismatch_examples": goal_time_mismatch_examples,
            "not_found_goal_time_examples": not_found_goal_time_examples,
            "malformed_goal_time_examples": malformed_goal_times,
            "first_goal_time_mismatch_examples": first_goal_mismatch_examples,
            "eligible_for_model_features": False,
            "note": (
                "Blank and 'Not found' values are missing observations, not evidence of a goalless match. "
                "The source card claims 71,149 rows with goal times and 83 count mismatches; the pinned CSV "
                "contains 71,142 parseable lists, 7 'Not found' sentinels, and 78 parseable count mismatches. "
                "The source-card count discrepancy remains unresolved. Stoppage-time minutes use continuous "
                "minute numbering; use ht_result, not a minute <=45 cut, for half boundaries."
            ),
        },
        "target_competition_coverage": targets,
        "qualification": {
            "status": "QUARANTINE_ONLY",
            "score_integrity": "PASS" if score_integrity else "FAIL",
            "target_score_integrity": "PASS" if target_score_integrity else "FAIL",
            "historical_results_canonical_ingestion": False,
            "training_enabled": False,
            "prediction_enabled": False,
            "reason": (
                "The target subset has no duplicate-key groups or row-level score conflicts, but official "
                "result sampling, source-lineage assessment and the goal-time documentation discrepancies "
                "remain unresolved. The full 92-league file also contains duplicate groups, including one "
                "conflicting score pair outside the 20 target competitions."
            ),
        },
        "known_limitations": [
            "Snapshot covers completed seasons through 2026-07-05; it is not a 2026/27 live source.",
            "Only 14 of the 20 target competitions are present; Segunda División and the five cup/international targets are absent.",
            "No player records, lineups, xG, event timelines or tracking data are included.",
            "The full dataset has two duplicate-key groups: one exact duplicate and one conflicting score group; both are outside the 20 target competitions.",
            "The dataset card says 93 leagues in its introduction and 92 in its contents; the CSV contains 92.",
            "The dataset card claims 83 goal-time count mismatches; the strict audit finds 78 parseable mismatches plus 7 'Not found' sentinels, a discrepancy requiring source clarification.",
            "Goal-time lists are incomplete; 57 blank rows still have goals scored, and first_goal_time differs from the minimum all_goal_times value in 62 rows.",
            "Five rows have missing or invalid kickoff UTC; 85 rows have no half-time score.",
            "Play-off ties decided after extra time or penalties are excluded.",
            "Exact per-row upstream match-report lineage is not supplied in the dataset card.",
        ],
    }
    return report


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    integrity = report["integrity"]
    goal_times = report["goal_time_quality"]
    lines = [
        "# Football Charts historical results archive audit",
        "",
        f"- Retrieved: {report['retrieved_at_utc']}",
        f"- Source revision: `{report['source']['revision']}`",
        f"- File SHA-256: `{report['file']['sha256']}`",
        f"- Licence: {report['source']['license']}",
        f"- Qualification: **{report['qualification']['status']}**",
        "",
        "## Snapshot",
        "",
        f"- Rows: {summary['rows']:,}",
        f"- Leagues: {summary['league_count']}",
        f"- Countries: {summary['country_count']}",
        f"- Seasons: {summary['season_count']}",
        f"- Date range: {summary['first_match_date']} to {summary['last_match_date']}",
        f"- Target competitions: {summary['target_competition_count']}/{summary['target_competition_total']}",
        f"- Rows in target competitions: {summary['target_match_rows']:,}",
        "",
        "## Match integrity",
        "",
        f"- Duplicate-key groups: {integrity['duplicate_key_group_count']}",
        f"- Duplicate rows beyond first occurrence: {integrity['duplicate_row_count']}",
        f"- Exact duplicate groups: {integrity['exact_duplicate_group_count']}",
        f"- Conflicting duplicate groups: {integrity['conflicting_duplicate_group_count']}",
        f"- Duplicate groups with score conflicts: {integrity['score_conflict_duplicate_group_count']}",
        f"- Row-level score conflicts: {integrity['score_conflict_count']}",
        f"- Target-subset duplicate groups: {integrity['target_duplicate_group_count']}",
        f"- Target-subset score integrity: **{'PASS' if integrity['target_score_integrity_pass'] else 'FAIL'}**",
        f"- Whole-file score integrity: **{'PASS' if integrity['score_integrity_pass'] else 'FAIL'}**",
        f"- Missing/invalid kickoff UTC: {integrity['kickoff_missing_or_invalid_count']}",
        f"- Kickoff/date mismatches: {integrity['kickoff_utc_date_mismatch_count']}",
        f"- Missing half-time scores: {integrity['missing_half_time_score_count']}",
        "",
        "## Goal-time quality (not model eligible)",
        "",
        f"- Blank goal-time rows: {goal_times['blank_goal_time_rows']}",
        f"- Blank goal-time rows despite goals scored: {goal_times['blank_goal_time_rows_with_goals']}",
        f"- 'Not found' sentinel rows: {goal_times['not_found_goal_time_rows']}",
        f"- 'Not found' rows despite goals scored: {goal_times['not_found_goal_time_rows_with_goals']}",
        f"- Parseable goal-time lists: {goal_times['valid_goal_time_list_rows']}",
        f"- Parseable goal-time count mismatches: {goal_times['goal_time_count_mismatch_rows']}",
        f"- Dataset-card count-mismatch claim: {goal_times['published_card_count_mismatch_rows']}",
        f"- First-goal-time/minimum-list mismatches: {goal_times['first_goal_time_mismatch_rows']}",
        "",
        "## Target competition coverage and quality",
        "",
        "| Target | Present | Rows | Seasons | Goal-count mismatches | Blank with goals | First-goal mismatches |",
        "|---|---:|---:|---|---:|---:|---:|",
    ]
    for target, values in report["target_competition_coverage"].items():
        quality = values["quality"]
        lines.append(
            f"| {target} | {'yes' if values['covered'] else 'no'} | {values['rows']} | "
            f"{', '.join(values['seasons']) or '—'} | "
            f"{quality.get('goal_time_count_mismatch_rows', 0)} | "
            f"{quality.get('blank_goal_time_rows_with_goals', 0)} | "
            f"{quality.get('first_goal_time_mismatch_rows', 0)} |"
        )
    lines.extend(["", "## Duplicate groups", ""])
    for duplicate in integrity["duplicate_examples"]:
        lines.append(
            f"- {duplicate['classification']}: {duplicate['league_name']} — "
            f"{duplicate['home']} vs {duplicate['away']} (lines {', '.join(map(str, duplicate['row_lines']))}); "
            f"score conflict={duplicate['score_conflict']}; target={duplicate['target_competition'] or 'outside target set'}."
        )
    lines.extend(
        [
            "",
            "## Qualification boundary",
            "",
            "This snapshot remains quarantined. The target subset has no observed duplicate-key groups or row-level score conflicts, but independent official sampling and source-lineage review are still required. Goal-time fields remain excluded from model features. No canonical ingestion, training, feature promotion or prediction is enabled.",
            "",
            "## Attribution",
            "",
            "Data by football-charts.com (CC BY 4.0).",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output-json", required=True)
    parser.add_argument("--output-markdown", required=True)
    parser.add_argument("--source-revision", default=SOURCE_REVISION)
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--source-readme", default=None)
    args = parser.parse_args()

    report = audit_archive(
        args.input,
        source_revision=args.source_revision,
        run_id=args.run_id,
        source_readme_path=args.source_readme,
    )
    json_path = Path(args.output_json)
    markdown_path = Path(args.output_markdown)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    markdown_path.write_text(render_markdown(report), encoding="utf-8")
    print(
        json.dumps(
            {
                "rows": report["summary"]["rows"],
                "leagues": report["summary"]["league_count"],
                "countries": report["summary"]["country_count"],
                "sha256": report["file"]["sha256"],
                "whole_file_score_integrity": report["qualification"]["score_integrity"],
                "target_score_integrity": report["qualification"]["target_score_integrity"],
                "target_competitions": report["summary"]["target_competition_count"],
                "status": report["qualification"]["status"],
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
