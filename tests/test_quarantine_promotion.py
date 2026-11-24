import hashlib
import json

import pytest

from openfooty.csv_store import CsvStore
from openfooty.promotion import PromotionError, promote_staged_observations, validate_promotion_batch
from openfooty.quarantine import QuarantineStore, registry_source_id


def _controls(path, *, status="COLLECTION_APPROVED"):
    path.write_text(json.dumps({
        "schema_version": 1,
        "global": {"enabled": True},
        "sources": {
            "openfootball": {
                "enabled": True,
                "status": status,
                "approved_use_scope": "test fixture",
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
    assert envelope["canonical_ingestion"] is False
    assert envelope["prediction_use_authorized"] is True
    assert envelope["training_use_authorized"] is True


def test_public_openfootball_source_can_promote_without_lifecycle_approval(tmp_path):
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

def test_legacy_false_prediction_flag_does_not_block_public_private_use(tmp_path):
    staging = QuarantineStore(tmp_path / "staging")
    envelope = staging.retain(
        provider_source_id="openfootball_football_json",
        source_url="https://github.com/openfootball/football.json/blob/master/2026-27/en.1.json",
        retrieved_at_utc="2026-11-23T10:00:00Z",
        competition_id="eng-pl",
        season_id="eng-pl:2026-27",
        raw_payload=b'{"matches":[]}',
        normalized_records={"competitions": [_record()]},
    )
    envelope["prediction_use_authorized"] = False
    class MemoryStore:
        def read(self, dataset):
            return []
        def write_many_atomic(self, replacement_sets):
            self.writes = replacement_sets

    store = MemoryStore()
    result = promote_staged_observations(
        [envelope], store, staging_root=tmp_path / "staging"
    )
    assert result["promotion_authorized"] is True
    assert result["write_performed"] is True
