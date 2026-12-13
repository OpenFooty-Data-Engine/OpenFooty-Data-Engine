import pytest

from openfooty.datasportsapi_squad_change_audit import audit_snapshots


def team(team_id, players):
    return {"competition": "Premier League", "provider_team_id": str(team_id),
            "canonical_display_name": "Example FC", "players": players}


def player(player_id, injury=None, suspensions=None):
    return {"player_id": str(player_id), "player_name": f"Player {player_id}",
            "injury": injury, "suspensions": suspensions or []}


def snapshot(at, squads):
    return {"generated_at_utc": at, "squad_snapshots": squads}


def test_adjacent_squad_audit_is_aggregate_only():
    old = snapshot("2026-11-27T06:00:00Z", [team("10", [
        player("1", {"status": "out", "updatedAt": "2026-11-26T06:00:00Z",
                     "expectedReturn": "2026-12-01"}, [{"type": "ban"}]),
        player("2"),
    ])])
    new = snapshot("2026-11-28T06:00:00Z", [team("10", [
        player("1", {"status": "dayToDay", "updatedAt": "2026-11-28T05:00:00Z",
                     "expectedReturn": "2026-11-30"}),
        player("2", {"status": "out", "updatedAt": "2026-11-27T06:00:00Z",
                     "expectedReturn": "2026-12-05"}),
        player("3"),
    ])])
    result = audit_snapshots(old, new)
    assert result["coverage"]["matched_player_records"] == 2
    assert result["coverage"]["player_records_added"] == 1
    assert result["changes"]["matched_players_with_injury_record_change"] == 2
    assert result["changes"]["injury_status_transition_counts"] == {"out -> dayToDay": 1}
    assert result["changes"]["matched_players_with_suspension_record_change"] == 1
    assert result["coverage"]["older_suspension_entries"] == 1
    assert result["coverage"]["newer_suspension_entries"] == 0
    assert result["privacy_boundary"]["player_ids_emitted"] is False
    assert result["privacy_boundary"]["player_names_emitted"] is False
    assert "Player 1" not in str(result)
    assert '"1"' not in str(result)


def test_new_and_removed_sampled_teams_are_counted_separately():
    old = snapshot("2026-11-27T06:00:00Z", [team("10", [player("1")])])
    new = snapshot("2026-11-28T06:00:00Z", [team("20", [player("2"), player("3")])])
    result = audit_snapshots(old, new)
    assert result["snapshots"]["teams_added"] == 1
    assert result["snapshots"]["teams_removed"] == 1
    assert result["coverage"]["player_records_in_newly_sampled_teams"] == 2
    assert result["coverage"]["player_records_in_removed_teams"] == 1


def test_rejects_invalid_snapshot_time_order_or_timezone():
    squads = [team("10", [player("1")])]
    with pytest.raises(ValueError, match="timezone-aware"):
        audit_snapshots(snapshot("2026-11-27T06:00:00", squads),
                        snapshot("2026-11-28T06:00:00Z", squads))
    with pytest.raises(ValueError, match="later"):
        audit_snapshots(snapshot("2026-11-28T06:00:00Z", squads),
                        snapshot("2026-11-28T06:00:00Z", squads))


def test_rejects_duplicate_team_ids():
    duplicate = [team("10", []), team("10", [])]
    with pytest.raises(ValueError, match="Duplicate team snapshot"):
        audit_snapshots(snapshot("2026-11-27T06:00:00Z", duplicate),
                        snapshot("2026-11-28T06:00:00Z", duplicate))

def test_render_markdown_includes_aggregate_counts_without_player_identifiers():
    from openfooty.datasportsapi_squad_change_audit import render_markdown

    old = snapshot("2026-11-27T06:00:00Z", [team("10", [player("1")])])
    new = snapshot("2026-11-28T06:00:00Z", [team("10", [player("1")])])
    rendered = render_markdown(audit_snapshots(old, new))
    assert "Player records" in rendered
    assert "Aggregate-only diagnostics" in rendered
    assert "Player 1" not in rendered
