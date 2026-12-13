"""Build a deterministic, read-only competition-season scope catalogue."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
INPUTS = {
    "official_competition_catalogue": "data/identity/official_competition_source_catalog_2026-11-29.v1.json",
    "membership_decisions": "data/identity/openfootball_seed_2026-11-29/official_membership_decisions.v1.json",
    "identity_registry": "data/identity/openfootball_seed_2026-11-29/identity_registry.v1.snapshot.json",
    "official_identity_decisions": "data/identity/openfootball_seed_2026-11-29/official_club_profile_decisions.v1.json",
    "model_readiness": "diagnostics/model_feature_readiness_review_2026-11-30.json",
    "layer6_official_rules_adjudication": "data/verification/layer6_official_rules_adjudication_2026-11-30.json",
    "layer6_rfef_primera_rule_extract": "data/verification/layer6_rfef_primera_rule_extract_2026-12-01.json",
}
OUTPUT = ROOT / "diagnostics/competition_season_scope_catalogue_2026-12-01.json"


def _read(root: Path, path: str) -> tuple[dict[str, Any], bytes]:
    raw = (root / path).read_bytes()
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value, raw


def _git_blob_sha1(raw: bytes) -> str:
    return hashlib.sha1(f"blob {len(raw)}\0".encode("utf-8") + raw).hexdigest()


def build_catalogue(root: Path = ROOT) -> dict[str, Any]:
    loaded = {key: _read(root, path) for key, path in INPUTS.items()}
    data = {key: item[0] for key, item in loaded.items()}
    raw = {key: item[1] for key, item in loaded.items()}
    competitions = data["official_competition_catalogue"].get("competitions")
    memberships = data["membership_decisions"].get("decisions")
    teams = data["identity_registry"].get("canonical_teams")
    decisions = data["official_identity_decisions"].get("decisions")
    if not isinstance(competitions, dict) or not all(
        isinstance(value, list) for value in (memberships, teams, decisions)
    ):
        raise ValueError("required competition, membership or identity evidence is missing")

    registry_ids = {str(row.get("canonical_team_id")) for row in teams}
    approved_ids = {
        str(row.get("canonical_team_id"))
        for row in decisions
        if row.get("decision") == "approved_sporting_club_identity_and_official_display_alias"
    }
    if not approved_ids.issubset(registry_ids):
        raise ValueError("an approved identity decision references an unknown registry team")
    approved_decisions = [
        row for row in decisions
        if row.get("decision") == "approved_sporting_club_identity_and_official_display_alias"
    ]
    if len(approved_ids) != len(approved_decisions):
        raise ValueError("duplicate approved sporting-club identity decisions")

    readiness = data["model_readiness"]
    rule_adjudication = data["layer6_official_rules_adjudication"]
    rule_summary = rule_adjudication.get("summary") or {}
    layer6 = readiness.get("layer6_evidence") or {}
    layer7 = readiness.get("layer7_evidence") or {}
    layer8 = readiness.get("layer8_evidence") or {}
    tactical = (readiness.get("feature_components") or {}).get("tactical_analysis") or {}
    feature_evidence = {
        "layer6": {"status": layer6.get("status", "UNKNOWN"), "scope": "GLOBAL_ONLY_NOT_COMPETITION_SEASON_SCOPED", "blockers": layer6.get("blockers", []), "official_rules_adjudication": {"source": INPUTS["layer6_official_rules_adjudication"], "scope": "GLOBAL_ONLY_NOT_COMPETITION_SEASON_SCOPED", "verified_current_rule_scopes": rule_summary.get("verified_current_rule_scopes", 0), "partial_or_final_only_current_rule_scopes": rule_summary.get("partial_or_final_only_current_rule_scopes", 0), "canonical_rule_eligible": rule_summary.get("canonical_rule_eligible", 0)}},
        "layer7": {"status": layer7.get("status", "UNKNOWN"), "scope": "GLOBAL_ONLY_NOT_COMPETITION_SEASON_SCOPED", "blockers": layer7.get("blockers", [])},
        "layer8": {"status": (layer8.get("timeline") or {}).get("status", "OBSERVATIONS_ONLY_NOT_IMPACT_VALIDATED"), "scope": "GLOBAL_ONLY_NOT_COMPETITION_SEASON_SCOPED", "blockers": layer8.get("blockers", [])},
        "tactical_analysis": {"status": tactical.get("status", "UNKNOWN"), "scope": "GLOBAL_ONLY_NOT_COMPETITION_SEASON_SCOPED", "blockers": tactical.get("blockers", [])},
    }

    rows = []
    for competition_id, competition in competitions.items():
        season_id = str(competition.get("season_id") or "")
        if not season_id:
            raise ValueError(f"{competition_id} has no exact season ID")
        expected_names = set(competition.get("team_names") or [])
        scoped = [
            row for row in memberships
            if row.get("competition_id") == competition_id and row.get("season_id") == season_id
        ]
        team_ids = [str(row.get("canonical_team_id") or "") for row in scoped]
        unique_ids = set(team_ids)
        unconfirmed = [row for row in scoped if row.get("decision") != "confirmed"]
        missing_registry = unique_ids - registry_ids
        name_mismatches = [row for row in scoped if row.get("official_team_name") not in expected_names]
        duplicates = len(team_ids) - len(unique_ids)
        membership_ok = (
            len(scoped) == len(expected_names)
            and len(unique_ids) == len(expected_names)
            and not unconfirmed and not missing_registry and not name_mismatches and not duplicates
            and all(team_ids)
        )
        reviewed_ids = sorted(unique_ids & approved_ids)
        rows.append({
            "competition_id": competition_id,
            "season_id": season_id,
            "season": competition.get("season"),
            "official_authority": competition.get("authority"),
            "official_title": competition.get("title"),
            "official_source_urls": competition.get("urls", []),
            "official_team_count": len(expected_names),
            "membership": {
                "status": "CONFIRMED" if membership_ok else "INCOMPLETE",
                "records": len(scoped),
                "unique_canonical_teams": len(unique_ids),
                "confirmed": len(scoped) - len(unconfirmed),
                "exact_name_matches": sum(row.get("name_match_basis") == "exact" for row in scoped),
                "explicit_one_to_one_variants": sum(row.get("name_match_basis") == "explicit_variant" for row in scoped),
                "unconfirmed": len(unconfirmed),
                "duplicate_team_ids": duplicates,
                "missing_registry_teams": len(missing_registry),
                "official_name_mismatches": len(name_mismatches),
            },
            "team_identity": {
                "reviewed": len(reviewed_ids),
                "unreviewed": len(unique_ids) - len(reviewed_ids),
                "reviewed_canonical_team_ids": reviewed_ids,
                "provider_api_links_approved": 0,
                "identity_approval_scope": "SPORTING_CLUB_PROFILE_ONLY",
            },
            "feature_evidence": feature_evidence,
            "readiness": {
                "status": "NOT_EVALUATED_ROW_LEVEL_FEATURE_EVIDENCE_MISSING",
                "prediction_ready": False,
                "reason": "Membership confirmation is not identity approval; global feature evidence is not competition-season-scoped; no approved app-to-engine competition-season crosswalk is supplied.",
            },
            "app_join": {
                "status": "NOT_JOINABLE_NO_APPROVED_APP_TO_ENGINE_COMPETITION_SEASON_CROSSWALK",
                "join_key_namespace": "openfooty-official-competition-catalogue-v1",
            },
        })

    rows.sort(key=lambda row: row["competition_id"])
    source_files = {
        key: {
            "path": INPUTS[key],
            "git_blob_sha1": _git_blob_sha1(raw[key]),
        }
        for key in INPUTS
    }
    reviewed_total = sum(row["team_identity"]["reviewed"] for row in rows)
    generated_candidates = [
        str(readiness.get("reviewed_at_utc") or ""),
        str(data["official_identity_decisions"].get("reviewed_at_utc") or ""),
    ]
    generated_at_utc = max((value for value in generated_candidates if value), default=None)

    return {
        "schema_version": 1,
        "report_type": "competition_season_scope_catalogue",
        "catalogue_version": "openfooty-official-competition-season-scope-v1",
        "generated_at_utc": generated_at_utc,
        "source_files": source_files,
        "summary": {
            "competition_season_rows": len(rows),
            "official_team_memberships": sum(row["official_team_count"] for row in rows),
            "confirmed_memberships": sum(row["membership"]["confirmed"] for row in rows),
            "all_memberships_confirmed": all(row["membership"]["status"] == "CONFIRMED" for row in rows),
            "identity_reviewed_teams": reviewed_total,
            "identity_unreviewed_teams": len(teams) - reviewed_total,
            "approved_provider_api_links": 0,
            "competition_seasons_prediction_ready": 0,
        },
        "policy": {
            "membership_is_not_identity_approval": True,
            "source_name_similarity_is_not_identity_proof": True,
            "feature_evidence_must_be_scoped_to_exact_competition_and_season": True,
            "no_imputation": True,
            "model_weights_changed": False,
            "prediction_or_training_enabled": False,
        },
        "feature_evidence_scope": "GLOBAL_ONLY_NOT_COMPETITION_SEASON_SCOPED",
        "layer6_official_rules_adjudication": {
            "source": INPUTS["layer6_official_rules_adjudication"],
            "season": rule_adjudication.get("season"),
            "competition_snapshots": rule_summary.get("competition_snapshots"),
            "verified_current_rule_scopes": rule_summary.get("verified_current_rule_scopes"),
            "partial_or_final_only_current_rule_scopes": rule_summary.get("partial_or_final_only_current_rule_scopes"),
            "prior_season_only": rule_summary.get("prior_season_only"),
            "current_document_located_content_unretrieved": rule_summary.get("current_document_located_content_unretrieved"),
            "not_verified": rule_summary.get("not_verified"),
            "official_scope_not_extracted": rule_summary.get("official_scope_not_extracted"),
            "canonical_rule_eligible": rule_summary.get("canonical_rule_eligible"),
            "upstream_publisher_known": (rule_adjudication.get("provider_archive") or {}).get("upstream_publisher") != "UNKNOWN",
            "official_publisher_as_of_known": (rule_adjudication.get("provider_archive") or {}).get("official_publisher_as_of") != "NOT_EXPOSED",
            "scope": "GLOBAL_ADJUDICATION_NOT_JOINED_TO_CANONICAL_ENGINE_COMPETITION_SEASON_ROWS",
            "decision": "NO_CANONICAL_RULE_PROMOTION",
        },
        "limitations": [
            "This catalogue confirms official 2026/27 team membership only; it does not approve canonical team identities or provider crosswalks.",
            f"{reviewed_total} official sporting-club profile decisions exist; {len(teams) - reviewed_total} seeded team identities remain unreviewed.",
            "Layer 6, Layer 7, Layer 8 and tactical evidence is global or otherwise unscoped to these eight competition-season rows.",
            "Layer 6 official-rule adjudication covers 13 provider snapshots but is not joined to canonical competition-season rows; no rule scope is promoted by name or season-label similarity.",
            "Four current-season official rule scopes are verified and three are partial/final-classification only; Primera and Segunda RFEF rule extracts are retained separately, but provider equivalence and canonical rule eligibility remain unapproved for all 13 snapshots.",
            "No approved app-to-engine competition-season crosswalk is present; app rows must remain unjoined until an exact, reviewed mapping exists.",
            "This artifact does not qualify fixtures, kickoff instants, lifecycle, ten-match history, feature completeness or prediction readiness.",
        ],
        "competitions": rows,
    }


def write_catalogue(root: Path = ROOT) -> dict[str, Any]:
    report = build_catalogue(root)
    OUTPUT_PATH = root / "diagnostics/competition_season_scope_catalogue_2026-11-30.json"
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(write_catalogue()["summary"], sort_keys=True))
