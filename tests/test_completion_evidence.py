from __future__ import annotations

from openfooty.completion_evidence import (
    EvidenceError,
    is_aggregator_host,
    is_allowlisted_host,
    validate_candidate,
    validate_envelope,
)

_SHA_A = "a" * 64
_SHA_B = "b" * 64


def _candidate(**overrides):
    base = {
        "dataset": "fixtures",
        "entity_key": "f1",
        "field_name": "venue",
        "proposed_value": "Emirates Stadium",
        "source_url": "https://www.premierleague.com/match/1",
        "retrieved_at_utc": "2026-12-13T00:00:00Z",
        "quoted_evidence": "Venue: Emirates Stadium",
        "confidence": 0.9,
        "model_id": "gemini-3.8-flash",
        "prompt_sha256": _SHA_A,
        "response_sha256": _SHA_B,
    }
    base.update(overrides)
    return base


def test_accepts_a_well_formed_official_source_candidate():
    result = validate_candidate(_candidate())
    assert result.outcome == "ACCEPT"
    assert result.normalized["evidence_sha256"]
    assert result.normalized["retrieved_at_utc"] == "2026-12-13T00:00:00Z"


def test_rejects_missing_https_and_non_allowlisted_urls():
    for url, reason in (
        ("", "invalid or missing source_url"),
        ("http://www.premierleague.com/x", "evidence URL must be HTTPS"),
        ("https://evil.example/x", "evidence host is not allowlisted"),
    ):
        result = validate_candidate(_candidate(source_url=url))
        assert result.outcome == "REJECT"
        assert reason in result.reasons


def test_rejects_an_aggregator_mirror_as_independent_evidence():
    assert is_aggregator_host("https://www.flashscore.com/match/1")
    result = validate_candidate(_candidate(source_url="https://www.flashscore.com/match/1"))
    assert result.outcome == "REJECT"
    assert "aggregator mirror is not independent evidence" in result.reasons


def test_rejects_a_quote_that_does_not_contain_the_value():
    result = validate_candidate(_candidate(quoted_evidence="Some unrelated text"))
    assert result.outcome == "REJECT"
    assert "QUOTE_DOES_NOT_CONTAIN_VALUE" in result.reasons


def test_rejects_a_bad_iana_timezone():
    result = validate_candidate(_candidate(
        field_name="kickoff_timezone",
        proposed_value="Mars/Phobos",
        quoted_evidence="Kick-off 15:00 UTC+00:00",
    ))
    assert result.outcome == "REJECT"
    assert "INVALID_IANA_TIMEZONE" in result.reasons


def test_rejects_a_timezone_quote_without_a_utc_offset():
    result = validate_candidate(_candidate(
        field_name="kickoff_timezone",
        proposed_value="Europe/London",
        quoted_evidence="Kick-off at 15:00 local time",
    ))
    assert result.outcome == "ABSTAIN"
    assert result.reasons == ("TIMEZONE_NOT_INFERABLE_FROM_LOCAL_TIME",)


def test_rejects_a_negative_score():
    result = validate_candidate(_candidate(
        dataset="results", field_name="home_score", proposed_value="-1",
        quoted_evidence="Final score -1",
    ))
    assert result.outcome == "REJECT"
    assert "SCORE_NOT_A_NON_NEGATIVE_INTEGER" in result.reasons


def test_rejects_an_unknown_result_status():
    result = validate_candidate(_candidate(
        dataset="results", field_name="result_status", proposed_value="abducted",
        quoted_evidence="status: abducted",
    ))
    assert result.outcome == "REJECT"
    assert "UNKNOWN_RESULT_STATUS" in result.reasons


def test_accepts_an_evidenced_player_availability_status():
    result = validate_candidate(_candidate(
        dataset="availability",
        entity_key="f1:team-a:player-1",
        field_name="availability",
        proposed_value="unavailable",
        quoted_evidence="Mikel Merino is out with a knee injury.",
    ))
    assert result.outcome == "ACCEPT"
    assert result.normalized["dataset"] == "availability"


def test_rejects_availability_without_supporting_language():
    result = validate_candidate(_candidate(
        dataset="availability",
        entity_key="f1:team-a:player-1",
        field_name="availability",
        proposed_value="unavailable",
        quoted_evidence="Mikel Merino trained with the squad.",
    ))
    assert result.outcome == "REJECT"
    assert "QUOTE_DOES_NOT_SUPPORT_AVAILABILITY" in result.reasons


def test_rejects_unknown_availability_status():
    result = validate_candidate(_candidate(
        dataset="availability",
        entity_key="f1:team-a:player-1",
        field_name="availability",
        proposed_value="probably",
        quoted_evidence="Mikel Merino is probably fit.",
    ))
    assert result.outcome == "REJECT"
    assert "UNKNOWN_AVAILABILITY_STATUS" in result.reasons


def test_validates_availability_flags_and_importance():
    for field_name, value, reason in (
        ("starting_xi", "maybe", "INVALID_STARTING_XI_FLAG"),
        ("goalkeeper", "maybe", "INVALID_GOALKEEPER_FLAG"),
        ("importance", "101", "IMPORTANCE_OUT_OF_RANGE"),
        ("importance", "high", "IMPORTANCE_NOT_NUMERIC"),
    ):
        result = validate_candidate(_candidate(
            dataset="availability",
            entity_key="f1:team-a:player-1",
            field_name=field_name,
            proposed_value=value,
            quoted_evidence="Mikel Merino is in the squad.",
        ))
        assert result.outcome == "REJECT"
        assert reason in result.reasons


def test_availability_envelope_preserves_player_context():
    envelope = validate_envelope(_candidate(
        dataset="availability",
        entity_key="f1:team-a:player-1",
        field_name="player_name",
        proposed_value="Mikel Merino",
        quoted_evidence="Mikel Merino is in the squad.",
        player_id="player-1",
        player_name="Mikel Merino",
        importance="75",
        starting_xi="true",
        goalkeeper="false",
        reason="returning from injury",
    ))
    assert envelope["player_id"] == "player-1"
    assert envelope["player_name"] == "Mikel Merino"
    assert envelope["importance"] == "75"
    assert envelope["starting_xi"] == "true"
    assert envelope["goalkeeper"] == "false"
    assert envelope["reason"] == "returning from injury"


def test_requires_adjudication_when_contradicting_an_observation():
    result = validate_candidate(_candidate(), contradicts_observation=True)
    assert result.outcome == "REJECT"
    assert "CONTRADICTION_REQUIRES_ADJUDICATION" in result.reasons


def test_accepts_an_adjudicated_contradiction_naming_two_sources():
    result = validate_candidate(
        _candidate(adjudication={
            "sources": [
                "https://www.premierleague.com/match/1",
                "https://www.openligadb.de/match/1",
            ],
            "reason": "Official league page supersedes the community feed",
        }),
        contradicts_observation=True,
    )
    assert result.outcome == "ACCEPT"


def test_abstains_when_the_queue_marks_a_hard_abstention():
    result = validate_candidate(_candidate(abstain_reason="STATUS_NOT_INFERABLE_FROM_DATE"))
    assert result.outcome == "ABSTAIN"
    assert result.reasons == ("STATUS_NOT_INFERABLE_FROM_DATE",)


def test_abstains_on_a_worker_abstention_without_evidence_fields():
    result = validate_candidate({
        "dataset": "fixtures",
        "entity_key": "f1",
        "field_name": "kickoff_time_local",
        "abstain_reason": "NO_PUBLISHED_KICKOFF_TIME",
    })
    assert result.outcome == "ABSTAIN"
    assert result.reasons == ("NO_PUBLISHED_KICKOFF_TIME",)


def test_envelope_requires_full_sha256_digests():
    try:
        validate_envelope(_candidate(prompt_sha256="not-a-digest"))
    except EvidenceError as exc:
        assert "prompt_sha256" in str(exc)
    else:  # pragma: no cover - the assertion above must fire
        raise AssertionError("invalid digest was accepted")


def test_allowlisted_host_matching_is_case_insensitive_and_suffix_aware():
    assert is_allowlisted_host("https://www.premierleague.com/x")
    assert is_allowlisted_host("https://WWW.PREMIERLEAGUE.COM/x")
    assert not is_allowlisted_host("https://premierleague.com.evil.example/x")


def test_rejects_a_score_that_contradicts_a_scheduled_result_status():
    result = validate_candidate(_candidate(
        dataset="results",
        field_name="home_score",
        proposed_value="2",
        quoted_evidence="Full time: 2-1",
        result_status="scheduled",
    ))
    assert result.outcome == "REJECT"
    assert "SCORE_CONTRADICTS_RESULT_STATUS" in result.reasons


def test_rejects_non_ascii_digits_without_raising():
    result = validate_candidate(_candidate(
        dataset="results",
        field_name="home_score",
        proposed_value="\u00b2",
        quoted_evidence="Score: \u00b2",
    ))
    assert result.outcome == "REJECT"
    assert "SCORE_NOT_A_NON_NEGATIVE_INTEGER" in result.reasons


def test_rejects_adjudication_sources_without_a_host():
    result = validate_candidate(
        _candidate(adjudication={
            "sources": ["https:///match/1", "https://www.premierleague.com/match/1"],
            "reason": "Two sources",
        }),
        contradicts_observation=True,
    )
    assert result.outcome == "REJECT"
    assert "ADJUDICATION_SOURCES_MUST_BE_HTTPS" in result.reasons


def test_accepts_a_valid_kickoff_utc_candidate():
    result = validate_candidate(_candidate(
        field_name="kickoff_utc",
        proposed_value="2026-12-20T15:00:00Z",
        quoted_evidence="Kick-off 2026-12-20T15:00:00Z",
    ))
    assert result.outcome == "ACCEPT"


def test_rejects_a_naive_kickoff_utc_candidate():
    result = validate_candidate(_candidate(
        field_name="kickoff_utc",
        proposed_value="2026-12-20T15:00:00",
        quoted_evidence="Kick-off 2026-12-20T15:00:00",
    ))
    assert result.outcome == "REJECT"
    assert "INVALID_KICKOFF_UTC" in result.reasons


def test_accepts_a_local_kickoff_time_and_rejects_a_timezone_bearing_one():
    accepted = validate_candidate(_candidate(
        field_name="kickoff_time_local",
        proposed_value="15:00",
        quoted_evidence="Kick-off 15:00 local",
    ))
    assert accepted.outcome == "ACCEPT"

    rejected = validate_candidate(_candidate(
        field_name="kickoff_time_local",
        proposed_value="2026-12-20T15:00:00+00:00",
        quoted_evidence="Kick-off 2026-12-20T15:00:00+00:00",
    ))
    assert rejected.outcome == "REJECT"
    assert "LOCAL_KICKOFF_TIME_MUST_NOT_HAVE_TIMEZONE" in rejected.reasons


def test_rejects_impossible_or_date_only_local_kickoff_times():
    for value in ("99:99", "24:00", "12:60", "2026-12-20", "25:00"):
        result = validate_candidate(_candidate(
            field_name="kickoff_time_local",
            proposed_value=value,
            quoted_evidence=f"Kick-off {value}",
        ))
        assert result.outcome == "REJECT", value
        assert "INVALID_LOCAL_KICKOFF_TIME" in result.reasons, value


def test_rejects_a_status_inferred_from_a_date_only_quote():
    result = validate_candidate(_candidate(
        field_name="status",
        proposed_value="postponed",
        quoted_evidence="2026-12-20",
    ))
    assert result.outcome == "REJECT"
    assert "STATUS_INFERRED_FROM_DATE" in result.reasons


_OPENLIGADB_QUOTE = (
    '{"matchDateTime":"2026-12-13T19:30:00",'
    '"matchDateTimeUTC":"2026-12-13T18:30:00Z",'
    '"timeZoneID":"W. Europe Standard Time"}'
)


def test_accepts_the_source_local_clock_for_local_kickoff_time():
    result = validate_candidate(_candidate(
        field_name="kickoff_time_local",
        proposed_value="19:30:00",
        quoted_evidence=_OPENLIGADB_QUOTE,
        source_url="https://api.openligadb.de/getmatchdata/bl1/2026/",
    ))
    assert result.outcome == "ACCEPT"


def test_rejects_the_utc_clock_for_local_kickoff_time():
    result = validate_candidate(_candidate(
        field_name="kickoff_time_local",
        proposed_value="18:30:00",
        quoted_evidence=_OPENLIGADB_QUOTE,
        source_url="https://api.openligadb.de/getmatchdata/bl1/2026/",
    ))
    assert result.outcome == "REJECT"
    assert "LOCAL_TIME_MATCHES_UTC_NOT_SOURCE_LOCAL_TIME" in result.reasons


def test_rejects_the_local_clock_for_utc_kickoff_time():
    result = validate_candidate(_candidate(
        field_name="kickoff_utc",
        proposed_value="2026-12-13T19:30:00Z",
        quoted_evidence=_OPENLIGADB_QUOTE,
        source_url="https://api.openligadb.de/getmatchdata/bl1/2026/",
    ))
    assert result.outcome == "REJECT"
    assert "UTC_TIME_MATCHES_SOURCE_LOCAL_TIME" in result.reasons


def test_accepts_official_label_time_when_it_derives_the_utc_value():
    quote = '{"kickoff":{"millis":1797775200000,"label":"Sun 20 Dec 2026, 14:00 GMT"}}'
    result = validate_candidate(_candidate(
        field_name="kickoff_utc",
        proposed_value="2026-12-20T14:00:00Z",
        quoted_evidence=quote,
        source_url="https://footballapi.pulselive.com/football/fixtures?compSeasons=841",
    ))
    assert result.outcome == "ACCEPT"


def test_rejects_a_fractional_millisecond_quote():
    quote = '{"kickoff":{"millis":1797775200000.5}}'
    result = validate_candidate(_candidate(
        field_name="kickoff_utc",
        proposed_value="2026-12-20T14:00:00Z",
        quoted_evidence=quote,
        source_url="https://footballapi.pulselive.com/football/fixtures?compSeasons=841",
    ))
    assert result.outcome == "REJECT"
    assert "QUOTE_DOES_NOT_CONTAIN_VALUE" in result.reasons


def test_rejects_a_quote_whose_label_contradicts_millis():
    quote = '{"kickoff":{"millis":1797775200000,"label":"Sun 20 Dec 2026, 15:00 GMT"}}'
    result = validate_candidate(_candidate(
        field_name="kickoff_utc",
        proposed_value="2026-12-20T14:00:00Z",
        quoted_evidence=quote,
        source_url="https://footballapi.pulselive.com/football/fixtures?compSeasons=841",
    ))
    assert result.outcome == "REJECT"
    assert "QUOTE_DOES_NOT_CONTAIN_VALUE" in result.reasons


def test_rejects_a_utc_value_that_contradicts_the_official_label_time():
    quote = '{"kickoff":{"millis":1797775200000,"label":"Sun 20 Dec 2026, 14:00 GMT"}}'
    result = validate_candidate(_candidate(
        field_name="kickoff_utc",
        proposed_value="2026-12-20T15:00:00Z",
        quoted_evidence=quote,
        source_url="https://footballapi.pulselive.com/football/fixtures?compSeasons=841",
    ))
    assert result.outcome == "REJECT"
    assert "QUOTE_DOES_NOT_CONTAIN_VALUE" in result.reasons


def test_official_host_is_limited_to_the_fixture_path():
    assert is_allowlisted_host(
        "https://footballapi.pulselive.com/football/fixtures?compSeasons=841"
    )
    assert not is_allowlisted_host("https://footballapi.pulselive.com/admin/keys")
    assert not is_allowlisted_host(
        "https://footballapi.pulselive.com/football/../../admin/keys"
    )
