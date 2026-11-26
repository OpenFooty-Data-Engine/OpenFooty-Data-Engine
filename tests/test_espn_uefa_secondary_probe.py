from __future__ import annotations

from openfooty.espn_uefa_secondary_probe import (
    _canonical_team_key,
    _kickoff_utc,
    _team_key,
    audit_payloads,
)


def _event(event_id: str, home: str, away: str, kickoff: str) -> dict:
    return {
        "id": event_id,
        "date": kickoff,
        "season": {"year": 2026},
        "competitions": [{
            "timeValid": True,
            "status": {"type": {"name": "STATUS_SCHEDULED", "state": "pre", "completed": False}},
            "competitors": [
                {"homeAway": "home", "team": {"id": f"{event_id}-h", "displayName": home}},
                {"homeAway": "away", "team": {"id": f"{event_id}-a", "displayName": away}},
            ],
        }],
    }


def _reference() -> dict:
    return {
        "timezone": "Europe/Brussels",
        "competitions": [
            {
                "slug": "uefa.europa",
                "name": "UEFA Europa League",
                "official_source_url": "https://example.test/uel",
                "published_date": "2026-11-25",
                "matchdays": [
                    {
                        "matchday": 6,
                        "date": "2026-12-10",
                        "fixtures": [{
                            "date": "2026-12-10",
                            "home": "Beşiktaş",
                            "away": "N.E.C. Nijmegen",
                            "kickoff_local": "18:45",
                        }],
                    },
                    {
                        "matchday": 7,
                        "date": "2027-01-21",
                        "fixtures": [{
                            "date": "2027-01-21",
                            "home": "Beşiktaş",
                            "away": "Union SG",
                            "kickoff_local": "18:45",
                        }],
                    },
                ],
            },
            {
                "slug": "uefa.europa.conf",
                "name": "UEFA Conference League",
                "official_source_url": "https://example.test/uecl",
                "published_date": "2026-11-25",
                "matchdays": [
                    {
                        "matchday": 5,
                        "date": "2026-12-10",
                        "fixtures": [{
                            "date": "2026-12-10",
                            "home": "Kairat Almaty",
                            "away": "Universitatea Craiova",
                            "kickoff_local": "16:30",
                        }],
                    },
                    {
                        "matchday": 6,
                        "date": "2026-12-17",
                        "fixtures": [{
                            "date": "2026-12-17",
                            "home": "Ajax",
                            "away": "Getafe",
                            "kickoff_local": "21:00",
                        }],
                    },
                ],
            },
        ],
    }


def test_unicode_team_normalisation_and_cet_conversion() -> None:
    assert _team_key("Beşiktaş") == _team_key("Besiktas")
    assert _team_key("N.E.C. Nijmegen") == _team_key("NEC Nijmegen")
    assert _kickoff_utc("2026-12-10", "18:45", "Europe/Brussels") == "2026-12-10T17:45:00Z"


def test_explicit_team_aliases_are_competition_scoped() -> None:
    assert _canonical_team_key("AGF", "uefa.europa.conf") == (_team_key("Aarhus"), True)
    assert _canonical_team_key("Lillestrom", "uefa.europa") == (_team_key("Lillestrøm"), True)
    assert _canonical_team_key("TSG Hoffenheim", "uefa.europa") == (_team_key("Hoffenheim"), True)
    assert _canonical_team_key("TSG Hoffenheim", "uefa.europa.conf") == (_team_key("TSG Hoffenheim"), False)


def test_official_schedule_probe_matches_four_distinct_matchdays() -> None:
    reference = _reference()
    payloads = {
        "uefa.europa|2026-12-10": {"events": [_event("uel-6", "Besiktas", "NEC Nijmegen", "2026-12-10T17:45:00Z")]},
        "uefa.europa|2027-01-21": {"events": [_event("uel-7", "Besiktas", "Union St.-Gilloise", "2027-01-21T17:45:00Z")]},
        "uefa.europa.conf|2026-12-10": {"events": [_event("uecl-5", "Kairat Almaty", "CSU Craiova", "2026-12-10T15:30:00Z")]},
        "uefa.europa.conf|2026-12-17": {"events": [_event("uecl-6", "Ajax Amsterdam", "Getafe", "2026-12-17T20:00:00Z")]},
    }
    report = audit_payloads(payloads, reference)
    assert report["summary"]["official_fixtures_expected"] == 4
    assert report["summary"]["provider_events_returned"] == 4
    assert report["summary"]["ordered_pairings_matched"] == 4
    assert report["summary"]["kickoff_utc_matches"] == 4
    assert report["summary"]["time_valid_true"] == 4
    assert report["summary"]["scheduled_status_matches"] == 4
    assert report["qualification"]["status"] == "CANDIDATE_ONLY"


def test_probe_fails_when_kickoff_or_status_disagrees() -> None:
    reference = _reference()
    payloads = {
        "uefa.europa|2026-12-10": {"events": [_event("uel-6", "Besiktas", "NEC Nijmegen", "2026-12-10T18:45:00Z")]},
        "uefa.europa|2027-01-21": {"events": [_event("uel-7", "Besiktas", "Union St.-Gilloise", "2027-01-21T17:45:00Z")]},
        "uefa.europa.conf|2026-12-10": {"events": [_event("uecl-5", "Kairat Almaty", "CSU Craiova", "2026-12-10T15:30:00Z")]},
        "uefa.europa.conf|2026-12-17": {"events": [_event("uecl-6", "Ajax Amsterdam", "Getafe", "2026-12-17T20:00:00Z")]},
    }
    payloads["uefa.europa|2026-12-10"]["events"][0]["competitions"][0]["timeValid"] = False
    report = audit_payloads(payloads, reference)
    assert report["summary"]["ordered_pairings_matched"] == 4
    assert report["summary"]["kickoff_utc_matches"] == 4
    assert report["summary"]["time_valid_true"] == 3
    assert report["qualification"]["status"] == "QUARANTINE_ONLY"
