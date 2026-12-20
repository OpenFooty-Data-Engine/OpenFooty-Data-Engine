import json
import threading
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pytest

from openfooty.chatgpt_data_interface import ChatGptDataError, ChatGptDataInterface
from openfooty.chatgpt_data_api import build_server
from openfooty.csv_store import CsvStore
from openfooty.prediction_data_adapter import build_stored_prediction_response

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)
TOKEN = "test-token-0123456789abcdef"


def evidence(**overrides):
    value = {
        "source_name": "Official competition website",
        "source_url": "https://example.com/match",
        "retrieved_at_utc": "2026-12-19T10:00:00Z",
        "quoted_evidence": "Full-time: Example FC 2-1 Example United.",
        "classification": "VERIFIED",
        "confidence": "high",
    }
    value.update(overrides)
    return value


def record(dataset, values, *, operation="insert", expected_current=None, evidence_overrides=None):
    value = {
        "dataset": dataset,
        "operation": operation,
        "values": values,
        "evidence": evidence(**(evidence_overrides or {})),
    }
    if expected_current is not None:
        value["expected_current"] = expected_current
    return value


def envelope(batch_id, records, **overrides):
    value = {"batch_id": batch_id, "submitted_by": "chatgpt", "records": records}
    value.update(overrides)
    return value


def seed(root: Path, dataset: str, rows):
    CsvStore(root).write(dataset, rows)


def result_values(fixture_id="fixture-1", home="2", away="1"):
    return {
        "fixture_id": fixture_id,
        "home_score": home,
        "away_score": away,
        "half_time_home_score": "1",
        "half_time_away_score": "0",
        "result_status": "completed",
    }


def test_insert_writes_canonical_evidence_and_audit(tmp_path):
    interface = ChatGptDataInterface(tmp_path, token=TOKEN, now=NOW)

    response = interface.submit(envelope("B1", [record("results", result_values())]))

    assert response["status"] == "ACCEPTED"
    assert response["counts"]["inserted"] == 1
    rows = CsvStore(tmp_path).read("results")
    assert rows[0]["home_score"] == "2"
    assert rows[0]["source_id"] == "chatgpt"
    assert rows[0]["source_url"] == "https://example.com/match"
    assert rows[0]["parser_version"] == "chatgpt-direct-v1"
    assert len(CsvStore(tmp_path).read("data_evidence")) == 6
    assert len(CsvStore(tmp_path).read("chatgpt_data_audit")) == 1
    assert len(CsvStore(tmp_path).read("chatgpt_data_batches")) == 1

    verified = interface.verify("B1")
    assert verified["verified"] is True
    assert verified["verified_count"] == 1
    assert verified["records"][0]["outcome"] == "INSERTED"


def test_replaying_the_same_batch_is_idempotent(tmp_path):
    interface = ChatGptDataInterface(tmp_path, token=TOKEN, now=NOW)
    payload = envelope("B1", [record("results", result_values())])

    first = interface.submit(payload)
    second = interface.submit(payload)

    assert first["idempotent"] is False
    assert second["idempotent"] is True
    assert len(CsvStore(tmp_path).read("results")) == 1
    assert len(CsvStore(tmp_path).read("chatgpt_data_batches")) == 1

    with pytest.raises(ChatGptDataError) as error:
        interface.submit(envelope("B1", [record("results", result_values(home="3"))]))
    assert error.value.code == "BATCH_CONFLICT"


def test_update_requires_matching_expected_current(tmp_path):
    seed(tmp_path, "results", [result_values(home="1")])
    interface = ChatGptDataInterface(tmp_path, token=TOKEN, now=NOW)

    response = interface.submit(envelope("B2", [
        record(
            "results", result_values(home="3"), operation="update",
            expected_current={"home_score": "1"},
        )
    ]))

    assert response["status"] == "ACCEPTED"
    assert response["counts"]["updated"] == 1
    assert CsvStore(tmp_path).read("results")[0]["home_score"] == "3"

    conflict = interface.submit(envelope("B3", [
        record(
            "results", result_values(home="4"), operation="update",
            expected_current={"home_score": "9"},
        )
    ]))
    assert conflict["status"] == "REJECTED"
    assert conflict["records"][0]["outcome"] == "CONFLICT"


def test_insert_conflict_does_not_overwrite(tmp_path):
    seed(tmp_path, "results", [result_values(home="1")])
    interface = ChatGptDataInterface(tmp_path, token=TOKEN, now=NOW)

    response = interface.submit(envelope("B4", [record("results", result_values(home="2"))]))

    assert response["status"] == "REJECTED"
    assert response["records"][0]["outcome"] == "CONFLICT"
    assert CsvStore(tmp_path).read("results")[0]["home_score"] == "1"


def test_evidence_classifications_are_not_canonicalized(tmp_path):
    interface = ChatGptDataInterface(tmp_path, token=TOKEN, now=NOW)

    provisional = interface.submit(envelope("P1", [
        record("results", result_values(), evidence_overrides={"classification": "PROVISIONAL"})
    ]))
    conflicted = interface.submit(envelope("P2", [
        record("results", result_values(), evidence_overrides={"classification": "CONFLICTED"})
    ]))
    missing = interface.submit(envelope("P3", [
        {"dataset": "results", "operation": "insert", "values": result_values()}
    ]))

    assert provisional["records"][0]["outcome"] == "PROVISIONAL_RECORDED"
    assert conflicted["records"][0]["outcome"] == "CONFLICT"
    assert missing["records"][0]["outcome"] == "REJECTED"
    assert CsvStore(tmp_path).read("results") == []
    assert len(CsvStore(tmp_path).read("data_evidence")) == 12


def test_partial_batch_writes_valid_records_and_reports_failures(tmp_path):
    interface = ChatGptDataInterface(tmp_path, token=TOKEN, now=NOW)

    response = interface.submit(envelope("B5", [
        record("results", result_values("fixture-1")),
        {"dataset": "results", "operation": "insert", "values": result_values("fixture-2")},
    ]))

    assert response["status"] == "PARTIAL"
    assert response["counts"]["inserted"] == 1
    assert response["counts"]["rejected"] == 1
    assert [row["fixture_id"] for row in CsvStore(tmp_path).read("results")] == ["fixture-1"]


def test_as_of_read_excludes_later_retrieval(tmp_path):
    seed(tmp_path, "fixtures", [{
        "fixture_id": "fixture-1",
        "retrieved_at_utc": "2026-12-19T10:00:00Z",
        "source_id": "seed",
        "source_url": "https://example.com/seed",
        "parser_version": "seed",
        "record_hash": "a" * 64,
    }])
    interface = ChatGptDataInterface(tmp_path, token=TOKEN, now=NOW)

    early = interface.read("fixtures", as_of_utc="2026-12-19T09:00:00Z")
    late = interface.read("fixtures", as_of_utc="2026-12-19T11:00:00Z")

    assert early["count"] == 0
    assert late["count"] == 1


def test_cutoff_rejects_later_evidence(tmp_path):
    interface = ChatGptDataInterface(tmp_path, token=TOKEN, now=NOW)

    response = interface.submit(envelope("B6", [
        record("results", result_values())
    ], prediction_cutoff_utc="2026-12-19T09:00:00Z"))
    assert response["status"] == "REJECTED"
    assert response["records"][0]["outcome"] == "REJECTED"
    assert "EVIDENCE_AFTER_CUTOFF" in response["records"][0]["reason"]


def test_missing_report_counts_fixture_coverage(tmp_path):
    seed(tmp_path, "fixtures", [
        {"fixture_id": "f1", "competition_id": "c", "season_id": "s"},
        {"fixture_id": "f2", "competition_id": "c", "season_id": "s"},
    ])
    seed(tmp_path, "results", [{"fixture_id": "f1"}])
    interface = ChatGptDataInterface(tmp_path, token=TOKEN, now=NOW)

    report = interface.missing(competition_id="c", season_id="s")

    assert report["results"]["total"] == 2
    assert report["results"]["present"] == 1
    assert report["results"]["missing"] == 1
    assert report["results"]["missing_entity_ids"] == ["f2"]


def test_http_api_requires_auth_and_round_trips_a_submission(tmp_path):
    interface = ChatGptDataInterface(tmp_path, token=TOKEN, now=NOW)
    server = build_server(interface, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with urllib.request.urlopen(f"{base}/health", timeout=5) as response:
            assert json.loads(response.read())["status"] == "ok"

        request = urllib.request.Request(
            f"{base}/v1/submit",
            data=json.dumps(envelope("H1", [record("results", result_values())])).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(request, timeout=5)
        assert error.value.code == 401

        request.add_header("Authorization", f"Bearer {TOKEN}")
        with urllib.request.urlopen(request, timeout=5) as response:
            body = json.loads(response.read())
        assert body["status"] == "ACCEPTED"

        verify_request = urllib.request.Request(
            f"{base}/v1/batches/H1",
            headers={"Authorization": f"Bearer {TOKEN}"},
        )
        with urllib.request.urlopen(verify_request, timeout=5) as response:
            verified = json.loads(response.read())
        assert verified["verified"] is True
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_prediction_adapter_sees_a_chatgpt_result(tmp_path):
    common = {
        "source_id": "seed",
        "source_url": "https://example.com/seed",
        "retrieved_at_utc": "2026-12-19T10:00:00Z",
        "parser_version": "seed",
        "source_record_id": "",
        "record_hash": "",
    }
    seed(tmp_path, "teams", [
        {"team_id": "ars", "name": "Arsenal", **common},
        {"team_id": "che", "name": "Chelsea", **common},
        {"team_id": "opp", "name": "Opponent", **common},
    ])
    seed(tmp_path, "fixtures", [
        {
            "fixture_id": "target", "competition_id": "eng-pl", "season_id": "eng-pl:2026-27",
            "home_team_id": "ars", "away_team_id": "che", "kickoff_date": "2026-12-01",
            "kickoff_time_local": "20:00", "kickoff_timezone": "Europe/London",
            "status": "scheduled", "venue": "", "round": "15", **common,
        },
        {
            "fixture_id": "history", "competition_id": "eng-pl", "season_id": "eng-pl:2026-27",
            "home_team_id": "ars", "away_team_id": "opp", "kickoff_date": "2026-11-20",
            "kickoff_time_local": "19:00", "kickoff_timezone": "Europe/London",
            "status": "finished", "venue": "", "round": "13", **common,
        },
    ])
    seed(tmp_path, "match_statistics", [])
    interface = ChatGptDataInterface(tmp_path, token=TOKEN, now=NOW)
    interface.submit(envelope("R1", [
        record("results", result_values("history"), evidence_overrides={
            "retrieved_at_utc": "2026-11-20T22:00:00Z",
        })
    ]))

    response = build_stored_prediction_response(
        {
            "request_id": "prediction-req-0001",
            "competition_id": "eng-pl",
            "season_id": "eng-pl:2026-27",
            "home_team": "Arsenal",
            "away_team": "Chelsea",
            "kickoff_date": "2026-12-01",
        },
        data_dir=tmp_path,
        now=NOW,
    )

    assert response["response_status"] == "DATA_AVAILABLE"
    assert response["team_profiles"]["home"]["recent_matches"][0]["goals_for"] == 2


def test_unsupported_dataset_and_missing_expected_current_are_record_errors(tmp_path):
    interface = ChatGptDataInterface(tmp_path, token=TOKEN, now=NOW)

    unsupported = interface.submit(envelope("U1", [
        record("tactical_profiles", {"team_id": "team-1"})
    ]))
    missing_expected = interface.submit(envelope("U2", [
        record("results", result_values(), operation="update")
    ]))

    assert unsupported["status"] == "REJECTED"
    assert "UNSUPPORTED_DATASET" in unsupported["records"][0]["reason"]
    assert missing_expected["status"] == "REJECTED"
    assert "EXPECTED_CURRENT_REQUIRED" in missing_expected["records"][0]["reason"]


def test_reconcile_does_not_write(tmp_path):
    interface = ChatGptDataInterface(tmp_path, token=TOKEN, now=NOW)

    result = interface.reconcile(envelope("D1", [record("results", result_values())]))

    assert result["dry_run"] is True
    assert result["records"][0]["outcome"] == "INSERTED"
    assert CsvStore(tmp_path).read("results") == []
    assert CsvStore(tmp_path).read("data_evidence") == []


def test_availability_hash_matches_store_and_verification(tmp_path):
    interface = ChatGptDataInterface(tmp_path, token=TOKEN, now=NOW)
    response = interface.submit(envelope("A1", [record("availability", {
        "fixture_id": "fixture-1",
        "team_id": "team-1",
        "player_id": "player-1",
        "player_name": "Player One",
        "availability": "available",
        "starting_xi": "true",
    })]))

    assert response["status"] == "ACCEPTED"
    stored = CsvStore(tmp_path).read("availability")[0]
    assert stored["record_hash"]
    assert interface.verify("A1")["verified"] is True


def test_http_error_does_not_echo_the_token(tmp_path):
    interface = ChatGptDataInterface(tmp_path, token=TOKEN, now=NOW)
    server = build_server(interface, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        request = urllib.request.Request(
            f"{base}/v1/submit",
            data=json.dumps(envelope("E1", [record("results", result_values())])).encode(),
            headers={"Content-Type": "application/json", "Authorization": "Bearer wrong-token"},
            method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(request, timeout=5)
        body = error.value.read().decode()
        assert error.value.code == 401
        assert TOKEN not in body
        assert "wrong-token" not in body
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_blank_update_cannot_erase_existing_value(tmp_path):
    seed(tmp_path, "results", [result_values(home="1")])
    interface = ChatGptDataInterface(tmp_path, token=TOKEN, now=NOW)

    response = interface.submit(envelope("E2", [
        record(
            "results", {"fixture_id": "fixture-1", "home_score": ""},
            operation="update", expected_current={"home_score": "1"},
        )
    ]))

    assert response["records"][0]["outcome"] == "CONFLICT"
    assert CsvStore(tmp_path).read("results")[0]["home_score"] == "1"
