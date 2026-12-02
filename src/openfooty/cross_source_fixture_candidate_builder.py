"""Build a review-only 11footy/OpenFootball EPL fixture identity candidate registry.

Inputs are retained GitHub workflow artifacts. This module performs no network
requests, database access, provider collection, approval or canonical ID minting.
"""
from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from openfooty.cross_source_fixture_identity import validate_cross_source_fixture_identity

FOOTY_SOURCE = "11footy"
OPENFOOTBALL_SOURCE = "openfootball_football_json"
COMPETITION_ID = "eng-pl"
SEASON_ID = "eng-pl:2026-27"
FOOTY_COMPETITION_ID = "1"
FOOTY_SEASON_ID = "270"
FOOTY_ARTIFACT_REF = "artifact:11footy:workflow_run:45607663382:artifact:15018312949"
OPENFOOTBALL_ARTIFACT_REF = "artifact:openfootball:workflow_run:46634223094:artifact:15481630152"
RECONCILIATION_REF = (
    "prior_reconciliation_audit:"
    "diagnostics/espn_11footy_epl_fixture_reconciliation_2026-11-25.json"
)


class CrossSourceCandidateBuildError(ValueError):
    """Raised when retained source evidence cannot produce a deterministic candidate queue."""


def _utc(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip() or not value.endswith("Z"):
        raise CrossSourceCandidateBuildError(f"{field} must be explicit UTC ending in Z")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as error:
        raise CrossSourceCandidateBuildError(f"{field} must be ISO-8601 UTC") from error
    return parsed.astimezone(timezone.utc)


def _hash(value: Any, field: str) -> str:
    if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise CrossSourceCandidateBuildError(f"{field} must be lowercase SHA-256")
    return value


def _openfootball_kickoff_utc(row: dict[str, str], fallback_timezone: str) -> tuple[str, str | None, str]:
    date = row.get("kickoff_date", "")
    local_time = row.get("kickoff_time_local", "")
    if not date or not local_time:
        raise CrossSourceCandidateBuildError("OpenFootball fixture has no local kickoff date/time")
    try:
        local = datetime.strptime(f"{date}T{local_time}", "%Y-%m-%dT%H:%M")
    except ValueError as error:
        raise CrossSourceCandidateBuildError("OpenFootball local kickoff is invalid") from error
    source_timezone = row.get("kickoff_timezone") or ""
    if source_timezone:
        try:
            zone = ZoneInfo(source_timezone)
        except Exception as error:
            raise CrossSourceCandidateBuildError("OpenFootball source timezone is unsupported") from error
        basis = "SOURCE_REPORTED"
        recorded_timezone: str | None = source_timezone
    else:
        try:
            zone = ZoneInfo(fallback_timezone)
        except Exception as error:
            raise CrossSourceCandidateBuildError("fallback competition timezone is unsupported") from error
        basis = "CROSS_SOURCE_COMPETITION_ASSUMPTION"
        recorded_timezone = None
    return (
        local.replace(tzinfo=zone).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        recorded_timezone,
        basis,
    )


def _load_team_maps(
    team_candidates: list[dict[str, Any]],
    openfootball_team_links: list[dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    footy_map: dict[str, dict[str, Any]] = {}
    for row in team_candidates:
        if (
            row.get("source_id") != FOOTY_SOURCE
            or row.get("source_competition_id") != FOOTY_COMPETITION_ID
            or row.get("source_season_id") != FOOTY_SEASON_ID
            or row.get("candidate_status") != "candidate"
            or row.get("approval_status") != "NOT_APPROVED"
            or row.get("canonical_identity_status") != "evidence_reviewed"
            or row.get("canonical_openfootball_source_link_status") != "approved"
        ):
            raise CrossSourceCandidateBuildError("11footy team candidate has an unexpected approval/scope state")
        team_id = str(row.get("source_team_id", ""))
        canonical_id = str(row.get("canonical_team_id", ""))
        if not team_id or not canonical_id or team_id in footy_map:
            raise CrossSourceCandidateBuildError("11footy team candidate IDs are missing or duplicated")
        footy_map[team_id] = row

    openfootball_map: dict[str, dict[str, Any]] = {}
    for row in openfootball_team_links:
        if (
            row.get("source_id") != OPENFOOTBALL_SOURCE
            or row.get("source_competition_id") != COMPETITION_ID
            or row.get("source_season_id") != SEASON_ID
            or row.get("link_status") != "approved"
        ):
            continue
        team_id = str(row.get("source_team_id", ""))
        if not team_id or team_id in openfootball_map:
            raise CrossSourceCandidateBuildError("OpenFootball approved team source IDs are missing or duplicated")
        openfootball_map[team_id] = row

    if not footy_map or len(footy_map) != len(openfootball_map):
        raise CrossSourceCandidateBuildError("11footy candidate and OpenFootball approved team scopes differ")
    for source_team_id, candidate in footy_map.items():
        canonical_id = candidate["canonical_team_id"]
        matching = [
            row for row in openfootball_map.values()
            if row.get("canonical_team_id") == canonical_id
        ]
        if len(matching) != 1:
            raise CrossSourceCandidateBuildError(
                f"11footy candidate team {source_team_id} has no unique approved OpenFootball canonical team"
            )
    return footy_map, openfootball_map


def build_cross_source_candidate_registry(
    *,
    footy_payload: dict[str, Any],
    openfootball_rows: list[dict[str, str]],
    team_candidates: list[dict[str, Any]],
    openfootball_team_links: list[dict[str, Any]],
    generated_at_utc: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build candidate/blocked links for every fixture in the supplied retained scope."""
    footy_map, openfootball_map = _load_team_maps(team_candidates, openfootball_team_links)
    footy_records = [
        row for row in footy_payload.get("records", [])
        if str(row.get("competition_id")) == FOOTY_COMPETITION_ID
        and str(row.get("season_id")) == FOOTY_SEASON_ID
    ]
    of_records = [
        row for row in openfootball_rows
        if row.get("competition_id") == COMPETITION_ID and row.get("season_id") == SEASON_ID
    ]
    if not footy_records or not of_records:
        raise CrossSourceCandidateBuildError("retained source scope is empty")

    of_by_pair: dict[tuple[str, str], dict[str, str]] = {}
    for row in of_records:
        home_link = openfootball_map.get(row.get("home_team_id", ""))
        away_link = openfootball_map.get(row.get("away_team_id", ""))
        if home_link is None or away_link is None:
            raise CrossSourceCandidateBuildError("OpenFootball fixture has an unapproved/out-of-scope team identity")
        pair = (home_link["canonical_team_id"], away_link["canonical_team_id"])
        if pair in of_by_pair:
            raise CrossSourceCandidateBuildError(f"duplicate ordered OpenFootball canonical team pair: {pair}")
        of_by_pair[pair] = row

    links: list[dict[str, Any]] = []
    used_openfootball_fixtures: set[str] = set()
    source_a_ids: set[str] = set()
    exact_count = 0
    conflict_count = 0
    assumption_count = 0

    for footy in footy_records:
        home_candidate = footy_map.get(str(footy.get("home_team_id", "")))
        away_candidate = footy_map.get(str(footy.get("away_team_id", "")))
        if home_candidate is None or away_candidate is None:
            raise CrossSourceCandidateBuildError("11footy fixture has a team outside the candidate membership scope")
        canonical_home = home_candidate["canonical_team_id"]
        canonical_away = away_candidate["canonical_team_id"]
        pair = (canonical_home, canonical_away)
        of = of_by_pair.get(pair)
        if of is None:
            raise CrossSourceCandidateBuildError(f"11footy fixture has no ordered OpenFootball team-pair match: {pair}")

        footy_fixture_id = str(footy.get("source_record_id", ""))
        of_fixture_id = str(of.get("source_record_id") or of.get("fixture_id") or "")
        if not footy_fixture_id or not of_fixture_id:
            raise CrossSourceCandidateBuildError("source fixture identity is missing")
        if footy_fixture_id in source_a_ids or of_fixture_id in used_openfootball_fixtures:
            raise CrossSourceCandidateBuildError("duplicate source-native fixture identity")
        source_a_ids.add(footy_fixture_id)
        used_openfootball_fixtures.add(of_fixture_id)

        footy_kickoff = _utc(footy.get("kickoff_utc"), "11footy.kickoff_utc")
        footy_timezone = str(footy.get("competition_timezone") or "")
        if not footy_timezone:
            raise CrossSourceCandidateBuildError("11footy competition timezone is missing")
        of_kickoff_text, of_timezone, of_timezone_basis = _openfootball_kickoff_utc(of, footy_timezone)
        of_kickoff = _utc(of_kickoff_text, "openfootball.derived_kickoff_utc")
        exact = footy_kickoff == of_kickoff
        decision = "EXACT_UTC_MATCH" if exact else "KICKOFF_CONFLICT"
        status = "candidate" if exact else "blocked"
        exact_count += int(exact)
        conflict_count += int(not exact)
        has_assumption = of_timezone_basis == "CROSS_SOURCE_COMPETITION_ASSUMPTION"
        assumption_count += int(has_assumption)

        evidence_refs = [
            FOOTY_ARTIFACT_REF,
            OPENFOOTBALL_ARTIFACT_REF,
            RECONCILIATION_REF,
            f"11footy_team_candidate:{home_candidate['candidate_id']}",
            f"11footy_team_candidate:{away_candidate['candidate_id']}",
            f"official_membership_decision:{home_candidate['official_membership_decision_id']}",
            f"official_membership_decision:{away_candidate['official_membership_decision_id']}",
            f"openfootball_approved_team_link:{openfootball_map[of['home_team_id']]['link_id']}",
            f"openfootball_approved_team_link:{openfootball_map[of['away_team_id']]['link_id']}",
            "kickoff_timezone_assumption:Europe/London:from_11footy_competition_timezone:UNREVIEWED",
        ]
        links.append({
            "source_a": {
                "source_id": FOOTY_SOURCE,
                "source_fixture_id": footy_fixture_id,
                "source_competition_id": str(footy["competition_id"]),
                "source_season_id": str(footy["season_id"]),
                "source_record_sha256": _hash(footy.get("raw_record_sha256"), "11footy.raw_record_sha256"),
                "source_retrieved_at_utc": _utc(
                    footy.get("retrieved_at_utc") or footy_payload.get("retrieved_at_utc"),
                    "11footy.retrieved_at_utc",
                ).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "source_kickoff_at_utc": footy_kickoff.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "source_kickoff_timezone": footy_timezone,
                "source_kickoff_timezone_basis": "SOURCE_REPORTED",
            },
            "source_b": {
                "source_id": OPENFOOTBALL_SOURCE,
                "source_fixture_id": of_fixture_id,
                "source_competition_id": of["competition_id"],
                "source_season_id": of["season_id"],
                "source_record_sha256": _hash(of.get("record_hash"), "openfootball.record_hash"),
                "source_retrieved_at_utc": _utc(
                    of.get("retrieved_at_utc"), "openfootball.retrieved_at_utc"
                ).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "source_kickoff_at_utc": of_kickoff.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "source_kickoff_timezone": of_timezone,
                "source_kickoff_timezone_basis": of_timezone_basis,
            },
            "canonical_competition_id": COMPETITION_ID,
            "canonical_season_id": SEASON_ID,
            "canonical_home_team_id": canonical_home,
            "canonical_away_team_id": canonical_away,
            "kickoff_decision": decision,
            "kickoff_assumption_review_status": "UNREVIEWED" if has_assumption else "NOT_REQUIRED",
            "identity_status": status,
            "canonical_fixture_id": None,
            "evidence_refs": evidence_refs,
            "reviewer_ids": None,
            "reviewed_at_utc": None,
        })

    if len(used_openfootball_fixtures) != len(of_records):
        raise CrossSourceCandidateBuildError("OpenFootball fixture scope contains unmatched source fixtures")

    registry = {
        "registry_version": "openfooty-cross-source-fixture-identity-v1",
        "generated_at_utc": generated_at_utc or datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "links": links,
    }
    validation = validate_cross_source_fixture_identity(registry)
    report = {
        "schema_version": "openfooty-cross-source-fixture-candidate-build-report-v1",
        "generated_at_utc": registry["generated_at_utc"],
        "canonical_competition_id": COMPETITION_ID,
        "canonical_season_id": SEASON_ID,
        "source_scopes": {
            "source_a": {"source_id": FOOTY_SOURCE, "competition_id": FOOTY_COMPETITION_ID, "season_id": FOOTY_SEASON_ID},
            "source_b": {"source_id": OPENFOOTBALL_SOURCE, "competition_id": COMPETITION_ID, "season_id": SEASON_ID},
        },
        "fixture_count": len(links),
        "candidate_exact_kickoff_count": exact_count,
        "blocked_kickoff_conflict_count": conflict_count,
        "timezone_assumption_unreviewed_count": assumption_count,
        "approved_link_count": 0,
        "canonical_fixture_ids_minted": 0,
        "source_team_candidates_used": len(footy_map),
        "openfootball_approved_team_links_used": len(openfootball_map),
        "engine_registry_validation": validation,
        "guardrails": {
            "provider_requests": 0,
            "database_writes": 0,
            "source_collection": 0,
            "crosswalk_approvals": 0,
            "predictions": 0,
            "training_runs": 0,
        },
        "limitations": [
            "All exact kickoff matches remain candidates because the 11footy source-to-canonical team links are unapproved.",
            "OpenFootball local kickoff values were interpreted using Europe/London from the 11footy competition timezone; this assumption is explicitly unreviewed.",
            "Kickoff conflicts remain blocked.",
            "No canonical fixture UUID is minted; the app-to-engine competition/season crosswalk remains unapproved.",
            "Both retained source snapshots are preserved with source record hashes and retrieval timestamps; freshness is assessed separately under ADP-01.",
        ],
    }
    return registry, report


def read_fixture_csv(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))
