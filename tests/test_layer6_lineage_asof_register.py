from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from scripts.build_layer6_lineage_asof_register import (
    Layer6LineageRegisterError,
    build_layer6_lineage_asof_register,
)

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "data/verification/layer6_provider_standings_raw_manifest_2026-11-30.json"
NOW = "2026-11-30T16:30:00Z"


def _manifest():
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def test_register_covers_every_retained_snapshot_and_hash():
    manifest = _manifest()
    report = build_layer6_lineage_asof_register(manifest, generated_at_utc=NOW)
    assert report["summary"] == {
        "snapshot_count": 13,
        "standing_rows": 282,
        "unique_raw_response_hashes": 13,
        "http_200_snapshots": 13,
        "upstream_publisher_identified": 0,
        "upstream_lineage_unresolved": 13,
        "official_asof_timestamps_exposed": 0,
        "asof_unknown": 13,
        "official_rule_equivalence_verified": 0,
    }
    assert {row["raw_response_sha256"] for row in report["records"]} == {
        row["raw_sha256"] for row in manifest["snapshots"]
    }


def test_retrieval_time_is_not_substituted_for_asof():
    report = build_layer6_lineage_asof_register(_manifest(), generated_at_utc=NOW)
    for row in report["records"]:
        assert row["retrieved_at_utc"]
        assert row["as_of"]["provider_table_as_of_utc"] is None
        assert row["as_of"]["official_publisher_as_of_utc"] is None
        assert row["as_of"]["retrieved_at_is_not_as_of"] is True
        assert row["as_of"]["as_of_status"] == "NOT_EXPOSED_IN_RETAINED_SNAPSHOT"


def test_generic_upstream_marker_does_not_become_publisher_identity():
    report = build_layer6_lineage_asof_register(_manifest(), generated_at_utc=NOW)
    assert all(row["lineage"]["provider_meta_source_marker"] is None for row in report["records"])
    assert all(row["lineage"]["provider_meta_source_marker_status"] == "NOT_RETAINED_IN_MANIFEST" for row in report["records"])
    assert all(row["lineage"]["upstream_publisher"] is None for row in report["records"])
    assert all(row["lineage"]["upstream_per_record_lineage_status"] == "UNRESOLVED" for row in report["records"])
    assert report["guardrails"]["generic_upstream_marker_treated_as_publisher_identity"] is False


def test_provider_tiebreak_metadata_is_preserved_but_not_promoted_to_official_rule():
    manifest = _manifest()
    report = build_layer6_lineage_asof_register(manifest, generated_at_utc=NOW)
    for source, record in zip(manifest["snapshots"], report["records"], strict=True):
        assert record["provider_table_metadata"]["provider_tie_break_rule"] == source["provider_tie_break_rule"]
        assert record["provider_table_metadata"]["score_unit"] == source["score_unit"]
        assert record["provider_table_metadata"]["official_rule_equivalence"] == "NOT_VERIFIED"


def test_duplicate_raw_response_hash_is_rejected():
    manifest = copy.deepcopy(_manifest())
    manifest["snapshots"][1]["raw_sha256"] = manifest["snapshots"][0]["raw_sha256"]
    with pytest.raises(Layer6LineageRegisterError, match="valid and unique"):
        build_layer6_lineage_asof_register(manifest, generated_at_utc=NOW)


def test_missing_retrieval_timestamp_is_rejected():
    manifest = copy.deepcopy(_manifest())
    manifest["snapshots"][0]["retrieved_at_utc"] = None
    with pytest.raises(Layer6LineageRegisterError, match="retrieval timestamps"):
        build_layer6_lineage_asof_register(manifest, generated_at_utc=NOW)


def test_lineage_claim_is_rejected_without_per_record_publisher_evidence():
    manifest = copy.deepcopy(_manifest())
    manifest["summary"]["upstream_source"] = "Publisher X"
    with pytest.raises(Layer6LineageRegisterError, match="must remain unknown"):
        build_layer6_lineage_asof_register(manifest, generated_at_utc=NOW)



def test_committed_register_is_reproducible_from_retained_manifest():
    committed_path = ROOT / "data/verification/layer6_lineage_asof_register_2026-11-30.json"
    committed = json.loads(committed_path.read_text(encoding="utf-8"))
    rebuilt = build_layer6_lineage_asof_register(
        _manifest(), generated_at_utc=committed["generated_at_utc"]
    )
    assert committed == rebuilt

def test_non_utc_generation_timestamp_is_rejected():
    with pytest.raises(Layer6LineageRegisterError, match="explicit UTC"):
        build_layer6_lineage_asof_register(_manifest(), generated_at_utc="2026-11-30T19:30:00+03:00")
