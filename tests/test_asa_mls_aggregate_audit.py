from datetime import date
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.audit_asa_mls_aggregates import ambiguity_date_relation, build_aggregate, classify_ambiguous


def row(day, score=(1, 0), home_raw="Club A", away_raw="Club B"):
    return {"date": date.fromisoformat(day), "home": "club a", "away": "club b", "score": score, "home_raw": home_raw, "away_raw": away_raw}


def test_ambiguity_classification():
    assert classify_ambiguous([row("2020-01-01"), row("2020-01-01")], date(2020, 1, 1)) == "duplicate_source_rows"
    assert classify_ambiguous([row("2020-01-01"), row("2020-01-02", home_raw="Club-A")], date(2020, 1, 1)) == "team_name_normalization_collision"
    assert classify_ambiguous([row("2020-01-01"), row("2020-01-01", score=(2, 0))], date(2020, 1, 1)) == "repeated_same_day_pairings"
    assert classify_ambiguous([row("2020-01-02"), row("2020-01-03", score=(2, 0))], date(2020, 1, 1)) == "other_or_unknown"
    assert ambiguity_date_relation([row("2020-01-02"), row("2020-01-05")], date(2020, 1, 1)) == "adjacent_calendar_day_timezone_candidate"
    assert classify_ambiguous([row("2020-01-05"), row("2020-01-08", score=(2, 0))], date(2020, 1, 1)) == "season_date_mismatch"
    assert classify_ambiguous([row("2020-01-02"), row("2020-01-03", score=(2, 0))], None) == "other_or_unknown"


def test_aggregate_conflict_group_and_privacy_invariants():
    asa = [{"date_time_utc": "2020-01-01T12:00:00Z", "home_team_id": 1, "away_team_id": 2, "home_score": 2, "away_score": 1}]
    provenance = {"team_names": {"1": "club a", "2": "club b"}, "public_provenance": {"asa_response_sha256": "fixture-hash"}}
    report = build_aggregate(asa, [row("2020-01-01")], provenance)
    assert report["denominators"]["score_conflicts"] == 1
    assert report["denominators"]["unique_identity_matches"] == 1
    assert report["ambiguity_classification_total"] == 0
    assert report["raw_match_rows_written"] is False
    assert report["individual_match_identifiers_written"] is False
    assert report["score_conflict_aggregate_groups"][0]["conflict_count"] == 1


def test_empty_inputs_have_explicit_zero_safe_schema():
    report = build_aggregate([], [], {"team_names": {}, "public_provenance": {}})
    assert report["denominators"]["asa_rows_in_reference_years"] == 0
    assert report["results"]["exact_score_agreement_rate_among_unique_matches"] is None
    assert report["score_conflict_aggregate_groups"] == []
    assert report["ambiguity_classification_total"] == 0
