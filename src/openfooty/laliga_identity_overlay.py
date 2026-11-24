"""La Liga fixture-identity and CC0 reference-only fixture overlays.

These overlays enrich derived audit/model-feature datasets without mutating
provider-native OpenLigaDB observations.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path


OVERLAY_RELATIVE_PATH = Path(
    "data/corrections/openligadb_laliga_fixture_identity_overlay_2026-11-24.json"
)


def _stable_hash(record: dict) -> str:
    payload = json.dumps(
        record, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def load_laliga_identity_overlay(project_root: str | Path | None = None):
    """Load the committed identity overlay and CC0 reference-only fixture set."""
    root = (
        Path(project_root)
        if project_root is not None
        else Path(__file__).resolve().parents[2]
    )
    overlay_path = root / OVERLAY_RELATIVE_PATH
    overlay = json.loads(overlay_path.read_text(encoding="utf-8"))
    reference_path = root / overlay["reference_only_additions"]["path"]
    reference = json.loads(reference_path.read_text(encoding="utf-8"))
    return overlay, reference


def build_laliga_fixture_identity_outputs(
    provider_rows: list[dict],
    roster_audit_rows: list[dict],
    *,
    project_root: str | Path | None = None,
):
    """Build separate identity audits and reference-only candidate fixture rows."""
    overlay, reference = load_laliga_identity_overlay(project_root)
    outcome_by_id = {
        str(row["source_event_id"]): row
        for row in overlay.get("fixture_identity_outcomes", [])
    }
    roster_by_id = {
        str(row["match_id"]): row
        for row in roster_audit_rows
        if row.get("league_shortcut") == "la1"
    }
    calendar_url = overlay["reference"]["calendar_url"]
    issue_url = "https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/issues/77"
    identity_rows = []

    for provider in provider_rows:
        if (
            provider.get("league_shortcut") != "la1"
            or str(provider.get("league_season")) != str(overlay["season"].split("/")[-1])
        ):
            continue
        match_id = str(provider.get("match_id") or "")
        roster = roster_by_id.get(match_id, {})
        outcome = outcome_by_id.get(match_id)
        if outcome:
            status = outcome["classification"]
            reason = outcome["reason"]
            references = [outcome.get("evidence_url") or outcome.get("evidence_url")]
            if outcome.get("evidence_issue"):
                references.append(issue_url)
            if not any(references):
                references = [overlay["reference"].get("calendar_url", "")]
        elif roster.get("roster_status") == "ROSTER_MATCH":
            status = "VERIFIED_LALIGA_PAIRING"
            reason = "Ordered home/away pairing matches the official 2026/27 LALIGA calendar."
            references = [calendar_url]
        elif roster.get("roster_status") == "IDENTITY_INCOMPLETE":
            status = "IDENTITY_INCOMPLETE"
            reason = "One or both participant names are missing."
            references = []
        else:
            status = "UNRESOLVED_OTHER_COMPETITION"
            reason = "No fixture-specific identity resolution is available."
            references = []
        record = {
            "source_id": provider.get("source_id", "openligadb"),
            "league_shortcut": "la1",
            "league_season": str(provider.get("league_season") or "2026"),
            "match_id": match_id,
            "provider_team1_name": provider.get("team1_name", ""),
            "provider_team2_name": provider.get("team2_name", ""),
            "roster_status": roster.get("roster_status", "IDENTITY_INCOMPLETE"),
            "fixture_identity_status": status,
            "fixture_identity_reason": reason,
            "fixture_identity_reference": json.dumps(
                [url for url in references if url],
                ensure_ascii=False,
                sort_keys=True,
            ),
            "source_url": provider.get("source_url", ""),
            "retrieved_at_utc": provider.get("retrieved_at_utc", ""),
            "parser_version": "laliga-identity-overlay-1",
            "source_record_id": provider.get("source_record_id") or match_id,
        }
        record["record_hash"] = _stable_hash(record)
        identity_rows.append(record)

    reference_meta = reference["reference"]
    additions = []
    for fixture in reference["missing_reference_fixtures"]["fixtures"]:
        kickoff_local = str(fixture.get("kickoff_local") or "")
        line = int(fixture["line"])
        record = {
            "source_id": "openfootball",
            "competition_id": "la1",
            "season_id": "la1:2026",
            "source_record_id": f"openfootball:espana:2026-27:line:{line}",
            "source_line": str(line),
            "home_team": str(fixture["home_team"]),
            "away_team": str(fixture["away_team"]),
            "kickoff_date": str(fixture["date"]),
            "kickoff_time_local": kickoff_local,
            "kickoff_timezone": "",
            "kickoff_utc": "",
            "kickoff_precision": (
                "explicit_local_time_timezone_unverified"
                if kickoff_local
                else "date_only"
            ),
            "fixture_identity_status": "REFERENCE_ONLY_CANDIDATE",
            "source_license": str(reference_meta["license"]),
            "source_url": str(reference_meta["url"]),
            "source_blob_sha": str(reference_meta["blob_sha"]),
            "retrieved_at_utc": str(reference.get("generated_at_utc") or ""),
            "parser_version": "openfootball-reference-1",
        }
        record["record_hash"] = _stable_hash(record)
        additions.append(record)

    identity_counts = Counter(row["fixture_identity_status"] for row in identity_rows)
    kickoff_counts = Counter(row["kickoff_precision"] for row in additions)
    summary = {
        "provider_identity_audit_rows": len(identity_rows),
        "fixture_identity_status_counts": dict(sorted(identity_counts.items())),
        "reference_only_candidate_rows": len(additions),
        "reference_kickoff_precision_counts": dict(sorted(kickoff_counts.items())),
        "raw_provider_observations_mutated": False,
        "kickoff_utc_inferred": False,
    }
    return identity_rows, additions, summary
