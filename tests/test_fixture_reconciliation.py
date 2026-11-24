import pytest

from openfooty.fixture_reconciliation import reconcile_fixture_sets


def fixture(
    source_id,
    record_id,
    *,
    kickoff="2026-11-22T15:00:00Z",
    home="club-a",
    away="club-b",
    competition="league-a",
    season="2026/27",
):
    return {
        "competition_key": competition,
        "season": season,
        "home_team_key": home,
        "away_team_key": away,
        "home_team_name": home,
        "away_team_name": away,
        "kickoff_utc": kickoff,
        "status": "scheduled",
        "source_id": source_id,
        "source_record_id": record_id,
        "source_url": f"https://{source_id}.example/fixtures/{record_id}",
        "retrieved_at_utc": "2026-11-22T12:00:00Z",
    }


def test_equal_utc_instants_match_even_when_offsets_differ():
    left = [fixture("source-a", "1", kickoff="2026-11-22T15:00:00Z")]
    right = [fixture("source-b", "9", kickoff="2026-11-22T18:00:00+03:00")]

    report = reconcile_fixture_sets(left, right)

    assert report["status_counts"]["MATCH"] == 1
    assert report["cases"][0]["status"] == "MATCH"


def test_different_kickoff_instants_are_conflicts_not_reschedules():
    left = [fixture("source-a", "1")]
    right = [fixture("source-b", "9", kickoff="2026-11-23T15:00:00Z")]

    report = reconcile_fixture_sets(left, right)

    assert report["cases"][0]["status"] == "KICKOFF_CONFLICT"
    assert report["cases"][0]["reason"] == "timezone_aware_kickoff_instants_differ"
    assert report["cases"][0]["left"]["kickoff_utc"] == "2026-11-22T15:00:00Z"
    assert report["cases"][0]["right"]["kickoff_utc"] == "2026-11-23T15:00:00Z"


def test_duplicate_ordered_pairing_is_held_not_arbitrarily_matched():
    left = [fixture("source-a", "1"), fixture("source-a", "2")]
    right = [fixture("source-b", "9")]

    report = reconcile_fixture_sets(left, right)

    assert report["cases"][0]["status"] == "AMBIGUOUS_DUPLICATE_PAIRING"
    assert len(report["cases"][0]["left"]) == 2
    assert len(report["cases"][0]["right"]) == 1


def test_missing_fixture_is_reported_as_source_only():
    report = reconcile_fixture_sets(
        [fixture("source-a", "1")],
        [fixture("source-b", "9", home="club-c", away="club-d")],
    )

    assert report["status_counts"]["SOURCE_ONLY"] == 2
    assert {case["present_in"] for case in report["cases"]} == {"left", "right"}


def test_reversed_home_away_order_is_not_the_same_fixture():
    report = reconcile_fixture_sets(
        [fixture("source-a", "1")],
        [fixture("source-b", "9", home="club-b", away="club-a")],
    )

    assert report["status_counts"]["SOURCE_ONLY"] == 2


def test_missing_or_naive_kickoff_is_unverifiable():
    left = [fixture("source-a", "1")]
    right = [fixture("source-b", "9", kickoff="2026-11-22T15:00:00")]

    report = reconcile_fixture_sets(left, right)

    assert report["cases"][0]["status"] == "KICKOFF_UNVERIFIABLE"


def test_missing_required_provenance_is_rejected():
    row = fixture("source-a", "1")
    del row["source_url"]

    with pytest.raises(ValueError, match="source_url"):
        reconcile_fixture_sets([row], [fixture("source-b", "9")])


def test_self_fixture_is_rejected():
    row = fixture("source-a", "1", home="club-a", away="club-a")

    with pytest.raises(ValueError, match="identical home and away"):
        reconcile_fixture_sets([row], [fixture("source-b", "9")])


def test_explicit_identity_keys_allow_only_caller_asserted_alias_mapping():
    left = [fixture("source-a", "1", home="canonical-a")]
    right = [fixture("source-b", "9", home="canonical-a", away="club-b")]

    report = reconcile_fixture_sets(left, right)

    assert report["cases"][0]["status"] == "MATCH"


def test_report_never_authorizes_canonical_or_prediction_use():
    report = reconcile_fixture_sets(
        [fixture("source-a", "1")],
        [fixture("source-b", "9")],
    )

    assert report["canonical_promotion_authorized"] is False
    assert report["prediction_use_authorized"] is True
    assert report["training_use_authorized"] is True


def test_source_labels_must_be_distinct():
    with pytest.raises(ValueError, match="non-empty and distinct"):
        reconcile_fixture_sets(
            [fixture("source-a", "1")],
            [fixture("source-b", "9")],
            left_source_label="same",
            right_source_label="same",
        )


def test_missing_source_record_id_is_allowed_with_stable_record_evidence():
    left = fixture("openfootball", "unused", kickoff=None)
    del left["source_record_id"]
    left["fixture_id"] = "openfootball:fixture:stable-generated-key"
    left["record_hash"] = "a" * 64

    report = reconcile_fixture_sets(
        [left],
        [fixture("openligadb", "86528")],
    )

    case = report["cases"][0]
    assert case["status"] == "KICKOFF_UNVERIFIABLE"
    assert case["left"]["source_record_id"] is None
    assert case["left"]["source_record_id_kind"] == "not_provided_by_source"
    assert case["left"]["fixture_id"] == "openfootball:fixture:stable-generated-key"
    assert case["left"]["record_hash"] == "a" * 64


def test_missing_source_record_id_without_stable_reference_is_rejected():
    row = fixture("openfootball", "unused")
    del row["source_record_id"]

    with pytest.raises(ValueError, match="source_record_id or a stable record_hash/fixture_id"):
        reconcile_fixture_sets([row], [fixture("openligadb", "86528")])


def test_non_string_source_record_id_is_rejected():
    row = fixture("openfootball", "unused")
    row["source_record_id"] = 123
    row["fixture_id"] = "openfootball:fixture:stable-generated-key"

    with pytest.raises(ValueError, match="source_record_id must be a string or null"):
        reconcile_fixture_sets([row], [fixture("openligadb", "86528")])


def test_reconciliation_does_not_mutate_input_rows_when_defaulting_id_kind():
    left = fixture("source-a", "1")
    right = fixture("source-b", "9")
    original_left = dict(left)
    original_right = dict(right)

    reconcile_fixture_sets([left], [right])

    assert left == original_left
    assert right == original_right
