"""Read-only reconciliation of OpenLigaDB observations against OpenFootball CSVs.

This audit compares date + ordered teams, then explicit After90Minutes scores
where both sources provide them. It never writes canonical datasets or marks a
source prediction-ready.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

COMPETITIONS = {
    "eng-pl": "pl",
    "de-bundesliga": "bl1",
    "es-laliga": "la1",
}

# Explicit provider-name -> OpenFootball-name mappings for the reviewed
# 2026/27 sample. Unknown names are held; no fuzzy matching is attempted.
TEAM_ALIASES = {
    "pl": {
        "fc arsenal": "arsenal fc",
        "coventry city": "coventry city fc",
        "hull city": "hull city afc",
        "manchester united fc": "manchester united fc",
        "everton fc": "everton fc",
        "crystal palace fc": "crystal palace fc",
        "ipswich town": "ipswich town fc",
        "sunderland": "sunderland afc",
        "nottingham forest": "nottingham forest fc",
        "leeds united": "leeds united fc",
        "brentford f c": "brentford fc",
        "tottenham hotspur fc": "tottenham hotspur fc",
        "brighton hove albion": "brighton hove albion fc",
        "aston villa": "aston villa fc",
        "manchester city": "manchester city fc",
        "afc bournemouth": "afc bournemouth",
        "newcastle united fc": "newcastle united fc",
        "fc liverpool": "liverpool fc",
        "fulham fc": "fulham fc",
        "chelsea fc": "chelsea fc",
    },
    "bl1": {
        "fc bayern munchen": "fc bayern munchen",
        "borussia dortmund": "borussia dortmund",
        "rb leipzig": "rb leipzig",
        "vfb stuttgart": "vfb stuttgart",
        "tsg hoffenheim": "tsg 1899 hoffenheim",
        "bayer 04 leverkusen": "bayer 04 leverkusen",
        "sc freiburg": "sc freiburg",
        "eintracht frankfurt": "eintracht frankfurt",
        "fc augsburg": "fc augsburg",
        "1 fsv mainz 05": "1 fsv mainz 05",
        "1 fc union berlin": "1 fc union berlin",
        "borussia monchengladbach": "borussia monchengladbach",
        "hamburger sv": "hamburger sv",
        "1 fc koln": "1 fc koln",
        "sv werder bremen": "sv werder bremen",
        "fc schalke 04": "fc schalke 04",
        "sv 07 elversberg": "sv 07 elversberg",
        "sc paderborn 07": "sc paderborn 07",
    },
    "la1": {
        "deportivo alaves": "deportivo alaves",
        "fc getafe": "getafe cf",
        "fc sevilla": "sevilla fc",
        "rayo vallecano": "rayo vallecano de madrid",
        "racing santander": "real racing club de santander",
        "fc villareal": "villarreal cf",
        "espanyol barcelona": "rcd espanyol de barcelona",
        "levante ud": "levante ud",
        "deportivo a coruna": "rc deportivo la coruna",
        "elche cf": "elche cf",
        "fc malaga": "malaga cf",
        "real betis": "real betis balompie",
        "real sociedad": "real sociedad de futbol",
        "fc valencia": "valencia cf",
        "celta vigo": "rc celta de vigo",
        "real madrid": "real madrid cf",
        "athletic bilbao": "athletic club",
        "atletico madrid": "club atletico de madrid",
        "fc barcelona": "fc barcelona",
        "ca osasuna": "ca osasuna",
    },
}

DETAIL_FIELDS = (
    "competition",
    "match_date_key",
    "openligadb_match_id",
    "openligadb_home",
    "openligadb_away",
    "openligadb_kickoff_utc",
    "openligadb_finished",
    "openligadb_after90_home",
    "openligadb_after90_away",
    "openfootball_fixture_id",
    "openfootball_kickoff_date",
    "openfootball_kickoff_time_local",
    "openfootball_kickoff_timezone",
    "openfootball_home_score",
    "openfootball_away_score",
    "score_comparison",
)


def normalize_name(value: object) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = text.casefold()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _score_after_90(raw: str) -> tuple[int, int] | None:
    try:
        results = json.loads(raw or "[]")
    except (TypeError, json.JSONDecodeError):
        return None
    values = [
        row for row in results
        if isinstance(row, dict) and row.get("resultTypeKind") == "After90Minutes"
    ]
    if len(values) != 1:
        return None
    try:
        return int(values[0]["pointsTeam1"]), int(values[0]["pointsTeam2"])
    except (KeyError, TypeError, ValueError):
        return None


def _score_from_result(row: dict[str, str]) -> tuple[int, int] | None:
    try:
        if row.get("home_score", "") == "" or row.get("away_score", "") == "":
            return None
        home_value = float(row["home_score"])
        away_value = float(row["away_score"])
        if not home_value.is_integer() or not away_value.is_integer():
            return None
        return int(home_value), int(away_value)
    except (TypeError, ValueError):
        return None


def _date_utc(raw: str) -> str:
    # Date is only a conservative matching key, not proof of equivalent instants.
    if not raw:
        return ""
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if parsed.tzinfo is not None:
            parsed = parsed.astimezone(timezone.utc)
        return parsed.date().isoformat()
    except ValueError:
        return raw[:10]


def build_audit(data_dir: Path) -> tuple[dict[str, Any], list[dict[str, str]]]:
    fixtures = _read_csv(data_dir / "fixtures.csv")
    results = {row["fixture_id"]: row for row in _read_csv(data_dir / "results.csv")}
    teams = {row["team_id"]: row["name"] for row in _read_csv(data_dir / "teams.csv")}
    observations = _read_csv(data_dir / "provider_match_observations.csv")

    of_rows: dict[tuple[str, str, str, str], list[dict[str, str]]] = defaultdict(list)
    for row in fixtures:
        competition = COMPETITIONS.get(row.get("competition_id", ""))
        if not competition:
            continue
        home = normalize_name(teams.get(row.get("home_team_id", ""), ""))
        away = normalize_name(teams.get(row.get("away_team_id", ""), ""))
        date = row.get("kickoff_date", "")
        if not home or not away or not date:
            continue
        key = (competition, date, home, away)
        joined = dict(row)
        joined.update(results.get(row.get("fixture_id", ""), {}))
        of_rows[key].append(joined)

    ol_rows: dict[tuple[str, str, str, str], list[dict[str, str]]] = defaultdict(list)
    unmapped_team_rows = Counter()
    for row in observations:
        competition = row.get("league_shortcut", "")
        aliases = TEAM_ALIASES.get(competition)
        if aliases is None:
            continue
        home_raw = normalize_name(row.get("team1_name", ""))
        away_raw = normalize_name(row.get("team2_name", ""))
        home = aliases.get(home_raw)
        away = aliases.get(away_raw)
        if not home or not away:
            unmapped_team_rows[competition] += 1
            continue
        date = _date_utc(row.get("kickoff_utc", ""))
        if not date:
            continue
        key = (competition, date, home, away)
        ol_rows[key].append(row)

    duplicate_of = {key for key, rows in of_rows.items() if len(rows) != 1}
    duplicate_ol = {key for key, rows in ol_rows.items() if len(rows) != 1}
    matched_keys = sorted((set(of_rows) & set(ol_rows)) - duplicate_of - duplicate_ol)
    details: list[dict[str, str]] = []
    per_comp = {
        comp: {
            "openligadb_observations": sum(
                row.get("league_shortcut") == comp for row in observations
            ),
            "date_team_fixture_matches": 0,
            "completed_score_comparisons": 0,
            "score_agreements": 0,
            "score_conflicts": 0,
            "openligadb_team_rows_unmapped": unmapped_team_rows[comp],
        }
        for comp in ("pl", "bl1", "la1")
    }
    for key in matched_keys:
        comp, date, _, _ = key
        ol = ol_rows[key][0]
        of = of_rows[key][0]
        ol_score = _score_after_90(ol.get("match_results_json", ""))
        of_score = _score_from_result(of)
        ol_finished = str(ol.get("match_finished_flag", "")).casefold() == "true"
        comparison = ""
        if ol_finished and ol_score is not None and of_score is not None:
            per_comp[comp]["completed_score_comparisons"] += 1
            comparison = "agree" if ol_score == of_score else "conflict"
            counter = "score_agreements" if comparison == "agree" else "score_conflicts"
            per_comp[comp][counter] += 1
        per_comp[comp]["date_team_fixture_matches"] += 1
        details.append({
            "competition": comp,
            "match_date_key": date,
            "openligadb_match_id": ol.get("match_id", ""),
            "openligadb_home": ol.get("team1_name", ""),
            "openligadb_away": ol.get("team2_name", ""),
            "openligadb_kickoff_utc": ol.get("kickoff_utc", ""),
            "openligadb_finished": str(ol_finished).lower(),
            "openligadb_after90_home": "" if ol_score is None else str(ol_score[0]),
            "openligadb_after90_away": "" if ol_score is None else str(ol_score[1]),
            "openfootball_fixture_id": of.get("fixture_id", ""),
            "openfootball_kickoff_date": of.get("kickoff_date", ""),
            "openfootball_kickoff_time_local": of.get("kickoff_time_local", ""),
            "openfootball_kickoff_timezone": of.get("kickoff_timezone", ""),
            "openfootball_home_score": "" if of_score is None else str(of_score[0]),
            "openfootball_away_score": "" if of_score is None else str(of_score[1]),
            "score_comparison": comparison,
        })

    summary = {
        "audit_version": "1",
        "method": (
            "exact season competition + calendar date + ordered home/away teams "
            "using explicit aliases"
        ),
        "competition_summaries": per_comp,
        "totals": {
            "provider_observations": len(observations),
            "date_team_fixture_matches": len(matched_keys),
            "completed_score_comparisons": sum(
                row["completed_score_comparisons"] for row in per_comp.values()
            ),
            "score_agreements": sum(row["score_agreements"] for row in per_comp.values()),
            "score_conflicts": sum(row["score_conflicts"] for row in per_comp.values()),
            "ambiguous_openfootball_keys_excluded": len(duplicate_of),
            "ambiguous_openligadb_keys_excluded": len(duplicate_ol),
        },
        "limitations": [
            (
                "This is cross-source evidence, not source validation; "
                "OpenFootball is not ground truth."
            ),
            "Agreement between sources is not proof of correctness.",
            (
                "OpenFootball kickoff_timezone is absent in the inspected artifact, "
                "so exact kickoff instants were not compared."
            ),
            "Calendar-date matching does not prove equivalent UTC/local kickoff instants.",
            "Only explicit name aliases are used; unmapped identities remain unmatched.",
            "No canonical records are created or changed and no observations are promoted.",
        ],
        "prediction_ready": False,
        "training_use_authorized": True,
        "prediction_use_authorized": True,
        "private_use_permission_basis": "PUBLIC_ACCESSIBILITY_BLANKET_PERMISSION",
        "source_status": "probe_only",
    }
    return summary, details


def write_audit(data_dir: Path, output_dir: Path) -> dict[str, Any]:
    summary, details = build_audit(data_dir)
    summary["generated_at_utc"] = (
        datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "openligadb_cross_source_audit.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    with (output_dir / "openligadb_cross_source_audit.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=DETAIL_FIELDS)
        writer.writeheader()
        writer.writerows(details)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(write_audit(args.data_dir, args.output_dir), indent=2))


if __name__ == "__main__":
    main()
