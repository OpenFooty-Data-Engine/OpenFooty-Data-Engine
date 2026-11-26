from __future__ import annotations

from openfooty.espn_uefa_secondary_probe import _canonical_team_key, _kickoff_utc, _team_key, audit_payloads


def _event(event_id: str, home: str, away: str, kickoff: str) -> dict:
    return {
        "id": event_id,
        "date": kickoff,
        "season": {"year": 2026},
        "competitions": [{
            "timeValid": True,
            "status": {"type": {"name": "STATUS_SCHEDULED", "state": "pre", "completed": False}},
            "competitors": [
                {"homeAway": "home", "team": {"id": "1", "displayName": home}},
                {"homeAway": "away", "team": {"id": "2", "displayName": away}},
            ],
        }],
    }


def test_unicode_team_normalisation_and_cet_conversion() -> None:
    assert _team_key("Beşiktaş") == _team_key("Besiktas")
    assert _team_key("N.E.C. Nijmegen") == _team_key("NEC Nijmegen")
    assert _kickoff_utc("2026-12-10", "18:45", "Europe/Brussels") == "2026-12-10T17:45:00Z"


def test_official_schedule_probe_matches_both_candidate_competitions() -> None:
    reference = {
        "date": "2026-12-10",
        "timezone": "Europe/Brussels",
        "competitions": [
            {
                "slug": "uefa.europa",
                "name": "UEFA Europa League",
                "matchday": 6,
                "official_source_url": "https://example.test/uel",
                "published_date": "2026-11-25",
                "fixtures": [{"date": "2026-12-10", "home": "Beşiktaş", "away": "N.E.C. Nijmegen", "kickoff_local": "18:45"}],
            },
            {
                "slug": "uefa.europa.conf",
                "name": "UEFA Conference League",
                "matchday": 5,
                "official_source_url": "https://example.test/uecl",
                "published_date": "2026-11-25",
                "fixtures": [{"date": "2026-12-10", "home": "Kairat Almaty", "away": "Universitatea Craiova", "kickoff_local": "16:30"}],
            },
        ],
    }
    payloads = {
        "uefa.europa": {"events": [_event("uel-1", "Besiktas", "NEC Nijmegen", "2026-12-10T17:45:00Z")]},
        "uefa.europa.conf": {"events": [_event("uecl-1", "Kairat Almaty", "Universitatea Craiova", "2026-12-10T15:30:00Z")]},
    }
    report = audit_payloads(payloads, reference, {"uefa.europa": {}, "uefa.europa.conf": {}})
    assert report["summary"]["official_fixtures_expected"] == 2
    assert report["summary"]["ordered_pairings_matched"] == 2
    assert report["summary"]["kickoff_utc_matches"] == 2
    assert report["qualification"]["status"] == "CANDIDATE_ONLY"


def test_probe_fails_when_kickoff_or_status_disagrees() -> None:
    reference = {
        "date": "2026-12-10",
        "timezone": "Europe/Brussels",
        "competitions": [{
            "slug": "uefa.europa",
            "name": "UEFA Europa League",
            "matchday": 6,
            "official_source_url": "https://example.test/uel",
            "published_date": "2026-11-25",
            "fixtures": [{"date": "2026-12-10", "home": "AZ Alkmaar", "away": "Sturm Graz", "kickoff_local": "18:45"}],
        }, {
            "slug": "uefa.europa.conf",
            "name": "UEFA Conference League",
            "matchday": 5,
            "official_source_url": "https://example.test/uecl",
            "published_date": "2026-11-25",
            "fixtures": [],
        }],
    }
    payloads = {
        "uefa.europa": {"events": [_event("uel-1", "AZ Alkmaar", "Sturm Graz", "2026-12-10T18:45:00Z")]},
        "uefa.europa.conf": {"events": []},
    }
    report = audit_payloads(payloads, reference)
    assert report["summary"]["ordered_pairings_matched"] == 1
    assert report["summary"]["kickoff_utc_matches"] == 0
    assert report["qualification"]["status"] == "QUARANTINE_ONLY"


def test_explicit_team_aliases_are_competition_scoped() -> None:
    assert _canonical_team_key("AGF", "uefa.europa.conf") == (_team_key("Aarhus"), True)
    assert _canonical_team_key("Lillestrom", "uefa.europa") == (_team_key("Lillestrøm"), True)
    assert _canonical_team_key("TSG Hoffenheim", "uefa.europa") == (_team_key("Hoffenheim"), True)
    assert _canonical_team_key("TSG Hoffenheim", "uefa.europa.conf") == (_team_key("TSG Hoffenheim"), False)
