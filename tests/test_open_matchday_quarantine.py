import hashlib
import json
from datetime import datetime, timezone

import pytest

from openfooty.open_matchday_quarantine import (
    DISCLAIMER_URL,
    LEAGUE_INDEX_URL,
    SOURCE_FILES,
    collect_quarantine,
    parse_fixture_csv,
    parse_league_index,
)
from openfooty.source_control import SourceControlError
from openfooty.open_matchday_snapshot_diff import compare_snapshots


def _controls(path, *, enabled=True, operations=None):
    payload = {
        "schema_version": 2,
        "global": {"enabled": True},
        "sources": {
            "open-matchday": {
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
    headers = {"Content-Type": "text/csv; charset=utf-8"}

    def __init__(self, body, *, status=200, headers=None):
        self.body = body
        self.status = status
        if headers is not None:
            self.headers = headers

    def read(self, size=-1):
        return self.body if size < 0 else self.body[:size]

    def getcode(self):
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None


def _csv(home="Home FC", away="Away FC", time="19:00", date="2026-11-29"):
    return (
        "gw,date,time,home,away\n"
        f"17,{date},{time},{home},{away}\n"
    ).encode("utf-8")


def test_parser_preserves_missing_status_id_and_timezone_and_hashes_row():
    retrieved = datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc)
    source_file = SOURCE_FILES[0]
    body = _csv(time="00:00")
    payload_hash = hashlib.sha256(body).hexdigest()
    fixtures, summary = parse_fixture_csv(
        body,
        source_file=source_file,
        retrieved_at=retrieved,
        payload_sha256=payload_hash,
    )
    row = fixtures[0]
    assert row["source_record_id"] is None
    assert row["source_record_id_status"] == "not_provided_by_source"
    assert row["status"] == "unknown"
    assert row["status_basis"] == "source_file_has_no_status_field"
    assert row["kickoff_source_time"] is None
    assert row["kickoff_timezone_id"] is None
    assert row["kickoff_utc"] is None
    assert row["kickoff_time_quality"] == "unverified_00_00"
    assert row["future_date_candidate"] is True
    assert row["fixture_id_basis"] == "generated_competition_season_home_away_hash"
    assert len(row["record_hash"]) == 64
    assert summary["unverified_00_00_count"] == 1
    assert summary["unknown_status_count"] == 1

 

def test_nonzero_kickoff_is_preserved_as_source_time_without_utc_inference():
    retrieved = datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc)
    fixtures, _ = parse_fixture_csv(
        _csv(time="20:30"),
        source_file=SOURCE_FILES[0],
        retrieved_at=retrieved,
        payload_sha256="c" * 64,
    )
    row = fixtures[0]
    assert row["source_time"] == "20:30"
    assert row["kickoff_source_time"] == "20:30"
    assert "kickoff_local_time" not in row
    assert row["kickoff_timezone_id"] is None
    assert row["kickoff_utc"] is None
    assert "UTC date" in row["time_convention_note"]
    assert "fixed CET-1 (UTC+1)" in row["time_convention_note"]


def test_fixture_id_is_stable_when_kickoff_date_changes():
    retrieved = datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc)
    source_file = SOURCE_FILES[0]
    first, _ = parse_fixture_csv(
        _csv(date="2026-11-29"),
        source_file=source_file,
        retrieved_at=retrieved,
        payload_sha256="a" * 64,
    )
    second, _ = parse_fixture_csv(
        _csv(date="2026-12-06"),
        source_file=source_file,
        retrieved_at=retrieved,
        payload_sha256="b" * 64,
    )
    assert first[0]["fixture_id"] == second[0]["fixture_id"]
    assert first[0]["record_hash"] != second[0]["record_hash"]



def test_fixture_id_uses_round_for_uefa_pairings():
    retrieved = datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc)
    source_file = next(
        item for item in SOURCE_FILES
        if item["competition_id"] == "uefa-champions-league"
    )
    first, _ = parse_fixture_csv(
        _csv(date="2026-11-29"),
        source_file=source_file,
        retrieved_at=retrieved,
        payload_sha256="a" * 64,
    )
    second_body = b"gw,date,time,home,away\n18,2026-12-06,19:00,Home FC,Away FC\n"
    second, _ = parse_fixture_csv(
        second_body,
        source_file=source_file,
        retrieved_at=retrieved,
        payload_sha256="b" * 64,
    )
    assert first[0]["fixture_id"] != second[0]["fixture_id"]
    assert (
        first[0]["fixture_id_basis"]
        == "generated_competition_season_round_home_away_hash"
    )

def test_parser_rejects_wrong_schema_and_duplicate_fixture_identity():
    retrieved = datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="header mismatch"):
        parse_fixture_csv(
            b"date,time,home,away\n",
            source_file=SOURCE_FILES[0],
            retrieved_at=retrieved,
            payload_sha256="a" * 64,
        )
    duplicate = (
        "gw,date,time,home,away\n"
        "17,2026-11-29,19:00,Home FC,Away FC\n"
        "18,2026-12-06,19:00,Home FC,Away FC\n"
    ).encode()
    with pytest.raises(ValueError, match="duplicate generated fixture identity"):
        parse_fixture_csv(
            duplicate,
            source_file=SOURCE_FILES[0],
            retrieved_at=retrieved,
            payload_sha256="a" * 64,
        )




def test_collection_records_partial_capture_without_overwriting_baseline(tmp_path):
    controls = _controls(tmp_path / "controls.json")

    def opener(request, timeout=25):
        url = request.full_url
        if url == LEAGUE_INDEX_URL:
            return _FakeResponse(_league_index_body())
        if url == DISCLAIMER_URL:
            return _FakeResponse(b"# Publisher disclaimer snapshot\n")
        if url == SOURCE_FILES[0]["url"]:
            return _FakeResponse(
                b"fixture file unavailable",
                status=404,
                headers={"Content-Type": "text/plain"},
            )
        index = next(i for i, item in enumerate(SOURCE_FILES) if item["url"] == url)
        return _FakeResponse(_csv(home=f"Home {index}", away=f"Away {index}"))

    result = collect_quarantine(
        tmp_path / "out",
        control_path=controls,
        opener=opener,
        retrieved_at=datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc),
    )
    report = json.loads(
        (tmp_path / "out" / "fixtures.json").read_text(encoding="utf-8")
    )
    assert result["decision"] == "QUARANTINE_COLLECTION_PARTIAL"
    assert result["fixture_count"] == 16
    assert len(result["failed_competitions"]) == 1
    assert report["collection_status"] == "partial"
    assert report["competition_files_expected"] == 17
    assert report["competition_files_collected"] == 16
    assert report["competition_files_failed"] == 1
    assert report["failed_competitions"][0]["http_status"] == 404
    assert len(report["raw_files"]) == 16
    assert len(report["error_files"]) == 1
    assert report["source_permissions"]["status"] == "QUARANTINE_ONLY"
    assert report["source_permissions"]["activity_permissions"]["quarantine_retention"] is True
    assert report["source_permissions"]["activity_permissions"]["canonical_ingestion"] is False
    assert report["source_permissions"]["activity_permissions"]["training"] is False
    assert report["source_permissions"]["activity_permissions"]["prediction"] is False
    assert report["canonical_ingestion_executed"] is False
    assert report["training_use_executed"] is False
    assert report["prediction_use_executed"] is False
    assert report["record_level_quality_gate_required"] is True


def test_collection_stops_if_publisher_upstream_registry_changes(tmp_path):
    controls = _controls(tmp_path / "controls.json")
    calls = []

    def opener(request, timeout=25):
        calls.append(request.full_url)
        if request.full_url == LEAGUE_INDEX_URL:
            changed = _league_index_body().decode("utf-8").replace(
                " | ESPN | ❌ | current round |",
                " | UnverifiedSource | ❌ | current round |",
                1,
            )
            return _FakeResponse(changed.encode("utf-8"))
        if request.full_url == DISCLAIMER_URL:
            return _FakeResponse(b"# Disclaimer\n")
        raise AssertionError("fixture CSVs must not be fetched after registry mismatch")

    with pytest.raises(ValueError, match="publisher source registry changed"):
        collect_quarantine(
            tmp_path / "out",
            control_path=controls,
            opener=opener,
            retrieved_at=datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc),
        )
    assert calls == [LEAGUE_INDEX_URL, DISCLAIMER_URL]

def test_collection_switch_off_blocks_before_any_request(tmp_path):
    controls = _controls(tmp_path / "controls.json", enabled=False)
    called = False

    def opener(*_args, **_kwargs):
        nonlocal called
        called = True
        raise AssertionError("network must not be called")

    with pytest.raises(SourceControlError, match="source switch is OFF"):
        collect_quarantine(
            tmp_path / "out",
            control_path=controls,
            opener=opener,
            retrieved_at=datetime(2026, 11, 23, tzinfo=timezone.utc),
        )
    assert called is False


def test_quarantine_collection_requires_permission_and_does_not_grant_collection(tmp_path):
    from openfooty.source_control import operation_is_allowed

    controls = _controls(tmp_path / "controls.json", operations=["qualification"])
    assert "allowed_operations" not in json.loads(controls.read_text(encoding="utf-8"))["sources"]["open-matchday"]
    assert operation_is_allowed("open-matchday", "quarantine_collection", path=controls)
    assert not operation_is_allowed("open-matchday", "collection", path=controls)
def _league_index_body():
    backtick = chr(96)
    lines = [
        "# League index",
        "| Folder | League | Country | Sources | Goal minutes | Fixture spine |",
        "|---|---|---|---|---|---|",
    ]
    for item in SOURCE_FILES:
        lines.append(
            "| "
            + backtick + item["folder"] + backtick
            + " | " + item["index_league_name"]
            + " | " + item["country"]
            + " | " + " + ".join(item["upstream_sources"])
            + " | ❌ | " + item["fixture_spine"] + " |"
        )
    return ("\n".join(lines) + "\n").encode("utf-8")


def test_parse_league_index_preserves_upstream_source_and_fixture_spine():
    index = parse_league_index(_league_index_body().decode("utf-8"))
    assert len(index) == 17
    assert index["GER_1_bundesliga"]["sources"] == [
        "OpenLigaDB", "fixturedownload", "ESPN", "fd.co.uk"
    ]
    assert index["UEFA_1_champions-league"]["fixture_spine"] == "full season"


def test_collects_only_seventeen_allowlisted_target_fixture_files_to_quarantine(
    tmp_path,
):
    controls = _controls(tmp_path / "controls.json")
    calls = []

    def opener(request, timeout=25):
        url = request.full_url
        calls.append(url)
        if url == LEAGUE_INDEX_URL:
            return _FakeResponse(_league_index_body())
        if url == DISCLAIMER_URL:
            return _FakeResponse(
                b"# Publisher disclaimer snapshot\n"
                b"Upstream provider terms remain applicable.\n"
            )
        index = next(i for i, item in enumerate(SOURCE_FILES) if item["url"] == url)
        return _FakeResponse(_csv(home=f"Home {index}", away=f"Away {index}"))

    retrieved = datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc)
    result = collect_quarantine(
        tmp_path / "out",
        control_path=controls,
        opener=opener,
        retrieved_at=retrieved,
    )
    payload_path = tmp_path / "out" / "fixtures.json"
    payload = json.loads(payload_path.read_text(encoding="utf-8"))
    expected_urls = {item["url"] for item in SOURCE_FILES}
    expected_urls.update({LEAGUE_INDEX_URL, DISCLAIMER_URL})
    assert len(SOURCE_FILES) == 17
    assert len(calls) == 19
    assert set(calls) == expected_urls
    assert result["decision"] == "QUARANTINE_COLLECTION_CAPTURED"
    assert result["fixture_count"] == 17
    assert result["publisher_requests_attempted"] == 19
    assert result["upstream_provider_requests_attempted"] == 0
    assert payload["publisher_requests_attempted"] == 19
    assert payload["competition_files_expected"] == 17
    assert payload["competition_files_collected"] == 17
    assert payload["competition_files_failed"] == 0
    assert len(payload["publisher_metadata_files"]) == 2
    assert len(payload["source_registry_snapshot"]) == 17
    assert len(payload["raw_files"]) == 17
    assert payload["season"] == "2026/27"
    assert payload["source_permissions"]["status"] == "QUARANTINE_ONLY"
    assert payload["source_permissions"]["activity_permissions"]["quarantine_retention"] is True
    assert payload["source_permissions"]["activity_permissions"]["canonical_ingestion"] is False
    assert payload["source_permissions"]["activity_permissions"]["training"] is False
    assert payload["source_permissions"]["activity_permissions"]["prediction"] is False
    assert payload["canonical_ingestion_executed"] is False
    assert payload["prediction_use_executed"] is False
    assert payload["training_use_executed"] is False
    assert payload["redistribution_authorized"] is False
    assert payload["record_level_quality_gate_required"] is True
    assert payload["storage_boundary"] == "quarantine_only"
    diff = compare_snapshots(payload, payload)
    assert diff["baseline_available"] is True
    assert diff["change_counts"]["unchanged_fixture_count"] == 17
    assert diff["change_counts"]["changed_fixture_count"] == 0
    assert diff["review_required"] is False
    assert len(list((tmp_path / "out" / "raw").glob("*.csv"))) == 17
    assert len(list((tmp_path / "out" / "metadata").glob("*.md"))) == 2
    assert all(row["status"] == "unknown" for row in payload["fixtures"])


def test_retrieval_time_must_be_timezone_aware(tmp_path):
    controls = _controls(tmp_path / "controls.json")
    with pytest.raises(ValueError, match="retrieved_at must be timezone-aware"):
        collect_quarantine(
            tmp_path / "out",
            control_path=controls,
            opener=lambda *_args, **_kwargs: None,
            retrieved_at=datetime(2026, 11, 23, 12, 0),
        )
