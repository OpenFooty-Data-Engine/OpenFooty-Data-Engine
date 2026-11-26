"""Audit the pinned OpenFootball 2026 FIFA World Cup Football.TXT files."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from .source_control import source_permission_snapshot

REPOSITORY = "openfootball/worldcup"
REVISION = "25260b1d629c74ade80b5724b0b7e21cd1104458"
BASE = f"https://raw.githubusercontent.com/{REPOSITORY}/{REVISION}"
GROUP_PATH = "2026--canada-usa-mexico/cup.txt"
KNOCKOUT_PATH = "2026--canada-usa-mexico/cup_finals.txt"
LICENSE_PATH = "LICENSE.md"

DATE_RE = re.compile(
    r"^(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+"
    r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|"
    r"January|February|March|April|June|July|August|September|October|November|December)"
    r"\s+(\d{1,2})(?:\s+(\d{4}))?$"
)
PREFIX_RE = re.compile(
    r"^(?:\((?P<number>\d{1,3})\)\s*)?"
    r"(?:(?P<time>\d{1,2}:\d{2})\s+(?P<zone>UTC(?:[+-]\d{1,2}(?::\d{2})?|±0))\s+)?"
    r"(?P<body>.+)$"
)
SCORE_RE = re.compile(r"\s(?P<hg>\d{1,2})-(?P<ag>\d{1,2})(?P<tail>.*)$")
PENALTY_RE = re.compile(r"(\d{1,2})-(\d{1,2})\s+pen\.", re.IGNORECASE)


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _parse_date(line: str, year: int) -> date | None:
    match = DATE_RE.fullmatch(line.strip())
    if not match:
        return None
    month_name, day_text, explicit_year = match.groups()
    month = datetime.strptime(month_name[:3], "%b").month
    return date(int(explicit_year or year), month, int(day_text))


def _away_name(tail: str) -> str:
    value = tail.split("@", 1)[0].split("##", 1)[0]
    value = PENALTY_RE.sub(" ", value)
    value = re.sub(r"\([^)]*\)", " ", value)
    value = re.sub(r"\ba\.e\.t\.?", " ", value, flags=re.IGNORECASE)
    value = re.sub(r"\b(?:pen\.|PSO|AET)\b", " ", value, flags=re.IGNORECASE)
    value = value.replace(",", " ").replace(";", " ")
    return " ".join(value.split()).strip()


def _penalties_agree(actual_home: int | None, actual_away: int | None, expected: list[int] | None) -> bool:
    if expected is None:
        return actual_home is None and actual_away is None
    return [actual_home, actual_away] == expected


def parse_matches(content: str, *, stage: str, source_url: str) -> list[dict[str, Any]]:
    """Parse match rows while retaining source-native metadata and missingness."""
    if stage not in {"group_stage", "knockout"}:
        raise ValueError("stage must be group_stage or knockout")
    current_date: date | None = None
    current_round = ""
    matches: list[dict[str, Any]] = []
    for line_number, raw in enumerate(content.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("="):
            continue
        parsed_date = _parse_date(line, 2026)
        if parsed_date:
            current_date = parsed_date
            continue
        if line.startswith("▪"):
            current_round = re.sub(r"^▪+\s*", "", line).strip()
            continue
        if current_date is None:
            continue
        prefix = PREFIX_RE.fullmatch(line)
        if not prefix:
            continue
        score = SCORE_RE.search(prefix.group("body"))
        if not score:
            continue
        home = prefix.group("body")[:score.start()].strip()
        away = _away_name(score.group("tail"))
        if not home or not away:
            continue
        tail = score.group("tail")
        ht = re.search(r"\((\d{1,2})-(\d{1,2})\)", tail)
        penalties = PENALTY_RE.search(tail)
        match_number = prefix.group("number")
        matches.append(
            {
                "stage": stage,
                "source_match_number": int(match_number) if match_number else None,
                "date": current_date.isoformat(),
                "kickoff_time_local": prefix.group("time") or "",
                "kickoff_timezone": prefix.group("zone") or "",
                "round": current_round,
                "home_team": home,
                "away_team": away,
                "home_score": int(score.group("hg")),
                "away_score": int(score.group("ag")),
                "half_time_home_score": int(ht.group(1)) if ht else None,
                "half_time_away_score": int(ht.group(2)) if ht else None,
                "extra_time": bool(re.search(r"\ba\.e\.t\.", tail, re.IGNORECASE)),
                "penalties_home": int(penalties.group(1)) if penalties else None,
                "penalties_away": int(penalties.group(2)) if penalties else None,
                "venue": raw.split("@", 1)[1].split("##", 1)[0].strip() if "@" in raw else "",
                "source_url": source_url,
                "source_line_number": line_number,
                "source_line_sha256": sha256_bytes(raw.encode("utf-8")),
            }
        )
    return matches


def audit_worldcup(
    group_file: str | Path,
    knockout_file: str | Path,
    license_file: str | Path,
    *,
    retrieved_at_utc: str | None = None,
    run_id: str | None = None,
) -> dict[str, Any]:
    group_bytes = Path(group_file).read_bytes()
    knockout_bytes = Path(knockout_file).read_bytes()
    license_bytes = Path(license_file).read_bytes()
    group_text = group_bytes.decode("utf-8-sig")
    knockout_text = knockout_bytes.decode("utf-8-sig")
    license_text = license_bytes.decode("utf-8-sig")
    group_url = f"{BASE}/{GROUP_PATH}"
    knockout_url = f"{BASE}/{KNOCKOUT_PATH}"
    group_matches = parse_matches(group_text, stage="group_stage", source_url=group_url)
    knockout_matches = parse_matches(knockout_text, stage="knockout", source_url=knockout_url)
    matches = group_matches + knockout_matches

    keys: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for row in matches:
        key = (row["date"], row["home_team"].casefold(), row["away_team"].casefold())
        keys.setdefault(key, []).append(row)
    duplicate_groups = [
        {"date": key[0], "home": key[1], "away": key[2], "count": len(values)}
        for key, values in keys.items()
        if len(values) > 1
    ]
    numbered = [row["source_match_number"] for row in knockout_matches]
    expected_numbers = list(range(73, 105))
    missing_numbers = sorted(set(expected_numbers) - set(numbered))
    extra_numbers = sorted(set(numbered) - set(expected_numbers))

    official_samples = [
        {
            "date": "2026-06-28", "home": "South Africa", "away": "Canada",
            "home_score": 0, "away_score": 1, "penalties": None,
            "url": "https://www.fifa.com/en/articles/match-schedule-fixtures-results-teams-stadiums",
        },
        {
            "date": "2026-06-29", "home": "Germany", "away": "Paraguay",
            "home_score": 1, "away_score": 1, "penalties": [3, 4],
            "url": "https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/articles/germany-paraguay-review-highlights",
        },
        {
            "date": "2026-07-07", "home": "Switzerland", "away": "Colombia",
            "home_score": 0, "away_score": 0, "penalties": [4, 3],
            "url": "https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/articles/switzerland-colombia-match-report-highlights",
        },
        {
            "date": "2026-07-14", "home": "France", "away": "Spain",
            "home_score": 0, "away_score": 2, "penalties": None,
            "url": "https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/articles/match-schedule-fixtures-results-teams-stadiums",
        },
        {
            "date": "2026-07-18", "home": "France", "away": "England",
            "home_score": 4, "away_score": 6, "penalties": None,
            "url": "https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/articles/france-england-report-highlights-bronze-final",
        },
        {
            "date": "2026-07-19", "home": "Spain", "away": "Argentina",
            "home_score": 1, "away_score": 0, "penalties": None,
            "url": "https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/articles/spain-argentina-final-report-highlights",
        },
    ]
    sample_results = []
    for expected in official_samples:
        found = [
            row for row in matches
            if row["date"] == expected["date"]
            and row["home_team"] == expected["home"]
            and row["away_team"] == expected["away"]
        ]
        matched = len(found) == 1
        if matched:
            row = found[0]
            score_ok = (row["home_score"], row["away_score"]) == (
                expected["home_score"], expected["away_score"]
            )
            penalties_ok = _penalties_agree(
                row["penalties_home"], row["penalties_away"], expected["penalties"]
            )
        else:
            score_ok = False
            penalties_ok = False
        sample_results.append(
            {
                "date": expected["date"],
                "home": expected["home"],
                "away": expected["away"],
                "official_home_score": expected["home_score"],
                "official_away_score": expected["away_score"],
                "official_penalties": expected["penalties"],
                "match_found_unique": matched,
                "score_agrees": score_ok,
                "penalties_agree": penalties_ok,
                "official_source_url": expected["url"],
            }
        )

    license_cc0 = "CC0 1.0 Universal" in license_text
    all_scored = all(isinstance(row["home_score"], int) and isinstance(row["away_score"], int) for row in matches)
    all_dates = all(row["date"] for row in matches)
    all_teams = all(row["home_team"] and row["away_team"] for row in matches)
    official_pass = all(
        row["match_found_unique"] and row["score_agrees"] and row["penalties_agree"]
        for row in sample_results
    )
    retrieved = retrieved_at_utc or datetime.now(timezone.utc).isoformat()
    dates = sorted(row["date"] for row in matches)
    teams = sorted({row["home_team"] for row in matches} | {row["away_team"] for row in matches})
    report = {
        "schema_version": 1,
        "report_type": "openfootball_worldcup_2026_results_audit",
        "retrieved_at_utc": retrieved,
        "run_id": run_id,
        "source": {
            "source_id": "openfootball_worldcup_2026",
            "source_family_id": "openfootball",
            "repository": REPOSITORY,
            "pinned_revision": REVISION,
            "repository_head_at_discovery": REVISION,
            "repository_head_committed_at_utc": "2026-10-21T16:00:19Z",
            "license": "CC0-1.0" if license_cc0 else "UNKNOWN",
            "attribution": "OpenFootball (CC0 1.0)",
            "files": [
                {
                    "path": GROUP_PATH,
                    "url": group_url,
                    "size_bytes": len(group_bytes),
                    "sha256": sha256_bytes(group_bytes),
                    "last_path_commit": "4b8415d5574cfa1b2531c7affa3e595ceed5d0b2",
                    "last_path_commit_at_utc": "2026-08-11T18:49:13Z",
                    "parsed_rows": len(group_matches),
                },
                {
                    "path": KNOCKOUT_PATH,
                    "url": knockout_url,
                    "size_bytes": len(knockout_bytes),
                    "sha256": sha256_bytes(knockout_bytes),
                    "last_path_commit": "bbddd21ecfbf1bd6d2e1cf838e8e885574705e47",
                    "last_path_commit_at_utc": "2026-07-29T11:40:19Z",
                    "parsed_rows": len(knockout_matches),
                },
                {
                    "path": LICENSE_PATH,
                    "url": f"{BASE}/{LICENSE_PATH}",
                    "size_bytes": len(license_bytes),
                    "sha256": sha256_bytes(license_bytes),
                    "license_verified": license_cc0,
                },
            ],
            "independence_note": "This is the OpenFootball source family. It is not independent corroboration for OpenFootball football.json or other OpenFootball regional repositories.",
            "source_permissions": source_permission_snapshot("openfootball_worldcup_2026"),
        },
        "summary": {
            "matches_parsed": len(matches),
            "group_stage_matches": len(group_matches),
            "knockout_matches": len(knockout_matches),
            "unique_match_keys": len(keys),
            "duplicate_match_key_groups": len(duplicate_groups),
            "missing_or_invalid_scores": sum(not isinstance(row["home_score"], int) or not isinstance(row["away_score"], int) for row in matches),
            "team_count": len(teams),
            "first_match_date": dates[0] if dates else None,
            "last_match_date": dates[-1] if dates else None,
            "extra_time_matches": sum(row["extra_time"] for row in matches),
            "penalty_shootout_matches": sum(row["penalties_home"] is not None for row in matches),
            "knockout_match_numbers_unique": len(set(numbered)) == len(numbered),
            "missing_knockout_match_numbers": missing_numbers,
            "unexpected_knockout_match_numbers": extra_numbers,
        },
        "integrity": {
            "duplicate_examples": duplicate_groups[:20],
            "all_rows_have_dates": all_dates,
            "all_rows_have_two_teams": all_teams,
            "all_rows_have_scores": all_scored,
            "expected_total_104": len(matches) == 104,
            "expected_group_stage_72": len(group_matches) == 72,
            "expected_knockout_32": len(knockout_matches) == 32,
            "knockout_numbers_73_to_104": not missing_numbers and not extra_numbers and len(set(numbered)) == 32,
            "pass": (
                license_cc0 and len(matches) == 104 and len(group_matches) == 72
                and len(knockout_matches) == 32 and not duplicate_groups and all_scored
                and all_dates and all_teams and not missing_numbers and not extra_numbers
            ),
        },
        "official_validation": {
            "sample_size": len(sample_results),
            "matches_agreeing": sum(row["match_found_unique"] and row["score_agrees"] and row["penalties_agree"] for row in sample_results),
            "matches_checked": sample_results,
            "status": "PASS_BOUNDED_SAMPLE" if official_pass else "FAIL",
            "scope_note": "Six selected fixtures spanning the round of 32, round of 16, semi-final, bronze final and final. This is not full 104-match independent validation.",
        },
        "qualification": {
            "status": "CANDIDATE_ONLY",
            "canonical_ingestion": False,
            "training_enabled": False,
            "prediction_enabled": False,
            "reason": "Pinned CC0 results archive passes structural checks and six selected FIFA official score/penalty checks. Full tournament-wide official reconciliation, source-family independence, chronology and model-use qualification remain separate gates.",
        },
        "matches": matches,
    }
    return report


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# OpenFootball FIFA World Cup 2026 audit",
        "",
        f"- Retrieved: {report['retrieved_at_utc']}",
        f"- Pinned repository revision: `{report['source']['pinned_revision']}`",
        f"- Licence: {report['source']['license']}",
        f"- Matches: {summary['matches_parsed']} ({summary['group_stage_matches']} group stage + {summary['knockout_matches']} knockout)",
        f"- Date range: {summary['first_match_date']} to {summary['last_match_date']}",
        f"- Teams: {summary['team_count']}",
        f"- Duplicate keys: {summary['duplicate_match_key_groups']}",
        f"- Official selected sample: {report['official_validation']['matches_agreeing']}/{report['official_validation']['sample_size']}",
        f"- Structural integrity: {'PASS' if report['integrity']['pass'] else 'FAIL'}",
        f"- Qualification: **{report['qualification']['status']}**",
        "",
        "## Boundaries",
        "",
        "- CC0 data from OpenFootball; this is one source family and not independent corroboration for other OpenFootball datasets.",
        "- Selected FIFA validation is a six-match sample, not full-tournament validation.",
        "- This audit is read-only. No canonical ingestion, model training or prediction is enabled.",
        "- Preserve the exact source revision, file hashes, original score, extra-time flag and penalty-shootout score separately.",
        "",
        "## Official validation sample",
        "",
        "| Date | Match | Score | Penalties | Match found | Score agrees |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for row in report["official_validation"]["matches_checked"]:
        score = f"{row['official_home_score']}-{row['official_away_score']}"
        penalties = "—" if row["official_penalties"] is None else f"{row['official_penalties'][0]}-{row['official_penalties'][1]}"
        lines.append(
            f"| {row['date']} | {row['home']} – {row['away']} | {score} | {penalties} | "
            f"{row['match_found_unique']} | {row['score_agrees'] and row['penalties_agree']} |"
        )
    lines.extend(["", "Attribution: OpenFootball (CC0 1.0).", ""])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group-file", required=True)
    parser.add_argument("--knockout-file", required=True)
    parser.add_argument("--license-file", required=True)
    parser.add_argument("--run-id")
    parser.add_argument("--output-json", required=True)
    parser.add_argument("--output-markdown", required=True)
    args = parser.parse_args()
    report = audit_worldcup(
        args.group_file, args.knockout_file, args.license_file, run_id=args.run_id
    )
    out_json = Path(args.output_json)
    out_md = Path(args.output_markdown)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    out_md.write_text(render_markdown(report), encoding="utf-8")
    print(json.dumps({
        "matches": report["summary"]["matches_parsed"],
        "group_stage": report["summary"]["group_stage_matches"],
        "knockout": report["summary"]["knockout_matches"],
        "official_sample": report["official_validation"]["matches_agreeing"],
        "integrity_pass": report["integrity"]["pass"],
        "qualification": report["qualification"]["status"],
    }))
    return 0 if report["integrity"]["pass"] and report["official_validation"]["status"] == "PASS_BOUNDED_SAMPLE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
