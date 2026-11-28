import json
import zipfile
from pathlib import Path

from openfooty.provider_artifact_reconciliation import name_key, parse_utc, reconcile_artifact, render_markdown


def _artifact(tmp_path: Path):
    report = {
        "generated_at_utc": "2026-11-26T16:00:00Z",
        "summary": {"target_season": "2026-27"},
        "providers": {
            "datasportsapi": {
                "provider": "datasportsapi",
                "responses": [{
                    "raw_file": "dsa.raw", "url": "https://api.example/fixtures?date=2026-11-27",
                    "retrieved_at_utc": "2026-11-26T16:00:01Z", "http_status": 200, "sha256": "a" * 64,
                }],
                "records": [{
                    "provider_event_id": "1", "provider_competition_id": "9", "provider_season_id": None,
                    "competition_name": "Premier League", "competition_country": None,
                    "target_competition": "Premier League", "home_team_id": "10", "home_team": "Club A",
                    "away_team_id": "11", "away_team": "Club B", "kickoff_raw": "2026-11-27T18:00:00Z",
                    "kickoff_utc": "2026-11-27T18:00:00Z", "lifecycle_raw": "notstarted",
                    "home_score": None, "away_score": None, "identity_valid": True, "time_valid": True,
                }],
            },
            "highlightly": {
                "provider": "highlightly",
                "responses": [{
                    "raw_file": "hl.raw", "url": "https://api.example/matches?date=2026-11-27",
                    "retrieved_at_utc": "2026-11-26T16:00:02Z", "http_status": 200, "sha256": "b" * 64,
                }],
                "records": [{
                    "provider_event_id": "2", "provider_competition_id": "90", "provider_season_id": "2026",
                    "competition_name": "Premier League", "competition_country": "England",
                    "target_competition": "Premier League", "home_team_id": "20", "home_team": "Club A",
                    "away_team_id": "21", "away_team": "Club B", "kickoff_raw": "2026-11-27T18:00:00Z",
                    "kickoff_utc": "2026-11-27T18:00:00Z", "lifecycle_raw": {"description": "Not started"},
                    "home_score": None, "away_score": None, "identity_valid": True, "time_valid": True,
                }],
            },
        },
    }
    path = tmp_path / "artifact.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("qualification_report.json", json.dumps(report))
        archive.writestr("dsa.raw", json.dumps({"data": [{"id": 1}]}))
        archive.writestr("hl.raw", json.dumps({"data": [{"id": 2}]}))
    targets = tmp_path / "targets.toml"
    targets.write_text(
        '[[competitions]]\ncompetition_id="eng-pl"\nname="Premier League"\nregion="England"\nseason_id="eng-pl:2026-27"\n',
        encoding="utf-8",
    )
    return path, targets


def test_name_key_normalizes_unicode_and_punctuation():
    assert name_key("Mönchengladbach") == "monchengladbach"


def test_parse_utc_rejects_naive_timestamp():
    assert parse_utc("2026-11-27T18:00:00") is None


def test_exact_cross_provider_pairing_retains_row_level_provenance(tmp_path):
    artifact, targets = _artifact(tmp_path)
    report = reconcile_artifact(artifact, targets)
    assert report["selected_identity_time_valid_observations"] == 2
    assert report["exact_cross_provider_match_groups"] == 1
    case = report["cases"][0]
    assert case["status"] == "EXACT_CROSS_PROVIDER_MATCH"
    assert {row["provider_event_id"] for row in case["records"]} == {"1", "2"}
    assert all(row["record_provenance_complete"] for row in case["records"])
    assert report["canonical_promotion_authorized"] is False
    assert report["prediction_use_authorized"] is False


def test_kickoff_difference_is_not_auto_rescheduled(tmp_path):
    artifact, targets = _artifact(tmp_path)
    updated_artifact = tmp_path / "kickoff-conflict.zip"
    with zipfile.ZipFile(artifact, "r") as source:
        report = json.loads(source.read("qualification_report.json"))
        row = report["providers"]["highlightly"]["records"][0]
        row["kickoff_utc"] = "2026-11-28T18:00:00Z"
        row["kickoff_raw"] = row["kickoff_utc"]
        with zipfile.ZipFile(updated_artifact, "w") as destination:
            for item in source.infolist():
                if item.filename == "qualification_report.json":
                    continue
                destination.writestr(item, source.read(item.filename))
            destination.writestr("qualification_report.json", json.dumps(report))
    result = reconcile_artifact(updated_artifact, targets)
    assert result["kickoff_conflict_groups"] == 1
    assert result["cases"][0]["status"] == "KICKOFF_CONFLICT"


def test_unknown_competition_activity_is_not_called_inactive(tmp_path):
    artifact, targets = _artifact(tmp_path)
    with targets.open("a", encoding="utf-8") as handle:
        handle.write(
            '\n[[competitions]]\ncompetition_id="afcon"\nname="Africa Cup of Nations"\n'
            'region="Africa"\nseason_id="afcon:2027"\n'
            'layer4_fixture_status="WAITING_FOR_FINALS_DRAW_AND_MATCH_SCHEDULE"\n'
        )
    report = reconcile_artifact(artifact, targets)
    row = next(item for item in report["competition_activity"] if item["name"] == "Africa Cup of Nations")
    assert row["activity_status"] == "WAITING_FOR_FINALS_DRAW_AND_MATCH_SCHEDULE"
    assert row["target_observation_count"] == 0
    assert "no minimum" in render_markdown(report)


def test_team_name_variants_are_candidates_not_automatic_links(tmp_path):
    artifact, targets = _artifact(tmp_path)
    updated_artifact = tmp_path / "team-alias-candidate.zip"
    with zipfile.ZipFile(artifact, "r") as source:
        report = json.loads(source.read("qualification_report.json"))
        row = report["providers"]["highlightly"]["records"][0]
        row["home_team"] = "Club A FC"
        row["away_team"] = "Club B FC"
        with zipfile.ZipFile(updated_artifact, "w") as destination:
            for item in source.infolist():
                if item.filename == "qualification_report.json":
                    continue
                destination.writestr(item, source.read(item.filename))
            destination.writestr("qualification_report.json", json.dumps(report))
    result = reconcile_artifact(updated_artifact, targets)
    assert result["exact_cross_provider_match_groups"] == 0
    assert result["manual_review_candidate_pairs"] == 1
    candidate = result["manual_review_candidates"][0]
    assert candidate["status"] == "MANUAL_REVIEW_ONLY_NOT_LINKED"
    assert candidate["reason"] == "REVIEW_BOTH_TEAM_NAMES_SIMILAR"
    assert candidate["target_season"] == "2026-27"
    assert all(row["target_season"] == "2026-27" for row in candidate["records"])


def test_unrelated_team_names_do_not_become_alias_candidates(tmp_path):
    artifact, targets = _artifact(tmp_path)
    updated_artifact = tmp_path / "unrelated-teams.zip"
    with zipfile.ZipFile(artifact, "r") as source:
        report = json.loads(source.read("qualification_report.json"))
        row = report["providers"]["highlightly"]["records"][0]
        row["home_team"] = "Completely Different Home"
        row["away_team"] = "Completely Different Away"
        with zipfile.ZipFile(updated_artifact, "w") as destination:
            for item in source.infolist():
                if item.filename == "qualification_report.json":
                    continue
                destination.writestr(item, source.read(item.filename))
            destination.writestr("qualification_report.json", json.dumps(report))
    result = reconcile_artifact(updated_artifact, targets)
    assert result["exact_cross_provider_match_groups"] == 0
    assert result["manual_review_candidate_pairs"] == 0



def test_postponed_lifecycle_rows_are_retained_but_excluded_from_active_matching(tmp_path):
    artifact, targets = _artifact(tmp_path)
    updated_artifact = tmp_path / "postponed-fixture.zip"
    with zipfile.ZipFile(artifact, "r") as source:
        report = json.loads(source.read("qualification_report.json"))
        report["providers"]["highlightly"]["records"][0]["lifecycle_raw"] = {
            "description": "Postponed"
        }
        with zipfile.ZipFile(updated_artifact, "w") as destination:
            for item in source.infolist():
                if item.filename == "qualification_report.json":
                    continue
                destination.writestr(item, source.read(item.filename))
            destination.writestr("qualification_report.json", json.dumps(report))
    result = reconcile_artifact(updated_artifact, targets)
    assert result["selected_identity_time_valid_observations"] == 2
    assert result["active_scheduled_observations"] == 1
    assert result["non_active_lifecycle_observations"] == 1
    assert result["exact_identity_group_count"] == 1
    assert result["exact_cross_provider_match_groups"] == 0
    assert result["source_only_groups"] == 1
    assert result["lifecycle_held_records"][0]["lifecycle_classification"] == "POSTPONED"
    row = result["competition_activity"][0]
    assert row["target_observation_count"] == 2
    assert row["active_scheduled_observation_count"] == 1
    assert row["non_active_lifecycle_observation_count"] == 1


def test_unknown_lifecycle_fails_closed():
    from openfooty.provider_artifact_reconciliation import classify_lifecycle

    assert classify_lifecycle("notstarted") == "ACTIVE_SCHEDULED"
    assert classify_lifecycle({"description": "Timed"}) == "ACTIVE_SCHEDULED"
    assert classify_lifecycle("postponed") == "POSTPONED"
    assert classify_lifecycle("cancelled") == "CANCELLED"
    assert classify_lifecycle("in_progress") == "LIVE"
    assert classify_lifecycle("provider-added-new-state") == "UNKNOWN"
