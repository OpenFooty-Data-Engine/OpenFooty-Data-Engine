from __future__ import annotations

import csv
import json
from pathlib import Path

from openfooty.adapters.espn_summaries import canonical_sha256
from openfooty.espn_identity_audit import build_espn_identity_register
from openfooty.identity_registry import IDENTITY_REGISTRY_VERSION

NOW = "2026-12-19T12:00:00Z"
TEAM_ID = "10000000-0000-4000-8000-000000000001"
LINK_ID = "20000000-0000-4000-8000-000000000001"
MEMBERSHIP_ID = "40000000-0000-4000-8000-000000000001"


def _registry(*, espn_link: bool = False, other: bool = False) -> dict:
    team = {
        "canonical_team_id": TEAM_ID,
        "canonical_name": "Pisa",
        "country_alpha2": "IT",
        "association_scope": "Italy",
        "gender": "unknown",
        "age_group": "senior",
        "team_scope": "first_team",
        "canonical_club_id": None,
        "identity_status": "evidence_reviewed",
        "created_at_utc": NOW,
        "created_by": "test",
        "identity_evidence_refs": ["official:club-profile:pisa"],
        "reviewed_at_utc": NOW,
        "reviewer_id": "test-reviewer",
    }
    links = [{
        "link_id": LINK_ID,
        "source_id": "openfootball_football_json",
        "source_team_id": "pisa-csv",
        "source_competition_id": "it-serie-b",
        "source_season_id": "it-serie-b:2026-27",
        "canonical_team_id": TEAM_ID,
        "observed_team_name": "Pisa",
        "link_status": "approved",
        "decision_basis": "Exact retained source row and official membership.",
        "evidence_refs": ["official:club-profile:pisa"],
        "created_at_utc": NOW,
        "created_by": "test",
        "reviewer_id": "test-reviewer",
        "decided_at_utc": NOW,
    }]
    if espn_link:
        links.append({
            **links[0],
            "link_id": "20000000-0000-4000-8000-000000000002",
            "source_id": "espn",
            "source_team_id": "espn-1",
            "observed_team_name": "Pisa",
            "evidence_refs": ["espn-archive:event-1:record_sha256:test"],
        })
    teams = [team]
    memberships = [{
        "membership_id": MEMBERSHIP_ID,
        "canonical_team_id": TEAM_ID,
        "competition_id": "it-serie-b",
        "season_id": "it-serie-b:2026-27",
        "membership_status": "confirmed",
        "source_id": "openfootball_football_json",
        "evidence_refs": ["official:membership:pisa"],
        "created_at_utc": NOW,
        "created_by": "test",
        "reviewer_id": "test-reviewer",
        "decided_at_utc": NOW,
    }]
    if other:
        other_id = "10000000-0000-4000-8000-000000000002"
        teams.append({
            **team,
            "canonical_team_id": other_id,
            "canonical_name": "Other",
            "identity_evidence_refs": ["official:club-profile:other"],
        })
        links.append({
            **links[0],
            "link_id": "20000000-0000-4000-8000-000000000003",
            "source_team_id": "other-csv",
            "canonical_team_id": other_id,
            "observed_team_name": "Other",
            "evidence_refs": ["official:club-profile:other"],
        })
        memberships.append({
            **memberships[0],
            "membership_id": "40000000-0000-4000-8000-000000000002",
            "canonical_team_id": other_id,
            "evidence_refs": ["official:membership:other"],
        })
    return {
        "registry_version": IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": NOW,
        "canonical_teams": teams,
        "source_links": links,
        "alias_evidence": [],
        "team_competition_memberships": memberships,
        "identity_events": [],
    }


def _archive(root: Path, *, away_name: str = "Unknown FC") -> Path:
    teams = [
        {
            "home_away": "home",
            "team_id": "espn-1",
            "team_name": "Pisa",
            "metrics": {},
            "metric_count": 0,
            "missing_core_metrics": [],
            "non_numeric_metrics": [],
        },
        {
            "home_away": "away",
            "team_id": "espn-2",
            "team_name": away_name,
            "metrics": {},
            "metric_count": 0,
            "missing_core_metrics": [],
            "non_numeric_metrics": [],
        },
    ]
    team_stats = canonical_sha256(teams)
    result = canonical_sha256({
        "home_score_raw": "1",
        "away_score_raw": "0",
        "home_goals": 1,
        "away_goals": 0,
    })
    record = canonical_sha256({
        "team_stats_sha256": team_stats,
        "match_result_sha256": result,
    })
    observation = {
        "schema_version": 1,
        "source_id": "espn",
        "source_event_id": "event-1",
        "competition_slug": "ita.2",
        "season_label": "2026/27",
        "season_year": 2026,
        "kickoff_utc": "2026-11-25T19:00:00Z",
        "status": "completed",
        "home_score_raw": "1",
        "away_score_raw": "0",
        "home_goals": 1,
        "away_goals": 0,
        "home_team_id": "espn-1",
        "away_team_id": "espn-2",
        "teams": teams,
        "team_stats_sha256": team_stats,
        "match_result_sha256": result,
        "record_sha256": record,
        "summary_source_url": "https://example.test/espn/event-1",
        "source_retrieved_at_utc": NOW,
        "fixture_retrieved_at_utc": NOW,
        "source_response_sha256": "test",
    }
    path = root / "observations" / "2026" / "27" / "ita.2" / "event-1.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(observation), encoding="utf-8")
    index = {
        "schema_version": 1,
        "archive_type": "espn_private_team_summary_archive",
        "observations": {
            "2026/27/ita.2/event-1": {
                "path": path.relative_to(root).as_posix(),
                "source_event_id": "event-1",
                "competition_slug": "ita.2",
                "season_year": 2026,
                "record_sha256": record,
            }
        },
        "revisions": {},
    }
    (root / "archive_index.json").write_text(json.dumps(index), encoding="utf-8")
    return root


def _fixtures(path: Path, rows: list[dict[str, str]] | None = None) -> Path:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["fixture_id", "competition_id", "season_id", "kickoff_date",
                        "home_team_id", "away_team_id", "source_id"],
        )
        writer.writeheader()
        writer.writerows(rows or [])
    return path


def test_exact_name_is_proposed_but_never_approved(tmp_path):
    registry_path = tmp_path / "registry.json"
    registry_path.write_text(json.dumps(_registry()), encoding="utf-8")
    report = build_espn_identity_register(
        archive_dir=_archive(tmp_path / "archive"),
        registry_path=registry_path,
        fixtures_path=_fixtures(tmp_path / "fixtures.csv"),
    )
    assert report["status_counts"] == {"PROPOSED_EXACT_NAME": 1, "UNMAPPED": 1}
    assert report["proposed_mapping_count"] == 1
    assert report["already_approved_count"] == 0
    assert report["promotable_observation_count"] == 0
    proposed = next(row for row in report["mappings"] if row["status"] == "PROPOSED_EXACT_NAME")
    assert proposed["proposed_canonical_team_id"] == TEAM_ID
    assert proposed["canonical_membership_confirmed"] is True
    assert proposed["decision_required"] is True


def test_audit_resolves_fixture_through_approved_aliases_and_forward_window(tmp_path):
    registry_path = tmp_path / "registry.json"
    registry_path.write_text(json.dumps(_registry(other=True)), encoding="utf-8")
    fixtures_path = _fixtures(tmp_path / "fixtures.csv", [{
        "fixture_id": "fixture-1",
        "competition_id": "it-serie-b",
        "season_id": "it-serie-b:2026-27",
        "kickoff_date": "2026-11-25",
        "home_team_id": "pisa-csv",
        "away_team_id": "other-csv",
        "source_id": "openfootball_football_json",
    }])
    forward_path = tmp_path / "forward.json"
    forward_path.write_text(json.dumps({"records": [{"fixture_id": "fixture-1"}]}), encoding="utf-8")
    report = build_espn_identity_register(
        archive_dir=_archive(tmp_path / "archive", away_name="Other"),
        registry_path=registry_path,
        fixtures_path=fixtures_path,
        forward_report_path=forward_path,
    )
    assert report["status_counts"] == {"PROPOSED_EXACT_NAME": 2}
    for row in report["mappings"]:
        assert row["fixture_id"] == "fixture-1"
        assert row["fixture_match_reason"] == "EXACT_DATE_AND_TEAMS"
        assert row["forward_window_team"] is True
        assert row["forward_window_fixture_count"] == 1


def test_approved_espn_link_is_reported_without_creating_a_scope(tmp_path):
    registry_path = tmp_path / "registry.json"
    registry_path.write_text(json.dumps(_registry(espn_link=True)), encoding="utf-8")
    report = build_espn_identity_register(
        archive_dir=_archive(tmp_path / "archive"),
        registry_path=registry_path,
        fixtures_path=_fixtures(tmp_path / "fixtures.csv"),
    )
    approved = next(row for row in report["mappings"] if row["status"] == "ALREADY_APPROVED")
    assert approved["proposed_canonical_team_id"] == TEAM_ID
    assert approved["decision_required"] is False
    assert report["promotable_observation_count"] == 0
