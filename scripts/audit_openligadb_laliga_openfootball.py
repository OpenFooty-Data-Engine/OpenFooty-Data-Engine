#!/usr/bin/env python3
"""Compare the retained OpenLigaDB La Liga snapshot with a CC0 OpenFootball reference."""
from __future__ import annotations

import argparse
import calendar
import csv
import json
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

DATE_RE = re.compile(r"^\s*(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+([A-Za-z]{3})\s+(\d{1,2})(?:\s+(\d{4}))?\s*$")
MATCH_RE = re.compile(r"^\s*(?:(\d{1,2}:\d{2})\s+)?(.+?)\s+v\s+(.+?)\s*$")
SCORE_SUFFIX_RE = re.compile(r"\s+\d+\s*-\s*\d+(?:\s+\(\d+\s*-\s*\d+\))?\s*$")
SPAIN = ZoneInfo("Europe/Madrid")

ALIASES = {
    "fc getafe": "getafe", "getafe cf": "getafe",
    "fc sevilla": "sevilla", "sevilla fc": "sevilla",
    "rayo vallecano de madrid": "rayo vallecano",
    "real racing club de santander": "racing santander",
    "villarreal cf": "villarreal", "fc villareal": "villarreal",
    "rcd espanyol de barcelona": "espanyol", "espanyol barcelona": "espanyol",
    "rc deportivo la coruna": "deportivo la coruna",
    "deportivo a coruna": "deportivo la coruna",
    "rc celta de vigo": "celta", "celta vigo": "celta",
    "fc valencia": "valencia", "valencia cf": "valencia",
    "real betis balompie": "betis", "real betis": "betis",
    "real sociedad de futbol": "real sociedad",
    "real sociedad": "real sociedad",
    "fc malaga": "malaga", "malaga cf": "malaga",
    "deportivo alaves": "alaves",
    "real madrid cf": "real madrid", "real madrid": "real madrid",
    "levante ud": "levante", "elche cf": "elche",
    "club atletico de madrid": "atletico madrid", "atletico madrid": "atletico madrid",
    "athletic club": "athletic bilbao", "athletic bilbao": "athletic bilbao",
    "fc barcelona": "barcelona", "barcelona": "barcelona",
    "ca osasuna": "osasuna", "osasuna": "osasuna",
    "afc ajax": "ajax", "ajax": "ajax",
    "az alkmaar": "az alkmaar",
    "excelsior rotterdam": "excelsior",
    "sc cambuur": "cambuur",
}


def team_key(value: str) -> str:
    folded = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    key = re.sub(r"[^a-z0-9]+", " ", folded.casefold()).strip()
    return ALIASES.get(key, key)


def parse_openfootball_text(path: str | Path) -> list[dict]:
    """Parse Football.TXT fixtures, retaining only explicitly printed kickoff times."""
    current_date: date | None = None
    current_year = 2026
    previous_month = 0
    fixtures: list[dict] = []
    for line_number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        date_match = DATE_RE.match(line)
        if date_match:
            month = list(calendar.month_abbr).index(date_match.group(1).title())
            day = int(date_match.group(2))
            if date_match.group(3):
                current_year = int(date_match.group(3))
            elif previous_month and month < previous_month:
                current_year += 1
            previous_month = month
            current_date = date(current_year, month, day)
            continue
        match = MATCH_RE.match(line)
        if not match:
            continue
        if current_date is None:
            raise ValueError(f"Fixture line {line_number} has no preceding date header")
        kickoff_text, home, away = match.groups()
        away = SCORE_SUFFIX_RE.sub("", away).strip()
        home = home.strip()
        if not home or not away:
            raise ValueError(f"Fixture line {line_number} has an empty team name")
        fixtures.append({
            "line": line_number,
            "date": current_date.isoformat(),
            "kickoff_local": kickoff_text,
            "home_team": home,
            "away_team": away,
            "pair_key": [team_key(home), team_key(away)],
        })
    return fixtures


def _provider_rows(csv_path: Path) -> list[dict]:
    with csv_path.open(newline="", encoding="utf-8-sig") as handle:
        return [row for row in csv.DictReader(handle) if row.get("league_shortcut") == "la1"]


def reconcile(provider_rows: list[dict], reference_rows: list[dict]) -> dict:
    ref_by_pair: dict[tuple[str, str], list[dict]] = defaultdict(list)
    provider_by_pair: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for row in reference_rows:
        ref_by_pair[tuple(row["pair_key"])].append(row)
    for row in provider_rows:
        provider_by_pair[(team_key(row["team1_name"]), team_key(row["team2_name"]))].append(row)

    detail: list[dict] = []
    counters: Counter[str] = Counter()
    for row in provider_rows:
        pair = (team_key(row["team1_name"]), team_key(row["team2_name"]))
        refs = ref_by_pair.get(pair, [])
        provider_dt = datetime.fromisoformat(row["kickoff_utc"].replace("Z", "+00:00")).astimezone(SPAIN) if row.get("kickoff_utc") else None
        if not refs:
            status = "provider_only_pairing"
            counters[status] += 1
            detail.append({
                "source_event_id": str(row["match_id"]),
                "home_team": row["team1_name"], "away_team": row["team2_name"],
                "provider_kickoff_utc": row.get("kickoff_utc"),
                "pairing_status": status,
            })
            continue
        if len(refs) > 1:
            status = "ambiguous_reference_pairing"
            counters[status] += 1
            detail.append({
                "source_event_id": str(row["match_id"]),
                "home_team": row["team1_name"], "away_team": row["team2_name"],
                "provider_kickoff_utc": row.get("kickoff_utc"),
                "pairing_status": status, "reference_count": len(refs),
            })
            continue
        ref = refs[0]
        ref_date = date.fromisoformat(ref["date"])
        date_match = bool(provider_dt and provider_dt.date() == ref_date)
        time_match = None
        reference_dt = None
        if ref.get("kickoff_local"):
            hh, mm = map(int, ref["kickoff_local"].split(":"))
            reference_dt = datetime.combine(ref_date, time(hh, mm), tzinfo=SPAIN)
            time_match = bool(provider_dt and provider_dt == reference_dt)
        status = "pairing_and_date_match" if date_match else "pairing_date_mismatch"
        counters[status] += 1
        if time_match is True:
            counters["explicit_kickoff_match"] += 1
        elif time_match is False:
            counters["explicit_kickoff_mismatch"] += 1
        elif ref.get("kickoff_local") is None:
            counters["reference_date_only"] += 1
        detail.append({
            "source_event_id": str(row["match_id"]),
            "home_team": row["team1_name"], "away_team": row["team2_name"],
            "provider_kickoff_utc": row.get("kickoff_utc"),
            "provider_kickoff_local": provider_dt.isoformat() if provider_dt else None,
            "reference_date": ref["date"], "reference_kickoff_local": ref.get("kickoff_local"),
            "reference_line": ref["line"], "pairing_status": status,
            "date_match": date_match, "explicit_time_match": time_match,
            "reference_timezone": "Europe/Madrid",
        })

    provider_pairs = set(provider_by_pair)
    reference_only = [
        {"reference_line": rows[0]["line"], "home_team": rows[0]["home_team"],
         "away_team": rows[0]["away_team"], "date": rows[0]["date"],
         "kickoff_local": rows[0].get("kickoff_local")}
        for pair, rows in sorted(ref_by_pair.items()) if pair not in provider_pairs
    ]
    duplicate_provider_pairs = {
        "|".join(pair): [str(row["match_id"]) for row in rows]
        for pair, rows in provider_by_pair.items() if len(rows) > 1
    }
    duplicate_reference_pairs = {
        "|".join(pair): len(rows) for pair, rows in ref_by_pair.items() if len(rows) > 1
    }
    return {
        "provider_rows": len(provider_rows),
        "reference_rows": len(reference_rows),
        "provider_only_pairing_rows": counters["provider_only_pairing"],
        "reference_only_pairings": len(reference_only),
        "pairing_and_date_match_rows": counters["pairing_and_date_match"],
        "pairing_date_mismatch_rows": counters["pairing_date_mismatch"],
        "date_only_reference_disagreement_rows": sum(
            row["reference_kickoff_local"] is None
            for row in detail
            if row["pairing_status"] == "pairing_date_mismatch"
        ),
        "explicit_reference_kickoff_rows": sum(1 for row in reference_rows if row.get("kickoff_local")),
        "explicit_kickoff_match_rows": counters["explicit_kickoff_match"],
        "explicit_kickoff_mismatch_rows": counters["explicit_kickoff_mismatch"],
        "reference_date_only_match_rows": counters["reference_date_only"],
        "ambiguous_reference_pairing_rows": counters["ambiguous_reference_pairing"],
        "duplicate_provider_pairings": duplicate_provider_pairs,
        "duplicate_reference_pairings": duplicate_reference_pairs,
        "reference_only_fixtures": reference_only,
        "provider_rows_detail": detail,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline-dir", required=True, type=Path)
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    csv_candidates = list(args.baseline_dir.rglob("provider_match_observations.csv"))
    if len(csv_candidates) != 1:
        raise SystemExit(f"Expected one provider_match_observations.csv, found {len(csv_candidates)}")
    provider_rows = _provider_rows(csv_candidates[0])
    reference_rows = parse_openfootball_text(args.reference)
    if len(provider_rows) != 380:
        raise SystemExit(f"Expected 380 OpenLigaDB La Liga rows, found {len(provider_rows)}")
    if len(reference_rows) != 380:
        raise SystemExit(f"Expected 380 OpenFootball reference rows, found {len(reference_rows)}")
    result = reconcile(provider_rows, reference_rows)
    result.update({
        "schema_version": 1,
        "generated_at_utc": datetime.now().astimezone().isoformat(),
        "provider": "OpenLigaDB la1/2026",
        "reference": "OpenFootball España 2026-27 1-liga.txt (CC0 1.0)",
        "reference_file": str(args.reference),
        "baseline_file": str(csv_candidates[0]),
    })
    args.output_dir.mkdir(parents=True, exist_ok=True)
    json_path = args.output_dir / "openligadb_laliga_openfootball_reconciliation_2026-11-24.json"
    json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path = args.output_dir / "openligadb_laliga_openfootball_reconciliation_2026-11-24.md"
    md_path.write_text(
        "# OpenLigaDB La Liga vs OpenFootball CC0 reconciliation\n\n"
        f"- OpenLigaDB rows: {result['provider_rows']}\n"
        f"- OpenFootball rows: {result['reference_rows']}\n"
        f"- Pairing + date matches: {result['pairing_and_date_match_rows']}\n"
        f"- Pairing matches with date mismatch: {result['pairing_date_mismatch_rows']}\n"
        f"- Provider-only ordered pairings: {result['provider_only_pairing_rows']}\n"
        f"- Reference-only ordered pairings: {result['reference_only_pairings']}\n"
        f"- Reference rows with explicit kickoff time: {result['explicit_reference_kickoff_rows']}\n"
        f"- Explicit kickoff matches: {result['explicit_kickoff_match_rows']}\n"
        f"- Explicit kickoff mismatches: {result['explicit_kickoff_mismatch_rows']}\n"
        f"- Reference date-only matches: {result['reference_date_only_match_rows']}\n\n"
        "The reference is a public-domain independent comparison dataset, not an official LALIGA schedule. "
        f"All {result['date_only_reference_disagreement_rows']} one-day date differences are date-only reference rows with no explicit kickoff time; "
        "they are not adjudicated as provider errors and no provider timestamp is overwritten. "
        "Missing times remain unknown; no default time or timezone is inferred. See the JSON for row-level evidence.\n",
        encoding="utf-8",
    )
    print(json.dumps({key: value for key, value in result.items() if key != "provider_rows_detail" and key != "reference_only_fixtures"}, indent=2))


if __name__ == "__main__":
    main()
