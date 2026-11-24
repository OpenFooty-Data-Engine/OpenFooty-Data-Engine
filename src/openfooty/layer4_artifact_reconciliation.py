"""Offline reconciliation of retained current-season collection artifacts."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from datetime import date, datetime, timezone
import zipfile
from pathlib import Path
from typing import Any

from openfooty.fixture_reconciliation import reconcile_fixture_sets
from openfooty.roster_validation import (
    BUNDESLIGA_2026_ALIASES,
    BUNDESLIGA_2026_REFERENCE_ID,
    BUNDESLIGA_2026_REFERENCE_URL,
    BUNDESLIGA_2026_TEAMS,
    PREMIER_LEAGUE_2026_ALIASES,
    PREMIER_LEAGUE_2026_REFERENCE_ID,
    PREMIER_LEAGUE_2026_REFERENCE_URL,
    PREMIER_LEAGUE_2026_TEAMS,
    audit_competition_roster,
    normalize_team_name,
)

SEASON = "2026/27"
COMPETITIONS = {
    "eng-pl": {
        "shortcut": "pl",
        "name": "Premier League",
        "key": PREMIER_LEAGUE_2026_REFERENCE_ID,
        "teams": PREMIER_LEAGUE_2026_TEAMS,
        "aliases": PREMIER_LEAGUE_2026_ALIASES,
        "reference_url": PREMIER_LEAGUE_2026_REFERENCE_URL,
        "openfootball_aliases": {
            "Arsenal FC": "Arsenal",
            "Aston Villa FC": "Aston Villa",
            "Brentford FC": "Brentford",
            "Brighton & Hove Albion FC": "Brighton & Hove Albion",
            "Chelsea FC": "Chelsea",
            "Coventry City FC": "Coventry City",
            "Crystal Palace FC": "Crystal Palace",
            "Everton FC": "Everton",
            "Fulham FC": "Fulham",
            "Hull City AFC": "Hull City",
            "Ipswich Town FC": "Ipswich Town",
            "Leeds United FC": "Leeds United",
            "Liverpool FC": "Liverpool",
            "Manchester City FC": "Manchester City",
            "Manchester United FC": "Manchester United",
            "Newcastle United FC": "Newcastle United",
            "Nottingham Forest FC": "Nottingham Forest",
            "Sunderland AFC": "Sunderland",
            "Tottenham Hotspur FC": "Tottenham Hotspur",
        },
    },
    "de-bundesliga": {
        "shortcut": "bl1",
        "name": "Bundesliga",
        "key": BUNDESLIGA_2026_REFERENCE_ID,
        "teams": BUNDESLIGA_2026_TEAMS,
        "aliases": BUNDESLIGA_2026_ALIASES,
        "reference_url": BUNDESLIGA_2026_REFERENCE_URL,
        "openfootball_aliases": {
            "SC Freiburg": "Sport-Club Freiburg",
            "SV 07 Elversberg": "SV Elversberg",
            "TSG 1899 Hoffenheim": "TSG Hoffenheim",
        },
    },
}


def _csv_from_zip(archive: zipfile.ZipFile, name: str) -> list[dict[str, str]]:
    try:
        with archive.open(name) as handle:
            return list(csv.DictReader(line.decode("utf-8-sig") for line in handle))
    except KeyError as exc:
        raise ValueError(f"Collection artifact is missing {name}") from exc


def _team_key(name: str, aliases: dict[str, str], expected: tuple[str, ...]) -> str:
    alias_lookup = {normalize_team_name(alias): canonical for alias, canonical in aliases.items()}
    candidate = alias_lookup.get(normalize_team_name(name), name)
    expected_lookup = {normalize_team_name(team): team for team in expected}
    canonical = expected_lookup.get(normalize_team_name(candidate))
    if canonical is None:
        raise ValueError(f"Unmapped team name; refusing fuzzy identity inference: {name!r}")
    return normalize_team_name(canonical)


def _openfootball_rows(
    fixtures: list[dict[str, str]],
    teams_by_id: dict[str, str],
    config: dict[str, Any],
) -> list[dict[str, Any]]:
    rows = []
    for fixture in fixtures:
        home_name = teams_by_id.get(fixture.get("home_team_id", ""))
        away_name = teams_by_id.get(fixture.get("away_team_id", ""))
        if not home_name or not away_name:
            raise ValueError(f"OpenFootball fixture has an unknown team ID: {fixture.get('fixture_id')}")
        rows.append({
            "competition_key": config["key"],
            "season": SEASON,
            "home_team_key": _team_key(home_name, config["openfootball_aliases"], config["teams"]),
            "away_team_key": _team_key(away_name, config["openfootball_aliases"], config["teams"]),
            "home_team_name": home_name,
            "away_team_name": away_name,
            # A local wall-clock value is not UTC without a source timezone.
            "kickoff_utc": None,
            "kickoff_date": fixture.get("kickoff_date"),
            "kickoff_time_local": fixture.get("kickoff_time_local"),
            "kickoff_timezone": fixture.get("kickoff_timezone"),
            "status": fixture.get("status"),
            "result_observation_status": (
                "result_present" if fixture.get("status") == "completed" else "result_not_reported"
            ),
            "source_id": fixture.get("source_id", "openfootball_football_json"),
            "source_record_id": fixture.get("fixture_id", ""),
            "source_record_id_kind": "normalized_fixture_id_not_provider_native_id",
            "fixture_id": fixture.get("fixture_id"),
            "source_url": fixture.get("source_url", ""),
            "retrieved_at_utc": fixture.get("retrieved_at_utc", ""),
            "parser_version": fixture.get("parser_version"),
            "record_hash": fixture.get("record_hash"),
        })
    return rows



def _future_kickoff_candidate(
    kickoff_utc: str | None,
    retrieved_at_utc: str | None,
    match_finished_flag: str | None,
) -> bool | None:
    """Return a future-date candidate without treating an unfinished flag as scheduled."""
    if match_finished_flag != "false":
        return False if match_finished_flag == "true" else None
    if not kickoff_utc or not retrieved_at_utc:
        return None
    try:
        kickoff = datetime.fromisoformat(kickoff_utc.replace("Z", "+00:00"))
        retrieved = datetime.fromisoformat(retrieved_at_utc.replace("Z", "+00:00"))
    except ValueError:
        return None
    if kickoff.tzinfo is None or retrieved.tzinfo is None:
        return None
    return kickoff.astimezone(timezone.utc) > retrieved.astimezone(timezone.utc)

def _openligadb_rows(
    observations: list[dict[str, str]], config: dict[str, Any]
) -> list[dict[str, Any]]:
    rows = []
    for observation in observations:
        try:
            result_items = json.loads(observation.get("match_results_json") or "[]")
        except (TypeError, ValueError):
            result_items = []
        if not isinstance(result_items, list):
            result_items = []
        after_90 = next(
            (
                item for item in result_items
                if isinstance(item, dict) and item.get("resultTypeKind") == "After90Minutes"
            ),
            None,
        )
        rows.append({
            "competition_key": config["key"],
            "season": SEASON,
            "home_team_key": _team_key(observation.get("team1_name", ""), config["aliases"], config["teams"]),
            "away_team_key": _team_key(observation.get("team2_name", ""), config["aliases"], config["teams"]),
            "home_team_name": observation.get("team1_name"),
            "away_team_name": observation.get("team2_name"),
            "kickoff_utc": observation.get("kickoff_utc"),
            "status": "completed" if observation.get("match_finished_flag") == "true" else "unknown",
            "status_basis": (
                "match_finished_flag_true"
                if observation.get("match_finished_flag") == "true"
                else "match_finished_flag_false_status_unclassified"
            ),
            "future_kickoff_candidate": _future_kickoff_candidate(
                observation.get("kickoff_utc"),
                observation.get("retrieved_at_utc"),
                observation.get("match_finished_flag"),
            ),
            "result_observation_status": "result_present" if after_90 else "result_missing",
            "match_finished_flag": observation.get("match_finished_flag"),
            "match_results_json": observation.get("match_results_json"),
            "result_verification_status": observation.get("result_verification_status"),
            "score_after_90": (
                {"home": after_90.get("pointsTeam1"), "away": after_90.get("pointsTeam2")}
                if after_90 else None
            ),
            "source_id": observation.get("source_id", "openligadb"),
            "source_record_id": observation.get("source_record_id") or observation.get("match_id", ""),
            "source_record_id_kind": "provider_native_match_id",
            "source_url": observation.get("source_url", ""),
            "retrieved_at_utc": observation.get("retrieved_at_utc", ""),
            "parser_version": observation.get("parser_version"),
            "record_hash": observation.get("record_hash"),
        })
    return rows


def build_artifact_reconciliation(
    artifact_path: str | Path,
    *,
    artifact_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Re-audit PL/Bundesliga pairings and roster aliases from a retained ZIP.

    This is an offline evidence replay. It does not fetch data, repair records,
    promote fixtures, or grant prediction authorization.
    """
    with zipfile.ZipFile(artifact_path) as archive:
        fixtures = _csv_from_zip(archive, "fixtures.csv")
        teams = _csv_from_zip(archive, "teams.csv")
        observations = _csv_from_zip(archive, "provider_match_observations.csv")

    teams_by_id = {row["team_id"]: row["name"] for row in teams}
    comparisons = []
    for competition_id, config in COMPETITIONS.items():
        openfootball_source = [
            row for row in fixtures
            if row.get("competition_id") == competition_id
            and row.get("season_id") == f"{competition_id}:2026-27"
        ]
        openligadb_source = [
            row for row in observations
            if row.get("league_shortcut") == config["shortcut"]
            and row.get("league_season") == "2026"
        ]
        roster_summary, roster_rows = audit_competition_roster(
            openligadb_source,
            expected_teams=config["teams"],
            aliases=config["aliases"],
            reference_id=config["key"],
            reference_url=config["reference_url"],
        )
        left = _openfootball_rows(openfootball_source, teams_by_id, config)
        right = _openligadb_rows(openligadb_source, config)
        reconciliation = reconcile_fixture_sets(
            left,
            right,
            left_source_label="openfootball",
            right_source_label="openligadb",
        )
        result_availability: Counter[str] = Counter()
        provider_flag_result_inconsistencies = []
        calendar_date_offsets: Counter[int] = Counter()
        for case in reconciliation["cases"]:
            left_case = case.get("openfootball")
            right_case = case.get("openligadb")
            if not left_case or not right_case:
                continue
            result_availability[
                f"{left_case.get('result_observation_status')}|finished_flag={right_case.get('match_finished_flag')}|{right_case.get('result_observation_status')}"
            ] += 1
            if (
                right_case.get("match_finished_flag") == "false"
                and right_case.get("result_observation_status") == "result_present"
            ):
                provider_flag_result_inconsistencies.append({
                    "openligadb_source_record_id": right_case.get("source_record_id"),
                    "home_team_name": right_case.get("home_team_name"),
                    "away_team_name": right_case.get("away_team_name"),
                    "kickoff_utc": right_case.get("kickoff_utc"),
                    "score_after_90": right_case.get("score_after_90"),
                    "result_verification_status": right_case.get("result_verification_status"),
                    "openfootball_result_observation_status": left_case.get("result_observation_status"),
                })
            local_date = left_case.get("kickoff_date")
            utc_kickoff = right_case.get("kickoff_utc")
            if local_date and utc_kickoff:
                try:
                    offset = (date.fromisoformat(utc_kickoff[:10]) - date.fromisoformat(local_date)).days
                except ValueError:
                    continue
                calendar_date_offsets[offset] += 1
        comparisons.append({
            "competition_id": competition_id,
            "competition_name": config["name"],
            "season": SEASON,
            "official_roster_reference": {
                "reference_id": config["key"],
                "reference_url": config["reference_url"],
            },
            "openligadb_roster_reaudit": roster_summary,
            "openligadb_roster_audit_row_count": len(roster_rows),
            "reconciliation": reconciliation,
            "openfootball_timezone_coverage": {
                "fixture_count": len(openfootball_source),
                "timezone_present_count": sum(bool(row.get("kickoff_timezone")) for row in openfootball_source),
                "local_time_present_count": sum(bool(row.get("kickoff_time_local")) for row in openfootball_source),
            },
            "source_observation_counts": {
                "openfootball": len(left),
                "openligadb": len(right),
            },
            "result_availability_vs_finished_flag_counts": dict(sorted(result_availability.items())),
            "openfootball_result_availability_counts": dict(sorted(Counter(row.get("result_observation_status") for row in left).items())),
            "openligadb_result_availability_counts": dict(sorted(Counter(row.get("result_observation_status") for row in right).items())),
            "openligadb_finished_flag_counts": dict(sorted(Counter(row.get("match_finished_flag") for row in right).items())),
            "openligadb_result_verification_status_counts": dict(sorted(Counter(row.get("result_verification_status") for row in right).items())),
            "result_availability_mismatch_count": sum(
                (left_case.get("result_observation_status") == "result_present")
                != (right_case.get("result_observation_status") == "result_present")
                for case in reconciliation["cases"]
                if (left_case := case.get("openfootball")) and (right_case := case.get("openligadb"))
            ),
            "unverified_openligadb_results_present_count": sum(
                row.get("result_observation_status") == "result_present"
                and row.get("result_verification_status") == "unverified"
                for row in right
            ),
            "provider_flag_result_inconsistencies": provider_flag_result_inconsistencies,
            "calendar_date_offset_counts_utc_minus_openfootball_local_date": {
                str(offset): count for offset, count in sorted(calendar_date_offsets.items())
            },
            "calendar_date_offset_warning": (
                "UTC calendar date is compared with an OpenFootball local date; "
                "without the OpenFootball timezone this is not an instant or "
                "authoritative schedule comparison."
            ),
        })

    artifact_file = Path(artifact_path)
    metadata = {
        "file_name": artifact_file.name,
        "size_bytes": artifact_file.stat().st_size,
        "sha256": hashlib.sha256(artifact_file.read_bytes()).hexdigest(),
    }
    if artifact_metadata:
        metadata.update(artifact_metadata)

    return {
        "schema_version": 1,
        "report_type": "layer4_fixture_artifact_reconciliation",
        "season_scope": SEASON,
        "artifact_metadata": metadata,
        "comparisons": comparisons,
        "acceptance": {
            "ordered_pairing_reconciliation_passed": all(
                item["reconciliation"]["status_counts"]["SOURCE_ONLY"] == 0
                and item["reconciliation"]["status_counts"]["AMBIGUOUS_DUPLICATE_PAIRING"] == 0
                and item["openligadb_roster_reaudit"]["status"] == "PASS"
                for item in comparisons
            ),
            "fixture_status_transitions_verified": False,
            "score_verification_authorized": False,
            "kickoff_instants_verified": all(
                item["reconciliation"]["status_counts"]["KICKOFF_UNVERIFIABLE"] == 0
                and item["reconciliation"]["status_counts"]["KICKOFF_CONFLICT"] == 0
                for item in comparisons
            ),
            "canonical_promotion_authorized": False,
            "prediction_use_authorized": True,
            "training_use_authorized": True,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", help="Path to the retained collection artifact ZIP")
    parser.add_argument("--output", required=True, help="Path for the JSON diagnostic report")
    args = parser.parse_args()
    report = build_artifact_reconciliation(args.artifact)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report["acceptance"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
