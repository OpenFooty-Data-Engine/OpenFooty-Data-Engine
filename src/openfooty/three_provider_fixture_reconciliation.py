"""Offline three-provider fixture overlap audit for retained Actions artifacts.

This is a diagnostic candidate matcher only. Strict matching normalizes Unicode
and punctuation. A second, explicitly heuristic pass removes common club suffix
tokens and selected naming particles; it is never treated as canonical identity.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
import zipfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

API_NINJAS_COMPETITIONS = {
    "epl": "Premier League",
    "championship": "Championship",
    "laliga": "La Liga",
    "laliga2": "Segunda División",
    "bundesliga": "Bundesliga",
    "bundesliga2": "2. Bundesliga",
    "ligue1": "Ligue 1",
    "ligue2": "Ligue 2",
    "seriea": "Serie A",
    "serieb": "Serie B",
    "eredivisie": "Eredivisie",
    "primeiraliga": "Liga Portugal",
    "scottishpremiership": "Scottish Premiership",
    "superlig": "Süper Lig",
    "saudiproleague": "Saudi Pro League",
    "mls": "MLS",
}
HEURISTIC_DROP_TOKENS = {
    "fc", "cf", "afc", "sc", "ac", "sv", "fk", "cd", "ud", "rcd",
    "real", "club",
}


def normalize_strict(value: str | None) -> str:
    value = unicodedata.normalize("NFKD", value or "").casefold()
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", value).split())


def normalize_candidate(value: str | None) -> str:
    return " ".join(
        token for token in normalize_strict(value).split()
        if token not in HEURISTIC_DROP_TOKENS
    )


def parse_utc(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def load_json_from_zip(path: Path, member: str) -> Any:
    with zipfile.ZipFile(path) as archive:
        return json.loads(archive.read(member))


def load_api_ninjas(path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    report = load_json_from_zip(path, "api_provider_trial.json")
    return report["api_ninjas"]["observations"], report["api_ninjas"]


def load_football_data(path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    report = load_json_from_zip(path, "probe_report.json")
    provider = report["provider_result"]
    return provider["records"], provider


def load_football_charts(path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with zipfile.ZipFile(path) as archive:
        report = json.loads(archive.read("probe_report.json"))
        for name in archive.namelist():
            if not name.startswith("raw/") or not name.endswith(".json") or name.endswith(".headers.json"):
                continue
            payload = json.loads(archive.read(name))
            if isinstance(payload, dict) and isinstance(payload.get("matches"), list):
                for row in payload["matches"]:
                    item = dict(row)
                    item["_artifact_member"] = name
                    rows.append(item)
    return rows, report


def row_fields(provider: str, row: dict[str, Any]) -> tuple[str, str, str, str, str | None]:
    if provider == "api_ninjas":
        kickoff = parse_utc(row.get("start_time"))
        return (
            API_NINJAS_COMPETITIONS.get(str(row.get("league")), str(row.get("league"))),
            kickoff.date().isoformat() if kickoff else "",
            str(row.get("home_team") or ""),
            str(row.get("away_team") or ""),
            row.get("start_time"),
        )
    if provider == "football_data":
        kickoff = parse_utc(row.get("kickoff_utc"))
        return (
            str(row.get("target_competition") or ""),
            kickoff.date().isoformat() if kickoff else "",
            str(row.get("home_team") or ""),
            str(row.get("away_team") or ""),
            row.get("kickoff_utc"),
        )
    kickoff_raw = None
    if row.get("match_date") and row.get("time"):
        kickoff_raw = f"{row['match_date']}T{row['time']}:00Z"
    return (
        str(row.get("real_league_name") or ""),
        str(row.get("match_date") or ""),
        str(row.get("home_team") or ""),
        str(row.get("away_team") or ""),
        kickoff_raw,
    )


def key_for(provider: str, row: dict[str, Any], candidate: bool) -> tuple[str, str, str, str]:
    competition, day, home, away, _ = row_fields(provider, row)
    normalizer = normalize_candidate if candidate else normalize_strict
    return competition, day, normalizer(home), normalizer(away)


def compare_pair(
    left_name: str,
    left_rows: list[dict[str, Any]],
    right_name: str,
    right_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    output: dict[str, Any] = {}
    for mode, candidate in (("strict_normalized", False), ("heuristic_candidate_only", True)):
        left_index: dict[tuple[str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
        right_index: dict[tuple[str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
        for row in left_rows:
            key = key_for(left_name, row, candidate)
            if all(key):
                left_index[key].append(row)
        for row in right_rows:
            key = key_for(right_name, row, candidate)
            if all(key):
                right_index[key].append(row)

        matched = []
        ambiguous = []
        for key in sorted(set(left_index) & set(right_index)):
            lrows, rrows = left_index[key], right_index[key]
            if len(lrows) != 1 or len(rrows) != 1:
                ambiguous.append({
                    "key": list(key),
                    "left_count": len(lrows),
                    "right_count": len(rrows),
                })
                continue
            lrow, rrow = lrows[0], rrows[0]
            _, _, _, _, lkickoff = row_fields(left_name, lrow)
            _, _, _, _, rkickoff = row_fields(right_name, rrow)
            lt, rt = parse_utc(lkickoff), parse_utc(rkickoff)
            matched.append({
                "competition": key[0],
                "date": key[1],
                "home_key": key[2],
                "away_key": key[3],
                "left_kickoff": lkickoff,
                "right_kickoff": rkickoff,
                "kickoff_delta_minutes": (
                    (rt - lt).total_seconds() / 60 if lt and rt else None
                ),
            })
        output[mode] = {
            "candidate_pairs": len(matched),
            "ambiguous_keys": len(ambiguous),
            "exact_time_matches": sum(
                row["kickoff_delta_minutes"] == 0 for row in matched
            ),
            "time_mismatches": sum(
                row["kickoff_delta_minutes"] not in (None, 0) for row in matched
            ),
            "time_uncomparable": sum(
                row["kickoff_delta_minutes"] is None for row in matched
            ),
            "pairs": matched,
            "ambiguous": ambiguous,
        }
    output["comparison"] = f"{left_name} vs {right_name}"
    return output


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_report(api_zip: Path, charts_zip: Path, football_data_zip: Path) -> dict[str, Any]:
    api_rows, api_summary = load_api_ninjas(api_zip)
    charts_rows, charts_report = load_football_charts(charts_zip)
    fd_rows, fd_summary = load_football_data(football_data_zip)
    comparisons = [
        compare_pair("api_ninjas", api_rows, "football_data", fd_rows),
        compare_pair("football_charts", charts_rows, "football_data", fd_rows),
        compare_pair("api_ninjas", api_rows, "football_charts", charts_rows),
    ]
    return {
        "report_type": "three_provider_fixture_candidate_overlap_audit",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "inputs": {
            "api_ninjas": {
                "artifact": api_zip.name,
                "sha256": sha256(api_zip),
                "observation_count": len(api_rows),
                "unique_fixture_ids": len({
                    row.get("game_id") for row in api_rows if row.get("game_id")
                }),
                "requests_attempted": api_summary.get("requests_attempted"),
                "status": api_summary.get("status"),
            },
            "football_charts": {
                "artifact": charts_zip.name,
                "sha256": sha256(charts_zip),
                "observation_count": len(charts_rows),
                "unique_fixture_keys": charts_report.get("summary", {}).get("unique_fixture_keys"),
                "requests_succeeded": charts_report.get("source", {}).get("requests_succeeded"),
                "status": charts_report.get("qualification", {}).get("status"),
                "provider_native_kickoff_utc_present": charts_report.get("summary", {}).get("kickoff_utc_present_count"),
                "contract_derived_kickoffs": charts_report.get("summary", {}).get("kickoff_utc_derived_from_documented_contract_count"),
            },
            "football_data": {
                "artifact": football_data_zip.name,
                "sha256": sha256(football_data_zip),
                "observation_count": len(fd_rows),
                "unique_event_ids": fd_summary.get("unique_event_ids"),
                "requests_attempted": fd_summary.get("requests_attempted"),
                "status": fd_summary.get("status"),
            },
        },
        "matching_rules": {
            "strict_normalized": "Unicode accent folding and punctuation/whitespace normalization only.",
            "heuristic_candidate_only": (
                "Strict normalization plus removal of common club suffix tokens "
                f"{sorted(HEURISTIC_DROP_TOKENS)}. This may collapse distinct names; "
                "it is only a review queue and is never canonical identity."
            ),
            "ordered_teams": True,
            "competition_and_date_required": True,
            "fuzzy_matching": False,
            "kickoff_comparison": (
                "API Ninjas and football-data.org timestamps are explicit UTC. "
                "Football Charts date/time is interpreted as UTC under its documented "
                "contract, but the API response has no native offset field; those "
                "comparisons are contract-based, not independent empirical timezone proof."
            ),
        },
        "comparisons": comparisons,
        "interpretation": {
            "candidate_pairs_are_canonical_identity": False,
            "provider_upstream_independence_established": False,
            "lifecycle_equivalence_established": False,
            "canonical_ingestion_authorized": False,
            "prediction_use_enabled": False,
            "provider_model_predictions_used": False,
            "reason": (
                "This is a bounded overlap audit of retained artifacts. Team-name "
                "heuristics do not establish identity; repeated snapshots are needed "
                "for lifecycle validation; and numerical agreement does not establish "
                "independent upstream provenance."
            ),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-ninjas-zip", type=Path, required=True)
    parser.add_argument("--football-charts-zip", type=Path, required=True)
    parser.add_argument("--football-data-zip", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    args = parser.parse_args()
    report = build_report(args.api_ninjas_zip, args.football_charts_zip, args.football_data_zip)
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        comparison["comparison"]: {
            mode: {
                "candidate_pairs": comparison[mode]["candidate_pairs"],
                "exact_time_matches": comparison[mode]["exact_time_matches"],
                "time_mismatches": comparison[mode]["time_mismatches"],
                "ambiguous_keys": comparison[mode]["ambiguous_keys"],
            }
            for mode in ("strict_normalized", "heuristic_candidate_only")
        }
        for comparison in report["comparisons"]
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
