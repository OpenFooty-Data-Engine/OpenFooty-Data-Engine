import json
from pathlib import Path

import jsonschema

from openfooty.layer6_standings_comparison import compare_reconstruction_to_official_standings


def reconstruction():
    return {
        "competition":"Test League","season":"2026/27",
        "as_of_utc":"2026-11-25T00:00:00Z","knowledge_cutoff_utc":"2026-11-25T00:00:00Z",
        "rows":[
            {"team_id":"A","overall":{"played":1,"wins":1,"draws":0,"losses":0,"goals_for":2,"goals_against":0,"goal_difference":2},"points":3},
            {"team_id":"B","overall":{"played":1,"wins":0,"draws":0,"losses":1,"goals_for":0,"goals_against":2,"goal_difference":-2},"points":0}
        ]
    }


def official():
    return {
        "competition":"Test League","season":"2026/27","as_of_utc":"2026-11-25T00:00:00Z",
        "coverage_status":"OFFICIAL_STANDINGS_REGISTER_COMPLETE","team_count":2,
        "source_authority":"governing_body","source_publisher":"League",
        "source_url":"https://example.org/table","retrieved_at_utc":"2026-11-24T10:00:00Z",
        "payload_sha256":"a"*64,"retained_artifact_ref":"artifact:table:1",
        "evidence_refs":["official:table"],"reviewer_id":"reviewer",
        "reviewed_at_utc":"2026-11-24T11:00:00Z","review_status":"APPROVED",
        "rows":[
            {"team_id":"A","team_identity_status":"VERIFIED","played":1,"wins":1,"draws":0,"losses":0,"goals_for":2,"goals_against":0,"goal_difference":2,"points":3,"position":1},
            {"team_id":"B","team_identity_status":"VERIFIED","played":1,"wins":0,"draws":0,"losses":1,"goals_for":0,"goals_against":2,"goal_difference":-2,"points":0,"position":2}
        ]
    }


def test_exact_complete_official_snapshot_matches_reconstruction():
    result=compare_reconstruction_to_official_standings(reconstruction(),official())
    assert result["comparison_status"]=="EXACT_MATCH"
    assert len(result["field_comparisons"])==16
    assert result["unresolved_conflicts"]==[]
    assert result["canonical_standings_eligible"] is False
    schema=json.loads((Path(__file__).parents[1]/"contracts/official-standings-comparison.v1.schema.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator(schema,format_checker=jsonschema.FormatChecker()).validate(result)


def test_mismatch_is_machine_readable_and_does_not_promote():
    snapshot=official()
    snapshot["rows"][0]["points"]=4
    result=compare_reconstruction_to_official_standings(reconstruction(),snapshot)
    assert result["comparison_status"]=="CONFLICTS_FOUND"
    assert result["unresolved_conflicts"][0]["reason"]=="VALUE_MISMATCH"
    assert result["canonical_standings_eligible"] is False


def test_missing_official_asof_blocks_comparison():
    snapshot=official()
    snapshot["as_of_utc"]="2026-11-24T00:00:00Z"
    import pytest
    with pytest.raises(ValueError,match="must exactly match"):
        compare_reconstruction_to_official_standings(reconstruction(),snapshot)


def test_partial_or_unreviewed_official_table_is_blocked():
    snapshot=official()
    snapshot["coverage_status"]="PARTIAL"
    result=compare_reconstruction_to_official_standings(reconstruction(),snapshot)
    assert result["comparison_status"]=="BLOCKED_OFFICIAL_SNAPSHOT_EVIDENCE"
    assert "official_standings_register_not_complete" in result["blocked_reasons"]
    assert result["field_comparisons"]==[]


def test_unverified_team_identity_blocks_full_table_comparison():
    snapshot=official()
    snapshot["rows"][0]["team_identity_status"]="AMBIGUOUS"
    result=compare_reconstruction_to_official_standings(reconstruction(),snapshot)
    assert result["comparison_status"]=="BLOCKED_OFFICIAL_SNAPSHOT_EVIDENCE"
    assert "official_team_identity_unverified:A" in result["blocked_reasons"]
