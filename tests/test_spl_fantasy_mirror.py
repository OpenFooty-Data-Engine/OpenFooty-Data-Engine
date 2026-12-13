from datetime import datetime, timezone
import json

import pytest

from openfooty.adapters.spl_fantasy_mirror import FIXTURES_URL, MANIFEST_URL, collect, normalize_rows

CSV = """fixture_id,fixture_opta_id,gameweek,team_h_id,team_h_opta_id,team_h_name,team_a_id,team_a_opta_id,team_a_name,team_h_score,team_a_score,kickoff_time,finished,started
1,2672467,1,16,9619,Abha,15,6846,Al Hazem,,,2026-11-26T14:25:00Z,False,False
2,2672468,1,10,6774,Al Shabab,12,6775,Al Qadsiah,2,1,2026-11-20T18:00:00Z,True,True
"""


def test_normalize_preserves_ids_times_scores_and_unknown_status():
    rows = normalize_rows(CSV, retrieved_at=datetime(2026, 11, 23, tzinfo=timezone.utc))
    assert rows[0]["source_fixture_id"] == "1"
    assert rows[0]["source_fixture_opta_id"] == "2672467"
    assert rows[0]["kickoff_utc"] == "2026-11-26T14:25:00Z"
    assert rows[0]["future_dated_candidate"] is True
    assert rows[0]["status"] == "unknown"
    assert rows[1]["status"] == "completed"
    assert rows[1]["home_score"] == 2


def test_normalize_rejects_missing_timezone():
    bad = CSV.replace("2026-11-26T14:25:00Z", "2026-11-26T14:25:00")
    with pytest.raises(ValueError, match="explicit timezone"):
        normalize_rows(bad, retrieved_at=datetime(2026, 11, 23, tzinfo=timezone.utc))


def test_normalize_rejects_duplicate_fixture_ids_and_natural_keys():
    duplicate_id = CSV + CSV.splitlines()[1] + "\n"
    with pytest.raises(ValueError, match="Duplicate SPL source fixture IDs"):
        normalize_rows(duplicate_id, retrieved_at=datetime(2026, 11, 23, tzinfo=timezone.utc))
    duplicate_key = CSV + "3,2672469,1,16,9619,Abha,15,6846,Al Hazem,,,2026-11-26T14:25:00Z,False,False\n"
    with pytest.raises(ValueError, match="Duplicate SPL natural fixture keys"):
        normalize_rows(duplicate_key, retrieved_at=datetime(2026, 11, 23, tzinfo=timezone.utc))


def test_collect_gates_before_any_network_request(tmp_path, monkeypatch):
    import openfooty.adapters.spl_fantasy_mirror as adapter
    calls = []
    def blocked(*args, **kwargs):
        calls.append(args)
        raise RuntimeError("must not be called")
    monkeypatch.setattr(adapter, "require_source_operation", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("blocked")))
    with pytest.raises(RuntimeError, match="blocked"):
        collect(tmp_path, opener=blocked, retrieved_at=datetime(2026, 11, 23, tzinfo=timezone.utc))
    assert calls == []


def test_collect_saves_raw_payloads_and_hashes(tmp_path, monkeypatch):
    import openfooty.adapters.spl_fantasy_mirror as adapter
    class Response:
        status = 200
        headers = {"ETag": "test-etag"}
        def __init__(self, body): self.body = body
        def __enter__(self): return self
        def __exit__(self, *args): return None
        def read(self, limit): return self.body
        def getcode(self): return 200
    manifest = json.dumps({"season": 2026, "last_run": "2026-11-21T02:34:22Z", "completed": True}).encode()
    responses = {FIXTURES_URL: CSV.encode(), MANIFEST_URL: manifest}
    def opener(request, timeout):
        return Response(responses[request.full_url])
    monkeypatch.setattr(adapter, "require_source_operation", lambda *a, **k: None)
    result = collect(tmp_path, opener=opener, retrieved_at=datetime(2026, 11, 23, tzinfo=timezone.utc))
    report = json.loads((tmp_path / "spl_fixtures.json").read_text())
    assert result["fixture_count"] == 2
    assert len(report["payload_sha256"]["fixtures_csv"]) == 64
    assert report["manifest_freshness"]["status"] == "stale"
    assert report["redistribution_authorized"] is True
    assert report["commercial_use_authorized"] is True
    assert report["project_use_permission_snapshot"]["public_access_evidence_present"] is True
    assert report["redistribution_performed"] is False
    assert (tmp_path / "spl_fixtures_raw.csv").exists()
    assert (tmp_path / "spl_fetch_manifest_raw.json").exists()


def test_normalize_rejects_invalid_booleans_and_empty_payload():
    bad = CSV.replace("False,False", "yes,no")
    with pytest.raises(ValueError, match="Invalid boolean"):
        normalize_rows(bad, retrieved_at=datetime(2026, 11, 23, tzinfo=timezone.utc))
    with pytest.raises(ValueError, match="no data rows"):
        normalize_rows(CSV.splitlines()[0] + "\n", retrieved_at=datetime(2026, 11, 23, tzinfo=timezone.utc))
