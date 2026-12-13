from openfooty.fixture_verification_records import build_verification_records


def test_public_evidence_joins_to_private_manifest_and_leaves_unsupported_fields_pending():
    manifest = {
        "sample": [{
            "event_id": "private-123",
            "home_team_name": "Home FC",
            "away_team_name": "Away FC",
            "tournament_name": "Premier Division",
            "unique_tournament_name": "League",
            "country_name": "England",
            "country_alpha2": "GB",
            "kickoff_utc": "2026-11-21T14:00:00Z",
            "status": "finished",
            "design_weight": 1,
        }]
    }
    evidence_packet = {
        "cases": [{
            "fixture": {
                "home_team_name": "Home FC",
                "away_team_name": "Away FC",
                "tournament_name": "Premier Division",
                "date_utc": "2026-11-21",
            },
            "field_results": {
                "home_team": {
                    "outcome": "match",
                    "evidence": [{
                        "source_id": "official-league",
                        "source_family_id": "unresolved:official-league",
                        "url": "https://example.org/match",
                        "independence_status": "unknown",
                        "retrieved_at_utc": "2026-11-20T22:04:31Z",
                        "observed_value": "Home FC",
                    }],
                },
                "status": {
                    "outcome": "match",
                    "adjudication": "walkover",
                    "evidence": [{
                        "source_id": "official-league",
                        "source_family_id": "unresolved:official-league",
                        "url": "https://example.org/match",
                        "independence_status": "unknown",
                        "retrieved_at_utc": "2026-11-20T22:04:31Z",
                        "observed_value": "Away walkover win",
                    }],
                },
            },
        }]
    }

    records = build_verification_records(manifest, evidence_packet)
    fields = records[0]["field_results"]
    assert fields["home_team"]["provider_value"] == {"home_team_name": "Home FC"}
    assert fields["home_team"]["outcome"] == "match"
    assert fields["status"]["adjudication"] == "walkover"
    assert fields["away_team"]["outcome"] == "not_checked"
    assert fields["kickoff_utc"]["outcome"] == "not_checked"


def test_public_evidence_join_rejects_ambiguous_private_manifest_match():
    row = {
        "event_id": "one",
        "home_team_name": "Home FC",
        "away_team_name": "Away FC",
        "tournament_name": "League",
        "unique_tournament_name": "League",
        "country_name": "England",
        "country_alpha2": "GB",
        "kickoff_utc": "2026-11-21T14:00:00Z",
        "status": "finished",
        "design_weight": 1,
    }
    duplicate = {**row, "event_id": "two"}
    packet = {
        "cases": [{
            "fixture": {
                "home_team_name": "Home FC",
                "away_team_name": "Away FC",
                "tournament_name": "League",
                "date_utc": "2026-11-21",
            },
            "field_results": {},
        }]
    }
    import pytest

    with pytest.raises(ValueError, match="found 2"):
        build_verification_records({"sample": [row, duplicate]}, packet)


def test_public_evidence_event_context_is_derived_and_preserved():
    manifest = {
        "sample": [{
            "event_id": "private-456",
            "home_team_name": "Nantes",
            "away_team_name": "Grenoble Foot 38",
            "tournament_name": "Ligue 2",
            "unique_tournament_name": "Ligue 2",
            "kickoff_utc": "2026-11-21T13:00:00Z",
            "design_weight": 1,
        }]
    }
    context = {
        "competition": "Ligue 2 BKT",
        "competition_alias_basis": "Sponsor-branded name for Ligue 2.",
        "home_team": "FC Nantes",
        "home_team_alias_basis": "Official full name; provider short label.",
        "away_team": "Grenoble Foot 38",
        "kickoff_utc": "2026-11-23T19:45:00Z",
        "rescheduled_from_kickoff_utc": "2026-11-21T13:00:00Z",
        "rescheduled_to_kickoff_utc": "2026-11-23T19:45:00Z",
        "event_identity_basis": "Both official clubs confirm the LFP rescheduling.",
    }
    source = {
        "source_id": "fcnantes",
        "source_family_id": "unresolved:fcnantes",
        "url": "https://www.fcnantes.com/match",
        "independence_status": "unknown",
        "retrieved_at_utc": "2026-11-20T22:04:31Z",
        "observed_value": "FC Nantes vs Grenoble Foot 38, moved to 23 November 20:45 CET",
        "event_context": context,
    }
    packet = {
        "cases": [{
            "fixture": {
                "home_team_name": "Nantes",
                "away_team_name": "Grenoble Foot 38",
                "tournament_name": "Ligue 2",
                "date_utc": "2026-11-21",
            },
            "field_results": {
                "home_team": {"outcome": "alias_only", "evidence": [source]},
            },
        }]
    }
    records = build_verification_records(manifest, packet)
    event_context = records[0]["field_results"]["home_team"]["evidence"][0]["event_context"]
    assert event_context["status"] == "rescheduled_same_event"
    assert event_context["identity_match_basis"]["home_team"] == "documented_alias"


def test_summary_accepts_normalized_event_context_records():
    from openfooty.fixture_verification import build_verification_summary

    manifest = {
        "sample": [{
            "event_id": "private-789",
            "home_team_name": "Nantes",
            "away_team_name": "Grenoble Foot 38",
            "tournament_name": "Ligue 2",
            "unique_tournament_name": "Ligue 2",
            "kickoff_utc": "2026-11-21T13:00:00Z",
            "design_weight": 1,
            "stratum": {"country": "FR", "status": "postponed"},
            "stratum_event_count": 1,
            "stratum_competition_count": 1,
        }]
    }
    context = {
        "competition": "Ligue 2 BKT",
        "competition_alias_basis": "Sponsor-branded name for Ligue 2.",
        "home_team": "FC Nantes",
        "home_team_alias_basis": "Official full name; provider short label.",
        "away_team": "Grenoble Foot 38",
        "kickoff_utc": "2026-11-23T19:45:00Z",
        "rescheduled_from_kickoff_utc": "2026-11-21T13:00:00Z",
        "rescheduled_to_kickoff_utc": "2026-11-23T19:45:00Z",
        "event_identity_basis": "Both official clubs confirm the LFP rescheduling.",
    }
    source = {
        "source_id": "fcnantes",
        "source_family_id": "unresolved:fcnantes",
        "url": "https://www.fcnantes.com/match",
        "independence_status": "unknown",
        "retrieved_at_utc": "2026-11-20T22:04:31Z",
        "observed_value": "FC Nantes vs Grenoble Foot 38, moved to 23 November 20:45 CET",
        "event_context": context,
    }
    packet = {"cases": [{
        "fixture": {
            "home_team_name": "Nantes",
            "away_team_name": "Grenoble Foot 38",
            "tournament_name": "Ligue 2",
            "date_utc": "2026-11-21",
        },
        "field_results": {
            "home_team": {"outcome": "alias_only", "evidence": [source]},
            "status": {"outcome": "match", "adjudication": "postponed", "evidence": [source]},
        },
    }]}
    records = build_verification_records(manifest, packet)
    summary = build_verification_summary(manifest, records)
    assert summary["event_context_summary"]["status_counts"]["rescheduled_same_event"] == 2
