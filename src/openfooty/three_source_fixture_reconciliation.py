"""Offline three-source fixture reconciliation; all links remain candidate-only."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import unicodedata
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

START_DATE = "2026-11-29"
END_DATE = "2026-12-06"
FOOTBALL_DATA_COMPETITIONS = {
    "Premier League": "eng-pl",
    "Championship": "eng-championship",
    "Bundesliga": "de-bundesliga",
    "Ligue 1": "fr-ligue-1",
    "La Liga": "es-laliga",
    "Serie A": "it-serie-a",
    "Eredivisie": "nl-eredivisie",
    "Primeira Liga": "pt-primeira-liga",
}
FOOTBALL_CHARTS_LEAGUES = {
    "premier": "eng-pl",
    "cha": "eng-championship",
    "germany1": "de-bundesliga",
    "france1": "fr-ligue-1",
    "spain1": "es-laliga",
    "italy1": "it-serie-a",
    "holland1": "nl-eredivisie",
    "portugal1": "pt-primeira-liga",
}
CLUB_DESIGNATORS = {"fc", "afc", "cf", "sc", "ac", "sv", "fk"}


def normalize_team(value: str) -> str:
    """Normalize accents/punctuation and remove common club designators only."""
    value = unicodedata.normalize("NFKD", value or "").casefold()
    value = "".join(char for char in value if not unicodedata.combining(char))
    tokens = re.sub(r"[^a-z0-9]+", " ", value).split()
    return " ".join(token for token in tokens if token not in CLUB_DESIGNATORS)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_csv(archive: zipfile.ZipFile, name: str) -> list[dict[str, str]]:
    with archive.open(name) as stream:
        return list(csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8")))


def load_openfootball(path: Path):
    with zipfile.ZipFile(path) as archive:
        fixtures = _read_csv(archive, "processed/fixtures.csv")
        teams = {
            row["team_id"]: row["name"]
            for row in _read_csv(archive, "processed/teams.csv")
        }
    rows = []
    for row in fixtures:
        date = row.get("kickoff_date", "")
        if START_DATE <= date <= END_DATE:
            rows.append({
                "competition_id": row["competition_id"],
                "date": date,
                "home": teams[row["home_team_id"]],
                "away": teams[row["away_team_id"]],
                "event_id": row["fixture_id"],
                "clock": row.get("kickoff_time_local") or "",
                "timezone": row.get("kickoff_timezone") or "",
                "lifecycle": row.get("status") or "unknown",
            })
    metadata = {
        "run_id": 46219666784,
        "artifact_id": 15293800014,
        "artifact_sha256": _sha256(path),
        "records": len(rows),
    }
    return rows, metadata


def load_football_data(path: Path):
    with zipfile.ZipFile(path) as archive:
        report = json.loads(archive.read("probe_report.json"))
    rows = []
    for row in report["provider_result"]["records"]:
        competition_id = FOOTBALL_DATA_COMPETITIONS.get(row.get("target_competition", ""))
        kickoff = row.get("kickoff_utc", "")
        if competition_id and START_DATE <= kickoff[:10] <= END_DATE:
            rows.append({
                "competition_id": competition_id,
                "date": kickoff[:10],
                "home": row["home_team"],
                "away": row["away_team"],
                "event_id": str(row["provider_event_id"]),
                "clock": kickoff[11:16],
                "timezone": "UTC" if kickoff.endswith("Z") else "",
                "lifecycle": row.get("lifecycle_raw") or "unknown",
            })
    metadata = {
        "run_id": 46229697621,
        "artifact_id": 15297102774,
        "artifact_sha256": _sha256(path),
        "records": len(rows),
        "requests_attempted": report["provider_result"].get("requests_attempted"),
        "pagination_truncated": report["provider_result"].get("pagination_truncated", {}).get("upcoming"),
    }
    return rows, metadata


def load_football_charts(path: Path):
    rows = []
    hash_checks = []
    with zipfile.ZipFile(path) as archive:
        report = json.loads(archive.read("probe_report.json"))
        for result in report.get("league_results", {}).values():
            response = result.get("response", {})
            filename = response.get("raw_file")
            expected_hash = response.get("sha256")
            if filename and expected_hash:
                actual_hash = hashlib.sha256(archive.read(f"raw/{filename}")).hexdigest()
                hash_checks.append(actual_hash == expected_hash)
        for league_code, competition_id in FOOTBALL_CHARTS_LEAGUES.items():
            payload = json.loads(archive.read(f"raw/{league_code}.json"))
            for row in payload.get("matches", []):
                date = row.get("match_date", "")
                if START_DATE <= date <= END_DATE:
                    rows.append({
                        "competition_id": competition_id,
                        "date": date,
                        "home": row.get("home_team", ""),
                        "away": row.get("away_team", ""),
                        "event_id": row.get("slug", ""),
                        "clock": row.get("time") or "",
                        "timezone": "DOCUMENTED_UTC_NOT_EMPIRICALLY_VERIFIED",
                        "lifecycle": row.get("status") or "unknown",
                    })
    metadata = {
        "run_id": 46120703887,
        "artifact_id": 15253072821,
        "artifact_sha256": _sha256(path),
        "records": len(rows),
        "requests_attempted": report["source"].get("requests_attempted"),
        "requests_succeeded": report["source"].get("requests_succeeded"),
        "raw_payload_hashes_checked": len(hash_checks),
        "raw_payload_hashes_verified": bool(hash_checks) and all(hash_checks),
    }
    return rows, metadata


def _key(row):
    return (
        row["competition_id"],
        row["date"],
        normalize_team(row["home"]),
        normalize_team(row["away"]),
    )


def _index(rows):
    result = defaultdict(list)
    for row in rows:
        result[_key(row)].append(row)
    return result


def _pair_summary(left, right):
    left_index = _index(left)
    right_index = _index(right)
    matches = []
    unmatched = []
    ambiguous = []
    used_right = set()
    for key, rows in left_index.items():
        candidates = right_index.get(key, [])
        if len(rows) == 1 and len(candidates) == 1:
            matches.append((rows[0], candidates[0]))
            used_right.add(id(candidates[0]))
        elif len(rows) > 1 or len(candidates) > 1:
            ambiguous.extend(rows)
        else:
            unmatched.extend(rows)
    return {
        "candidate_matches": len(matches),
        "unmatched_left_records": len(unmatched),
        "ambiguous_left_records": len(ambiguous),
        "unmatched_right_records": sum(id(row) not in used_right for row in right),
        "matched_by_competition": dict(sorted(
            Counter(left_row["competition_id"] for left_row, _ in matches).items()
        )),
        "pairs": matches,
    }


def reconcile(openfootball, football_data, football_charts, metadata):
    pairwise = {
        "football_data_org_vs_openfootball": _pair_summary(football_data, openfootball),
        "football_charts_vs_openfootball": _pair_summary(football_charts, openfootball),
        "football_charts_vs_football_data_org": _pair_summary(football_charts, football_data),
    }
    indexes = {
        "openfootball": _index(openfootball),
        "football_data_org": _index(football_data),
        "football_charts": _index(football_charts),
    }
    common_keys = (
        set(indexes["openfootball"])
        & set(indexes["football_data_org"])
        & set(indexes["football_charts"])
    )
    triples = []
    for key in sorted(common_keys):
        groups = [indexes[name][key] for name in indexes]
        if not all(len(group) == 1 for group in groups):
            continue
        openfootball_row, football_data_row, football_charts_row = (
            group[0] for group in groups
        )
        triples.append({
            "competition_id": key[0],
            "date": key[1],
            "home": openfootball_row["home"],
            "away": openfootball_row["away"],
            "openfootball_fixture_id": openfootball_row["event_id"],
            "football_data_event_id": football_data_row["event_id"],
            "football_charts_slug": football_charts_row["event_id"],
            "openfootball_local_clock": openfootball_row["clock"] or None,
            "openfootball_timezone": openfootball_row["timezone"] or None,
            "openfootball_lifecycle": openfootball_row["lifecycle"],
            "football_data_utc_clock": football_data_row["clock"],
            "football_charts_clock": football_charts_row["clock"],
            "clock_strings_equal": bool(
                football_data_row["clock"]
                and football_data_row["clock"] == football_charts_row["clock"]
            ),
            "football_data_lifecycle": football_data_row["lifecycle"],
            "football_charts_lifecycle": football_charts_row["lifecycle"],
            "candidate_only": True,
        })
    clock_rows = [
        row for row in triples
        if row["football_data_utc_clock"] and row["football_charts_clock"]
    ]
    return {
        "report_id": "openfooty_three_source_fixture_candidate_reconciliation",
        "window": {
            "start_date": START_DATE,
            "end_date": END_DATE,
            "inclusive_days": 8,
            "date_basis": "source-reported calendar date; no timezone conversion",
        },
        "inputs": metadata,
        "record_counts": {
            "openfootball": len(openfootball),
            "football_data_org": len(football_data),
            "football_charts": len(football_charts),
        },
        "pairwise": {
            name: {key: value for key, value in summary.items() if key != "pairs"}
            for name, summary in pairwise.items()
        },
        "three_source_candidate_matches": len(triples),
        "three_source_matches_by_competition": dict(sorted(
            Counter(row["competition_id"] for row in triples).items()
        )),
        "clock_comparison": {
            "equal": sum(row["clock_strings_equal"] for row in clock_rows),
            "compared": len(clock_rows),
            "meaning": "HH:MM string equality only; Football Charts UTC contract is not empirically validated.",
        },
        "openfootball_fields": {
            "local_clock_present": sum(bool(row["openfootball_local_clock"]) for row in triples),
            "timezone_present": sum(bool(row["openfootball_timezone"]) for row in triples),
            "lifecycle_unknown": sum(row["openfootball_lifecycle"] == "unknown" for row in triples),
        },
        "candidate_pairs": triples,
        "interpretation": {
            "canonical_identity_established": False,
            "source_independence_established": False,
            "kickoff_equivalence_established": False,
            "lifecycle_equivalence_established": False,
            "timezone_inferred": False,
            "lifecycle_inferred": False,
            "provider_predictions_used": False,
            "canonical_ingestion": False,
            "prediction_use_enabled": False,
        },
    }


def render_markdown(report):
    lines = [
        "# Three-source fixture candidate reconciliation — 29 November 2026",
        "",
        "**Scope:** 29 November–6 December 2026 inclusive. Offline artifact analysis; no provider requests.",
        "",
        "## Inputs",
        "",
    ]
    for source, metadata in report["inputs"].items():
        lines.append(
            f"- {source}: run #{metadata['run_id']}, artifact #{metadata['artifact_id']}, "
            f"SHA-256 {metadata['artifact_sha256']}"
        )
    lines.extend(["", "## Counts", ""])
    lines.extend(f"- {name}: {count}" for name, count in report["record_counts"].items())
    lines.extend([
        "",
        "| Pair | Candidate links | Unmatched left | Ambiguous left |",
        "|---|---:|---:|---:|",
    ])
    for name, summary in report["pairwise"].items():
        lines.append(
            f"| {name.replace('_', ' ')} | {summary['candidate_matches']} | "
            f"{summary['unmatched_left_records']} | {summary['ambiguous_left_records']} |"
        )
    lines.extend([
        "",
        f"## Three-source intersection: {report['three_source_candidate_matches']} candidate links",
        "",
        "| Competition | Links |",
        "|---|---:|",
    ])
    lines.extend(
        f"| {name} | {count} |"
        for name, count in report["three_source_matches_by_competition"].items()
    )
    clock = report["clock_comparison"]
    openfootball = report["openfootball_fields"]
    lines.extend([
        "",
        "## Kickoff and lifecycle",
        "",
        f"- football-data.org / Football Charts HH:MM strings equal: {clock['equal']}/{clock['compared']}.",
        f"- OpenFootball local clocks present: {openfootball['local_clock_present']}/{report['three_source_candidate_matches']}.",
        f"- OpenFootball explicit timezones present: {openfootball['timezone_present']}/{report['three_source_candidate_matches']}.",
        f"- OpenFootball lifecycle unknown: {openfootball['lifecycle_unknown']}/{report['three_source_candidate_matches']}.",
        "- Clock equality is not proof of UTC correctness; Football Charts UTC semantics remain empirically unverified.",
        "- OpenFootball local clocks were not converted because no timezone was supplied.",
        "- Provider lifecycle values remain separate; no lifecycle was inferred.",
        "",
        "## Candidate rows",
        "",
        "| Competition | Date | Fixture | football-data.org UTC clock | Football Charts clock | OpenFootball local clock |",
        "|---|---|---|---:|---:|---:|",
    ])
    for row in report["candidate_pairs"]:
        lines.append(
            f"| {row['competition_id']} | {row['date']} | {row['home']} vs {row['away']} | "
            f"{row['football_data_utc_clock']} | {row['football_charts_clock']} | "
            f"{row['openfootball_local_clock'] or '—'} |"
        )
    lines.extend([
        "",
        "**Decision: Layer 4 remains IN PROGRESS.** These are candidate links only. The 90-unique-fixtures/day target, 20-competition coverage, empirical timezone checks, lifecycle verification and official schedule reconciliation remain open. No source promotion, canonical write, model feature activation, training or prediction occurred.",
        "",
    ])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--openfootball-zip", type=Path, required=True)
    parser.add_argument("--football-data-zip", type=Path, required=True)
    parser.add_argument("--football-charts-zip", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-md", type=Path, required=True)
    args = parser.parse_args()
    openfootball, openfootball_metadata = load_openfootball(args.openfootball_zip)
    football_data, football_data_metadata = load_football_data(args.football_data_zip)
    football_charts, football_charts_metadata = load_football_charts(args.football_charts_zip)
    report = reconcile(
        openfootball,
        football_data,
        football_charts,
        {
            "openfootball": openfootball_metadata,
            "football_data_org": football_data_metadata,
            "football_charts": football_charts_metadata,
        },
    )
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_md.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    args.output_md.write_text(render_markdown(report), encoding="utf-8")
    print(json.dumps({
        "record_counts": report["record_counts"],
        "pairwise": report["pairwise"],
        "three_source_candidate_matches": report["three_source_candidate_matches"],
    }, indent=2))


if __name__ == "__main__":
    main()
