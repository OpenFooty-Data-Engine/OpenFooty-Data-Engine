import json
from pathlib import Path


def test_datasportsapi_and_highlightly_official_score_samples_are_recorded_without_promotion():
    root = Path(__file__).parents[1]
    matrix = json.loads((root / "docs/source_capability_matrix.v2.json").read_text(encoding="utf-8"))
    for source_id in ("datasportsapi", "highlightly"):
        source = next(row for row in matrix["sources"] if row["source_id"] == source_id)
        sample = source["observed_evidence"]["official_result_sample"]
        assert sample["fixtures"] == 30
        assert sample["score_pairs_checked"] == 30
        assert sample["exact_official_score_matches"] == 30
        assert sample["conflicts"] == 0
        assert sample["official_kickoff_utc_verified"] is False
        assert source["control"]["status"] == "QUARANTINE_ONLY"
        assert source["implementation"]["canonical_ingestion"] is False
        assert "PER_RECORD_UPSTREAM_LINEAGE_NOT_DISCLOSED" in source["provenance"]["status"] or "PER_MATCH_UPSTREAM_LINEAGE_NOT_DOCUMENTED" in source["provenance"]["status"]
