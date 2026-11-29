from __future__ import annotations

from copy import deepcopy

import pytest

from openfooty.fixture_candidate_review import (
    FixtureCandidateReviewError,
    REPORT_FIELDS,
    build_fixture_candidate_review_packet,
)

SHA = "a" * 64
NOW = "2026-11-30T00:00:00Z"


def fixture_row(**changes):
    row = {
        "fixture_id": "openfootball:fixture:one",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "home_team_id": "openfootball:team:home",
        "away_team_id": "openfootball:team:away",
        "kickoff_date": "2026-12-02",
        "kickoff_time_local": "19:30",
        "kickoff_timezone": "",
        "status": "unknown",
        "source_id": "openfootball_football_json",
        "source_url": "https://github.com/openfootball/football.json/blob/master/2026-27/en.1.json",
        "retrieved_at_utc": "2026-11-29T03:17:31Z",
        "parser_version": "2",
        "record_hash": "b" * 64,
    }
    return {**row, **changes}


def report_row(**changes):
    row = {
        "competition_id": "eng-pl",
        "date": "2026-12-02",
        "official_home_name": "Home FC",
        "official_away_name": "Away FC",
        "football_data_event_id": "event-1",
        "openfootball_fixture_id": "openfootball:fixture:one",
        "official_local_time": "19:30",
        "official_timezone": "GMT",
        "football_data_utc": "19:30",
        "football_charts_clock": "19:30",
        "openfootball_local_clock": "19:30",
        "openfootball_clock_result": "match",
        "openfootball_difference_minutes": 0,
        "official_source_id": "premierleague_2026-10-19",
        "broadcaster_time_source_id": None,
    }
    return {**row, **changes}


def make_report(rows=None):
    rows = rows or [report_row()]
    return {
        "report_id": "layer4_30_fixture_official_schedule_crosscheck",
        "checked_at": "2026-11-29",
        "sample_design": {"sample_size": len(rows)},
        "source_artifacts": {
            "openfootball": {"run_id": 10, "artifact_id": 20, "sha256": SHA}
        },
        "field_order": list(REPORT_FIELDS),
        "fixtures": [[row[field] for field in REPORT_FIELDS] for row in rows],
        "summary": {
            "official_fixture_identity_confirmed": len(rows),
            "official_kickoff_time_verified": sum(bool(r["official_local_time"] and r["official_timezone"]) for r in rows),
            "broadcaster_kickoff_time_only": sum(bool(r["broadcaster_time_source_id"] and not r["official_local_time"]) for r in rows),
            "openfootball_clock_matches": sum(r["openfootball_clock_result"] == "match" for r in rows),
            "openfootball_clock_mismatches": sum(r["openfootball_clock_result"] == "mismatch" for r in rows),
            "openfootball_clock_missing": sum(r["openfootball_clock_result"] == "missing" for r in rows),
            "openfootball_clock_broadcaster_only": sum(r["openfootball_clock_result"] == "broadcaster_match" for r in rows),
        },
    }


def teams():
    return [
        {"team_id": "openfootball:team:home", "name": "Home FC", "source_id": "openfootball_football_json", "record_hash": "c" * 64},
        {"team_id": "openfootball:team:away", "name": "Away FC", "source_id": "openfootball_football_json", "record_hash": "d" * 64},
    ]


def build(rows=None, report=None):
    return build_fixture_candidate_review_packet(
        [fixture_row()], teams(), report or make_report(rows),
        openfootball_artifact_sha256=SHA, generated_at_utc=NOW,
    )


def test_exact_join_creates_review_packet_without_identity_or_schedule_approval():
    packet, summary = build()
    item = packet["items"][0]
    assert summary["exact_source_fixture_rows_joined"] == 1
    assert item["source_identity"]["source_record_hash"] == "b" * 64
    assert item["source_fixture"]["home_team"]["source_team_id"] == "openfootball:team:home"
    assert item["official_crosscheck"]["fixture_identity_confirmed_by_audit"] is True
    assert item["identity_review"]["canonical_fixture_id"] is None
    assert item["schedule_review"]["lifecycle_status"] == "unknown"
    assert item["selection_ready"] is False
    assert packet["guardrails"]["canonical_fixture_mappings_created"] == 0


def test_official_time_and_source_clock_are_kept_as_separate_evidence():
    packet, _ = build()
    item = packet["items"][0]
    assert item["official_crosscheck"]["official_local_time"] == "19:30"
    assert item["official_crosscheck"]["official_timezone"] == "GMT"
    assert item["source_fixture"]["kickoff_timezone"] is None
    assert "openfootball_kickoff_timezone_missing_or_unverified" in item["blockers"]


def test_broadcaster_only_time_is_not_promoted_to_official_time():
    row = report_row(
        official_local_time=None, official_timezone=None,
        broadcaster_time_source_id="sky_sports_2026-11-29",
        openfootball_clock_result="broadcaster_match",
    )
    packet, summary = build([row])
    item = packet["items"][0]
    assert item["official_crosscheck"]["official_time_status"] == "broadcaster_time_only"
    assert item["official_crosscheck"]["official_local_time"] is None
    assert summary["broadcaster_time_only"] == 1


def test_missing_exact_source_fixture_row_fails_closed():
    report = make_report()
    report["fixtures"][0][REPORT_FIELDS.index("openfootball_fixture_id")] = "not-in-csv"
    with pytest.raises(FixtureCandidateReviewError, match="absent from exact retained CSV"):
        build(report=report)


def test_competition_or_date_disagreement_fails_closed():
    report = make_report()
    report["fixtures"][0][REPORT_FIELDS.index("competition_id")] = "other-league"
    with pytest.raises(FixtureCandidateReviewError, match="does not match"):
        build(report=report)


def test_source_clock_disagreement_fails_closed():
    report = make_report()
    report["fixtures"][0][REPORT_FIELDS.index("openfootball_local_clock")] = "20:00"
    with pytest.raises(FixtureCandidateReviewError, match="clock does not match"):
        build(report=report)


def test_artifact_hash_mismatch_fails_closed():
    with pytest.raises(FixtureCandidateReviewError, match="SHA-256 does not match"):
        build(report={**make_report(), "source_artifacts": {"openfootball": {"sha256": "e" * 64}}})


def test_duplicate_audit_fixture_fails_closed():
    report = make_report()
    report["fixtures"].append(deepcopy(report["fixtures"][0]))
    report["sample_design"]["sample_size"] = 2
    report["summary"]["official_fixture_identity_confirmed"] = 2
    with pytest.raises(FixtureCandidateReviewError, match="duplicate audited OpenFootball"):
        build(report=report)


def test_missing_source_team_reference_fails_closed():
    source = fixture_row(home_team_id="missing-team")
    with pytest.raises(FixtureCandidateReviewError, match="unresolved source team"):
        build_fixture_candidate_review_packet(
            [source], teams(), make_report(),
            openfootball_artifact_sha256=SHA, generated_at_utc=NOW,
        )
