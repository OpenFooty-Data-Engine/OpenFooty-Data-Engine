import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from openfooty import source_control
from openfooty.source_control import SourceControlError
import importlib.util

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "probe_sportsapipro_match_details.py"
SCRIPT_SPEC = importlib.util.spec_from_file_location("probe_sportsapipro_match_details", SCRIPT_PATH)
assert SCRIPT_SPEC is not None and SCRIPT_SPEC.loader is not None
probe_module = importlib.util.module_from_spec(SCRIPT_SPEC)
SCRIPT_SPEC.loader.exec_module(probe_module)
MAX_DETAIL_REQUESTS = probe_module.MAX_DETAIL_REQUESTS
run_probe = probe_module.run_probe


FIELDS = ("home_team", "away_team", "competition", "country", "kickoff_utc", "status")


class FakeResponse:
    def __init__(self, payload, status=200):
        self.status = status
        self.headers = {"Content-Type": "application/json", "X-RateLimit-Remaining": "99"}
        self.body = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.body


def build_inputs(root: Path, count=50):
    sample = []
    records = []
    for index in range(count):
        event_id = str(10000 + index)
        sample.append({
            "event_id": event_id,
            "kickoff_timestamp": 1795289400 + index,
            "kickoff_utc": datetime.fromtimestamp(1795289400 + index, tz=timezone.utc).isoformat().replace("+00:00", "Z"),
            "status": "notstarted",
            "country_alpha2": "GB",
            "tournament_name": "Test League",
            "unique_tournament_name": "Test League",
            "home_team_id": str(20000 + index),
            "home_team_name": f"Home {index}",
            "away_team_id": str(30000 + index),
            "away_team_name": f"Away {index}",
            "provider_prominence_decile": 9,
            "tournament_id": 50000 + index,
            "unique_tournament_id": str(70000 + index),
        })
        records.append({
            "event_id": event_id,
            "field_results": {
                field: {"outcome": "not_checked", "evidence": []}
                for field in FIELDS
            },
        })
    manifest_path = root / "fixture_sample_manifest.json"
    records_path = root / "verification_records.json"
    manifest_path.write_text(json.dumps({"seed": "20261120", "source_run_id": "test-source-run", "frame_sha256": "test-frame", "sample": sample}), encoding="utf-8")
    records_path.write_text(json.dumps(records), encoding="utf-8")
    return manifest_path, records_path, sample


def detail_payload(sample):
    return {
        "success": True,
        "sourceDescriptor": {"provider": "top-level-provider"},
        "match": {
            "id": int(sample["event_id"]),
            "customId": f"custom-{sample['event_id']}",
            "detailId": 1,
            "season": {
                "id": 777 + int(sample.get("tournament_id", 0)),
                "name": "2026/27",
                "year": "2026/27",
            },
            "tournament": {
                "id": 88,
                "name": sample["tournament_name"],
                "category": {"country": {"alpha2": sample["country_alpha2"]}},
            },
            "uniqueTournament": {"id": 89, "name": sample["unique_tournament_name"]},
            "homeTeam": {"id": int(sample["home_team_id"]), "name": sample["home_team_name"]},
            "awayTeam": {"id": int(sample["away_team_id"]), "name": sample["away_team_name"]},
            "status": {"type": sample["status"]},
            "startTimestamp": sample["kickoff_timestamp"],
            "sourceMetadata": {"provider": "opaque-upstream"},
            "odds": {"provider": "bookmaker-17", "source": "bookmaker-feed"},
        },
    }


def test_probe_uses_full_bounded_rotation_and_records_provenance_fields(tmp_path, monkeypatch):
    manifest_path, records_path, sample = build_inputs(tmp_path)
    by_id = {item["event_id"]: item for item in sample}
    calls = []

    def opener(request, timeout=25):
        event_id = request.full_url.rsplit("/", 1)[-1]
        calls.append((request.full_url, timeout))
        return FakeResponse(detail_payload(by_id[event_id]))

    monkeypatch.setattr(source_control, "require_source_operation", lambda *_a, **_k: None)
    monkeypatch.setattr(probe_module.time, "sleep", lambda *_a: None)
    report = run_probe(
        manifest_path=manifest_path,
        records_path=records_path,
        output_dir=tmp_path / "out",
        max_requests=40,
        api_key="test-key",
        opener=opener,
    )

    assert report["provider_requests_attempted"] == 40
    assert report["selected_event_count"] == 40
    assert report["successful_detail_responses"] == 40
    assert report["remaining_after_this_run"] == 10
    assert report["provenance_field_events"] == 40
    assert report["api_version"] == "v2"
    assert report["documented_match_detail_endpoint_template"] == "https://api.sportsapipro.com/v2/football/api/match/{event_id}"
    assert report["candidate_event_level_provenance_found"] is True
    assert report["explicit_upstream_provider_identified"] is False
    assert len(calls) == 40
    assert all("/v2/football/api/match/" in url for url, _timeout in calls)
    assert "match.sourceMetadata.provider" in report["provenance_key_paths_seen"]
    assert "sourceDescriptor.provider" in report["provenance_key_paths_seen"]
    assert "sourceMetadata.provider" in report["event_level_candidate_provenance_paths_seen"]
    assert "odds.provider" in report["excluded_non_lineage_provider_paths_seen"]
    assert all("odds" not in path for path in report["event_level_candidate_provenance_paths_seen"])
    saved = json.loads((tmp_path / "out" / "match_detail_probe_report.json").read_text())
    assert saved["results"][0]["identifier_candidates"]["customId"].startswith("custom-")
    expected_season_id = 777 + int(saved["results"][0]["sample"]["tournament_id"])
    assert saved["results"][0]["identifier_candidates"]["season.id"] == expected_season_id
    assert saved["results"][0]["season_metadata"]["season_id"] == expected_season_id
    assert report["season_metadata_summary"]["season_id_found_this_run"] == 40
    assert report["season_metadata_summary"]["remaining_unique_tournament_count"] == 10
    assert report["selected_unique_tournament_count"] == 40
    assert all(
        item["state"] == "match"
        for item in saved["results"][0]["same_provider_schedule_comparison"]
    )
    assert (tmp_path / "out" / "probe_state.json").is_file()
    saved_state = json.loads((tmp_path / "out" / "probe_state.json").read_text())
    assert saved_state["source_run_id"] == "test-source-run"
    assert saved_state["frame_sha256"] == "test-frame"


def test_probe_state_prevents_repeating_already_attempted_fixture_ids(tmp_path, monkeypatch):
    manifest_path, records_path, sample = build_inputs(tmp_path)
    by_id = {item["event_id"]: item for item in sample}
    monkeypatch.setattr(source_control, "require_source_operation", lambda *_a, **_k: None)
    monkeypatch.setattr(probe_module.time, "sleep", lambda *_a: None)

    def opener(request, timeout=25):
        event_id = request.full_url.rsplit("/", 1)[-1]
        return FakeResponse(detail_payload(by_id[event_id]))

    first_dir = tmp_path / "first"
    first = run_probe(
        manifest_path=manifest_path,
        records_path=records_path,
        output_dir=first_dir,
        max_requests=40,
        api_key="test-key",
        opener=opener,
    )
    second = run_probe(
        manifest_path=manifest_path,
        records_path=records_path,
        previous_state_path=first_dir / "probe_state.json",
        output_dir=tmp_path / "second",
        max_requests=40,
        api_key="test-key",
        opener=opener,
    )

    assert len(set(first["selected_event_ids"]) & set(second["selected_event_ids"])) == 0
    assert second["selected_event_count"] == 10
    assert second["provider_requests_attempted"] == 10
    assert second["cumulative_attempted_event_count"] == 50
    assert second["remaining_after_this_run"] == 0


def test_probe_prioritizes_distinct_unresolved_tournament_ids(tmp_path, monkeypatch):
    manifest_path, records_path, sample = build_inputs(tmp_path, count=60)
    for index, item in enumerate(sample):
        item["tournament_id"] = 80000 + index // 2
        item["unique_tournament_id"] = str(90000 + index // 2)
    manifest_path.write_text(
        json.dumps({"seed": "season-priority", "sample": sample}),
        encoding="utf-8",
    )
    by_id = {item["event_id"]: item for item in sample}
    monkeypatch.setattr(source_control, "require_source_operation", lambda *_a, **_k: None)
    monkeypatch.setattr(probe_module.time, "sleep", lambda *_a: None)

    def opener(request, timeout=25):
        event_id = request.full_url.rsplit("/", 1)[-1]
        return FakeResponse(detail_payload(by_id[event_id]))

    first_dir = tmp_path / "season-first"
    first = run_probe(
        manifest_path=manifest_path,
        records_path=records_path,
        output_dir=first_dir,
        max_requests=20,
        api_key="test-key",
        opener=opener,
    )
    assert first["provider_requests_attempted"] == 20
    assert first["selected_unique_tournament_count"] == 20
    assert len(set(first["selected_tournament_ids"])) == 20
    assert first["season_metadata_summary"]["season_id_found_this_run"] == 20
    assert first["season_metadata_summary"]["remaining_unique_tournament_count"] == 10

    second = run_probe(
        manifest_path=manifest_path,
        records_path=records_path,
        previous_state_path=first_dir / "probe_state.json",
        output_dir=tmp_path / "season-second",
        max_requests=20,
        api_key="test-key",
        opener=opener,
    )
    assert second["provider_requests_attempted"] == 20
    assert second["selected_unique_tournament_count"] == 20
    assert len(set(second["selected_tournament_ids"])) == 20
    assert second["season_metadata_summary"]["season_id_found_this_run"] == 20
    assert second["season_metadata_summary"]["remaining_unique_tournament_count"] == 0


def test_switch_off_blocks_every_match_detail_request(tmp_path, monkeypatch):
    calls = []

    def blocked(*_args, **_kwargs):
        raise SourceControlError("source disabled", status="SKIPPED_SOURCE_SWITCH_OFF")

    def opener(*_args, **_kwargs):
        calls.append(True)
        raise AssertionError("provider request must not be made when switch is OFF")

    monkeypatch.setattr(source_control, "require_source_operation", blocked)
    report = run_probe(
        manifest_path=tmp_path / "does-not-need-to-exist.json",
        records_path=tmp_path / "does-not-need-to-exist-records.json",
        output_dir=tmp_path / "off",
        api_key="test-key",
        opener=opener,
    )

    assert report["decision"] == "SKIPPED_SOURCE_SWITCH_OFF_OR_OPERATION_NOT_ALLOWED"
    assert report["provider_requests_attempted"] == 0
    assert calls == []


def test_probe_rejects_request_budget_above_free_tier_allocation(tmp_path):
    manifest_path, records_path, _ = build_inputs(tmp_path, count=1)
    with pytest.raises(ValueError, match="between 1 and 40"):
        run_probe(
            manifest_path=manifest_path,
            records_path=records_path,
            output_dir=tmp_path / "invalid",
            max_requests=MAX_DETAIL_REQUESTS + 1,
            api_key="test-key",
        )


def test_probe_reports_missing_credential_without_sending_requests(tmp_path, monkeypatch):
    manifest_path, records_path, _ = build_inputs(tmp_path, count=1)
    calls = []
    monkeypatch.setattr(source_control, "require_source_operation", lambda *_a, **_k: None)

    def opener(*_args, **_kwargs):
        calls.append(True)
        raise AssertionError("no credential means no provider request")

    with pytest.raises(ValueError, match="no provider request was sent"):
        run_probe(
            manifest_path=manifest_path,
            records_path=records_path,
            output_dir=tmp_path / "missing-key",
            api_key="",
            opener=opener,
        )
    assert calls == []



def test_probe_uses_documented_v2_match_detail_endpoint(tmp_path, monkeypatch):
    manifest_path, records_path, sample = build_inputs(tmp_path, count=1)
    monkeypatch.setattr(source_control, "require_source_operation", lambda *_a, **_k: None)
    monkeypatch.setattr(probe_module.time, "sleep", lambda *_a: None)
    calls = []

    def opener(request, timeout=25):
        calls.append(request.full_url)
        return FakeResponse(detail_payload(sample[0]))

    report = run_probe(
        manifest_path=manifest_path,
        records_path=records_path,
        output_dir=tmp_path / "documented-v2",
        max_requests=4,
        api_key="test-key",
        opener=opener,
    )

    assert report["provider_requests_attempted"] == 1
    assert report["successful_detail_responses"] == 1
    assert report["decision"] == "MATCH_DETAIL_PROBE_COMPLETE"
    assert calls == ["https://api.sportsapipro.com/v2/football/api/match/10000"]


def test_probe_stops_on_authentication_or_quota_failure(tmp_path, monkeypatch):
    manifest_path, records_path, _ = build_inputs(tmp_path, count=20)
    monkeypatch.setattr(source_control, "require_source_operation", lambda *_a, **_k: None)
    monkeypatch.setattr(probe_module.time, "sleep", lambda *_a: None)
    calls = []

    def opener(request, timeout=25):
        calls.append(request.full_url)
        return FakeResponse({"error": "unauthorized"}, status=401)

    report = run_probe(
        manifest_path=manifest_path,
        records_path=records_path,
        output_dir=tmp_path / "auth-failure",
        max_requests=20,
        api_key="test-key",
        opener=opener,
    )

    assert len(calls) == 1
    assert report["provider_requests_attempted"] == 1
    assert report["decision"] == "MATCH_DETAIL_PROBE_INTERRUPTED"
    assert "401" in report["stop_reason"]
    assert report["attempted_event_count"] == 0



def test_probe_includes_partially_verified_sample_fixtures(tmp_path, monkeypatch):
    manifest_path, records_path, sample = build_inputs(tmp_path, count=1)
    records = json.loads(records_path.read_text(encoding="utf-8"))
    records[0]["field_results"]["home_team"]["outcome"] = "match"
    records_path.write_text(json.dumps(records), encoding="utf-8")
    monkeypatch.setattr(source_control, "require_source_operation", lambda *_a, **_k: None)
    monkeypatch.setattr(probe_module.time, "sleep", lambda *_a: None)

    def opener(request, timeout=25):
        event_id = request.full_url.rsplit("/", 1)[-1]
        item = next(value for value in sample if value["event_id"] == event_id)
        return FakeResponse(detail_payload(item))

    report = run_probe(
        manifest_path=manifest_path,
        records_path=records_path,
        output_dir=tmp_path / "partial",
        max_requests=5,
        api_key="test-key",
        opener=opener,
    )

    assert report["selected_event_count"] == 1
    assert report["results"][0]["sample"]["missing_fields"] == [
        "away_team", "competition", "country", "kickoff_utc", "status"
    ]
