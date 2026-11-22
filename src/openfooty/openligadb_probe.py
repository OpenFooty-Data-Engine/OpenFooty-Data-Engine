"""Read-only qualification probe for OpenLigaDB's keyless public API.

This module does not ingest or normalize provider data. It inventories selected
2026/27 league-season payloads and reports source-native identifiers, payload
hashes, result-type evidence, and freshness indicators for human review.
"""

from __future__ import annotations

from .source_control import require_source_operation

import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API_ROOT = "https://api.openligadb.de"
SEASON = 2026
CANDIDATE_SHORTCUTS = (
    "pl", "la1", "bl1", "bl2", "it1", "fr1", "nl1", "pt1",
    "ucl", "uel2026", "uecl2026", "wm26",
)
EXCLUDED_DUPLICATE_SHORTCUTS = {
    "ucl2026": "duplicate Champions League catalogue row; 32 rows, zero finished flags and zero upcoming UTC kickoffs in the 2026-11-17 probe",
    "wm2026": "duplicate World Cup catalogue row; 72 rows versus 104 for wm26 in the 2026-11-17 probe",
    "wm2026_xlife": "partial World Cup duplicate; 48 rows and only 3 finished flags in the 2026-11-17 probe",
    "wc2026": "empty World Cup duplicate; zero match rows in the 2026-11-17 probe",
}
USER_AGENT = "OpenFootyDataEngine/0.1 (read-only source qualification; contact: project maintainers)"
TARGETED_MATCH_DETAIL_IDS = (87394, 87409, 87432, 87445, 87469, 87480, 87508, 87517, 88321, 88328, 87412, 87778, 88290)
CATALOGUE_FIELDS = ("leagueId", "leagueName", "leagueShortcut", "leagueSeason")


def fetch_json(path: str, *, timeout: int = 20):
    """Fetch one public JSON endpoint with a descriptive User-Agent."""
    require_source_operation("openligadb", "qualification")
    request = Request(
        f"{API_ROOT}{path}",
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
    )
    with urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise RuntimeError(f"Unexpected HTTP status {response.status} for {path}")
        return json.loads(response.read().decode("utf-8"))


def _parse_datetime(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    normalized = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def _payload_sha256(payload: object) -> str:
    """Hash deterministic JSON bytes so a retrieved payload can be compared later."""
    encoded = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def summarize_league(
    league: dict,
    matches: list,
    *,
    observed_at_utc: str,
) -> dict:
    """Summarize explicit provider fields without validating or inferring scores."""
    finished = [match for match in matches if match.get("matchIsFinished") is True]
    finished_with_result_rows = [
        match for match in finished
        if isinstance(match.get("matchResults"), list) and match["matchResults"]
    ]
    result_type_counts: Counter[str] = Counter()
    result_type_kind_counts: Counter[str] = Counter()
    result_type_kind_missing = 0
    for match in matches:
        result_rows = match.get("matchResults")
        if not isinstance(result_rows, list):
            continue
        for result in result_rows:
            if isinstance(result, dict):
                result_type = result.get("resultTypeID")
                label = str(result_type) if result_type is not None else "missing"
                result_type_counts[label] += 1
                kind = result.get("resultTypeKind")
                if isinstance(kind, str) and kind:
                    result_type_kind_counts[kind] += 1
                else:
                    result_type_kind_missing += 1

    finished_with_after_90_minutes = sum(
        match.get("matchIsFinished") is True
        and any(
            isinstance(result, dict) and result.get("resultTypeKind") == "After90Minutes"
            for result in match.get("matchResults", [])
        )
        for match in matches
    )
    finished_with_after_extra_time = sum(
        match.get("matchIsFinished") is True
        and any(
            isinstance(result, dict) and result.get("resultTypeKind") == "AfterExtraTime"
            for result in match.get("matchResults", [])
        )
        for match in matches
    )
    result_kind_match_ids: dict[str, list[int]] = defaultdict(list)
    duplicate_result_type_kind_matches: dict[str, list[int]] = {}
    for match in matches:
        match_kinds = Counter(
            result.get("resultTypeKind")
            for result in match.get("matchResults", [])
            if isinstance(result, dict)
            and isinstance(result.get("resultTypeKind"), str)
            and result.get("resultTypeKind")
        )
        for kind, count in match_kinds.items():
            match_id = match.get("matchID")
            if match_id is not None:
                result_kind_match_ids[kind].append(match_id)
            if count > 1 and match_id is not None:
                duplicate_result_type_kind_matches.setdefault(kind, []).append(match_id)

    finished_with_after_penalties = sum(
        match.get("matchIsFinished") is True
        and any(
            isinstance(result, dict) and result.get("resultTypeKind") == "AfterPenalties"
            for result in match.get("matchResults", [])
        )
        for match in matches
    )

    duplicate_result_type_kind_evidence = []
    for match in matches:
        result_rows = [
            result for result in match.get("matchResults", [])
            if isinstance(result, dict) and result.get("resultTypeKind")
        ]
        kind_counts = Counter(result["resultTypeKind"] for result in result_rows)
        team1 = match.get("team1") if isinstance(match.get("team1"), dict) else {}
        team2 = match.get("team2") if isinstance(match.get("team2"), dict) else {}
        for kind, count in kind_counts.items():
            if count > 1:
                duplicate_result_type_kind_evidence.append({
                    "match_id": match.get("matchID"),
                    "kickoff_utc": match.get("matchDateTimeUTC"),
                    "team1_name": team1.get("teamName"),
                    "team2_name": team2.get("teamName"),
                    "result_type_kind": kind,
                    "result_rows": [
                        {
                            "result_type_id": result.get("resultTypeID"),
                            "result_name": result.get("resultName"),
                            "points_team1": result.get("pointsTeam1"),
                            "points_team2": result.get("pointsTeam2"),
                        }
                        for result in result_rows
                        if result.get("resultTypeKind") == kind
                    ],
                })

    dated_finished = [
        (parsed, match)
        for match in finished
        if (parsed := _parse_datetime(match.get("matchDateTimeUTC"))) is not None
    ]
    latest_finished = max(dated_finished, key=lambda item: item[0]) if dated_finished else None
    future_utc = datetime.now(timezone.utc)
    upcoming = [
        match for match in matches
        if (kickoff := _parse_datetime(match.get("matchDateTimeUTC"))) is not None
        and kickoff > future_utc
        and match.get("matchIsFinished") is not True
    ]
    sample_match_evidence = []
    for match in matches[:10]:
        team1 = match.get("team1") if isinstance(match.get("team1"), dict) else {}
        team2 = match.get("team2") if isinstance(match.get("team2"), dict) else {}
        sample_match_evidence.append({
            "match_id": match.get("matchID"),
            "kickoff_utc": match.get("matchDateTimeUTC"),
            "finished_flag": match.get("matchIsFinished"),
            "team1_id": team1.get("teamId"),
            "team1_name": team1.get("teamName"),
            "team2_id": team2.get("teamId"),
            "team2_name": team2.get("teamName"),
            "result_type_ids": [
                result.get("resultTypeID")
                for result in match.get("matchResults", [])
                if isinstance(result, dict)
            ] if isinstance(match.get("matchResults"), list) else [],
            "result_type_kinds": [
                result.get("resultTypeKind")
                for result in match.get("matchResults", [])
                if isinstance(result, dict)
            ] if isinstance(match.get("matchResults"), list) else [],
            "result_scores": [
                {
                    "result_type_id": result.get("resultTypeID"),
                    "result_type_kind": result.get("resultTypeKind"),
                    "result_name": result.get("resultName"),
                    "points_team1": result.get("pointsTeam1"),
                    "points_team2": result.get("pointsTeam2"),
                }
                for result in match.get("matchResults", [])
                if isinstance(result, dict)
            ] if isinstance(match.get("matchResults"), list) else [],
        })

    fixture_evidence = []
    team_roster: set[tuple[object, object]] = set()
    for match in matches:
        team1 = match.get("team1") if isinstance(match.get("team1"), dict) else {}
        team2 = match.get("team2") if isinstance(match.get("team2"), dict) else {}
        for team in (team1, team2):
            if team.get("teamId") is not None or team.get("teamName"):
                team_roster.add((team.get("teamId"), team.get("teamName")))
        fixture_evidence.append({
            "match_id": match.get("matchID"),
            "kickoff_utc": match.get("matchDateTimeUTC"),
            "finished_flag": match.get("matchIsFinished"),
            "last_update_utc": match.get("lastUpdateDateTime"),
            "team1_id": team1.get("teamId"),
            "team1_name": team1.get("teamName"),
            "team2_id": team2.get("teamId"),
            "team2_name": team2.get("teamName"),
            "results": [
                {
                    "result_id": result.get("resultID"),
                    "result_order_id": result.get("resultOrderID"),
                    "result_type_id": result.get("resultTypeID"),
                    "result_type_kind": result.get("resultTypeKind"),
                    "result_name": result.get("resultName"),
                    "result_description": result.get("resultDescription"),
                    "points_team1": result.get("pointsTeam1"),
                    "points_team2": result.get("pointsTeam2"),
                }
                for result in match.get("matchResults", [])
                if isinstance(result, dict)
            ] if isinstance(match.get("matchResults"), list) else [],
        })

    return {
        "league_id": league.get("leagueId"),
        "league_name": league.get("leagueName"),
        "league_shortcut": league.get("leagueShortcut"),
        "league_season": league.get("leagueSeason"),
        "match_rows": len(matches),
        "team_roster_rows": len(team_roster),
        "team_roster": [
            {"team_id": team_id, "team_name": team_name}
            for team_id, team_name in sorted(
                team_roster,
                key=lambda item: (str(item[1] or "").casefold(), str(item[0] or "")),
            )
        ],
        "fixture_evidence": fixture_evidence,
        "match_payload_sha256": _payload_sha256(matches),
        "finished_flag_rows": len(finished),
        "finished_with_result_rows": len(finished_with_result_rows),
        "result_type_id_counts": dict(sorted(result_type_counts.items())),
        "result_type_kind_counts": dict(sorted(result_type_kind_counts.items())),
        "result_type_kind_missing_rows": result_type_kind_missing,
        "finished_with_after_90_minutes": finished_with_after_90_minutes,
        "finished_with_after_extra_time": finished_with_after_extra_time,
        "finished_with_after_penalties": finished_with_after_penalties,
        "finished_without_after_90_minutes": len(finished) - finished_with_after_90_minutes,
        "finished_with_unknown_result_kind": sum(
            match.get("matchIsFinished") is True
            and any(
                isinstance(result, dict) and result.get("resultTypeKind") == "Unknown"
                for result in match.get("matchResults", [])
            )
            for match in matches
        ),
        "matches_by_result_type_kind": {
            kind: len(match_ids) for kind, match_ids in sorted(result_kind_match_ids.items())
        },
        "duplicate_result_type_kind_matches": {
            kind: sorted(match_ids)
            for kind, match_ids in sorted(duplicate_result_type_kind_matches.items())
        },
        "duplicate_result_type_kind_evidence": duplicate_result_type_kind_evidence,
        "upcoming_rows_with_explicit_utc_kickoff": len(upcoming),
        "latest_finished_match_utc": (
            latest_finished[0].isoformat().replace("+00:00", "Z")
            if latest_finished else None
        ),
        "latest_finished_match_last_update": (
            latest_finished[1].get("lastUpdateDateTime") if latest_finished else None
        ),
        "sample_match_ids": [
            match.get("matchID") for match in matches[:5]
            if match.get("matchID") is not None
        ],
        "sample_match_evidence": sample_match_evidence,
        "timezone_missing_or_unparseable_rows": sum(
            1 for match in matches
            if _parse_datetime(match.get("matchDateTimeUTC")) is None
        ),
        "observed_at_utc": observed_at_utc,
        "status": "probe_only_not_validated",
    }


def run_probe(fetcher=fetch_json) -> dict:
    """Read the season catalogue and selected league payloads once each."""
    observed_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    catalogue = fetcher(f"/getavailableleagues/{SEASON}")
    if not isinstance(catalogue, list):
        raise TypeError("OpenLigaDB league catalogue must be a JSON array")

    catalogue_items = [item for item in catalogue if isinstance(item, dict)]
    catalogue_field_coverage = {
        field: sum(item.get(field) is not None for item in catalogue_items)
        for field in CATALOGUE_FIELDS
    }
    catalogue_schema_warnings = []
    errors = []
    has_shortcut_evidence = catalogue_field_coverage["leagueShortcut"] > 0
    if catalogue and not has_shortcut_evidence:
        errors.append({
            "scope": "catalogue",
            "error": (
                "No catalogue row contains a non-empty leagueShortcut field; "
                "refusing to classify candidate competitions as unavailable. "
                "Check the provider JSON field names against the documented schema."
            ),
        })
    elif catalogue_field_coverage["leagueShortcut"] < len(catalogue_items):
        catalogue_schema_warnings.append(
            "Some catalogue rows have no leagueShortcut; only explicit shortcuts are considered."
        )

    global_result_types = []
    if has_shortcut_evidence:
        try:
            global_result_types = fetcher("/getresulttypes")
            if not isinstance(global_result_types, list):
                raise TypeError("result types endpoint must return a JSON array")
        except (HTTPError, URLError, TimeoutError, RuntimeError, TypeError, ValueError) as error:
            errors.append({"scope": "result_types", "error": str(error)})

    catalogue_leagues = [
        {
            "league_id": item.get("leagueId"),
            "league_name": item.get("leagueName"),
            "league_shortcut": item.get("leagueShortcut"),
            "league_season": item.get("leagueSeason"),
        }
        for item in catalogue_items
    ]
    by_shortcut = {
        str(item.get("leagueShortcut", "")).casefold(): item
        for item in catalogue_items
        if isinstance(item.get("leagueShortcut"), str) and item["leagueShortcut"].strip()
    }
    reports = []
    unavailable = []
    if has_shortcut_evidence:
        for shortcut in CANDIDATE_SHORTCUTS:
            league = by_shortcut.get(shortcut)
            if league is None:
                unavailable.append(shortcut)
                continue
            try:
                matches = fetcher(f"/getmatchdata/{shortcut}/{SEASON}")
                if not isinstance(matches, list):
                    raise TypeError("match endpoint must return a JSON array")
                reports.append(
                    summarize_league(league, matches, observed_at_utc=observed_at)
                )
            except (HTTPError, URLError, TimeoutError, RuntimeError, TypeError, ValueError) as error:
                errors.append({"league_shortcut": shortcut, "error": str(error)})


    # Targeted provider-native single-match reads for known identity/result anomalies.
    # These are read-only and deliberately preserve the full response so that
    # the season endpoint can be compared with the individual match endpoint.
    identity_match_details = []
    season_identity_by_match_id = {
        row.get("match_id"): {
            "league_id": report.get("league_id"),
            "league_shortcut": report.get("league_shortcut"),
            "league_season": report.get("league_season"),
            "kickoff_utc": row.get("kickoff_utc"),
            "team1_id": row.get("team1_id"),
            "team1_name": row.get("team1_name"),
            "team2_id": row.get("team2_id"),
            "team2_name": row.get("team2_name"),
        }
        for report in reports
        for row in report.get("fixture_evidence", [])
    }
    identity_match_errors = []
    for match_id in (TARGETED_MATCH_DETAIL_IDS if has_shortcut_evidence else ()):
        try:
            detail = fetcher(f"/getmatchdata/{match_id}")
            if not isinstance(detail, dict):
                raise TypeError("single-match endpoint must return a JSON object")
            team1 = detail.get("team1") if isinstance(detail.get("team1"), dict) else {}
            team2 = detail.get("team2") if isinstance(detail.get("team2"), dict) else {}
            season_row = season_identity_by_match_id.get(match_id)
            detail_identity = {
                "league_id": detail.get("leagueId"),
                "league_shortcut": detail.get("leagueShortcut"),
                "league_season": detail.get("leagueSeason"),
                "kickoff_utc": detail.get("matchDateTimeUTC"),
                "team1_id": team1.get("teamId"),
                "team1_name": team1.get("teamName"),
                "team2_id": team2.get("teamId"),
                "team2_name": team2.get("teamName"),
            }
            identity_match_details.append({
                "requested_match_id": match_id,
                "returned_match_id": detail.get("matchID"),
                "raw_payload_sha256": _payload_sha256(detail),
                "detail_identity": detail_identity,
                "season_identity": season_row,
                "detail_matches_season_identity": (
                    all(
                        str(detail_identity.get(key)) == str(value)
                        for key, value in season_row.items()
                        if key in detail_identity
                    )
                    if season_row is not None else None
                ),
                "raw_payload": detail,
            })
        except (HTTPError, URLError, TimeoutError, RuntimeError, TypeError, ValueError) as error:
            identity_match_errors.append({"match_id": match_id, "error": str(error)})

    cross_competition_team_id_356 = []
    for report in reports:
        for row in report.get("fixture_evidence", []):
            if row.get("team1_id") == 356 or row.get("team2_id") == 356:
                cross_competition_team_id_356.append({
                    "league_shortcut": report.get("league_shortcut"),
                    "match_id": row.get("match_id"),
                    "team1_id": row.get("team1_id"),
                    "team1_name": row.get("team1_name"),
                    "team2_id": row.get("team2_id"),
                    "team2_name": row.get("team2_name"),
                    "kickoff_utc": row.get("kickoff_utc"),
                })

    return {
        "probe": "openligadb_read_only_qualification",
        "season_start_year": SEASON,
        "api_root": API_ROOT,
        "observed_at_utc": observed_at,
        "catalogue_rows": len(catalogue),
        "catalogue_payload_sha256": _payload_sha256(catalogue),
        "catalogue_field_coverage": catalogue_field_coverage,
        "catalogue_schema_warnings": catalogue_schema_warnings,
        "catalogue_leagues": catalogue_leagues,
        "global_result_types": global_result_types,
        "excluded_duplicate_shortcuts": EXCLUDED_DUPLICATE_SHORTCUTS,
        "catalogue_shortcuts": sorted(by_shortcut),
        "candidate_shortcuts": list(CANDIDATE_SHORTCUTS),
        "available_candidate_shortcuts": [
            row["league_shortcut"] for row in reports
        ],
        "unavailable_candidate_shortcuts": unavailable,
        "league_reports": reports,
        "identity_match_details": identity_match_details,
        "identity_match_errors": identity_match_errors,
        "cross_competition_team_id_356": cross_competition_team_id_356,
        "errors": errors,
        "decision": (
            "probe_only_schema_mismatch"
            if not has_shortcut_evidence and catalogue
            else "discovered_only_requires_independent_reconciliation"
        ),
        "limitations": [
            "Community-entered data is not editorially reviewed.",
            "Provider terms disclaim accuracy, completeness, and timeliness guarantees.",
            "Use resultTypeKind=After90Minutes for regulation-time scores; AfterExtraTime and AfterPenalties are separate knockout outcomes.",
            "A finished flag or result row is not an independently verified score.",
            "Payload hashes support repeat-run comparison but do not establish source accuracy.",
            "No source activation, canonical identity mapping, or prediction use is authorized by this probe.",
        ],
    }


def main() -> int:
    from .source_control import operation_is_allowed

    if not operation_is_allowed("openligadb", "qualification"):
        print(json.dumps({
            "probe": "openligadb_read_only_qualification",
            "decision": "SKIPPED_SOURCE_SWITCH_OFF_OR_OPERATION_BLOCKED",
            "source_id": "openligadb",
            "requests_attempted": 0,
            "canonical_ingestion": False,
        }, indent=2, sort_keys=True))
        return 0

    try:
        report = run_probe()
    except (HTTPError, URLError, TimeoutError, RuntimeError, TypeError, ValueError) as error:
        print(json.dumps({"probe": "openligadb_read_only_qualification", "error": str(error)}))
        return 1
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if not report["errors"] else 1


if __name__ == "__main__":
    sys.exit(main())
