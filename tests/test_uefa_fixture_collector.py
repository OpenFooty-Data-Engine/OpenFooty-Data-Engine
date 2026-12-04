from __future__ import annotations

import json
from pathlib import Path

import pytest

from openfooty import uefa_fixture_collector as collector


class FakeResponse:
    def __init__(self, payload, *, status_code=200):
        self.payload = payload
        self.status_code = status_code
        self.content = json.dumps(payload).encode("utf-8")
        self.url = "https://match.uefa.com/v5/matches"

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError("HTTP error")

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, pages):
        self.pages = pages
        self.calls = []

    def get(self, url, *, params, headers, timeout):
        self.calls.append(params.copy())
        return FakeResponse(self.pages[(params["competitionId"], params["offset"])])


def match(event_id, kickoff="2026-12-10T17:45:00Z", *, season=2027, competition_id=2, home_id=1, away_id=2, home="Roma", away="Aston Villa"):
    return {
        "id": event_id,
        "competition": {"id": competition_id},
        "seasonYear": season,
        "homeTeam": {"id": home_id, "internationalName": home},
        "awayTeam": {"id": away_id, "internationalName": away},
        "kickOffTime": {"dateTime": kickoff},
        "status": "NOT_STARTED",
        "matchday": 6,
    }


def _patch_source(monkeypatch):
    monkeypatch.setattr(collector, "require_source_operation", lambda *_: None)
    monkeypatch.setattr(collector, "source_permission_snapshot", lambda *_: {
        "public_access_evidence_present": True,
        "activity_permissions": {"redistribution": True, "commercial_use": True},
    })


def test_uefa_collector_paginates_until_empty_page_and_validates_reference(monkeypatch):
    _patch_source(monkeypatch)
    session = FakeSession({
        (2, 0): [match("1"), match("2", home_id=3, away_id=4, home="Porto", away="Real Sociedad")],
        (2, 2): [match("3", home_id=5, away_id=6, home="Ajax", away="Roma")],
        (2, 3): [],
    })
    reference = {
        "timezone": "Europe/Brussels",
        "competitions": [{
            "slug": "uefa.europa",
            "matchdays": [{
                "matchday": 6,
                "date": "2026-12-10",
                "fixtures": [{
                    "date": "2026-12-10",
                    "kickoff_local": "18:45",
                    "home": "Roma",
                    "away": "Aston Villa",
                }],
            }],
        }],
    }
    report = collector.collect_uefa_fixtures(
        session=session,
        retrieved_at_utc="2026-11-30T05:00:00Z",
        competitions=[{"competition_id": 2, "slug": "uefa.europa", "name": "UEFA Europa League"}],
        reference=reference,
        limit=2,
        max_pages=3,
    )
    assert [call["offset"] for call in session.calls] == [0, 2, 3]
    assert report["summary"]["fixture_count"] == 3
    assert report["summary"]["pagination_complete"] is True
    assert report["summary"]["reference_pairings_matched"] == 1
    assert report["summary"]["reference_kickoff_matches"] == 1
    assert report["summary"]["overall_pass"] is True


def test_uefa_collector_fails_closed_for_naive_kickoff_and_incomplete_pagination(monkeypatch):
    _patch_source(monkeypatch)
    session = FakeSession({
        (1, 0): [match("1", "2026-12-10T18:45:00", season=2027, competition_id=1)],
        (1, 1): [match("2", home_id=3, away_id=4, competition_id=1, home="Porto", away="Real Sociedad")],
    })
    report = collector.collect_uefa_fixtures(
        session=session,
        competitions=[{"competition_id": 1, "slug": "uefa.champions", "name": "UCL"}],
        limit=1,
        max_pages=2,
    )
    assert report["summary"]["pagination_complete"] is False
    assert report["summary"]["invalid_or_incomplete_events"] == 1
    assert report["summary"]["overall_pass"] is False


def test_uefa_collector_honours_source_switch_before_network(monkeypatch):
    monkeypatch.setattr(
        collector,
        "require_source_operation",
        lambda *_: (_ for _ in ()).throw(RuntimeError("source switch disabled")),
    )
    session = FakeSession({})
    with pytest.raises(RuntimeError, match="source switch disabled"):
        collector.collect_uefa_fixtures(session=session)
    assert session.calls == []


def test_duplicate_event_ids_quarantine_every_occurrence(monkeypatch):
    _patch_source(monkeypatch)
    session = FakeSession({
        (2, 0): [
            match("duplicate-1"),
            match("duplicate-1", home_id=3, away_id=4, home="Porto", away="Real Sociedad"),
            match("unique-1", home_id=5, away_id=6, home="Ajax", away="Roma"),
        ],
        (2, 3): [],
    })
    report = collector.collect_uefa_fixtures(
        session=session,
        competitions=[{"competition_id": 2, "slug": "uefa.europa", "name": "UEL"}],
        limit=3,
        max_pages=2,
    )
    assert report["duplicate_event_ids"] == ["duplicate-1"]
    assert report["duplicate_event_id_counts"] == {"duplicate-1": 2}
    assert report["summary"]["retrieved_event_count"] == 3
    assert report["summary"]["fixture_count"] == 1
    assert report["summary"]["duplicate_rows_quarantined"] == 2
    assert [row["source_event_id"] for row in report["duplicate_events"]] == [
        "duplicate-1", "duplicate-1"
    ]
    assert [row["source_event_id"] for row in report["events"]] == ["unique-1"]
    assert report["production_use"]["canonical_ingestion"] is False
    assert report["production_use"]["training"] is False
    assert report["production_use"]["prediction"] is False
    assert report["production_use"]["ledger_writes"] is False


def test_duplicate_natural_keys_quarantine_every_occurrence(monkeypatch):
    _patch_source(monkeypatch)
    first = match("event-a")
    second = match("event-b")
    session = FakeSession({(2, 0): [first, second], (2, 2): []})
    report = collector.collect_uefa_fixtures(
        session=session,
        competitions=[{"competition_id": 2, "slug": "uefa.europa", "name": "UEL"}],
        limit=2,
        max_pages=2,
    )
    assert report["summary"]["duplicate_natural_keys"] == 1
    assert report["summary"]["duplicate_rows_quarantined"] == 2
    assert report["events"] == []
    assert len(report["duplicate_events"]) == 2
    assert report["duplicate_natural_key_counts"][0]["count"] == 2


def test_workflow_is_manual_read_only_and_quarantine_only():
    workflow = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "uefa-first-party-fixture-collection.yml"
    content = workflow.read_text(encoding="utf-8")
    assert "workflow_dispatch:" in content
    assert "schedule:" not in content
    assert "cron:" not in content
    assert "push:" not in content
    assert "pull_request:" not in content
    assert "contents: read" in content
    assert "contents: write" not in content
    assert "git push" not in content
