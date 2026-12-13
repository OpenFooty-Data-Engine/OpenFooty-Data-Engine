import json

import pytest

from openfooty.source_control import SourceControlError
from openfooty.voetbalinbelgie import collect_schedule, parse_match_rows


SCHEDULE_HTML = """
<table>
<tr class="match-row">
  <td class="club club--home"><span class="club-comp-match-club__name">KFC Houtvenne</span></td>
  <td class="result text-nowrap"><span class="match-result-pill match-result-pill--time"><time datetime="2026-11-21T20:00">20:00</time></span></td>
  <td class="club club--away"><span class="club-comp-match-club__name">SK Roeselare</span></td>
  <td class="actions"><a href="/en/wedstrijd/767085/21-11-2026-houtvenne-kfc-roeselare-sk/">Head-to-head</a></td>
</tr>
<tr class="match-row">
  <td class="club club--home"><span class="club-comp-match-club__name">Hoogstraten VV</span></td>
  <td class="result text-nowrap"><span class="match-result-pill match-result-pill--score"><span class="score-home">2</span><span class="score-away">1</span></span></td>
  <td class="club club--away"><span class="club-comp-match-club__name">KVV Thes Sport Tessenderlo</span></td>
  <td class="actions"><a href="/en/wedstrijd/767086/20-11-2026-hoogstraten-vv-thes-sport/">Head-to-head</a></td>
</tr>
</table>
"""


def _controls(path, *, enabled=True, global_enabled=True, operations=None):
    payload = {
        "schema_version": 2,
        "global": {"enabled": global_enabled},
        "sources": {
            "voetbalinbelgie": {
                "enabled": enabled,
                "rights_status": "TEST",
                "status": "QUARANTINE_ONLY",
                "approved_use_scope": "quarantine collection only",
                "activity_permissions": {
                    "discovery": True,
                    "technical_evaluation": True,
                    "quarantine_retention": True,
                    "collection_retention": False,
                    "canonical_ingestion": False,
                    "analytics": False,
                    "training": False,
                    "evaluation": False,
                    "prediction": False,
                    "redistribution": False,
                    "commercial_use": False,
                },
                "model_readiness": {"training": False, "prediction": False},
            }
        },
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


class _FakeResponse:
    status = 200
    headers = {"Content-Type": "text/html; charset=UTF-8"}

    def __init__(self, body):
        self.body = body

    def read(self):
        return self.body

    def getcode(self):
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None


def test_parses_source_event_identity_and_converts_belgian_kickoff_to_utc():
    fixtures = parse_match_rows(SCHEDULE_HTML)
    target = next(item for item in fixtures if item["source_event_id"] == "767085")
    assert target["home_team"] == "KFC Houtvenne"
    assert target["away_team"] == "SK Roeselare"
    assert target["kickoff_local"] == "2026-11-21T20:00"
    assert target["kickoff_timezone"] == "Europe/Brussels"
    assert target["kickoff_utc"] == "2026-11-21T19:00:00Z"
    assert target["date_local"] == "2026-11-21"
    assert target["status"] == "scheduled"
    assert target["source_event_url"].endswith("/en/wedstrijd/767085/21-11-2026-houtvenne-kfc-roeselare-sk/")


def test_parses_completed_score_without_inventing_kickoff_time():
    fixtures = parse_match_rows(SCHEDULE_HTML)
    result = next(item for item in fixtures if item["source_event_id"] == "767086")
    assert result["status"] == "completed"
    assert result["score_home"] == 2
    assert result["score_away"] == 1
    assert result["kickoff_utc"] is None
    assert result["date_local"] == "2026-11-20"


def test_rejects_duplicate_source_event_ids():
    duplicate = SCHEDULE_HTML.replace(
        '767086/20-11-2026-hoogstraten-vv-thes-sport/',
        '767085/20-11-2026-hoogstraten-vv-thes-sport/',
    )
    with pytest.raises(ValueError, match="duplicate Voetbal in België event ID"):
        parse_match_rows(duplicate)


def test_collection_switch_off_blocks_before_any_network_request(tmp_path):
    controls = _controls(tmp_path / "controls.json", enabled=False)
    called = False

    def opener(*_args, **_kwargs):
        nonlocal called
        called = True
        raise AssertionError("network must not be called")

    with pytest.raises(SourceControlError, match="source switch is OFF"):
        collect_schedule(tmp_path / "out", control_path=controls, opener=opener)
    assert called is False


def test_quarantine_collection_requires_explicit_permission(tmp_path):
    from openfooty.source_control import operation_is_allowed

    controls = _controls(tmp_path / "controls.json")
    assert "allowed_operations" not in json.loads(controls.read_text(encoding="utf-8"))["sources"]["voetbalinbelgie"]
    assert operation_is_allowed("voetbalinbelgie", "quarantine_collection", path=controls)
    assert not operation_is_allowed("voetbalinbelgie", "collection", path=controls)
def test_collection_writes_raw_and_normalized_records_to_quarantine_only(tmp_path):
    controls = _controls(tmp_path / "controls.json")

    def opener(*_args, **_kwargs):
        return _FakeResponse(SCHEDULE_HTML.encode("utf-8"))

    result = collect_schedule(tmp_path / "out", control_path=controls, opener=opener)
    payload = json.loads((tmp_path / "out" / "fixtures.json").read_text(encoding="utf-8"))
    assert result["decision"] == "QUARANTINE_COLLECTION_CAPTURED"
    assert result["fixture_count"] == 2
    assert payload["source_permissions"]["status"] == "QUARANTINE_ONLY"
    assert payload["source_permissions"]["activity_permissions"]["quarantine_retention"] is True
    assert payload["source_permissions"]["activity_permissions"]["canonical_ingestion"] is False
    assert payload["source_permissions"]["activity_permissions"]["prediction"] is False
    assert payload["canonical_ingestion"] is False
    assert payload["prediction_use_authorized"] is False
    assert payload["training_use_authorized"] is False
    assert payload["storage_boundary"] == "quarantine_only"
    assert (tmp_path / "out" / "voetbalinbelgie_competition_schedule.raw").is_file()
