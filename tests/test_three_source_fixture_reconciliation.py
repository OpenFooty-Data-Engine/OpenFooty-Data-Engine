from openfooty.three_source_fixture_reconciliation import normalize_team, reconcile


def row(source, **changes):
    value = {
        "competition_id": "eng-pl", "date": "2026-12-02",
        "home": "Chelsea FC", "away": "Crystal Palace AFC",
        "event_id": f"{source}-1", "clock": "19:30",
        "timezone": "", "lifecycle": "unknown",
    }
    return {**value, **changes}


def test_normalization_removes_only_common_club_designators():
    assert normalize_team("SC Freiburg") == "freiburg"
    assert normalize_team("AFC Ajax") == "ajax"
    assert normalize_team("Atlético de Madrid") == "atletico de madrid"


def test_three_source_match_remains_candidate_and_preserves_unknown_fields():
    report = reconcile(
        [row("of", clock="20:00", lifecycle="unknown")],
        [row("fd", timezone="UTC", lifecycle="TIMED")],
        [row("fc", timezone="DOCUMENTED_UTC_NOT_EMPIRICALLY_VERIFIED", lifecycle="scheduled")],
        {},
    )
    assert report["three_source_candidate_matches"] == 1
    candidate = report["candidate_pairs"][0]
    assert candidate["candidate_only"] is True
    assert candidate["openfootball_timezone"] is None
    assert candidate["openfootball_lifecycle"] == "unknown"
    assert report["interpretation"]["timezone_inferred"] is False
    assert report["interpretation"]["prediction_use_enabled"] is False


def test_reversed_home_away_pair_does_not_match():
    report = reconcile(
        [row("of")], [row("fd")],
        [row("fc", home="Crystal Palace AFC", away="Chelsea FC")], {},
    )
    assert report["three_source_candidate_matches"] == 0


def test_duplicate_candidate_keys_are_held_as_ambiguous():
    report = reconcile(
        [row("of")],
        [row("fd"), row("fd-duplicate", event_id="fd-duplicate")],
        [row("fc")], {},
    )
    assert report["three_source_candidate_matches"] == 0
    assert report["pairwise"]["football_charts_vs_football_data_org"]["ambiguous_left_records"] == 1


def test_competition_and_source_date_are_part_of_candidate_key():
    report = reconcile(
        [row("of")],
        [row("fd", date="2026-12-03")],
        [row("fc")], {},
    )
    assert report["three_source_candidate_matches"] == 0
