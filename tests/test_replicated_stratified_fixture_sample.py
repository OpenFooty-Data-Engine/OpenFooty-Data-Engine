import json
from datetime import datetime

from openfooty.replicated_stratified_fixture_sample import build_replicated_audit


def timestamp(value):
    return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())


def event(event_id, comp_id, status="notstarted", country="KE", user_count=100):
    return {
        "event_id": str(event_id),
        "kickoff_utc": "2026-11-21T12:00:00Z",
        "kickoff_timestamp": timestamp("2026-11-21T12:00:00Z"),
        "status": status,
        "country_alpha2": country,
        "country_stratum": country,
        "country_name": country,
        "tournament_id": comp_id + 1000,
        "tournament_name": f"League {comp_id}",
        "unique_tournament_id": str(comp_id),
        "unique_tournament_name": f"Unique League {comp_id}",
        "competition_sampling_id": f"unique:{comp_id}",
        "competition_metadata_missing": False,
        "provider_user_count": user_count,
        "home_team_id": f"h-{event_id}",
        "home_team_name": "Home",
        "away_team_id": f"a-{event_id}",
        "away_team_name": "Away",
    }


def report():
    return {
        "generated_at_utc": "2026-11-20T19:15:07Z",
        "results": [{
            "name": "next_day_schedule",
            "schedule_summary": {"requested_date_utc": "2026-11-21"},
        }],
    }


def test_replicated_builder_samples_two_per_non_singleton_and_censuses_singleton():
    frame = [
        event(1, 101), event(2, 101), event(3, 101),
        event(4, 202, country="NG"), event(5, 202, country="NG"),
        event(6, 303, country="ZA"),
    ]
    manifest, summary, snapshot, allocation = build_replicated_audit(
        report(), frame, seed=41, source_run_id="source-1"
    )
    assert summary["frame_event_count"] == 6
    assert summary["sample_event_count"] == 5
    assert summary["singleton_strata_count"] == 1
    assert summary["replicated_strata_count"] == 2
    assert summary["all_non_singleton_strata_sampled_at_least_twice"] is True
    assert len(snapshot) == 6
    assert len(manifest["sample"]) == 5
    assert allocation["allocation_rule"] == "census_singletons_and_sample_two_per_non_singleton_stratum"
    for row in manifest["sample"]:
        assert row["inclusion_probability"] == row["stratum_sample_size"] / row["stratum_population_size"]
        assert row["design_weight"] == 1 / row["inclusion_probability"]


def test_replicated_builder_is_deterministic_and_keeps_original_frame_unchanged():
    frame = [event(1, 101), event(2, 101), event(3, 101)]
    before = json.loads(json.dumps(frame))
    first, _, _, _ = build_replicated_audit(report(), frame, seed=7, source_run_id="source-1")
    second, _, _, _ = build_replicated_audit(report(), frame, seed=7, source_run_id="source-1")
    assert [x["event_id"] for x in first["sample"]] == [x["event_id"] for x in second["sample"]]
    assert frame == before


def test_manifest_records_frame_and_allocation_hashes():
    frame = [event(1, 101), event(2, 101)]
    manifest, summary, _, _ = build_replicated_audit(
        report(), frame, seed=9, source_run_id="source-2"
    )
    assert len(manifest["frame_sha256"]) == 64
    assert len(manifest["allocation_sha256"]) == 64
    assert summary["manifest_sha256"] == manifest["manifest_sha256"]
    assert manifest["canonical_ingestion"] is False
    assert manifest["model_use_authorized"] is False
