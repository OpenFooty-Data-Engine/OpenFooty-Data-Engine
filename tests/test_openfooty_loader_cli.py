"""Execution-mode guards for the universal bulk loader CLI.

``--dry-run`` and ``--commit`` share the ``dry_run`` argparse destination, so a
regression that reads ``args.commit`` fails every invocation with an
AttributeError before the batch is read. These tests pin the mode mapping and
the rule that a committing run must ask for promotion explicitly.
"""
from __future__ import annotations

import json
import sys

import pytest

from loader import openfooty_loader as loader


class RecordingService:
    def __init__(self):
        self.calls = []

    def submit(self, raw, *, promote=False, dry_run=False):
        self.calls.append({"promote": promote, "dry_run": dry_run})
        return {"batch_id": "batch-1", "items": [], "skipped": []}


@pytest.fixture()
def harness(tmp_path, monkeypatch):
    service = RecordingService()
    batch = tmp_path / "batch.json"
    batch.write_text(json.dumps({"batch_id": "00000000-0000-4000-8000-000000000001"}), encoding="utf-8")
    monkeypatch.setenv("CONFIRM_BRANCH", loader.EXPECTED_BRANCH)
    monkeypatch.setenv("NEON_DATABASE_URL", "postgresql://user:secret@db.example.test/openfooty")
    monkeypatch.setattr(loader, "NeonIngestionService", lambda: service)

    def run(*flags):
        argv = ["openfooty_loader", "--input", str(batch), "--out", str(tmp_path / "out"), *flags]
        monkeypatch.setattr(sys, "argv", argv)
        return loader.main()

    return run, service


def test_commit_without_promote_is_refused(harness):
    run, service = harness
    with pytest.raises(SystemExit) as excinfo:
        run("--commit")
    assert "--commit requires --promote" in str(excinfo.value)
    assert service.calls == []


def test_default_mode_is_a_dry_run(harness):
    run, service = harness
    assert run() == 0
    assert service.calls == [{"promote": False, "dry_run": True}]


def test_dry_run_of_promotion_is_allowed(harness):
    run, service = harness
    assert run("--dry-run", "--promote") == 0
    assert service.calls == [{"promote": True, "dry_run": True}]


def test_commit_with_promote_submits_a_committing_run(harness):
    run, service = harness
    assert run("--commit", "--promote") == 0
    assert service.calls == [{"promote": True, "dry_run": False}]
