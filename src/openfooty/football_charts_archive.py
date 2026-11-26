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
    "league",
    "league_name",
    "country",
    "season",
    "match_date",
    "time",
    "kickoff_utc",
    "home_team",
    "away_team",
    "ht_result",
    "ft_result",
    "home_goals",
    "away_goals",
    "total_goals",
    "result",
    "first_goal_time",
    "all_goal_times",
}

TARGETS: dict[str, dict[str, list[str]]] = {
    "Premier League": {"countries": ["england"], "leagues": ["premier league"]},
    "Championship": {"countries": ["england"], "leagues": ["championship"]},
    "La Liga": {"countries": ["spain"], "leagues": ["la liga", "laliga"]},
    "Segunda División": {
        "countries": ["spain"],
        "leagues": ["segunda division", "laliga2", "la liga 2"],
    },
    "Bundesliga": {"countries": ["germany"], "leagues": ["bundesliga"]},
    "2. Bundesliga": {
        "countries": ["germany"],
        "leagues": ["2 bundesliga", "2 bundesliga"],
    },
    "Serie A": {"countries": ["italy"], "leagues": ["serie a"]},
    "Serie B": {"countries": ["italy"], "leagues": ["serie b"]},
    "Ligue 1": {"countries": ["france"], "leagues": ["ligue 1"]},
    "Ligue 2": {"countries": ["france"], "leagues": ["ligue 2"]},
    "UEFA Champions League": {
        "countries": ["europe", "uefa", "international"],
        "leagues": ["champions league", "uefa champions league"],
    },
    "UEFA Europa League": {
        "countries": ["europe", "uefa", "international"],
        "leagues": ["europa league", "uefa europa league"],
    },
    "UEFA Conference League": {
        "countries": ["europe", "uefa", "international"],
        "leagues": ["conference league", "uefa conference league"],
    },
    "Eredivisie": {"countries": ["netherlands"], "leagues": ["eredivisie"]},
    "Primeira Liga": {
        "countries": ["portugal"],
        "leagues": ["primeira liga", "liga portugal"],
    },
    "Premiership": {
        "countries": ["scotland"],
        "leagues": ["premiership", "scottish premiership"],
    },
    "Süper Lig": {
        "countries": ["turkey", "turkiye", "türkiye"],
        "leagues": ["super lig", "super lig", "süper lig"],
    },
    "Saudi Pro League": {
        "countries": ["saudi arabia"],
        "leagues": ["saudi pro league", "saudi professional league"],
    },
    "FIFA World Cup": {
        "countries": ["international", "world", "fifa"],
        "leagues": ["world cup", "fifa world cup"],
    },
    "Africa Cup of Nations": {
        "countries": ["africa", "international"],
        "leagues": ["africa cup of nations", "afcon"],
    },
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


def _goal_times(value: str) -> tuple[list[int], bool]:
    if value is None or not str(value).strip():
        return [], False
    values: list[int] = []
    for token in str(value).split(","):
        parsed = _integer(token)
        if parsed is None or parsed < 1 or parsed > 130:
            return values, True
        values.append(parsed)
    return values, False


def _target_for(country: str, league_name: str) -> str | None:
    country_key = _normalise(country)
    league_key = _normalise(league_name)
    for target, aliases in TARGETS.items():
        country_match = country_key in {_normalise(item) for item in aliases["countries"]}
        league_match = league_key in {_normalise(item) for item in aliases["leagues"]}
        if country_match and league_match:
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
    seen_keys: set[tuple[str, ...]] = set()
    duplicate_examples: list[dict[str, Any]] = []
    duplicate_key_count = 0
    score_conflicts: list[dict[str, Any]] = []
    score_conflict_count = 0
    kickoff_date_mismatches: list[dict[str, Any]] = []
    malformed_goal_times: list[dict[str, Any]] = []
    goal_time_mismatch_examples: list[dict[str, Any]] = []
    first_goal_mismatch_examples: list[dict[str, Any]] = []

    blank_goal_time_rows = 0
    blank_goal_time_rows_with_goals = 0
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
            countries.add(country)
            seasons.add(season)
            if match_date:
                date_values.append(match_date)

            league_counts[(league, league_name, country)] += 1
            season_counts[season] += 1

            if not kickoff_utc:
                kickoff_missing += 1
            else:
                try:
                    parsed_kickoff = datetime.fromisoformat(kickoff_utc.replace("Z", "+00:00"))
                    if match_date and parsed_kickoff.date().isoformat() != match_date:
                        kickoff_date_mismatch_count += 1
                        if len(kickoff_date_mismatches) < 20:
                            kickoff_date_mismatches.append(
                                {"line": line_number, "match_date": match_date, "kickoff_utc": kickoff_utc}
                            )
                except ValueError:
                    kickoff_missing += 1

            identity_time = kickoff_utc or f"{match_date}T{time_value}"
            key = (_normalise(league), season, identity_time, _normalise(home), _normalise(away))
            if all(key):
                if key in seen_keys:
                    duplicate_key_count += 1
                    if len(duplicate_examples) < 20:
                        duplicate_examples.append(
                            {"line": line_number, "league": league, "season": season, "home": home, "away": away}
                        )
                else:
                    seen_keys.add(key)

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
            elif _score(row.get("ht_result", "")) is None:
                reasons.append("malformed_half_time_score")

            if reasons:
                score_conflict_count += 1
                if len(score_conflicts) < 30:
                    score_conflicts.append(
                        {
                            "line": line_number,
                            "league": league,
                            "season": season,
                            "home": home,
                            "away": away,
                            "reasons": reasons,
                        }
                    )

            goal_times, malformed = _goal_times(row.get("all_goal_times", ""))
            if malformed:
                malformed_goal_time_count += 1
                if len(malformed_goal_times) < 20:
                    malformed_goal_times.append({"line": line_number, "value": row.get("all_goal_times", "")})
            if not (row.get("all_goal_times") or "").strip():
                blank_goal_time_rows += 1
                if total_goals is not None and total_goals > 0:
                    blank_goal_time_rows_with_goals += 1
            elif total_goals is not None and len(goal_times) != total_goals:
                goal_time_mismatches += 1
                if len(goal_time_mismatch_examples) < 20:
                    goal_time_mismatch_examples.append(
                        {"line": line_number, "league": league, "home": home, "away": away,
                         "total_goals": total_goals, "goal_time_count": len(goal_times)}
                    )

            first_goal = _integer(row.get("first_goal_time", ""))
            if goal_times and first_goal is None:
                first_goal_time_missing_count += 1
            elif goal_times and first_goal != min(goal_times):
                first_goal_mismatches += 1
                if len(first_goal_mismatch_examples) < 20:
                    first_goal_mismatch_examples.append(
                        {"line": line_number, "first_goal_time": first_goal, "minimum_goal_time": min(goal_times)}
                    )

            target = _target_for(country, league_name)
            if target:
                target_counts[target] += 1
                target_seasons[target].add(season)

    targets = {
        target: {
            "covered": target_counts[target] > 0,
            "rows": target_counts[target],
            "seasons": sorted(target_seasons[target]),
        }
        for target in TARGETS
    }
    score_integrity = duplicate_key_count == 0 and score_conflict_count == 0
    report = {
        "schema_version": 1,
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
            "league_rows": [
                {"league_code": code, "league_name": name, "country": country, "rows": count}
                for (code, name, country), count in sorted(league_counts.items())
            ],
            "season_rows": dict(sorted(season_counts.items())),
        },
        "integrity": {
            "duplicate_match_keys": duplicate_key_count,
            "score_conflict_count": score_conflict_count,
            "score_conflicts": score_conflicts,
            "kickoff_missing_or_invalid_count": kickoff_missing,
            "kickoff_utc_date_mismatch_count": kickoff_date_mismatch_count,
            "kickoff_utc_date_mismatch_examples": kickoff_date_mismatches,
            "missing_half_time_score_count": missing_half_time_scores,
            "score_integrity_pass": score_integrity,
            "duplicate_examples": duplicate_examples,
        },
        "goal_time_quality": {
            "blank_goal_time_rows": blank_goal_time_rows,
            "blank_goal_time_rows_with_goals": blank_goal_time_rows_with_goals,
            "goal_time_count_mismatch_rows": goal_time_mismatches,
            "malformed_goal_time_rows": malformed_goal_time_count,
            "first_goal_time_missing_rows": first_goal_time_missing_count,
            "first_goal_time_mismatch_rows": first_goal_mismatches,
            "goal_time_mismatch_examples": goal_time_mismatch_examples,
            "malformed_goal_time_examples": malformed_goal_times,
            "first_goal_time_mismatch_examples": first_goal_mismatch_examples,
            "eligible_for_model_features": False,
            "note": (
                "A blank goal-time list alone does not establish a goalless match; compare it with total_goals. "
                "Stoppage-time minutes use continuous minute numbering; use the half-time score, not a minute <=45 cut, "
                "for half boundaries."
            ),
        },
        "target_competition_coverage": targets,
        "qualification": {
            "status": "QUARANTINE_ONLY",
            "score_integrity": "PASS" if score_integrity else "FAIL",
            "historical_results_canonical_ingestion": False,
            "training_enabled": False,
            "prediction_enabled": False,
            "reason": (
                "Pinned historical snapshot requires independent official sampling, target coverage review, "
                "and source-lineage assessment before canonical ingestion."
            ),
        },
        "known_limitations": [
            "Snapshot covers completed seasons through 2026-07-05; it is not a 2026/27 live source.",
            "No player records, lineups, xG, event timelines or tracking data are included.",
            "Goal-time fields are incomplete and have known score-count conflicts; do not use them as model features.",
            "Play-off ties decided after extra time or penalties are excluded from the described dataset.",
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
        "",
        "## Integrity",
        "",
        f"- Duplicate match keys: {integrity['duplicate_match_keys']}",
        f"- Score conflicts: {integrity['score_conflict_count']}",
        f"- Missing/invalid kickoff UTC: {integrity['kickoff_missing_or_invalid_count']}",
        f"- Kickoff/date mismatches: {integrity['kickoff_utc_date_mismatch_count']}",
        f"- Half-time scores missing: {integrity['missing_half_time_score_count']}",
        f"- Score integrity: **{'PASS' if integrity['score_integrity_pass'] else 'FAIL'}**",
        "",
        "## Goal-time quality (not model eligible)",
        "",
        f"- Blank goal-time rows (includes goalless matches): {goal_times['blank_goal_time_rows']}",
        f"- Blank goal-time rows despite goals scored: {goal_times['blank_goal_time_rows_with_goals']}",
        f"- Goal-time count mismatches: {goal_times['goal_time_count_mismatch_rows']}",
        f"- Malformed goal-time rows: {goal_times['malformed_goal_time_rows']}",
        f"- Missing first-goal-time values with a goal-time list: {goal_times['first_goal_time_missing_rows']}",
        f"- First-goal-time mismatches: {goal_times['first_goal_time_mismatch_rows']}",
        "",
        "## Target competition coverage",
        "",
        "| Target | Present | Rows | Seasons |",
        "|---|---:|---:|---|",
    ]
    for target, values in report["target_competition_coverage"].items():
        lines.append(
            f"| {target} | {'yes' if values['covered'] else 'no'} | "
            f"{values['rows']} | {', '.join(values['seasons']) or '—'} |"
        )
    lines.extend(
        [
            "",
            "## Qualification boundary",
            "",
            "This snapshot remains quarantined. No canonical ingestion, training, feature promotion or prediction is enabled.",
            "Score correctness and target coverage must be validated independently. Goal-time fields are explicitly excluded.",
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
                "score_integrity": report["qualification"]["score_integrity"],
                "status": report["qualification"]["status"],
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
