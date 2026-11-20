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
