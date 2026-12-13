import json
from pathlib import Path

import jsonschema

from openfooty.layer6_table_ranking import rank_standings_asof


def base_reconstruction():
    return {
        "competition":"Bundesliga","season":"2026/27",
        "as_of_utc":"2026-11-25T00:00:00Z","knowledge_cutoff_utc":"2026-11-25T00:00:00Z",
        "reconciliation_status":"RESULTS_AND_POINTS_RECONCILED","excluded_fixtures":[],
        "points_system_status":"OFFICIAL_RULE_VERIFIED","result_coverage_status":"OFFICIAL_RESULT_REGISTER_COMPLETE","event_coverage_status":"OFFICIAL_REGISTER_COMPLETE",
        "included_fixture_ids":["f1","f2"],
        "points_system":{"win":3,"draw":1,"loss":0,"evidence_ref":"rules:points"},
        "rows":[
            {"team_id":"A","points":3,"overall":{"goal_difference":0,"goals_for":3},"away":{"goals_for":1}},
            {"team_id":"B","points":3,"overall":{"goal_difference":0,"goals_for":3},"away":{"goals_for":0}}
        ]
    }


def matches():
    return [
        {"fixture_id":"f1","competition":"Bundesliga","season":"2026/27","fixture_status":"finished","result_status":"final","home_team_id":"A","away_team_id":"B","kickoff_at_utc":"2026-10-01T15:00:00Z","result_published_at_utc":"2026-10-01T17:00:00Z","home_goals":2,"away_goals":0,"source_provenance":[{"source_id":"p","source_record_id":"f1","record_sha256":"a"*64,"source_url":"https://example.org/f1","retrieved_at_utc":"2026-10-02T00:00:00Z","validation_status":"VERIFIED"}]},
        {"fixture_id":"f2","competition":"Bundesliga","season":"2026/27","fixture_status":"finished","result_status":"final","home_team_id":"B","away_team_id":"A","kickoff_at_utc":"2026-10-08T15:00:00Z","result_published_at_utc":"2026-10-08T17:00:00Z","home_goals":3,"away_goals":1,"source_provenance":[{"source_id":"p","source_record_id":"f2","record_sha256":"b"*64,"source_url":"https://example.org/f2","retrieved_at_utc":"2026-10-09T00:00:00Z","validation_status":"VERIFIED"}]}
    ]


def rule_evidence():
    return {
        "rule_id":"DFL_2026_27","status":"OFFICIAL_RULE_VERIFIED",
        "source_authority":"governing_body","source_publisher":"DFL",
        "source_url":"https://example.org/rules","official_published_at_utc":"2026-08-01T00:00:00Z",
        "effective_from_utc":"2026-08-01T00:00:00Z","retrieved_at_utc":"2026-08-02T00:00:00Z",
        "reviewed_at_utc":"2026-08-03T00:00:00Z","payload_sha256":"a"*64,
        "retained_artifact_ref":"artifact:rules","reviewer_id":"reviewer",
        "review_status":"APPROVED","evidence_ref":"official:dfl:2026/27",
        "classification_stage":"ongoing_season"
    }


def test_dfl_two_club_tie_uses_direct_away_goals_when_required():
    result=rank_standings_asof(base_reconstruction(),matches(),ranking_rules=rule_evidence())
    rows={row["team_id"]:row for row in result["rows"]}
    assert result["ranking_status"]=="RANKED"
    assert rows["A"]["table_position"]==1
    assert rows["B"]["table_position"]==2
    assert rows["A"]["tie_break_status"]=="ORDERED_BY_DFL_DIRECT_COMPARISON_CRITERIA"
    assert result["canonical_standings_eligible"] is False
    schema=json.loads((Path(__file__).parents[1]/"contracts/table-ranking.v1.schema.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator(schema,format_checker=jsonschema.FormatChecker()).validate(result)


def test_missing_official_rule_evidence_blocks_ranking():
    result=rank_standings_asof(base_reconstruction(),matches(),ranking_rules=None)
    assert result["ranking_status"]=="BLOCKED_RULE_EVIDENCE_OR_INPUT"
    assert result["rows"]==[]
    assert "official_rule_evidence_missing" in result["blocked_reasons"]
    schema=json.loads((Path(__file__).parents[1]/"contracts/table-ranking.v1.schema.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator(schema,format_checker=jsonschema.FormatChecker()).validate(result)


def test_unsupported_competition_scope_blocks_ranking():
    reconstruction=base_reconstruction()
    reconstruction["competition"]="Premier League"
    result=rank_standings_asof(reconstruction,matches(),ranking_rules=rule_evidence())
    assert result["ranking_status"]=="BLOCKED_RULE_EVIDENCE_OR_INPUT"
    assert "unsupported_competition_or_season_rule_scope" in result["blocked_reasons"]


def test_unresolved_multi_club_tie_keeps_position_null_and_range():
    reconstruction=base_reconstruction()
    reconstruction["rows"].append({"team_id":"C","points":3,"overall":{"goal_difference":0,"goals_scored":3},"away":{"goals_for":0}})
    reconstruction["included_fixture_ids"]=[]
    result=rank_standings_asof(reconstruction,[],ranking_rules=rule_evidence())
    assert result["ranking_status"]=="RANKED_WITH_UNRESOLVED_TIES"
    assert all(row["table_position"] is None for row in result["rows"])
    assert all(row["position_range_start"]==1 and row["position_range_end"]==3 for row in result["rows"])
    schema=json.loads((Path(__file__).parents[1]/"contracts/table-ranking.v1.schema.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator(schema,format_checker=jsonschema.FormatChecker()).validate(result)



def test_dfl_equal_all_criteria_preserves_shared_position():
    fixtures = matches()
    fixtures[0]["home_goals"], fixtures[0]["away_goals"] = 1, 0
    fixtures[1]["home_goals"], fixtures[1]["away_goals"] = 1, 0
    reconstruction = base_reconstruction()
    reconstruction["rows"][0]["overall"] = {"goal_difference": 0, "goals_for": 1}
    reconstruction["rows"][0]["away"] = {"goals_for": 0}
    reconstruction["rows"][1]["overall"] = {"goal_difference": 0, "goals_for": 1}
    reconstruction["rows"][1]["away"] = {"goals_for": 0}
    result = rank_standings_asof(reconstruction, fixtures, ranking_rules=rule_evidence())
    assert result["ranking_status"] == "RANKED"
    assert {row["table_position"] for row in result["rows"]} == {1}
    assert all(row["tie_break_status"] == "SHARED_TABLE_POSITION_ALL_IN_SEASON_CRITERIA_EXHAUSTED" for row in result["rows"])


def test_boolean_points_and_duplicate_fixture_ids_fail_closed():
    reconstruction = base_reconstruction()
    reconstruction["rows"][0]["points"] = True
    result = rank_standings_asof(reconstruction, matches(), ranking_rules=rule_evidence())
    assert result["ranking_status"] == "BLOCKED_RULE_EVIDENCE_OR_INPUT"
    assert "reconstructed_team_identity_or_points_invalid" in result["blocked_reasons"]

    reconstruction = base_reconstruction()
    reconstruction["included_fixture_ids"] = ["f1", "f1"]
    result = rank_standings_asof(reconstruction, matches(), ranking_rules=rule_evidence())
    assert result["ranking_status"] == "BLOCKED_RULE_EVIDENCE_OR_INPUT"
    assert "ranking_matches_do_not_match_reconstruction_fixture_set" in result["blocked_reasons"]
