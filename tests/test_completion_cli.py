from __future__ import annotations

import json
import sys

import pytest


def _run(monkeypatch, argv):
    import openfooty.cli as cli

    monkeypatch.setattr(sys, "argv", ["openfooty", *argv])
    cli.main()


def _queue(path, *, state="MISSING", entity_key="f1", field_name="venue"):
    payload = {
        "queue_version": "completion-queue-v1",
        "current_season": "2026-27",
        "queue_sha256": "a" * 64,
        "items": [{
            "dataset": "fixtures",
            "entity_key": entity_key,
            "field_name": field_name,
            "state": state,
            "current_value": "",
            "competition_id": "eng-pl",
            "season_id": "eng-pl:2026-27",
            "source_id": "",
        }],
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _candidate(**overrides):
    base = {
        "dataset": "fixtures",
        "entity_key": "f1",
        "field_name": "venue",
        "proposed_value": "Emirates Stadium",
        "source_url": "https://www.premierleague.com/match/1",
        "retrieved_at_utc": "2026-12-13T00:00:00Z",
        "quoted_evidence": "Venue: Emirates Stadium",
        "confidence": 0.9,
        "model_id": "gemini-3.8-flash",
        "prompt_sha256": "a" * 64,
        "response_sha256": "b" * 64,
    }
    base.update(overrides)
    return base


def test_validate_binds_candidates_to_the_queue_and_appends_the_overlay(
    monkeypatch, tmp_path, capsys,
):
    queue_path = _queue(tmp_path / "queue.json")
    candidates_path = tmp_path / "candidates.json"
    candidates_path.write_text(json.dumps([_candidate()]), encoding="utf-8")

    _run(monkeypatch, [
        "completion-validate", str(candidates_path),
        "--queue", str(queue_path), "--output", str(tmp_path / "out"),
    ])
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "CANDIDATES_VALIDATED"
    assert payload["candidate_count"] == 1
    assert payload["outcomes"] == {"ACCEPT": 1}
    assert payload["overlay_rows"] == 1
    assert (tmp_path / "out" / "completion_candidates.csv").exists()

    _run(monkeypatch, [
        "completion-validate", str(candidates_path),
        "--queue", str(queue_path), "--output", str(tmp_path / "out"),
    ])
    payload = json.loads(capsys.readouterr().out)
    assert payload["overlay_rows"] == 1


def test_validate_rejects_a_candidate_that_was_never_queued(monkeypatch, tmp_path, capsys):
    queue_path = _queue(tmp_path / "queue.json", entity_key="f2")
    candidates_path = tmp_path / "candidates.json"
    candidates_path.write_text(json.dumps([_candidate()]), encoding="utf-8")

    _run(monkeypatch, [
        "completion-validate", str(candidates_path),
        "--queue", str(queue_path), "--output", str(tmp_path / "out"),
    ])
    payload = json.loads(capsys.readouterr().out)
    assert payload["outcomes"] == {"REJECT": 1}
    artifact = json.loads(
        next((tmp_path / "out").glob("completion_candidates_*.json")).read_text(encoding="utf-8")
    )
    assert "candidate identity is not in the completion queue" in (
        artifact["candidates"][0]["validator_reason"]
    )


def test_validate_records_non_object_candidates_as_reject(monkeypatch, tmp_path, capsys):
    queue_path = _queue(tmp_path / "queue.json")
    candidates_path = tmp_path / "candidates.json"
    candidates_path.write_text(json.dumps(["not-an-object"]), encoding="utf-8")

    _run(monkeypatch, [
        "completion-validate", str(candidates_path),
        "--queue", str(queue_path), "--output", str(tmp_path / "out"),
    ])
    payload = json.loads(capsys.readouterr().out)
    assert payload["candidate_count"] == 1
    assert payload["outcomes"] == {"REJECT": 1}
    artifact = json.loads(
        next((tmp_path / "out").glob("completion_candidates_*.json")).read_text(encoding="utf-8")
    )
    assert artifact["candidates"][0]["validator_reason"] == "candidate is not an object"


def test_validate_requires_the_queue(monkeypatch, tmp_path, capsys):
    candidates_path = tmp_path / "candidates.json"
    candidates_path.write_text(json.dumps([_candidate()]), encoding="utf-8")

    with pytest.raises(SystemExit) as exc:
        _run(monkeypatch, [
            "completion-validate", str(candidates_path),
            "--output", str(tmp_path / "out"),
        ])
    assert exc.value.code == 2
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "INVALID_INPUT"
    assert "--queue is required" in payload["error"]


def test_validate_requires_adjudication_for_a_conflicting_queue_item(
    monkeypatch, tmp_path, capsys,
):
    queue_path = _queue(tmp_path / "queue.json", state="CONFLICTING")
    candidates_path = tmp_path / "candidates.json"
    candidates_path.write_text(json.dumps([_candidate()]), encoding="utf-8")

    _run(monkeypatch, [
        "completion-validate", str(candidates_path),
        "--queue", str(queue_path), "--output", str(tmp_path / "out"),
    ])
    payload = json.loads(capsys.readouterr().out)
    assert payload["outcomes"] == {"REJECT": 1}
    artifact = json.loads(
        next((tmp_path / "out").glob("completion_candidates_*.json")).read_text(encoding="utf-8")
    )
    assert "CONTRADICTION_REQUIRES_ADJUDICATION" in (
        artifact["candidates"][0]["validator_reason"]
    )
