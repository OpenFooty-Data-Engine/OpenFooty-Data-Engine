import json
from pathlib import Path

import jsonschema

from openfooty.layer6_standings_reconstruction import reconstruct_standings_asof


def provenance(retrieved="2026-11-24T10:00:00Z", updated=None):
    value = {"source_id":"provider-a","source_record_id":"row-1","record_sha256":"a"*64,"source_url":"https://example.org/result/1","retrieved_at_utc":retrieved,"validation_status":"VERIFIED"}
    if updated:
        value["source_updated_at_utc"] = updated
    return [value]


def match(fixture_id, home="A", away="B", home_goals=2, away_goals=1, **overrides):
    row = {"fixture_id":fixture_id,"competition":"Test League","season":"2026/27","fixture_status":"finished","result_status":"final","home_team_id":home,"away_team_id":away,"kickoff_at_utc":"2026-11-20T15:00:00Z","result_published_at_utc":"2026-11-20T17:00:00Z","home_goals":home_goals,"away_goals":away_goals,"source_provenance":provenance()}
    row.update(overrides)
    return row


def teams():
    return [{"team_id":"A","team_name":"Alpha"},{"team_id":"B","team_name":"Beta"},{"team_id":"C","team_name":"Gamma"}]


def build(matches, **kwargs):
    return reconstruct_standings_asof(teams(),matches,competition="Test League",season="2026/27",as_of_utc="2026-11-25T00:00:00Z",knowledge_cutoff_utc="2026-11-25T00:00:00Z",**kwargs)


def test_reconstructs_overall_home_away_and_clean_sheet_metrics():
    result=build([match("f1","A","B",2,0),match("f2","B","C",1,1),match("f3","C","A",0,3)])
    rows={row["team_id"]:row for row in result["rows"]}
    assert rows["A"]["overall"]["played"]==2
    assert rows["A"]["overall"]["wins"]==2
    assert rows["A"]["overall"]["goals_for"]==5
    assert rows["A"]["overall"]["clean_sheets"]==2
    assert rows["A"]["home"]["played"]==1 and rows["A"]["away"]["played"]==1
    assert rows["B"]["overall"]["draws"]==1
    assert result["canonical_standings_eligible"] is False


def test_accepts_any_number_of_fixtures_without_a_count_gate():
    result=build([match(f"f-{i}") for i in range(137)])
    assert len(result["included_fixture_ids"])==137
    assert result["excluded_fixtures"]==[]


def test_missing_rule_evidence_does_not_assume_three_one_zero():
    result=build([match("f1")])
    assert result["rows"][0]["points_before_deductions"] is None
    assert result["points_system_status"]=="UNVERIFIED"


def test_verified_points_system_and_complete_event_register_produce_points():
    result=build(
        [match("f1")],
        points_system={"status":"OFFICIAL_RULE_VERIFIED","evidence_ref":"official:rules:1","win":3,"draw":1,"loss":0},
        event_coverage_status="OFFICIAL_REGISTER_COMPLETE",
        event_coverage_evidence={
            "competition":"Test League","season":"2026/27","coverage_status":"OFFICIAL_REGISTER_COMPLETE",
            "coverage_as_of_utc":"2026-11-25T00:00:00Z","source_authority":"governing_body",
            "source_publisher":"League","source_url":"https://example.org/register",
            "retrieved_at_utc":"2026-11-24T10:00:00Z","payload_sha256":"b"*64,
            "retained_artifact_ref":"artifact:1","evidence_refs":["official:register"],
            "reviewer_id":"reviewer","reviewed_at_utc":"2026-11-24T11:00:00Z","review_status":"APPROVED"
        },
        result_coverage_status="OFFICIAL_RESULT_REGISTER_COMPLETE",
        result_coverage_evidence={
            "competition":"Test League","season":"2026/27","coverage_status":"OFFICIAL_RESULT_REGISTER_COMPLETE",
            "coverage_as_of_utc":"2026-11-25T00:00:00Z","source_authority":"governing_body",
            "source_publisher":"League","source_url":"https://example.org/results",
            "retrieved_at_utc":"2026-11-24T10:00:00Z","payload_sha256":"c"*64,
            "retained_artifact_ref":"results-artifact:1","evidence_refs":["official:results"],
            "reviewer_id":"reviewer","reviewed_at_utc":"2026-11-24T11:00:00Z","review_status":"APPROVED"
        }
    )
    row=next(item for item in result["rows"] if item["team_id"]=="A")
    assert row["points_before_deductions"]==3 and row["points"]==3
    assert result["model_feature_eligible"] is False
    assert result["reconciliation_status"]=="RESULTS_AND_POINTS_RECONCILED"
    assert row["opponent_strength"]["method"]=="MEAN_OPPONENT_POINTS_PER_MATCH"
    assert row["opponent_strength"]["mean_opponent_points_per_match"]==0.0
    assert result["opponent_strength_status"]=="PARTIAL_INSUFFICIENT_OPPONENT_HISTORY"
    schema=json.loads((Path(__file__).parents[1]/"contracts/standings-reconstruction.v1.schema.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator(schema,format_checker=jsonschema.FormatChecker()).validate(result)
def test_future_unverified_and_live_results_are_excluded():
    result=build([match("future",kickoff_at_utc="2026-11-26T15:00:00Z"),match("unverified",source_provenance=[]),match("live",fixture_status="live")])
    assert {item["reason"] for item in result["excluded_fixtures"]}=={"kickoff_not_before_as_of","result_provenance_unverified_or_out_of_time","fixture_not_final"}


def test_duplicate_fixture_id_is_not_double_counted():
    result=build([match("same"),match("same")])
    assert result["rows"][0]["overall"]["played"]==1
    assert result["excluded_fixtures"]==[{"fixture_id":"same","reason":"duplicate_fixture_id"}]


def test_source_update_after_asof_is_excluded():
    result=build([match("late",source_provenance=provenance(updated="2026-11-26T00:00:00Z"))])
    assert result["excluded_fixtures"][0]["reason"]=="result_provenance_unverified_or_out_of_time"


def test_post_cutoff_publication_is_excluded():
    result=build([match("late",result_published_at_utc="2026-11-26T00:00:00Z")])
    assert result["excluded_fixtures"][0]["reason"]=="result_not_published_by_as_of"


def test_knowledge_cutoff_cannot_precede_standings_cutoff():
    import pytest
    with pytest.raises(ValueError,match="cannot precede"):
        reconstruct_standings_asof(teams(),[],competition="Test League",season="2026/27",as_of_utc="2026-11-25T00:00:00Z",knowledge_cutoff_utc="2026-11-24T00:00:00Z")



def test_complete_result_register_requires_exact_coverage_evidence():
    import pytest
    with pytest.raises(ValueError, match="requires official coverage evidence"):
        build([], result_coverage_status="OFFICIAL_RESULT_REGISTER_COMPLETE")


def test_empty_team_registry_is_rejected():
    import pytest
    with pytest.raises(ValueError, match="at least one competition team"):
        reconstruct_standings_asof([], [], competition="Test League", season="2026/27", as_of_utc="2026-11-25T00:00:00Z", knowledge_cutoff_utc="2026-11-25T00:00:00Z")
