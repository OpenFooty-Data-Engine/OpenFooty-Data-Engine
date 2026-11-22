import pytest
from openfooty.fixture_verification import build_verification_summary, validate_records


def manifest():
    return {
        "source_id": "sportsapipro",
        "requested_date_utc": "2026-11-21",
        "frame_sha256": "abc",
        "sample": [
            {"event_id": "1", "design_weight": 2, "stratum": {"country": "KE", "status": "notstarted"}, "stratum_event_count": 20, "stratum_competition_count": 5},
            {"event_id": "2", "design_weight": 3, "stratum": {"country": "UG", "status": "postponed"}, "stratum_event_count": 10, "stratum_competition_count": 3},
        ],
    }


def evidence(family="official-league", independence="verified_independent", url="https://example.org/fixture"):
    return {
        "source_id": f"publisher-{family}",
        "source_family_id": family,
        "url": url,
        "independence_status": independence,
        "retrieved_at_utc": "2026-11-20T20:00:00Z",
        "observed_value": "Published fixture field value",
        **(
            {
                "independence_basis": "Source publisher operates its own competition schedule.",
                "independence_evidence_url": "https://example.org/about-data",
                "independence_reviewed_at_utc": "2026-11-20T20:00:00Z",
            }
            if independence == "verified_independent" else {}
        ),
    }


def record(event_id, home_outcome="match", evidence_rows=None):
    fields = {
        "home_team": {"outcome": home_outcome, "evidence": evidence_rows or [evidence()]},
        "away_team": {"outcome": "match", "evidence": [evidence()]},
        "competition": {"outcome": "alias_only", "evidence": [evidence()]},
        "country": {"outcome": "match", "evidence": [evidence()]},
        "kickoff_utc": {"outcome": "match", "evidence": [evidence()]},
        "status": {"outcome": "uncertain", "evidence": [evidence()]},
    }
    return {"event_id": event_id, "field_results": fields}


def test_weighted_rates_keep_alias_and_uncertain_separate():
    summary = build_verification_summary(manifest(), [
        record("1", "mismatch"),
        record("2", "alias_only"),
    ])
    home = summary["field_summaries"]["home_team"]
    assert home["weighted_totals"]["mismatch"] == 2
    assert home["weighted_totals"]["alias_only"] == 3
    assert home["weighted_mismatch_rate"] == 0.4
    assert home["weighted_alias_only_rate"] == 0.6
    status = summary["field_summaries"]["status"]
    assert status["uncertain_weight"] == 5
    assert status["weighted_mismatch_rate"] is None


def test_missing_record_is_not_checked_not_match():
    summary = build_verification_summary(manifest(), [record("1")])
    home = summary["field_summaries"]["home_team"]
    assert home["raw_counts"]["not_checked"] == 1
    assert home["not_checked_weight"] == 3
    assert summary["pending_fixture_count"] == 1


def test_field_verification_coverage_distinguishes_missing_records_and_unchecked_fields():
    partial = record("1")
    partial["field_results"]["status"] = {"outcome": "not_checked", "evidence": []}
    summary = build_verification_summary(manifest(), [partial])
    coverage = summary["field_verification_coverage"]

    assert summary["recorded_fixture_count"] == 1
    assert summary["pending_fixture_count"] == 1
    assert coverage["total_field_outcomes"] == 12
    assert coverage["checked_field_outcomes"] == 5
    assert coverage["not_checked_field_outcomes"] == 7
    assert coverage["fixtures_with_any_checked_field"] == 1
    assert coverage["fixtures_with_all_fields_checked"] == 0
    assert coverage["fixtures_with_some_fields_unchecked"] == 1
    assert coverage["fixtures_with_no_fields_checked"] == 1
    assert coverage["fixtures_with_incomplete_field_verification"] == 2


def test_source_families_are_deduplicated_and_unknown_is_not_independent():
    rows = [
        evidence("same-upstream", "verified_independent", "https://a.example/fixture"),
        evidence("same-upstream", "verified_independent", "https://b.example/fixture"),
        evidence("unknown-lineage", "unknown", "https://c.example/fixture"),
    ]
    summary = build_verification_summary(manifest(), [record("1", evidence_rows=rows)])
    home = summary["field_summaries"]["home_team"]
    assert home["distinct_source_families_seen"] == 2
    assert home["verified_independent_source_families"] == 1


def test_verified_independence_requires_a_review_basis():
    invalid = evidence()
    invalid.pop("independence_basis")
    with pytest.raises(ValueError, match="independence_basis"):
        validate_records(manifest(), [record("1", evidence_rows=[invalid])])


def test_rejects_evidence_without_url_or_retrieval_timestamp():
    invalid = evidence()
    invalid["retrieved_at_utc"] = "2026-11-20 20:00"
    with pytest.raises(ValueError, match="timezone-aware"):
        validate_records(manifest(), [record("1", evidence_rows=[invalid])])


def test_rejects_conflicting_source_family_independence_labels():
    rows = [
        evidence("same-family", "verified_independent", "https://a.example/fixture"),
        evidence("same-family", "unknown", "https://b.example/fixture"),
    ]
    with pytest.raises(ValueError, match="conflicting independence"):
        validate_records(manifest(), [record("1", evidence_rows=rows)])


def test_not_found_requires_a_search_evidence_reference():
    fields = record("1")["field_results"]
    fields["status"] = {"outcome": "not_found", "evidence": []}
    with pytest.raises(ValueError, match="requires evidence"):
        validate_records(manifest(), [{"event_id": "1", "field_results": fields}])


def test_rejects_unknown_event_and_duplicate_record():
    with pytest.raises(ValueError, match="unknown event_id"):
        validate_records(manifest(), [record("999")])
    with pytest.raises(ValueError, match="Duplicate verification record"):
        validate_records(manifest(), [record("1"), record("1")])


def test_status_adjudications_are_separate_from_field_match_outcomes():
    awarded = record("1")
    awarded["field_results"]["status"]["adjudication"] = "awarded"
    walkover = record("2")
    walkover["field_results"]["status"]["adjudication"] = "walkover"

    summary = build_verification_summary(manifest(), [awarded, walkover])
    adjudication = summary["status_adjudication_summary"]
    assert adjudication["raw_counts"]["awarded"] == 1
    assert adjudication["raw_counts"]["walkover"] == 1
    assert adjudication["weighted_totals"]["awarded"] == 2
    assert adjudication["weighted_totals"]["walkover"] == 3
    assert adjudication["classified_fixture_count"] == 2
    assert summary["field_summaries"]["status"]["weighted_mismatch_rate"] is None


def test_status_adjudication_rejects_unknown_category():
    invalid = record("1")
    invalid["field_results"]["status"]["adjudication"] = "maybe-finished"
    with pytest.raises(ValueError, match="Invalid status adjudication"):
        validate_records(manifest(), [invalid])


def test_status_adjudication_is_only_valid_for_status_field():
    invalid = record("1")
    invalid["field_results"]["home_team"]["adjudication"] = "awarded"
    with pytest.raises(ValueError, match="only valid for the status field"):
        validate_records(manifest(), [invalid])


def test_status_adjudication_requires_evidence_backed_outcome():
    invalid = record("1")
    invalid["field_results"]["status"] = {
        "outcome": "not_checked",
        "evidence": [],
        "adjudication": "awarded",
    }
    with pytest.raises(ValueError, match="evidence-backed outcome"):
        validate_records(manifest(), [invalid])


def test_unclassified_status_adjudication_weight_is_explicit():
    summary = build_verification_summary(manifest(), [record("1")])
    adjudication = summary["status_adjudication_summary"]
    assert adjudication["unclassified_fixture_count"] == 2
    assert adjudication["unclassified_weight"] == 5


def test_current_one_per_stratum_design_does_not_claim_confidence_interval():
    summary = build_verification_summary(manifest(), [])
    assert summary["confidence_interval"]["status"] == "NOT_ESTIMABLE_FROM_CURRENT_DESIGN"

def test_rejects_unknown_field_names_instead_of_silently_ignoring_them():
    fields = record("1")["field_results"]
    fields["home_teams"] = fields["home_team"]
    with pytest.raises(ValueError, match="unknown fields: home_teams"):
        validate_records(manifest(), [{"event_id": "1", "field_results": fields}])


def test_evidence_preserves_source_observation_and_provider_snapshot_value():
    sample = manifest()
    sample["sample"][0].update({
        "home_team_name": "Home FC",
        "away_team_name": "Away FC",
        "tournament_name": "Premier League",
        "unique_tournament_name": "Premier League",
        "country_name": "Kenya",
        "country_alpha2": "KE",
        "kickoff_utc": "2026-11-21T12:00:00Z",
        "status": "notstarted",
    })
    normalized = validate_records(sample, [record("1")])["1"]["field_results"]
    assert normalized["home_team"]["provider_value"] == {"home_team_name": "Home FC"}
    assert normalized["competition"]["provider_value"] == {
        "tournament_name": "Premier League",
        "unique_tournament_name": "Premier League",
    }
    assert normalized["home_team"]["evidence"][0]["observed_value"] == (
        "Published fixture field value"
    )


def test_documented_field_level_shared_upstream_lineage_is_preserved():
    item = evidence("club-publisher", "unknown")
    item.update({
        "upstream_family_id": "league-organizer",
        "upstream_lineage_status": "documented_shared_upstream",
        "upstream_lineage_basis_url": "https://league.example/fixture-notice",
    })
    normalized = validate_records(
        manifest(), [record("1", evidence_rows=[item])]
    )["1"]["field_results"]["home_team"]["evidence"][0]
    assert normalized["source_family_id"] == "club-publisher"
    assert normalized["upstream_family_id"] == "league-organizer"
    assert normalized["upstream_lineage_status"] == "documented_shared_upstream"


def test_upstream_lineage_metadata_requires_explicit_basis():
    invalid = evidence("club-publisher", "unknown")
    invalid["upstream_family_id"] = "league-organizer"
    invalid["upstream_lineage_status"] = "documented_shared_upstream"
    with pytest.raises(ValueError, match="HTTPS upstream_lineage_basis_url"):
        validate_records(manifest(), [record("1", evidence_rows=[invalid])])


def test_evidence_rejects_missing_observed_source_value():
    invalid = evidence()
    invalid.pop("observed_value")
    with pytest.raises(ValueError, match="observed_value"):
        validate_records(manifest(), [record("1", evidence_rows=[invalid])])


def test_same_source_id_cannot_be_split_across_source_families():
    fields = record("1")["field_results"]
    fields["home_team"]["evidence"][0]["source_id"] = "same-source"
    fields["away_team"]["evidence"] = [
        {
            **evidence("different-family", "verified_independent", "https://other.example/fixture"),
            "source_id": "same-source",
        }
    ]
    with pytest.raises(ValueError, match="assigned to conflicting source families"):
        validate_records(manifest(), [{"event_id": "1", "field_results": fields}])


def test_summary_reports_exact_field_denominators_and_rates_per_stratum():
    summary = build_verification_summary(manifest(), [
        record("1", "mismatch"),
        record("2", "alias_only"),
    ])

    assert summary["strata_count"] == 2
    assert len(summary["stratum_summaries"]) == 2
    by_country = {
        item["stratum"]["country"]: item
        for item in summary["stratum_summaries"]
    }
    assert by_country["KE"]["frame_event_count"] == 20
    assert by_country["KE"]["frame_competition_count"] == 5
    assert by_country["KE"]["sampled_event_fraction"] == 0.05

    kenya_home = by_country["KE"]["field_summaries"]["home_team"]
    assert kenya_home["raw_counts"]["mismatch"] == 1
    assert kenya_home["raw_decided_count"] == 1
    assert kenya_home["raw_mismatch_rate"] == 1.0
    assert kenya_home["decided_weight"] == 2
    assert kenya_home["weighted_mismatch_rate"] == 1.0
    assert kenya_home["not_checked_count"] == 0

    uganda_home = by_country["UG"]["field_summaries"]["home_team"]
    assert uganda_home["raw_counts"]["alias_only"] == 1
    assert uganda_home["raw_decided_count"] == 1
    assert uganda_home["raw_mismatch_rate"] == 0.0
    assert uganda_home["weighted_mismatch_rate"] == 0.0

    kenya_status = by_country["KE"]["field_summaries"]["status"]
    assert kenya_status["uncertain_count"] == 1
    assert kenya_status["raw_decided_count"] == 0
    assert kenya_status["raw_mismatch_rate"] is None
    assert kenya_status["weighted_mismatch_rate"] is None


def test_summary_rejects_missing_stratum_in_manifest():
    invalid_manifest = manifest()
    invalid_manifest["sample"][0].pop("stratum")
    with pytest.raises(ValueError, match="missing or invalid stratum"):
        build_verification_summary(invalid_manifest, [])



def replicated_manifest():
    sample = []
    strata = [
        ("A", 4, 2, 2, {"country": "KE", "status": "played"}),
        ("B", 2, 2, 1, {"country": "UG", "status": "played"}),
        ("C", 1, 1, 1, {"country": "TZ", "status": "played"}),
    ]
    event = 1
    for stratum_id, population, selected, weight, stratum in strata:
        for _ in range(selected):
            sample.append({
                "event_id": str(event),
                "design_weight": weight,
                "stratum": stratum,
                "stratum_id": stratum_id,
                "stratum_event_count": population,
                "stratum_competition_count": 1,
            })
            event += 1
    return {
        "source_id": "sportsapipro",
        "requested_date_utc": "2026-11-21",
        "frame_sha256": "replicated-frame",
        "sample": sample,
    }


def test_replicated_design_reports_fpc_estimates_and_distinguishes_census_strata():
    current = replicated_manifest()
    records = [record(row["event_id"]) for row in current["sample"]]
    summary = build_verification_summary(current, records)

    assert summary["replicated_strata_count"] == 2
    assert summary["noncensus_replicated_strata_count"] == 1
    assert summary["census_strata_count"] == 2
    assert summary["singleton_census_strata_count"] == 1
    assert summary["noncensus_singleton_strata_count"] == 0
    assert summary["confidence_interval"]["status"] == "FIELD_SPECIFIC_ESTIMABILITY_REPORTED"

    estimate = summary["field_category_estimates"]["home_team"]["match"]
    assert estimate["status"] == "ESTIMABLE"
    assert estimate["population_fixture_count"] == 7
    assert estimate["sampled_fixture_count"] == 5
    assert estimate["variance_method"] == "stratified_srswor_with_finite_population_correction"
    # A tiny sample is not promoted to a normal confidence interval.
    assert estimate["confidence_interval_95"] is None
    assert "not design-based population estimates" in summary["field_summary_interpretation"]


def test_replicated_design_with_incomplete_field_verification_suppresses_estimates():
    current = replicated_manifest()
    records = [record("1"), record("2")]
    summary = build_verification_summary(current, records)

    assert summary["confidence_interval"]["status"] == "NOT_ESTIMABLE_INCOMPLETE_FIELD_VERIFICATION"
    estimate = summary["field_category_estimates"]["home_team"]["match"]
    assert estimate["status"] == "NOT_ESTIMABLE_INCOMPLETE_VERIFICATION"
    assert estimate["missing_fixture_count"] == 3
    assert estimate["estimate"] is None
    assert estimate["confidence_interval_95"] is None


def _context_manifest(home, away, competition, kickoff):
    current = manifest()
    current["sample"][0].update({
        "home_team_name": home,
        "away_team_name": away,
        "tournament_name": competition,
        "unique_tournament_name": competition,
        "kickoff_utc": kickoff,
    })
    return current


def _context_evidence(**context):
    row = evidence()
    row["event_context"] = context
    return row


def test_event_context_accepts_exact_fixture_identity():
    current = _context_manifest(
        "Al Wakrah", "Al Shahania", "Qatar Stars League", "2026-11-21T12:30:00Z"
    )
    row = _context_evidence(
        competition="Qatar Stars League",
        home_team="Al Wakrah",
        away_team="Al Shahania",
        kickoff_utc="2026-11-21T12:30:00+00:00",
    )
    normalized = validate_records(current, [record("1", evidence_rows=[row])])
    context = normalized["1"]["field_results"]["home_team"]["evidence"][0]["event_context"]
    assert context["status"] == "same_event"


def test_qsl_reversed_home_away_and_wrong_date_is_different_event():
    current = _context_manifest(
        "Al Wakrah", "Al Shahania", "Qatar Stars League", "2026-11-21T12:30:00Z"
    )
    row = _context_evidence(
        competition="Qatar Stars League",
        home_team="Al Shahania",
        away_team="Al Wakrah",
        kickoff_utc="2026-11-06T16:30:00Z",
    )
    normalized = validate_records(current, [record("1", "mismatch", [row])])
    context = normalized["1"]["field_results"]["home_team"]["evidence"][0]["event_context"]
    assert context["status"] == "different_event"
    assert "home_team_or_order" in context["reason"]


def test_nzs_explicit_old_new_kickoff_chain_is_rescheduled_same_event():
    current = _context_manifest(
        "Koper", "Aluminij", "Prva Liga", "2026-11-21T16:00:00Z"
    )
    row = _context_evidence(
        competition="Prva Liga",
        home_team="Koper",
        away_team="Aluminij",
        kickoff_utc="2026-11-23T16:30:00Z",
        rescheduled_from_kickoff_utc="2026-11-21T16:00:00Z",
        rescheduled_to_kickoff_utc="2026-11-23T16:30:00Z",
        event_identity_basis="Official NZS rescheduling notice links the same teams and fixture.",
    )
    normalized = validate_records(current, [record("1", evidence_rows=[row])])
    context = normalized["1"]["field_results"]["home_team"]["evidence"][0]["event_context"]
    assert context["status"] == "rescheduled_same_event"


def test_fss_changed_home_team_is_different_event():
    current = _context_manifest(
        "SU Dinamo Jug Vranje", "OFK Vrsac", "Serbian First League", "2026-11-21T16:00:00Z"
    )
    row = _context_evidence(
        competition="Serbian First League",
        home_team="GFK Dubocica 1923",
        away_team="OFK Vrsac",
        kickoff_utc="2026-11-22T15:00:00Z",
    )
    normalized = validate_records(current, [record("1", "mismatch", [row])])
    context = normalized["1"]["field_results"]["home_team"]["evidence"][0]["event_context"]
    assert context["status"] == "different_event"


def test_changed_kickoff_without_reschedule_link_is_insufficient_context():
    current = _context_manifest("Koper", "Aluminij", "Prva Liga", "2026-11-21T16:00:00Z")
    row = _context_evidence(
        competition="Prva Liga",
        home_team="Koper",
        away_team="Aluminij",
        kickoff_utc="2026-11-23T16:30:00Z",
    )
    normalized = validate_records(current, [record("1", "uncertain", [row])])
    context = normalized["1"]["field_results"]["home_team"]["evidence"][0]["event_context"]
    assert context["status"] == "insufficient_context"


def test_event_context_mismatch_cannot_be_counted_as_field_match():
    current = _context_manifest(
        "Al Wakrah", "Al Shahania", "Qatar Stars League", "2026-11-21T12:30:00Z"
    )
    row = _context_evidence(
        competition="Qatar Stars League",
        home_team="Al Shahania",
        away_team="Al Wakrah",
        kickoff_utc="2026-11-06T16:30:00Z",
    )
    with pytest.raises(ValueError, match="not allowed for event context different_event"):
        validate_records(current, [record("1", "match", [row])])


def test_event_context_summary_separates_unassessed_evidence():
    summary = build_verification_summary(manifest(), [record("1")])
    assert summary["event_context_summary"]["status_counts"]["not_assessed"] == 6
    assert summary["event_context_summary"]["fixture_identity_eligible_evidence_count"] == 0


def test_event_context_accepts_documented_team_and_competition_aliases():
    current = _context_manifest(
        "Nantes", "Grenoble Foot 38", "Ligue 2", "2026-11-21T13:00:00Z"
    )
    row = _context_evidence(
        competition="Ligue 2 BKT",
        competition_alias_basis="Official LFP and club notices use the sponsor-branded Ligue 2 BKT name for this provider Ligue 2 competition.",
        home_team="FC Nantes",
        home_team_alias_basis="The official club's full name is FC Nantes; the provider shortens it to Nantes.",
        away_team="Grenoble Foot 38",
        kickoff_utc="2026-11-23T19:45:00Z",
        rescheduled_from_kickoff_utc="2026-11-21T13:00:00Z",
        rescheduled_to_kickoff_utc="2026-11-23T19:45:00Z",
        event_identity_basis="Both official club notices state the original 21-Nov 14:00 CET fixture was moved by LFP to 23-Nov 20:45 CET.",
    )
    normalized = validate_records(current, [record("1", evidence_rows=[row])])
    context = normalized["1"]["field_results"]["home_team"]["evidence"][0]["event_context"]
    assert context["status"] == "rescheduled_same_event"
    assert context["identity_match_basis"]["home_team"] == "documented_alias"
    assert context["identity_match_basis"]["competition"] == "documented_alias"
    assert context["identity_match_basis"]["away_team"] == "exact"


def test_event_context_without_alias_basis_rejects_name_variants():
    current = _context_manifest(
        "Nantes", "Grenoble Foot 38", "Ligue 2", "2026-11-21T13:00:00Z"
    )
    row = _context_evidence(
        competition="Ligue 2 BKT",
        home_team="FC Nantes",
        away_team="Grenoble Foot 38",
        kickoff_utc="2026-11-21T13:00:00Z",
    )
    normalized = validate_records(current, [record("1", "mismatch", [row])])
    context = normalized["1"]["field_results"]["home_team"]["evidence"][0]["event_context"]
    assert context["status"] == "different_event"
    assert "competition" in context["reason"]
    assert "home_team_or_order" in context["reason"]


def test_event_context_normalizes_unicode_diacritics():
    current = _context_manifest(
        "NK Jedinstvo Bihać", "FK Igman Konjic", "Prva Liga", "2026-11-21T12:30:00Z"
    )
    row = _context_evidence(
        competition="Prva Liga",
        home_team="NK Jedinstvo Bihac",
        away_team="FK Igman Konjic",
        kickoff_utc="2026-11-21T12:30:00Z",
    )
    normalized = validate_records(current, [record("1", evidence_rows=[row])])
    context = normalized["1"]["field_results"]["home_team"]["evidence"][0]["event_context"]
    assert context["status"] == "same_event"
    assert context["identity_match_basis"]["home_team"] == "exact"


def test_event_context_validation_is_idempotent():
    current = _context_manifest(
        "Nantes", "Grenoble Foot 38", "Ligue 2", "2026-11-21T13:00:00Z"
    )
    row = _context_evidence(
        competition="Ligue 2 BKT",
        competition_alias_basis="Sponsor-branded name for Ligue 2.",
        home_team="FC Nantes",
        home_team_alias_basis="Official full name; provider short label.",
        away_team="Grenoble Foot 38",
        kickoff_utc="2026-11-23T19:45:00Z",
        rescheduled_from_kickoff_utc="2026-11-21T13:00:00Z",
        rescheduled_to_kickoff_utc="2026-11-23T19:45:00Z",
        event_identity_basis="Both official clubs confirm the LFP rescheduling.",
    )
    first = validate_records(current, [record("1", evidence_rows=[row])])["1"]
    second = validate_records(current, [first])["1"]
    first_context = first["field_results"]["home_team"]["evidence"][0]["event_context"]
    second_context = second["field_results"]["home_team"]["evidence"][0]["event_context"]
    assert first_context == second_context
