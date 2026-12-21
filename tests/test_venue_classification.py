"""Venue classification contract: schema and validators."""

from __future__ import annotations

from openfooty.completion_evidence import validate_candidate
from openfooty.schemas import SCHEMAS
from openfooty.venue_classification import (
    classify_venue,
    validate_fixture_venue,
    validate_team_home_venue,
    validate_team_home_venue_registry,
    validate_venue_batch,
)

_SHA_A = "a" * 64
_SHA_B = "b" * 64


def _candidate(**overrides):
    base = {
        "dataset": "fixtures",
        "entity_key": "f1",
        "field_name": "venue_classification",
        "proposed_value": "HOME",
        "source_url": "https://www.premierleague.com/match/1",
        "retrieved_at_utc": "2026-12-13T00:00:00Z",
        "quoted_evidence": "Arsenal play their home games at Emirates Stadium.",
        "confidence": 0.9,
        "model_id": "external_csv",
        "prompt_sha256": _SHA_A,
        "response_sha256": _SHA_B,
        "home_team_id": "arsenal",
        "away_team_id": "chelsea",
    }
    base.update(overrides)
    return base


def test_schema_declares_fixture_venue_fields_and_team_home_venues():
    assert {
        "venue_id",
        "venue_name",
        "venue_classification",
        "venue_owner_team_id",
        "is_neutral_venue",
        "venue_source_id",
        "venue_verification_status",
    } <= set(SCHEMAS["fixtures"])
    assert SCHEMAS["team_home_venues"][:9] == (
        "team_home_venue_id",
        "team_id",
        "season_id",
        "venue_id",
        "venue_name",
        "ground_type",
        "valid_from",
        "valid_to",
        "venue_verification_status",
    )


def test_classify_venue_from_the_owner_not_the_home_team():
    assert classify_venue(
        home_team_id="home", away_team_id="away", venue_owner_team_id="home",
    ) == "HOME"
    assert classify_venue(
        home_team_id="home", away_team_id="away", venue_owner_team_id="away",
    ) == "AWAY"
    assert classify_venue(
        home_team_id="home", away_team_id="away", venue_owner_team_id="third",
    ) == "SECONDARY"
    assert classify_venue(
        home_team_id="home", away_team_id="away", venue_owner_team_id="",
    ) is None
    assert classify_venue(
        home_team_id="home", away_team_id="away", venue_owner_team_id="",
        is_neutral_venue="true",
    ) == "SECONDARY"


def test_unknown_owner_is_not_automatically_secondary():
    assert validate_fixture_venue(
        classification="SECONDARY", owner_team_id="",
        home_team_id="home", away_team_id="away",
    ) == ["SECONDARY_REQUIRES_OWNER_OR_NEUTRAL"]
    assert validate_fixture_venue(
        classification="SECONDARY", owner_team_id="",
        home_team_id="home", away_team_id="away", is_neutral_venue="true",
    ) == []


def test_secondary_does_not_imply_neutral():
    assert validate_fixture_venue(
        classification="SECONDARY", owner_team_id="third",
        home_team_id="home", away_team_id="away", is_neutral_venue="false",
    ) == []


def test_home_and_away_classifications_must_match_their_owner():
    assert validate_fixture_venue(
        classification="HOME", owner_team_id="away",
        home_team_id="home", away_team_id="away",
    ) == ["VENUE_OWNER_MUST_BE_HOME_TEAM"]
    assert validate_fixture_venue(
        classification="AWAY", owner_team_id="home",
        home_team_id="home", away_team_id="away",
    ) == ["VENUE_OWNER_MUST_BE_AWAY_TEAM"]
    assert validate_fixture_venue(
        classification="HOME", owner_team_id="", home_team_id="home",
    ) == ["VENUE_OWNER_REQUIRED_FOR_HOME"]


def test_neutral_requires_secondary_classification():
    assert validate_fixture_venue(
        classification="HOME", owner_team_id="home",
        home_team_id="home", away_team_id="away", is_neutral_venue="true",
    ) == ["NEUTRAL_VENUE_REQUIRES_SECONDARY"]


def test_unknown_classification_and_flag_are_rejected():
    assert validate_fixture_venue(
        classification="NEUTRAL", owner_team_id="home", home_team_id="home",
    ) == ["UNKNOWN_VENUE_CLASSIFICATION"]
    assert "INVALID_NEUTRAL_VENUE_FLAG" in validate_fixture_venue(
        classification="SECONDARY", owner_team_id="third",
        is_neutral_venue="maybe",
    )


def test_team_home_venue_requires_ground_type_and_valid_dates():
    assert validate_team_home_venue(
        ground_type="PRIMARY", team_id="t", venue_id="v", venue_name="V",
        valid_from="2025-07-01", valid_to="2026-06-30",
    ) == []
    assert "UNKNOWN_GROUND_TYPE" in validate_team_home_venue(
        ground_type="HOME", team_id="t", venue_id="v", venue_name="V",
    )
    assert "VALID_TO_BEFORE_VALID_FROM" in validate_team_home_venue(
        ground_type="PRIMARY", team_id="t", venue_id="v", venue_name="V",
        valid_from="2026-06-30", valid_to="2025-07-01",
    )
    assert {"TEAM_ID_REQUIRED", "VENUE_ID_REQUIRED", "VENUE_NAME_REQUIRED"} <= set(
        validate_team_home_venue(ground_type="PRIMARY")
    )


def test_batch_validator_flags_an_owner_that_contradicts_the_classification():
    rows = [
        {"entity_key": "f1", "field_name": "venue_classification", "proposed_value": "HOME"},
        {"entity_key": "f1", "field_name": "venue_owner_team_id", "proposed_value": "chelsea"},
    ]
    context = {"f1": {"home_team_id": "arsenal", "away_team_id": "chelsea"}}
    assert validate_venue_batch(rows, context=context) == {
        "f1": ["VENUE_OWNER_MUST_BE_HOME_TEAM"]
    }


def test_batch_validator_flags_secondary_without_owner_or_neutral():
    rows = [
        {"entity_key": "f1", "field_name": "venue_classification", "proposed_value": "SECONDARY"},
    ]
    context = {"f1": {"home_team_id": "arsenal", "away_team_id": "chelsea"}}
    assert validate_venue_batch(rows, context=context) == {
        "f1": ["SECONDARY_REQUIRES_OWNER_OR_NEUTRAL"]
    }


def test_batch_validator_flags_neutral_with_home_classification():
    rows = [
        {"entity_key": "f1", "field_name": "venue_classification", "proposed_value": "HOME"},
        {"entity_key": "f1", "field_name": "is_neutral_venue", "proposed_value": "true"},
    ]
    context = {"f1": {"home_team_id": "arsenal", "away_team_id": "chelsea"}}
    assert "NEUTRAL_VENUE_REQUIRES_SECONDARY" in validate_venue_batch(
        rows, context=context
    )["f1"]


def test_shared_primary_ground_is_flagged_for_verification():
    milan = {
        "entity_key": "a", "team_id": "milan", "season_id": "2026-27",
        "venue_id": "san-siro", "ground_type": "PRIMARY",
    }
    inter = {
        "entity_key": "b", "team_id": "inter", "season_id": "2026-27",
        "venue_id": "san-siro", "ground_type": "PRIMARY",
    }
    assert validate_team_home_venue_registry([milan, inter]) == {
        "a": ["SHARED_PRIMARY_GROUND_REQUIRES_VERIFICATION"],
        "b": ["SHARED_PRIMARY_GROUND_REQUIRES_VERIFICATION"],
    }
    assert validate_team_home_venue_registry([
        {**milan, "season_id": "2025-26"}, inter,
    ]) == {}
    assert validate_team_home_venue_registry([
        {**milan, "ground_type": "SECONDARY"}, inter,
    ]) == {}


def test_venue_classification_accepts_a_quote_without_the_literal_enum():
    result = validate_candidate(_candidate())
    assert result.outcome == "ACCEPT"


def test_venue_classification_rejects_unknown_values_and_owner_conflicts():
    result = validate_candidate(_candidate(proposed_value="NEUTRAL"))
    assert result.outcome == "REJECT"
    assert "UNKNOWN_VENUE_CLASSIFICATION" in result.reasons

    result = validate_candidate(_candidate(venue_owner_team_id="chelsea"))
    assert result.outcome == "REJECT"
    assert "VENUE_OWNER_MUST_BE_HOME_TEAM" in result.reasons


def test_neutral_flag_and_team_home_venue_fields_are_validated():
    result = validate_candidate(_candidate(
        field_name="is_neutral_venue", proposed_value="maybe",
    ))
    assert result.outcome == "REJECT"
    assert "INVALID_NEUTRAL_VENUE_FLAG" in result.reasons

    result = validate_candidate(_candidate(
        dataset="team_home_venues", field_name="ground_type", proposed_value="PRIMARY",
    ))
    assert result.outcome == "ACCEPT"

    result = validate_candidate(_candidate(
        dataset="team_home_venues", field_name="ground_type", proposed_value="HOME",
    ))
    assert result.outcome == "REJECT"
    assert "UNKNOWN_GROUND_TYPE" in result.reasons

    result = validate_candidate(_candidate(
        dataset="team_home_venues", field_name="valid_from",
        proposed_value="2026-12-01", valid_to="2026-11-01",
    ))
    assert result.outcome == "REJECT"
    assert "VALID_TO_BEFORE_VALID_FROM" in result.reasons


def test_venue_name_still_needs_a_supporting_quote():
    result = validate_candidate(_candidate(
        field_name="venue_name", proposed_value="Emirates Stadium",
        quoted_evidence="Some unrelated text",
    ))
    assert result.outcome == "REJECT"
    assert "QUOTE_DOES_NOT_CONTAIN_VALUE" in result.reasons
