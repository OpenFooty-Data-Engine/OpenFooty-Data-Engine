import copy

import pytest

from openfooty.replicated_stratified_sample import (
    draw_replicated_stratified_sample,
    estimate_field_category_proportion,
)


def frame():
    return [
        {"event_id": f"a{i}", "stratum": "A"} for i in range(1, 6)
    ] + [
        {"event_id": "b1", "stratum": "B"},
        {"event_id": "c1", "stratum": "C"},
        {"event_id": "c2", "stratum": "C"},
        {"event_id": "c3", "stratum": "C"},
    ]


def test_direct_sampling_replicates_non_singletons_and_censuses_singleton():
    result = draw_replicated_stratified_sample(
        frame(), seed=17, sample_sizes={"A": 2, "C": 3}
    )
    by_stratum = result["allocation"]
    assert by_stratum == {
        "A": {"population": 5, "sample": 2},
        "B": {"population": 1, "sample": 1},
        "C": {"population": 3, "sample": 3},
    }
    assert result["sample_event_count"] == 6
    assert all(row["inclusion_probability"] == 2 / 5
               for row in result["sample"] if row["stratum"] == "A")
    assert all(row["design_weight"] == 2.5
               for row in result["sample"] if row["stratum"] == "A")
    assert sum(row["stratum"] == "B" for row in result["sample"]) == 1


def test_sampling_is_deterministic_and_does_not_mutate_frozen_frame():
    source = frame()
    before = copy.deepcopy(source)
    a = draw_replicated_stratified_sample(
        source, seed=99, sample_sizes={"A": 3, "C": 2}
    )
    b = draw_replicated_stratified_sample(
        source, seed=99, sample_sizes={"A": 3, "C": 2}
    )
    assert [x["event_id"] for x in a["sample"]] == [
        x["event_id"] for x in b["sample"]
    ]
    assert source == before


def test_rejects_one_fixture_in_non_singleton_stratum():
    with pytest.raises(ValueError, match=r"\[2, 5\]"):
        draw_replicated_stratified_sample(
            frame(), seed=1, sample_sizes={"A": 1, "C": 2}
        )


def test_rejects_missing_allocation_and_unknown_stratum():
    with pytest.raises(ValueError, match="Missing frozen sample size"):
        draw_replicated_stratified_sample(frame(), seed=1, sample_sizes={"A": 2})
    with pytest.raises(ValueError, match="unknown strata"):
        draw_replicated_stratified_sample(
            frame(), seed=1, sample_sizes={"A": 2, "C": 2, "Z": 2}
        )


def test_rejects_duplicate_fixture_ids():
    bad = frame() + [{"event_id": "a1", "stratum": "A"}]
    with pytest.raises(ValueError, match="Duplicate event_id"):
        draw_replicated_stratified_sample(
            bad, seed=1, sample_sizes={"A": 2, "C": 2}
        )


def test_rejects_null_and_whitespace_fixture_identifiers():
    for bad_row in (
        {"event_id": None, "stratum": "A"},
        {"event_id": "x", "stratum": None},
        {"event_id": "   ", "stratum": "A"},
        {"event_id": "x", "stratum": "   "},
    ):
        with pytest.raises(ValueError):
            draw_replicated_stratified_sample(
                [bad_row], seed=1, sample_sizes={}
            )


def test_field_estimate_requires_complete_sample_verification():
    design = draw_replicated_stratified_sample(
        frame(), seed=7, sample_sizes={"A": 3, "C": 2}
    )
    partial = {row["event_id"]: "MATCH" for row in design["sample"][:-1]}
    result = estimate_field_category_proportion(
        design, partial, category="MATCH"
    )
    assert result["status"] == "NOT_ESTIMABLE_INCOMPLETE_VERIFICATION"
    assert result["estimate"] is None
    assert result["confidence_interval_95"] is None


def test_field_estimate_uses_stratified_fpc_and_singleton_census():
    design = draw_replicated_stratified_sample(
        frame(), seed=7, sample_sizes={"A": 3, "C": 2}
    )
    outcomes = {row["event_id"]: "MATCH" for row in design["sample"]}
    result = estimate_field_category_proportion(
        design, outcomes, category="MATCH"
    )
    assert result["status"] == "ESTIMABLE"
    assert result["estimate"] == pytest.approx(1.0)
    assert result["variance"] == pytest.approx(0.0)
    assert result["confidence_interval_95"] is None
    assert result["confidence_interval_status"] == "NOT_REPORTED_SMALL_SAMPLE_OR_ZERO_ESTIMATED_VARIANCE"


def test_nontrivial_field_variance_is_finite_and_bounded():
    design = draw_replicated_stratified_sample(
        frame(), seed=2, sample_sizes={"A": 3, "C": 2}
    )
    outcomes = {
        row["event_id"]: ("MATCH" if row["event_id"] in {"a1", "a2", "c1", "b1"} else "MISMATCH")
        for row in design["sample"]
    }
    result = estimate_field_category_proportion(
        design, outcomes, category="MATCH"
    )
    assert result["status"] == "ESTIMABLE"
    assert result["variance"] >= 0
    assert result["confidence_interval_95"] is None
    assert result["confidence_interval_status"] == "NOT_REPORTED_SMALL_SAMPLE_OR_ZERO_ESTIMATED_VARIANCE"
