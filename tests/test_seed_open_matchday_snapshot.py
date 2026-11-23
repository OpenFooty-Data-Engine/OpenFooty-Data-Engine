import pytest

from openfooty.seed_open_matchday_snapshot import prepare_baseline


def _snapshot():
    rows = []
    for competition_id in ("esp-segunda", "ita-serie-b", "fra-ligue-2"):
        for index in range(247):
            fixture_id = f"{competition_id}-{index}"
            rows.append({
                "fixture_id": fixture_id,
                "competition_id": competition_id,
                "season": "2026/27",
                "home_team": f"Home {index}",
                "away_team": f"Away {index}",
                "source_record_id": None,
                "status": "unknown",
                "record_hash": "a" * 64,
                "source_payload_sha256": "b" * 64,
            })
    return {
        "source_id": "open-matchday",
        "generated_at_utc": "2026-11-23T14:18:36Z",
        "fixture_count": len(rows),
        "fixtures": rows,
    }


def test_retained_artifact_is_validated_and_season_is_added():
    baseline = prepare_baseline(_snapshot())
    assert baseline["season"] == "2026/27"
    assert baseline["fixture_count"] == 741
    assert baseline["baseline_seeded_from_retained_artifact"] is True
    assert baseline["baseline_seed_artifact_run_id"] == 45192774626


def test_wrong_source_or_fixture_count_is_rejected():
    snapshot = _snapshot()
    snapshot["source_id"] = "other"
    with pytest.raises(ValueError, match="source_id"):
        prepare_baseline(snapshot)
    snapshot = _snapshot()
    snapshot["fixture_count"] = 740
    with pytest.raises(ValueError, match="fixture_count"):
        prepare_baseline(snapshot)


def test_duplicate_identity_and_nonunknown_status_are_rejected():
    snapshot = _snapshot()
    snapshot["fixtures"][1]["fixture_id"] = snapshot["fixtures"][0]["fixture_id"]
    with pytest.raises(ValueError, match="duplicate fixture_id"):
        prepare_baseline(snapshot)
    snapshot = _snapshot()
    snapshot["fixtures"][0]["status"] = "scheduled"
    with pytest.raises(ValueError, match="unknown status"):
        prepare_baseline(snapshot)


def test_unallowlisted_competition_and_invalid_hash_are_rejected():
    snapshot = _snapshot()
    snapshot["fixtures"][0]["competition_id"] = "saudi-pro-league"
    with pytest.raises(ValueError, match="three allowlisted"):
        prepare_baseline(snapshot)
    snapshot = _snapshot()
    snapshot["fixtures"][0]["record_hash"] = "not-a-hash"
    with pytest.raises(ValueError, match="valid record_hash"):
        prepare_baseline(snapshot)
