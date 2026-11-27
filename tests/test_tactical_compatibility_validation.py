import gzip
import json
from pathlib import Path


def test_tactical_compatibility_validation_report_is_valid_gzip_json():
    root = Path(__file__).parents[1]
    path = root / "data/verification/tactical_compatibility_validation_2026-11-27.json.gz"
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        report = json.load(stream)

    assert report["decision"] == "NOT_VALIDATED_FOR_PRODUCTION_NO_SCORE_GENERATED"
    assert report["candidate_v1_team_statistics_interactions"]["holdout_matches"] == 72
    assert report["production_decision"]["compatibility_score_generated"] is False
    assert report["production_decision"]["tactical_compatibility_10_percent_component_activated"] is False
