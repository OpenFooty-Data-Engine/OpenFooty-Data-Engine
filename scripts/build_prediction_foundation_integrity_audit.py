"""Build a deterministic, read-only baseline for prediction-foundation integrity."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
INPUTS = {
    "identity_review_progress": "diagnostics/identity_review_progress_2026-12-01.json",
    "competition_season_catalogue": "diagnostics/competition_season_scope_catalogue_2026-12-01.json",
    "cross_source_fixture_identity": "data/identity/cross_source_fixture_identity.v1.snapshot.json",
    "layer5_history_audit": "diagnostics/layer5_historical_results_form_audit_2026-12-01.json",
    "model_feature_readiness": "diagnostics/model_feature_readiness_review_2026-11-30.json",
}
OUTPUT = "diagnostics/prediction_foundation_integrity_baseline_2026-12-02.json"


def _load(root: Path, relative_path: str) -> tuple[dict[str, Any], bytes]:
    raw = (root / relative_path).read_bytes()
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError(f"{relative_path} must contain a JSON object")
    return value, raw


def _blob_sha1(raw: bytes) -> str:
    return hashlib.sha1(f"blob {len(raw)}\0".encode("utf-8") + raw).hexdigest()


def build_audit(root: Path = ROOT) -> dict[str, Any]:
    loaded = {key: _load(root, path) for key, path in INPUTS.items()}
    data = {key: item[0] for key, item in loaded.items()}
    raw = {key: item[1] for key, item in loaded.items()}

    identity = data["identity_review_progress"].get("totals") or {}
    scope = data["competition_season_catalogue"].get("summary") or {}
    links = data["cross_source_fixture_identity"].get("links")
    history = data["layer5_history_audit"]
    readiness = data["model_feature_readiness"]

    if not isinstance(links, list):
        raise ValueError("cross-source fixture identity links must be an array")
    required_counts = (
        "canonical_teams", "evidence_reviewed", "evidence_pending",
        "official_memberships_confirmed", "provider_api_links_approved",
    )
    if any(not isinstance(identity.get(key), int) for key in required_counts):
        raise ValueError("identity review totals are incomplete")
    if not isinstance(scope.get("competition_season_rows"), int):
        raise ValueError("competition-season catalogue summary is incomplete")

    identity_states: dict[str, int] = {}
    kickoff_decisions: dict[str, int] = {}
    canonical_assigned = 0
    missing_source_timezone = 0
    malformed_links = 0
    source_record_rows = 0
    valid_record_hashes = 0
    missing_record_hashes = 0
    valid_retrieval_timestamps = 0
    missing_retrieval_timestamps = 0
    valid_kickoff_timestamps = 0
    missing_kickoff_timestamps = 0
    missing_source_ids = 0
    missing_source_fixture_ids = 0
    timezone_offset_pattern = re.compile(r"(?:Z|[+-]\d{2}:?\d{2})$")
    timezone_missing_retrieval_timestamps = 0
    timezone_missing_kickoff_timestamps = 0
    for row in links:
        if not isinstance(row, dict):
            malformed_links += 1
            continue
        state = str(row.get("identity_status") or "MISSING")
        decision = str(row.get("kickoff_decision") or "MISSING")
        identity_states[state] = identity_states.get(state, 0) + 1
        kickoff_decisions[decision] = kickoff_decisions.get(decision, 0) + 1
        canonical_assigned += row.get("canonical_fixture_id") is not None
        source_a = row.get("source_a") or {}
        source_b = row.get("source_b") or {}
        if not source_a.get("source_kickoff_timezone") or not source_b.get("source_kickoff_timezone"):
            missing_source_timezone += 1
        for source in (source_a, source_b):
            source_record_rows += 1
            if re.fullmatch(r"[0-9a-f]{64}", str(source.get("source_record_sha256") or "")):
                valid_record_hashes += 1
            else:
                missing_record_hashes += 1
            retrieved = str(source.get("source_retrieved_at_utc") or "")
            kickoff_at = str(source.get("source_kickoff_at_utc") or "")
            if retrieved and not timezone_offset_pattern.search(retrieved):
                timezone_missing_retrieval_timestamps += 1
            if kickoff_at and not timezone_offset_pattern.search(kickoff_at):
                timezone_missing_kickoff_timestamps += 1
            if retrieved and timezone_offset_pattern.search(retrieved):
                valid_retrieval_timestamps += 1
            else:
                missing_retrieval_timestamps += 1
            if kickoff_at and timezone_offset_pattern.search(kickoff_at):
                valid_kickoff_timestamps += 1
            else:
                missing_kickoff_timestamps += 1
            missing_source_ids += not bool(source.get("source_id"))
            missing_source_fixture_ids += not bool(source.get("source_fixture_id"))

    reviewed = identity["evidence_reviewed"]
    pending = identity["evidence_pending"]
    total_teams = identity["canonical_teams"]
    if reviewed + pending != total_teams:
        raise ValueError("identity review totals do not reconcile to canonical team count")

    scope_ready = scope.get("competition_seasons_prediction_ready", 0)
    scope_rows = scope["competition_season_rows"]
    history_window = history.get("as_of_history_window_audit") or {}
    venue = history_window.get("venue_history") or {}
    components = readiness.get("feature_components") or {}
    if not isinstance(components, dict) or not components:
        raise ValueError("model feature readiness components are missing")

    source_files = {
        key: {"path": INPUTS[key], "git_blob_sha1": _blob_sha1(raw[key])}
        for key in INPUTS
    }
    gates = {
        "team_identity_review": {
            "status": "PASS" if pending == 0 else "BLOCKED",
            "reviewed": reviewed,
            "pending": pending,
            "total": total_teams,
            "provider_api_links_approved": identity["provider_api_links_approved"],
            "note": "Official sporting-club profile review is distinct from provider API crosswalk approval and from the identity-registry evidence_reviewed state.",
        },
        "competition_season_scope": {
            "status": "PASS" if scope_rows > 0 and scope_ready == scope_rows else "BLOCKED",
            "rows": scope_rows,
            "prediction_ready": scope_ready,
        },
        "cross_source_fixture_identity": {
            "status": "PASS" if links and canonical_assigned == len(links) and missing_source_timezone == 0 and malformed_links == 0 and missing_record_hashes == 0 and missing_retrieval_timestamps == 0 and missing_kickoff_timestamps == 0 and missing_source_ids == 0 and missing_source_fixture_ids == 0 else "BLOCKED",
            "rows": len(links),
            "identity_status_counts": identity_states,
            "kickoff_decision_counts": kickoff_decisions,
            "canonical_fixture_ids_assigned": canonical_assigned,
            "rows_missing_a_source_reported_timezone": missing_source_timezone,
            "source_record_rows": source_record_rows,
            "valid_source_record_hashes": valid_record_hashes,
            "missing_or_invalid_source_record_hashes": missing_record_hashes,
            "valid_retrieval_timestamps_with_offset": valid_retrieval_timestamps,
            "missing_or_invalid_retrieval_timestamps": missing_retrieval_timestamps,
            "valid_kickoff_timestamps_with_offset": valid_kickoff_timestamps,
            "missing_or_invalid_kickoff_timestamps": missing_kickoff_timestamps,
            "retrieval_timestamps_without_timezone_offset": timezone_missing_retrieval_timestamps,
            "kickoff_timestamps_without_timezone_offset": timezone_missing_kickoff_timestamps,
            "missing_source_ids": missing_source_ids,
            "missing_source_fixture_ids": missing_source_fixture_ids,
            "malformed_rows": malformed_links,
        },
        "historical_lifecycle_and_provenance": {
            "status": "REVIEW",
            "scope": "RETAINED_11FOOTY_PREMIER_LEAGUE_TWO_SEASON_SLICE_ONLY",
            "played": (history.get("lifecycle_inventory") or {}).get("played"),
            "scheduled": (history.get("lifecycle_inventory") or {}).get("scheduled"),
            "unknown": (history.get("lifecycle_inventory") or {}).get("unknown"),
            "raw_record_hashes_valid": (history.get("integrity_checks", {}).get("raw_record_sha256_valid") or {}).get("valid"),
            "raw_record_hashes_total": (history.get("integrity_checks", {}).get("raw_record_sha256_valid") or {}).get("total"),
            "source_correction_lineage": (history.get("integrity_checks") or {}).get("correction_lineage_fields_in_primary_11footy_record"),
            "note": "Lifecycle and raw-hash checks are valid only for this retained source slice; correction lineage is not supplied and the slice is not a universal lifecycle audit.",
        },
        "historical_form_freshness": {
            "status": "BLOCKED" if history.get("blockers_and_limits") else "REVIEW",
            "retrieved_at_utc": (history.get("primary_retained_artifact") or {}).get("retrieved_at_utc"),
            "last_played_kickoff_utc": (history.get("season_inventory") or {}).get("current_season_last_played_kickoff_utc"),
            "team_sides_with_ten_pre_kickoff_matches": history_window.get("team_sides_with_10_completed_pre_kickoff_matches"),
            "team_sides_evaluated": history_window.get("team_sides_evaluated_for_future_targets"),
            "same_venue_sides_with_ten_matches": venue.get("team_sides_with_at_least_10_same_venue_matches"),
            "same_venue_sides_incomplete": venue.get("incomplete_venue_sides", []),
            "note": "A retained offline audit is not proof of current freshness or production promotion.",
        },
        "model_activation": {
            "status": "BLOCKED" if readiness.get("decision", "").startswith("NOT_PREDICTION_READY") else "REVIEW",
            "decision": readiness.get("decision"),
            "all_components_production_ready": all(
                str(component.get("status", "")).endswith("PRODUCTION_READY")
                for component in components.values() if isinstance(component, dict)
            ),
        },
    }

    return {
        "schema_version": 1,
        "report_type": "prediction_foundation_integrity_baseline",
        "audit_date": "2026-12-02",
        "retrieval_mode": "offline_read_only_no_provider_requests",
        "source_files": source_files,
        "summary": {
            "overall_status": "BLOCKED",
            "milestone_a_integrity_baseline_established": True,
            "competition_season_rows": scope_rows,
            "competition_seasons_prediction_ready": scope_ready,
            "canonical_teams": total_teams,
            "official_profile_evidence_reviewed": reviewed,
            "official_profile_evidence_pending": pending,
            "approved_provider_api_links": identity["provider_api_links_approved"],
            "cross_source_fixture_candidates": len(links),
            "cross_source_fixture_candidates_with_canonical_id": canonical_assigned,
            "cross_source_fixture_rows_missing_source_timezone": missing_source_timezone,
        },
        "gates": gates,
        "policy": {
            "unreviewed_identity_is_not_promoted": True,
            "candidate_fixture_is_not_canonical": True,
            "timezone_assumption_is_not_source_evidence": True,
            "missing_data_is_not_imputed": True,
            "no_fixture_count_cap": True,
            "no_provider_requests_or_production_writes": True,
            "model_weights_changed": False,
            "training_enabled": False,
            "prediction_enabled": False,
        },
        "limitations": [
            "This is a read-only baseline audit; it does not approve team, provider, competition, season or fixture identities.",
            "Official sporting-club profile evidence review is a different control from provider API crosswalk approval and the identity registry's own evidence_reviewed status.",
            "Cross-source fixture matches with a competition-timezone assumption remain unreviewed and are not canonical fixture identities.",
            "Kickoff conflicts remain blocked; no source is silently preferred.",
            "Historical form evidence is limited to the retained 11footy two-season Premier League slice and is stale for current-season played data.",
            "Venue history remains incomplete for some team sides; no history-window extension or imputation is permitted.",
            "Global feature evidence does not establish prediction readiness for any exact competition-season scope.",
        ],
    }


def write_audit(root: Path = ROOT) -> dict[str, Any]:
    report = build_audit(root)
    destination = root / OUTPUT
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(write_audit()["summary"], indent=2))
