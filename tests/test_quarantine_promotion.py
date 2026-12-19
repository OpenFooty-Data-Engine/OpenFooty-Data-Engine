import csv
import hashlib
import json

import pytest

from openfooty.csv_store import CsvStore
from openfooty.promotion import PromotionError, promote_staged_observations, validate_promotion_batch
from openfooty.quarantine import QuarantineStore, registry_source_id
from openfooty.source_control import SourceControlError
from openfooty.schemas import SCHEMAS


def _controls(path, *, status="DOWNSTREAM_USE_APPROVED"):
    path.write_text(json.dumps({
        "schema_version": 2,
        "global": {"enabled": True},
        "sources": {
            "openfootball": {
                "enabled": True,
                "status": status,
                "rights_status": "CC0_1_0_LICENSE_VERIFIED",
                "approved_use_scope": "Synthetic unit test scope with explicit canonical-ingestion permission.",
                "activity_permissions": {
                    "discovery": True,
                    "technical_evaluation": True,
                    "quarantine_retention": True,
                    "collection_retention": True,
                    "canonical_ingestion": True,
                    "analytics": True,
                    "training": False,
                    "evaluation": False,
                    "prediction": False,
                    "redistribution": False,
                    "commercial_use": False,
                },
                "model_readiness": {"training": False, "prediction": False},
            }
        },
    }), encoding="utf-8")
    return path


def _record():
    return {
        "competition_id": "eng-pl",
        "name": "Premier League",
        "country": "England",
        "competition_type": "domestic_league",
        "gender": "",
        "age_group": "",
        "is_active": "",
        "source_id": "openfootball_football_json",
        "source_url": "https://github.com/openfootball/football.json/blob/master/2026-27/en.1.json",
        "retrieved_at_utc": "2026-11-23T10:00:00Z",
        "parser_version": "1",
        "source_record_id": "",
        "record_hash": "",
    }


def test_registry_alias_is_explicit_and_unknown_ids_fail_closed():
    assert registry_source_id("openfootball_football_json") == "openfootball"
    with pytest.raises(ValueError, match="Unmapped"):
        registry_source_id("openfootball-ish")


def test_quarantine_retains_exact_raw_bytes_and_provenance(tmp_path):
    raw = b'{ "matches": [], "name": "Premier League" }\n'
    store = QuarantineStore(tmp_path)
    envelope = store.retain(
        provider_source_id="openfootball_football_json",
        source_url="https://github.com/openfootball/football.json/blob/master/2026-27/en.1.json",
        retrieved_at_utc="2026-11-23T10:00:00Z",
        competition_id="eng-pl",
        season_id="eng-pl:2026-27",
        raw_payload=raw,
        normalized_records={"competitions": [_record()]},
    )
    raw_path = tmp_path / envelope["raw_payload_path"]
    assert raw_path.read_bytes() == raw
    assert envelope["payload_sha256"] == hashlib.sha256(raw).hexdigest()
    assert envelope["registry_source_id"] == "openfootball"
    assert envelope["source_permissions"]["status"] == "DOWNSTREAM_USE_APPROVED"
    assert envelope["source_permissions"]["activity_permissions"]["quarantine_retention"] is True
    assert envelope["canonical_ingestion"] is False
    assert envelope["prediction_use_authorized"] is False


def test_openfootball_promotion_requires_explicit_canonical_ingestion_permission(tmp_path):
    controls = _controls(tmp_path / "controls.json")
    record = _record()
    decision = validate_promotion_batch(
        {"competitions": [record]}, {"competitions": []}, control_path=str(controls)
    )
    assert decision["promotion_authorized"] is True


def test_mixed_or_unknown_sources_fail_whole_promotion_batch(tmp_path):
    controls = tmp_path / "controls.json"
    _controls(controls, status="DOWNSTREAM_USE_APPROVED")
    allowed = _record()
    unknown = {**_record(), "source_id": "unknown_provider"}
    with pytest.raises(PromotionError, match="Unmapped"):
        validate_promotion_batch(
            {"competitions": [allowed, unknown]}, {"competitions": []},
            control_path=str(controls),
        )


def test_conflicting_canonical_key_is_never_silently_overwritten(tmp_path):
    controls = tmp_path / "controls.json"
    _controls(controls, status="DOWNSTREAM_USE_APPROVED")
    incoming = _record()
    existing = {**incoming, "name": "Conflicting name"}
    with pytest.raises(PromotionError, match="refusing overwrite"):
        validate_promotion_batch(
            {"competitions": [incoming]}, {"competitions": [existing]},
            control_path=str(controls),
        )


def test_internal_promotion_is_not_blocked_by_source_switch_off(tmp_path):
    staging = QuarantineStore(tmp_path / "staging")
    raw = b'{"matches":[]}'
    controls = _controls(tmp_path / "controls.json")
    payload = json.loads(controls.read_text(encoding="utf-8"))
    payload["sources"]["openfootball"]["enabled"] = False
    controls.write_text(json.dumps(payload), encoding="utf-8")
    envelope = staging.retain(
        provider_source_id="openfootball_football_json",
        source_url="https://github.com/openfootball/football.json/blob/master/2026-27/en.1.json",
        retrieved_at_utc="2026-11-23T10:00:00Z",
        competition_id="eng-pl",
        season_id="eng-pl:2026-27",
        raw_payload=raw,
        normalized_records={"competitions": [_record()]},
        control_path=str(controls),
    )
    class MemoryStore:
        def __init__(self):
            self.writes = {}
        def read(self, dataset):
            return []
        def write_many_atomic(self, replacement_sets):
            self.writes = replacement_sets

    store = MemoryStore()
    result = promote_staged_observations(
        [envelope], store, staging_root=tmp_path / "staging", control_path=str(controls)
    )
    assert result["promotion_authorized"] is True
    assert result["write_performed"] is True
    assert "competitions" in store.writes
    assert (tmp_path / "staging" / envelope["raw_payload_path"]).read_bytes() == raw

def test_promotion_rejects_tampered_raw_evidence_before_authorization(tmp_path):
    staging = QuarantineStore(tmp_path / "staging")
    raw = b'{"matches":[]}'
    envelope = staging.retain(
        provider_source_id="openfootball_football_json",
        source_url="https://github.com/openfootball/football.json/blob/master/2026-27/en.1.json",
        retrieved_at_utc="2026-11-23T10:00:00Z",
        competition_id="eng-pl",
        season_id="eng-pl:2026-27",
        raw_payload=raw,
        normalized_records={"competitions": [_record()]},
    )
    (tmp_path / "staging" / envelope["raw_payload_path"]).write_bytes(b"tampered")
    class EmptyStore:
        def read(self, dataset):
            return []
        def upsert(self, dataset, records, key_fields):
            raise AssertionError("must not write")
    with pytest.raises(PromotionError, match="SHA-256"):
        promote_staged_observations(
            [envelope], EmptyStore(), staging_root=tmp_path / "staging"
        )


def test_identical_raw_payload_can_be_retained_again_at_a_later_time(tmp_path):
    store = QuarantineStore(tmp_path)
    args = {
        "provider_source_id": "openfootball_football_json",
        "source_url": "https://github.com/openfootball/football.json/blob/master/2026-27/en.1.json",
        "competition_id": "eng-pl",
        "season_id": "eng-pl:2026-27",
        "raw_payload": b'{"matches":[]}',
        "normalized_records": {"competitions": [_record()]},
    }
    first = store.retain(**args, retrieved_at_utc="2026-11-23T10:00:00Z")
    second = store.retain(**args, retrieved_at_utc="2026-11-24T10:00:00Z")
    assert first["payload_sha256"] == second["payload_sha256"]
    assert first["raw_payload_path"] == second["raw_payload_path"]
    assert first["retrieved_at_utc"] != second["retrieved_at_utc"]
    assert len(list((tmp_path / "observations").glob("*.json"))) == 2


def test_promotion_rejects_record_provenance_mismatch_with_envelope(tmp_path):
    staging = QuarantineStore(tmp_path / "staging")
    raw = b'{"matches":[]}'
    bad_record = {**_record(), "source_url": "https://example.invalid/other.json"}
    envelope = staging.retain(
        provider_source_id="openfootball_football_json",
        source_url="https://github.com/openfootball/football.json/blob/master/2026-27/en.1.json",
        retrieved_at_utc="2026-11-23T10:00:00Z",
        competition_id="eng-pl",
        season_id="eng-pl:2026-27",
        raw_payload=raw,
        normalized_records={"competitions": [bad_record]},
    )
    class EmptyStore:
        def read(self, dataset):
            return []
        def upsert(self, dataset, records, key_fields):
            raise AssertionError("must not write")
    with pytest.raises(PromotionError, match="source URL"):
        promote_staged_observations(
            [envelope], EmptyStore(), staging_root=tmp_path / "staging"
        )




def test_quarantine_retention_is_offline_and_not_blocked_by_network_switch(tmp_path):
    controls = _controls(tmp_path / "controls.json")
    payload = json.loads(controls.read_text(encoding="utf-8"))
    payload["sources"]["openfootball"]["enabled"] = False
    controls.write_text(json.dumps(payload), encoding="utf-8")
    store = QuarantineStore(tmp_path / "staging")
    envelope = store.retain(
        provider_source_id="openfootball_football_json",
        source_url="https://github.com/openfootball/football.json/blob/master/2026-27/en.1.json",
        retrieved_at_utc="2026-11-23T10:00:00Z",
        competition_id="eng-pl",
        season_id="eng-pl:2026-27",
        raw_payload=b'{"matches":[]}',
        normalized_records={"competitions": [_record()]},
        control_path=str(controls),
    )
    assert envelope["registry_source_id"] == "openfootball"
    assert envelope["source_permissions"]["source_enabled"] is False
    assert envelope["source_permissions"]["activity_permissions"]["quarantine_retention"] is True


def test_quarantine_retention_fails_when_lifecycle_is_not_approved(tmp_path):
    controls = _controls(tmp_path / "controls.json", status="TECHNICAL_TEST_ONLY")
    store = QuarantineStore(tmp_path / "staging")
    with pytest.raises(SourceControlError) as error:
        store.retain(
            provider_source_id="openfootball_football_json",
            source_url="https://github.com/openfootball/football.json/blob/master/2026-27/en.1.json",
            retrieved_at_utc="2026-11-23T10:00:00Z",
            competition_id="eng-pl",
            season_id="eng-pl:2026-27",
            raw_payload=b'{"matches":[]}',
            normalized_records={"competitions": [_record()]},
            control_path=str(controls),
        )
    assert error.value.status == "SOURCE_STATUS_NOT_APPROVED"


def test_authorized_promotion_uses_multi_dataset_transaction(tmp_path):
    controls = _controls(
        tmp_path / "controls.json",
        status="DOWNSTREAM_USE_APPROVED",
    )
    staging = QuarantineStore(tmp_path / "staging")
    envelope = staging.retain(
        provider_source_id="openfootball_football_json",
        source_url="https://github.com/openfootball/football.json/blob/master/2026-27/en.1.json",
        retrieved_at_utc="2026-11-23T10:00:00Z",
        competition_id="eng-pl",
        season_id="eng-pl:2026-27",
        raw_payload=b'{"matches":[]}',
        normalized_records={"competitions": [_record()]},
        control_path=str(controls),
    )
    canonical = CsvStore(tmp_path / "canonical")
    decision = promote_staged_observations(
        [envelope],
        canonical,
        staging_root=tmp_path / "staging",
        control_path=str(controls),
    )
    assert decision["transactional_write"] is True
    assert decision["write_performed"] is True
    assert canonical.read("competitions")[0]["competition_id"] == "eng-pl"



def test_promotion_creates_schema_only_results_and_statistics_inputs(tmp_path):
    staging_root = tmp_path / "staging"
    staging = QuarantineStore(staging_root)
    controls = _controls(tmp_path / "controls.json")
    envelope = staging.retain(
        provider_source_id="openfootball_football_json",
        source_url="https://github.com/openfootball/football.json/blob/master/2026-27/en.1.json",
        retrieved_at_utc="2026-11-23T10:00:00Z",
        competition_id="eng-pl",
        season_id="eng-pl:2026-27",
        raw_payload=b'{"matches":[]}',
        normalized_records={"competitions": [_record()]},
        control_path=str(controls),
    )
    store = CsvStore(tmp_path / "processed")
    result = promote_staged_observations(
        [envelope], store, staging_root=staging_root, control_path=str(controls)
    )
    assert result["write_performed"] is True
    for dataset in ("results", "match_statistics"):
        path = tmp_path / "processed" / f"{dataset}.csv"
        assert path.is_file()
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            assert reader.fieldnames == list(SCHEMAS[dataset])
            assert list(reader) == []


def test_match_statistics_promotion_uses_fixture_team_metric_key(tmp_path):
    controls = _controls(tmp_path / "controls.json")
    record = {
        "fixture_id": "f1",
        "team_id": "t1",
        "statistic": "shots",
        "value": "10",
        "unit": "count",
        "source_id": "openfootball_football_json",
        "source_url": "https://example.test/stats",
        "retrieved_at_utc": "2026-12-19T00:00:00Z",
        "parser_version": "1",
        "source_record_id": "f1:t1:shots",
        "record_hash": "a" * 64,
    }
    decision = validate_promotion_batch(
        {"match_statistics": [record]},
        {"match_statistics": []},
        control_path=str(controls),
    )
    assert decision["promotion_authorized"] is True
    with pytest.raises(PromotionError, match="refusing overwrite"):
        validate_promotion_batch(
            {"match_statistics": [record]},
            {"match_statistics": [{**record, "value": "9"}]},
            control_path=str(controls),
        )


def _result(fixture_id, home, away, *, retrieved="2026-12-18T17:49:34Z"):
    return {
        "fixture_id": fixture_id,
        "home_score": home,
        "away_score": away,
        "half_time_home_score": "",
        "half_time_away_score": "",
        "result_status": "final",
        "source_id": "openfootball_football_json",
        "source_url": "https://github.com/openfootball/football.json/blob/master/2025-26/de.1.json",
        "retrieved_at_utc": retrieved,
        "parser_version": "2",
        "source_record_id": "",
        "record_hash": "",
    }


def test_reuse_existing_entities_keeps_identical_result_and_adds_missing(tmp_path):
    controls = _controls(tmp_path / "controls.json")
    store = CsvStore(tmp_path / "processed")
    existing = _result("fixture-a", "1", "0")
    store.write("results", [existing])
    staging = tmp_path / "staging"
    envelope = QuarantineStore(staging).retain(
        provider_source_id="openfootball_football_json",
        source_url="https://github.com/openfootball/football.json/blob/master/2025-26/de.1.json",
        retrieved_at_utc="2026-12-19T10:00:00Z",
        competition_id="de-bundesliga",
        season_id="de-bundesliga:2025-26",
        raw_payload=b'{"matches": []}',
        normalized_records={
            "results": [
                _result("fixture-a", "1", "0", retrieved="2026-12-19T10:00:00Z"),
                _result("fixture-b", "0", "0", retrieved="2026-12-19T10:00:00Z"),
            ]
        },
        control_path=controls,
    )
    report = promote_staged_observations(
        [envelope],
        store,
        staging_root=staging,
        control_path=controls,
        datasets=["results"],
        reuse_existing_entities=True,
    )
    assert report["write_performed"] is True
    rows = {row["fixture_id"]: row for row in store.read("results")}
    assert set(rows) == {"fixture-a", "fixture-b"}
    assert rows["fixture-a"]["retrieved_at_utc"] == "2026-12-18T17:49:34Z"
    assert rows["fixture-b"]["home_score"] == "0"


def test_reuse_existing_entities_refuses_conflicting_result(tmp_path):
    controls = _controls(tmp_path / "controls.json")
    store = CsvStore(tmp_path / "processed")
    store.write("results", [_result("fixture-a", "1", "0")])
    staging = tmp_path / "staging"
    envelope = QuarantineStore(staging).retain(
        provider_source_id="openfootball_football_json",
        source_url="https://github.com/openfootball/football.json/blob/master/2025-26/de.1.json",
        retrieved_at_utc="2026-12-19T10:00:00Z",
        competition_id="de-bundesliga",
        season_id="de-bundesliga:2025-26",
        raw_payload=b'{"matches": []}',
        normalized_records={
            "results": [_result("fixture-a", "2", "0", retrieved="2026-12-19T10:00:00Z")]
        },
        control_path=controls,
    )
    with pytest.raises(PromotionError, match="disagrees on home_score"):
        promote_staged_observations(
            [envelope],
            store,
            staging_root=staging,
            control_path=controls,
            datasets=["results"],
            reuse_existing_entities=True,
        )
