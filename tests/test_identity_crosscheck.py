from __future__ import annotations

from openfooty.identity_crosscheck import build_crosscheck_report, normalize_value


def _evidence(source: str, family: str, value: str, *, independence: str = "unknown",
              context: str = "same_event") -> dict:
    return {
        "source_id": source,
        "source_family_id": family,
        "url": f"https://{source}.example/match/1",
        "independence_status": independence,
        "retrieved_at_utc": "2026-11-22T10:00:00Z",
        "observed_value": value,
        "event_context": {"status": context},
    }


def _inputs(evidence_a: dict, evidence_b: dict, *, field: str = "home_team"):
    manifest = {
        "sample": [{
            "event_id": "fixture-1",
            "home_team_name": "Alpha FC",
            "away_team_name": "Beta FC",
            "unique_tournament_name": "Premier League",
            "kickoff_utc": "2026-11-22T15:00:00Z",
            "country_alpha2": "GB",
        }]
    }
    fields = {
        name: {"outcome": "not_checked", "evidence": []}
        for name in ("home_team", "away_team", "competition", "country", "kickoff_utc", "status")
    }
    fields[field] = {"outcome": "match", "evidence": [evidence_a, evidence_b]}
    return manifest, [{"event_id": "fixture-1", "field_results": fields}]


def test_normalization_is_unicode_aware_and_does_not_mutate_original():
    original = "Bayern München"
    assert normalize_value(original) == "bayern munchen"
    assert original == "Bayern München"


def test_distinct_unknown_families_are_candidates_not_auto_verified():
    manifest, records = _inputs(
        _evidence("publisher-a", "family-a", "Alpha FC"),
        _evidence("publisher-b", "family-b", "Alpha FC"),
    )
    report = build_crosscheck_report(
        manifest, records, generated_at_utc="2026-11-22T12:00:00Z"
    )
    pair = report["pairs"][0]
    assert report["source_family_pair_count"] == 1
    assert pair["independence_status"] == "unknown"
    assert pair["agreements"] == 1
    assert pair["review_required"] is True
    assert pair["promotion_permitted"] is False
    assert report["automatic_identity_promotions"] == 0
    assert report["canonical_ingestion"] is False
    assert report["training_use_authorized"] is True
    assert report["prediction_use_authorized"] is True


def test_only_explicitly_verified_distinct_families_receive_independence_credit():
    manifest, records = _inputs(
        _evidence("publisher-a", "family-a", "Alpha FC", independence="verified_independent"),
        _evidence("publisher-b", "family-b", "Alpha FC", independence="verified_independent"),
    )
    report = build_crosscheck_report(manifest, records)
    assert report["verified_independent_pair_count"] == 1
    assert report["pairs"][0]["independence_status"] == "verified_independent"


def test_same_family_never_counts_as_independent_even_with_two_source_ids():
    manifest, records = _inputs(
        _evidence("publisher-a", "shared-family", "Alpha FC", independence="verified_independent"),
        _evidence("publisher-b", "shared-family", "Alpha FC", independence="verified_independent"),
    )
    report = build_crosscheck_report(manifest, records)
    assert report["source_family_pair_count"] == 0
    assert report["verified_independent_pair_count"] == 0


def test_documented_shared_upstream_groups_different_publishers_as_one_lineage():
    left = _evidence("fcnantes", "unresolved:fcnantes", "LFP moved the match")
    right = _evidence("gf38", "unresolved:gf38", "LFP officialised the move")
    for item in (left, right):
        item.update({
            "upstream_family_id": "lfp-official",
            "upstream_lineage_status": "documented_shared_upstream",
            "upstream_lineage_basis_url": "https://www.lfp.fr/article/fc-nantes-grenoble-foot-38-decale-au-lundi-23-novembre-a-20-h-45",
        })
    manifest, records = _inputs(left, right, field="kickoff_utc")
    report = build_crosscheck_report(manifest, records)
    assert report["source_family_pair_count"] == 0
    assert report["verified_independent_pair_count"] == 0


def test_ineligible_event_context_is_excluded():
    manifest, records = _inputs(
        _evidence("publisher-a", "family-a", "Alpha FC", context="same_event"),
        _evidence("publisher-b", "family-b", "Alpha FC", context="insufficient_context"),
    )
    report = build_crosscheck_report(manifest, records)
    assert report["source_family_pair_count"] == 0
    assert report["eligible_event_context_observations"] == 1
    assert report["ineligible_or_unassessed_observations"] == 1


def test_name_variants_are_reviewed_without_being_mislabeled_as_conflicts():
    manifest, records = _inputs(
        _evidence("publisher-a", "family-a", "Alpha FC"),
        _evidence("publisher-b", "family-b", "Alpha United"),
    )
    report = build_crosscheck_report(manifest, records)
    assert report["pairs"][0]["conflicts"] == 0
    assert report["pairs"][0]["name_variants_requiring_review"] == 1
    assert report["pairs"][0]["promotion_permitted"] is False


def test_country_name_variants_are_reviewed_without_forcing_a_conflict():
    manifest, records = _inputs(
        _evidence("publisher-a", "family-a", "England"),
        _evidence("publisher-b", "family-b", "United Kingdom"),
        field="country",
    )
    report = build_crosscheck_report(manifest, records)
    assert report["pairs"][0]["conflicts"] == 0
    assert report["pairs"][0]["name_variants_requiring_review"] == 1


def test_controlled_status_disagreement_is_reported_but_narrative_is_not_comparable():
    manifest, records = _inputs(
        _evidence("publisher-a", "family-a", "postponed"),
        _evidence("publisher-b", "family-b", "completed"),
        field="status",
    )
    report = build_crosscheck_report(manifest, records)
    assert report["pairs"][0]["conflicts"] == 1

    manifest, records = _inputs(
        _evidence("publisher-a", "family-a", "Pre-match preview published today"),
        _evidence("publisher-b", "family-b", "Fixture listed in upcoming matches"),
        field="status",
    )
    report = build_crosscheck_report(manifest, records)
    assert report["pairs"][0]["conflicts"] == 0
    assert report["pairs"][0]["field_comparison_count"] == 0


def test_kickoff_comparison_normalizes_utc_offsets_and_flags_near_matches():
    manifest, records = _inputs(
        _evidence("publisher-a", "family-a", "2026-11-22T15:00:00Z"),
        _evidence("publisher-b", "family-b", "2026-11-22T16:00:00+01:00"),
        field="kickoff_utc",
    )
    report = build_crosscheck_report(manifest, records)
    assert report["pairs"][0]["agreements"] == 1

    manifest, records = _inputs(
        _evidence("publisher-a", "family-a", "2026-11-22T15:00:00Z"),
        _evidence("publisher-b", "family-b", "2026-11-22T15:30:00Z"),
        field="kickoff_utc",
    )
    report = build_crosscheck_report(manifest, records)
    assert report["pairs"][0]["near_matches_requiring_review"] == 1

    manifest, records = _inputs(
        _evidence("publisher-a", "family-a", "Friday 20 November 2026, 22:15 Argentina local time (UTC-03:00)"),
        _evidence("publisher-b", "family-b", "Saturday 21 November 2026, 12:15 PM AEDT"),
        field="kickoff_utc",
    )
    report = build_crosscheck_report(manifest, records)
    assert report["pairs"][0]["agreements"] == 1


def test_records_must_cover_exact_sample_and_reject_duplicate_ids():
    manifest, records = _inputs(
        _evidence("publisher-a", "family-a", "Alpha FC"),
        _evidence("publisher-b", "family-b", "Alpha FC"),
    )
    try:
        build_crosscheck_report(manifest, [])
    except ValueError as exc:
        assert "exact manifest sample" in str(exc)
    else:
        raise AssertionError("Expected incomplete sample to be rejected")

    manifest["sample"].append(dict(manifest["sample"][0]))
    try:
        build_crosscheck_report(manifest, records)
    except ValueError as exc:
        assert "missing or duplicate event IDs" in str(exc)
    else:
        raise AssertionError("Expected duplicate manifest IDs to be rejected")
