from __future__ import annotations

from openfooty.api_ninjas_identity_queue import build_team_identity_queue, normalize_name


def _trial(rows):
    return {
        "generated_at_utc": "2026-11-27T19:00:00Z",
        "api_ninjas": {"observations": rows},
    }


def _row(team_id, team_name, *, league="epl", game_id="fixture-1"):
    return {
        "league": league,
        "game_id": game_id,
        "home_team_id": team_id,
        "home_team": team_name,
        "away_team_id": "opponent",
        "away_team": "Opponent",
    }


def _aliases():
    return {
        "target_season": "2026-27",
        "verified_events": [{
            "target_competition": "Premier League",
            "official_fixture_label": "Alpha FC v Beta FC",
            "kickoff_utc": "2026-11-28T15:00:00Z",
            "provider_observations": [{
                "provider": "football_data",
                "home_team_id": "101",
                "home_team": "Alpha FC",
                "away_team_id": "102",
                "away_team": "Beta FC",
            }],
            "official_evidence": {
                "publisher": "Premier League",
                "url": "https://example.com/fixture",
                "event_context": "same_event_and_exact_utc_kickoff",
            },
        }],
    }


def test_normalize_name_is_unicode_aware_and_non_mutating():
    value = "Bayern München"
    assert normalize_name(value) == "bayern munchen"
    assert value == "Bayern München"


def test_exact_name_creates_manual_review_candidate_not_canonical_mapping():
    report = build_team_identity_queue(
        _trial([_row("ninjas-alpha", "Alpha FC")]),
        _aliases(),
    )
    item = next(row for row in report["items"] if row["provider_team_id"] == "ninjas-alpha")
    assert item["resolution_status"] == "single_official_name_candidate_manual_review"
    assert item["candidate_official_team_names"] == ["Alpha FC"]
    assert item["canonical_team_id"] is None
    assert item["automatic_promotion"] is False
    assert report["automatic_identity_promotions"] == 0


def test_unknown_name_is_not_fuzzy_matched_or_called_a_mismatch():
    report = build_team_identity_queue(
        _trial([_row("ninjas-alpha", "Alpha Football Club")]),
        _aliases(),
    )
    item = next(row for row in report["items"] if row["provider_team_id"] == "ninjas-alpha")
    assert item["resolution_status"] == "no_exact_official_name_candidate"
    assert item["candidate_official_team_names"] == []
    assert report["summary"]["no_exact_official_name_candidate"] == 2


def test_conflicting_provider_id_names_are_held():
    rows = [
        _row("ninjas-alpha", "Alpha FC", game_id="fixture-1"),
        _row("ninjas-alpha", "Different FC", game_id="fixture-2"),
    ]
    report = build_team_identity_queue(_trial(rows), _aliases())
    item = next(row for row in report["items"] if row["provider_team_id"] == "ninjas-alpha")
    assert item["resolution_status"] == "provider_id_name_conflict"
    assert item["canonical_team_id"] is None
    assert report["summary"]["provider_id_name_conflicts"] == 1


def test_unmapped_competition_is_explicit():
    report = build_team_identity_queue(
        _trial([_row("ninjas-alpha", "Alpha FC", league="unknown")]),
        _aliases(),
    )
    item = next(row for row in report["items"] if row["provider_team_id"] == "ninjas-alpha")
    assert item["resolution_status"] == "competition_not_in_alias_register"


def test_alias_evidence_is_scoped_to_competition():
    aliases = _aliases()
    aliases["verified_events"][0]["target_competition"] = "Bundesliga"
    report = build_team_identity_queue(
        _trial([_row("ninjas-alpha", "Alpha FC", league="epl")]),
        aliases,
    )
    item = next(row for row in report["items"] if row["provider_team_id"] == "ninjas-alpha")
    assert item["resolution_status"] == "no_exact_official_name_candidate"


def test_repeated_team_observations_never_assign_canonical_identity():
    rows = [
        _row("ninjas-alpha", "Alpha FC", game_id="fixture-1"),
        _row("ninjas-alpha", "Alpha FC", game_id="fixture-2"),
    ]
    report = build_team_identity_queue(_trial(rows), _aliases())
    item = next(row for row in report["items"] if row["provider_team_id"] == "ninjas-alpha")
    assert item["resolution_status"] == "single_official_name_candidate_manual_review"
    assert item["canonical_team_id"] is None
    assert item["automatic_promotion"] is False
    assert report["canonical_team_ids_assigned"] == 0
    assert report["automatic_identity_promotions"] == 0
