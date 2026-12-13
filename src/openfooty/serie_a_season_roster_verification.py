"""Season-specific official Serie A 2026/27 roster evidence supplement."""
from __future__ import annotations

from copy import deepcopy
from uuid import NAMESPACE_DNS, uuid5
from typing import Any

from .identity_registry import validate_identity_registry_snapshot


SERIE_A_COMPETITION_ID = "it-serie-a"
SERIE_A_SEASON_ID = "it-serie-a:2026-27"
SERIE_A_ANNOUNCEMENT_URL = (
    "https://www.legaseriea.it/serie-a/news/calendario-della-serie-a-enilive-2026-27"
)
SERIE_A_CALENDAR_PDF_URL = (
    "https://images.legaseriea.it/image/private/fl_attachment/prd/aegoankwttfmjaamki5o.pdf"
)
SERIE_A_MATCHDAY_13_URL = "https://www.legaseriea.it/serie-a/calendario-risultati"
SERIE_A_MATCHDAY_13_FIXTURES = [
    {"date": "2026-11-27", "home": "Venezia", "away": "Bologna"},
    {"date": "2026-11-28", "home": "Frosinone", "away": "Parma"},
    {"date": "2026-11-28", "home": "Torino", "away": "Lazio"},
    {"date": "2026-11-28", "home": "Inter", "away": "Genoa"},
    {"date": "2026-11-29", "home": "Udinese", "away": "Fiorentina"},
    {"date": "2026-11-29", "home": "Sassuolo", "away": "Napoli"},
    {"date": "2026-11-29", "home": "Roma", "away": "Monza"},
    {"date": "2026-11-29", "home": "Como", "away": "Juventus"},
    {"date": "2026-11-30", "home": "Lecce", "away": "Atalanta"},
    {"date": "2026-11-30", "home": "Cagliari", "away": "Milan"},
]


def add_serie_a_season_roster_evidence(
    snapshot: dict[str, Any],
    membership_report: dict[str, Any],
    catalog: dict[str, Any],
    *,
    reviewed_at_utc: str,
    reviewer_id: str,
    catalog_git_blob_sha1: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Attach current-season official schedule evidence without changing identity."""
    if not reviewed_at_utc.endswith("Z") or not reviewer_id.strip():
        raise ValueError("A UTC review timestamp and reviewer ID are required.")
    updated = deepcopy(snapshot)
    decisions = [
        row for row in membership_report["decisions"]
        if row["competition_id"] == SERIE_A_COMPETITION_ID
        and row["season_id"] == SERIE_A_SEASON_ID
    ]
    if len(decisions) != 20:
        raise ValueError("Expected 20 confirmed Serie A 2026/27 membership decisions.")

    fixtures = deepcopy(SERIE_A_MATCHDAY_13_FIXTURES)
    observed_teams = sorted({
        team for fixture in fixtures for team in (fixture["home"], fixture["away"])
    })
    catalog_teams = sorted(catalog["competitions"][SERIE_A_COMPETITION_ID]["team_names"])
    if observed_teams != catalog_teams or len(fixtures) != 10:
        raise ValueError("Official 2026/27 matchday 13 fixture teams do not match the catalog.")

    memberships = {row["membership_id"]: row for row in updated["team_competition_memberships"]}
    event_ids = {row["event_id"] for row in updated["identity_events"]}
    changed = False
    decisions_out = []
    for decision in decisions:
        membership = memberships.get(decision["membership_id"])
        if membership is None or membership["membership_status"] != "confirmed":
            raise ValueError("Serie A membership must already be confirmed.")
        official_name = decision["official_team_name"]
        fixture = next(
            (row for row in fixtures if official_name in (row["home"], row["away"])),
            None,
        )
        if fixture is None:
            raise ValueError(f"Team absent from official matchday 13: {official_name}")
        evidence_refs = [
            f"official_2026_27_season_calendar_announcement_url:{SERIE_A_ANNOUNCEMENT_URL}",
            f"official_2026_27_full_calendar_pdf_url:{SERIE_A_CALENDAR_PDF_URL}",
            f"official_2026_27_matchday_13_results_url:{SERIE_A_MATCHDAY_13_URL}",
            "official_season_label:2026/2027",
            "official_matchday:13",
            f"official_matchday_13_fixture:{fixture['date']}:{fixture['home']} vs {fixture['away']}",
        ]
        existing_refs = membership.get("evidence_refs", [])
        merged_refs = list(dict.fromkeys([*existing_refs, *evidence_refs]))
        if merged_refs != existing_refs:
            membership["evidence_refs"] = merged_refs
            changed = True

        event_id = str(uuid5(
            NAMESPACE_DNS,
            f"openfooty:identity-event:membership-evidence-added:{membership['membership_id']}:{reviewed_at_utc}",
        ))
        reason = (
            f"Supplemented the confirmed 2026/27 Serie A membership with the official "
            f"Lega Serie A season-specific matchday 13 calendar. '{official_name}' "
            f"appears in the official {fixture['date']} fixture {fixture['home']} vs "
            f"{fixture['away']}; the 20-team matchday set matches the official "
            f"competition catalogue. Membership remains confirmed; no canonical "
            f"identity or provider-link decision was made."
        )
        if event_id not in event_ids:
            updated["identity_events"].append({
                "event_id": event_id,
                "entity_type": "membership",
                "entity_id": membership["membership_id"],
                "event_type": "evidence_added",
                "occurred_at_utc": reviewed_at_utc,
                "actor_id": reviewer_id,
                "reason": reason,
                "evidence_refs": evidence_refs,
                "previous_status": "confirmed",
                "new_status": "confirmed",
            })
            event_ids.add(event_id)
            changed = True
        decisions_out.append({
            "membership_id": membership["membership_id"],
            "canonical_team_id": decision["canonical_team_id"],
            "official_team_name": official_name,
            "fixture": fixture,
            "decision": "evidence_supplemented_membership_unchanged",
            "evidence_refs": evidence_refs,
        })

    if changed:
        updated["generated_at_utc"] = reviewed_at_utc
    validation = validate_identity_registry_snapshot(updated)
    if not validation["valid"]:
        raise ValueError("Supplemented identity registry failed validation.")

    report = {
        "verification_version": "serie-a-2026-27-roster-season-verification-v1",
        "generated_at_utc": reviewed_at_utc,
        "reviewer_id": reviewer_id,
        "competition_id": SERIE_A_COMPETITION_ID,
        "season_id": SERIE_A_SEASON_ID,
        "official_sources": {
            "season_calendar_announcement_url": SERIE_A_ANNOUNCEMENT_URL,
            "full_calendar_pdf_url": SERIE_A_CALENDAR_PDF_URL,
            "current_matchday_results_url": SERIE_A_MATCHDAY_13_URL,
            "season_label": "2026/2027",
            "matchday": 13,
        },
        "official_catalog_git_blob_sha1": catalog_git_blob_sha1,
        "summary": {
            "official_catalog_team_count": 20,
            "matchday_fixture_count": 10,
            "unique_matchday_teams": 20,
            "matched_catalog_teams": 20,
            "unmatched_catalog_teams": 0,
            "unmatched_matchday_teams": 0,
            "membership_status_changes": 0,
            "identity_decisions": 0,
            "provider_links_approved": 0,
        },
        "observed_teams": observed_teams,
        "fixtures": fixtures,
        "decision": "SUPPLEMENTAL_SEASON_SPECIFIC_ROSTER_EVIDENCE_CONFIRMED",
        "note": (
            "The club profile pages may display historical 2025/26 statistics; "
            "the official 2026/27 calendar and current matchday 13 fixture page "
            "explicitly establish the current season's roster. This supplement "
            "itself supports membership only; a separate 30 November profile review "
            "subsequently evidence-reviewed three Serie A sporting-club identities. "
            "No API provider crosswalks were approved."
        ),
        "decisions": decisions_out,
    }
    return updated, report
