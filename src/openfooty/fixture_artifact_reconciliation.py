"""Conservatively reconcile football-data.org and OpenFootball fixture artifacts.

Matches are candidate identity links only: competition, source-calendar date,
and ordered normalized team names. No timezone or lifecycle is inferred.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import unicodedata
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

COMPETITION_MAP = {
    "Premier League": "eng-pl",
    "Championship": "eng-championship",
    "Bundesliga": "de-bundesliga",
    "Ligue 1": "fr-ligue-1",
    "La Liga": "es-laliga",
    "Serie A": "it-serie-a",
    "Eredivisie": "nl-eredivisie",
    "Primeira Liga": "pt-primeira-liga",
}


def normalize_team_name(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "").casefold()
    value = "".join(char for char in value if not unicodedata.combining(char))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", value).split())


def _read_csv(archive: zipfile.ZipFile, name: str) -> list[dict[str, str]]:
    with archive.open(name) as stream:
        return list(csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8")))


def load_openfootball(path: Path, start_date: str, end_date: str) -> list[dict[str, Any]]:
    with zipfile.ZipFile(path) as archive:
        fixtures = _read_csv(archive, "processed/fixtures.csv")
        teams = {
            row["team_id"]: row["name"]
            for row in _read_csv(archive, "processed/teams.csv")
        }

    selected = []
    for row in fixtures:
        date = row.get("kickoff_date", "")
        if not start_date <= date <= end_date:
            continue
        selected.append({
            "fixture_id": row["fixture_id"],
            "competition_id": row["competition_id"],
            "date": date,
            "home_team": teams[row["home_team_id"]],
            "away_team": teams[row["away_team_id"]],
            "kickoff_time_local": row.get("kickoff_time_local", ""),
            "kickoff_timezone": row.get("kickoff_timezone", ""),
            "lifecycle": row.get("status", "unknown"),
        })
    return selected


def load_football_data(path: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    with zipfile.ZipFile(path) as archive:
        report = json.loads(archive.read("probe_report.json"))
    return report, report["provider_result"]["records"]


def reconcile_records(
    football_data_records: list[dict[str, Any]],
    openfootball_records: list[dict[str, Any]],
    *,
    start_date: str,
    end_date: str,
) -> dict[str, Any]:
    openfootball_index: dict[tuple[str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in openfootball_records:
        key = (
            row["competition_id"],
            row["date"],
            normalize_team_name(row["home_team"]),
            normalize_team_name(row["away_team"]),
        )
        openfootball_index[key].append(row)

    fd_index: dict[tuple[str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in football_data_records:
        competition_id = COMPETITION_MAP.get(row.get("target_competition", ""), "")
        kickoff = row.get("kickoff_utc", "")
        key = (
            competition_id,
            kickoff[:10],
            normalize_team_name(row.get("home_team", "")),
            normalize_team_name(row.get("away_team", "")),
        )
        fd_index[key].append(row)

    matched = []
    unmatched_fd = []
    ambiguous_fd = []
    used_openfootball_ids = set()

    for key, fd_rows in fd_index.items():
        candidates = openfootball_index.get(key, [])
        if len(fd_rows) == 1 and len(candidates) == 1:
            fd_row = fd_rows[0]
            of_row = candidates[0]
            used_openfootball_ids.add(of_row["fixture_id"])
            matched.append({
                "football_data_event_id": fd_row.get("provider_event_id"),
                "openfootball_fixture_id": of_row["fixture_id"],
                "competition": fd_row.get("target_competition"),
                "source_calendar_date": key[1],
                "home_team": fd_row.get("home_team"),
                "away_team": fd_row.get("away_team"),
                "football_data_kickoff_utc": fd_row.get("kickoff_utc"),
                "football_data_lifecycle_raw": fd_row.get("lifecycle_raw"),
                "openfootball_local_time": of_row.get("kickoff_time_local") or None,
                "openfootball_timezone": of_row.get("kickoff_timezone") or None,
                "openfootball_lifecycle": of_row.get("lifecycle"),
                "kickoff_equivalence": (
                    "not_comparable_missing_openfootball_timezone"
                    if not of_row.get("kickoff_timezone")
                    else "requires_timezone_aware_comparison"
                ),
                "candidate_only": True,
            })
        elif len(fd_rows) > 1 or len(candidates) > 1:
            ambiguous_fd.extend(str(row.get("provider_event_id")) for row in fd_rows)
        else:
            unmatched_fd.extend(str(row.get("provider_event_id")) for row in fd_rows)

    unmatched_of = [
        row["fixture_id"]
        for row in openfootball_records
        if row["fixture_id"] not in used_openfootball_ids
    ]
    lifecycle_counts = Counter(
        row.get("lifecycle", "unknown") for row in openfootball_records
    )
    matches_by_competition = Counter(row["competition"] for row in matched)

    return {
        "report_id": "football_data_openfootball_fixture_candidate_reconciliation",
        "window": {
            "start_date": start_date,
            "end_date": end_date,
            "date_basis": "source calendar date",
        },
        "inputs": {
            "football_data_records": len(football_data_records),
            "openfootball_records": len(openfootball_records),
            "football_data_records_with_explicit_utc": sum(
                bool(row.get("kickoff_utc")) for row in football_data_records
            ),
            "openfootball_records_with_local_clock": sum(
                bool(row.get("kickoff_time_local")) for row in openfootball_records
            ),
            "openfootball_records_with_explicit_timezone": sum(
                bool(row.get("kickoff_timezone")) for row in openfootball_records
            ),
        },
        "matching": {
            "method": (
                "exact competition crosswalk + source-calendar date + "
                "ordered normalized home/away names"
            ),
            "fuzzy_matching": False,
            "candidate_matches": len(matched),
            "unmatched_football_data_records": len(unmatched_fd),
            "unmatched_openfootball_records": len(unmatched_of),
            "ambiguous_football_data_records": len(ambiguous_fd),
            "matched_by_competition": dict(sorted(matches_by_competition.items())),
            "matched_openfootball_rows_with_local_clock": sum(
                bool(row["openfootball_local_time"]) for row in matched
            ),
        },
        "openfootball_lifecycle_counts": dict(sorted(lifecycle_counts.items())),
        "candidate_pairs": matched,
        "unmatched_football_data_event_ids": unmatched_fd,
        "ambiguous_football_data_event_ids": ambiguous_fd,
        "unmatched_openfootball_fixture_ids": unmatched_of,
        "interpretation": {
            "candidate_matches_are_canonical_identity": False,
            "kickoff_equivalence_established": False,
            "lifecycle_equivalence_established": False,
            "timezone_inferred": False,
            "lifecycle_inferred": False,
            "canonical_ingestion": False,
            "prediction_use_enabled": False,
            "reason": (
                "OpenFootball has no explicit timezone for these rows and lifecycle "
                "is unknown; matching source-calendar date and ordered teams cannot "
                "establish exact UTC event identity."
            ),
        },
    }


def render_markdown(report: dict[str, Any]) -> str:
    inputs = report["inputs"]
    matching = report["matching"]
    lines = [
        "# football-data.org / OpenFootball fixture candidate reconciliation",
        "",
        (
            f"Window: {report['window']['start_date']} to "
            f"{report['window']['end_date']} (source-calendar dates)."
        ),
        "",
        "## Counts",
        "",
        f"- football-data.org records: {inputs['football_data_records']}",
        f"- OpenFootball records: {inputs['openfootball_records']}",
        f"- Candidate matches: {matching['candidate_matches']}",
        f"- Unmatched football-data.org records: {matching['unmatched_football_data_records']}",
        f"- Unmatched OpenFootball records: {matching['unmatched_openfootball_records']}",
        f"- Ambiguous football-data.org records: {matching['ambiguous_football_data_records']}",
        (
            "- Matched OpenFootball rows with a local clock: "
            f"{matching['matched_openfootball_rows_with_local_clock']}"
        ),
        (
            "- OpenFootball rows with a local clock: "
            f"{inputs['openfootball_records_with_local_clock']}/"
            f"{inputs['openfootball_records']}"
        ),
        (
            "- OpenFootball rows with explicit timezone: "
            f"{inputs['openfootball_records_with_explicit_timezone']}/"
            f"{inputs['openfootball_records']}"
        ),
        "",
        "## Candidate matches by competition",
        "",
    ]
    lines.extend(
        f"- {name}: {count}"
        for name, count in matching["matched_by_competition"].items()
    )
    lines += [
        "",
        "## Interpretation and limits",
        "",
        (
            "- Matching uses an explicit competition crosswalk, source-calendar date, "
            "and exact normalized ordered home/away names; no fuzzy matching is used."
        ),
        "- These are candidate pairs, not canonical fixture identity or exact kickoff matches.",
        (
            "- football-data.org provides explicit UTC kickoffs, but OpenFootball has "
            "no explicit timezone on these rows. A local clock cannot be converted "
            "to UTC without that missing timezone."
        ),
        (
            "- OpenFootball lifecycle remains unknown; the football-data.org lifecycle "
            "value is preserved separately and is not copied across providers."
        ),
        "- No timezone or lifecycle is inferred; no canonical ingestion or prediction use is enabled.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--openfootball-zip", type=Path, required=True)
    parser.add_argument("--football-data-zip", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-md", type=Path, required=True)
    args = parser.parse_args()

    fd_report, fd_records = load_football_data(args.football_data_zip)
    scope = fd_report["requested_scope"]
    of_records = load_openfootball(
        args.openfootball_zip,
        scope["date_from_utc"],
        scope["date_to_utc"],
    )
    report = reconcile_records(
        fd_records,
        of_records,
        start_date=scope["date_from_utc"],
        end_date=scope["date_to_utc"],
    )
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_md.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    args.output_md.write_text(render_markdown(report), encoding="utf-8")
    print(json.dumps(report["matching"], indent=2))


if __name__ == "__main__":
    main()
