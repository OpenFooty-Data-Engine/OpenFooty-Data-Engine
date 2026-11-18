import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.audit_fjelstul_residual_identities import build_report


def test_aggregate_report_excludes_rows_and_reconciles_causes():
    matches = [
        {"season": "2020", "home_team_name": "No Alias", "away_team_name": "Known Club", "home_team_score": "1", "away_team_score": "0"},
        {"season": "", "home_team_name": "No Alias", "away_team_name": "Known Club", "home_team_score": "2", "away_team_score": "0"},
    ]
    sean = []
    aliases = [{"Name": "Known Club", "Team": "Known Club", "StartDate": "2000", "EndDate": ""}]
    report = build_report(matches, sean, aliases, {"fixture": "test"})
    assert report["denominators"]["fjelstul_match_rows_examined"] == 2
    assert report["denominators"]["unresolved_team_side_occurrences"] == 3
    assert report["unresolved_occurrence_counts_by_primary_cause"]["missing_alias"] == 1
    assert report["unresolved_occurrence_counts_by_primary_cause"]["season_evidence_missing"] == 2
    assert report["raw_match_rows_written"] is False
    assert report["team_names_written"] is False
    assert report["scores_written"] is False


def test_unique_sean_key_is_bridge_but_duplicate_key_is_not():
    match = {"season": "2020", "home_team_name": "A", "away_team_name": "B", "home_team_score": "1", "away_team_score": "0"}
    unique = build_report([match], [{"Season": "2020", "HomeTeam": "A", "AwayTeam": "B", "hGoal": "1", "aGoal": "0"}], [], {})
    duplicate = build_report([match], [
        {"Season": "2020", "HomeTeam": "A", "AwayTeam": "B", "hGoal": "1", "aGoal": "0"},
        {"Season": "2020", "HomeTeam": "A", "AwayTeam": "B", "hGoal": "1", "aGoal": "0"},
    ], [], {})
    assert unique["denominators"]["unique_season_ordered_team_identity_candidates"] == 1
    assert unique["denominators"]["unresolved_team_side_occurrences"] == 0
    assert duplicate["denominators"]["ambiguous_identity_candidate_rows"] == 1
    assert duplicate["denominators"]["unresolved_team_side_occurrences"] == 2


def test_score_disagreement_is_not_misclassified_as_unresolved_identity():
    match = {"season": "2020", "home_team_name": "A", "away_team_name": "B", "home_team_score": "2", "away_team_score": "0"}
    sean = [{"Season": "2020", "HomeTeam": "A", "AwayTeam": "B", "hGoal": "1", "aGoal": "0", "Date": "2020-01-01"}]
    report = build_report([match], sean, [], {})
    assert report["denominators"]["unique_season_ordered_team_identity_candidates"] == 1
    assert report["denominators"]["score_disagreements_on_unique_identity_candidates"] == 1
    assert report["denominators"]["unresolved_team_side_occurrences"] == 0
