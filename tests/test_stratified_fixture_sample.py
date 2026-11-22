import json
from datetime import datetime
import pytest
from openfooty.stratified_fixture_sample import build_stratified_sample, load_eligible_frame


def timestamp(value):
    return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())


def event(event_id, country, comp_id, user_count, status, kickoff="2026-11-21T12:00:00Z"):
    return {
        "id": event_id, "startTimestamp": timestamp(kickoff), "status": {"type": status},
        "homeTeam": {"id": f"h-{event_id}", "name": "Home"},
        "awayTeam": {"id": f"a-{event_id}", "name": "Away"},
        "tournament": {
            "id": comp_id + 1000, "name": f"League {comp_id}",
            "category": {"name": country, "country": {"alpha2": country, "name": country}},
            "uniqueTournament": {"id": comp_id, "name": f"Unique League {comp_id}", "userCount": user_count},
        },
    }


def write_evidence(root, pages):
    root.mkdir(parents=True, exist_ok=True)
    results, total = [], len(pages)
    for number, events in enumerate(pages, start=1):
        name = "next_day_schedule" if number == 1 else f"next_day_schedule_page_{number}"
        raw = f"{name}.raw"
        (root / raw).write_text(json.dumps({"events": events}), encoding="utf-8")
        results.append({
            "name": name, "http_status": 200, "raw_file": raw,
            "validation": {"valid": True, "success": True},
            "schedule_summary": {"page": number, "total_pages": total, "requested_date_utc": "2026-11-21"},
        })
    (root / "qualification_report.json").write_text(json.dumps({
        "source_id": "sportsapipro", "decision": "QUALIFICATION_SAMPLES_CAPTURED",
        "generated_at_utc": "2026-11-20T19:15:07Z",
        "results": results, "schedule_audit": {"page_sampling": {
            "all_pages_fetched": True, "total_pages_reported": total,
            "sampled_pages": list(range(1, total + 1)),
            "sampled_event_rows": sum(len(page) for page in pages),
            "sampled_unique_event_ids": sum(len(page) for page in pages),
            "duplicate_event_ids_across_sampled_pages": 0,
        }},
    }), encoding="utf-8")


def test_frame_filters_exact_utc_day_and_validates_pages(tmp_path):
    write_evidence(tmp_path, [[
        event(1, "KE", 101, 10, "notstarted"),
        event(2, "KE", 101, 10, "postponed"),
        event(3, "NG", 202, 200, "notstarted"),
    ], [
        event(4, "NG", 202, 200, "finished"),
        event(5, "KE", 303, 500, "notstarted", "2026-11-22T00:00:00Z"),
    ]])
    _, frame = load_eligible_frame(tmp_path)
    assert {row["event_id"] for row in frame} == {"1", "2", "3", "4"}


def test_sample_is_deterministic_and_covers_each_nonempty_stratum(tmp_path):
    write_evidence(tmp_path, [[
        event(1, "KE", 101, 10, "notstarted"),
        event(2, "KE", 101, 10, "postponed"),
        event(3, "NG", 202, 200, "notstarted"),
        event(4, "NG", 202, 200, "finished"),
        event(5, "KE", 303, 500, "notstarted"),
        event(6, "NG", 404, 1000, "notstarted"),
    ]])
    report, frame = load_eligible_frame(tmp_path)
    first, summary, _ = build_stratified_sample(report, frame, seed=42)
    second, _, _ = build_stratified_sample(report, frame, seed=42)
    assert [row["event_id"] for row in first["sample"]] == [row["event_id"] for row in second["sample"]]
    assert summary["sample_event_count"] == summary["strata_count"]
    assert summary["country_count_in_sample"] == 2
    assert all(row["design_weight"] >= 1 for row in first["sample"])


def test_frame_preserves_missing_country_code_as_unmapped(tmp_path):
    international = event(10, "International Youth", 101, 10, "notstarted")
    international["tournament"]["category"]["country"] = {}
    international["tournament"]["category"].pop("alpha2", None)
    write_evidence(tmp_path, [[international]])
    _, frame = load_eligible_frame(tmp_path)
    assert frame[0]["country_alpha2"] is None
    assert frame[0]["country_stratum"] == "UNMAPPED:International Youth"


def test_finished_future_kickoff_is_flagged_against_capture_time(tmp_path):
    write_evidence(tmp_path, [[
        event(1, "KE", 101, 10, "finished"),
        event(2, "NG", 202, 200, "notstarted"),
    ]])
    report, frame = load_eligible_frame(tmp_path)
    manifest, summary, _ = build_stratified_sample(report, frame, seed=9)
    selected = {row["event_id"]: row for row in manifest["sample"]}
    assert summary["temporal_status_anomaly_count_in_frame"] == 1
    assert selected["1"]["status_temporal_anomaly"] is True
    assert selected["2"]["status_temporal_anomaly"] is False


def test_frame_preserves_events_with_missing_competition_metadata(tmp_path):
    incomplete = event(11, "KE", 101, 10, "notstarted")
    incomplete["tournament"].pop("uniqueTournament")
    incomplete["status"] = {}
    write_evidence(tmp_path, [[incomplete]])
    report, frame = load_eligible_frame(tmp_path)
    manifest, summary, _ = build_stratified_sample(report, frame, seed=17)
    assert len(frame) == 1
    assert frame[0]["unique_tournament_id"] is None
    assert frame[0]["provider_user_count"] is None
    assert frame[0]["status"] == "unknown"
    assert manifest["sample"][0]["provider_prominence_decile"] == "UNRANKED"
    assert summary["unranked_competition_event_count"] == 1


def test_frame_hash_includes_temporal_anomaly_and_unmapped_category():
    report = {
        "results": [{"name": "next_day_schedule", "schedule_summary": {"requested_date_utc": "2026-11-21"}}],
        "generated_at_utc": "2026-11-20T19:15:07Z",
    }
    base = {
        "event_id": "99", "kickoff_timestamp": 1795262400, "status": "finished",
        "country_alpha2": None, "country_stratum": "UNMAPPED:World",
        "unique_tournament_id": None, "competition_sampling_id": "event:99",
        "provider_user_count": None, "unique_tournament_name": "unknown",
        "home_team_id": "h-99", "away_team_id": "a-99",
    }
    first = dict(base)
    second = dict(base, country_stratum="UNMAPPED:Europe Amateur")
    _, summary_a, _ = build_stratified_sample(report, [first], seed=1)
    _, summary_b, _ = build_stratified_sample(report, [second], seed=1)
    assert summary_a["frame_sha256"] != summary_b["frame_sha256"]
    assert summary_a["temporal_status_anomaly_count_in_frame"] == 1


def test_frame_rejects_duplicate_event_ids(tmp_path):
    duplicate = event(1, "KE", 101, 10, "notstarted")
    write_evidence(tmp_path, [[duplicate], [duplicate]])
    with pytest.raises(ValueError, match="Duplicate event ID"):
        load_eligible_frame(tmp_path)


def test_frame_rejects_missing_page_evidence(tmp_path):
    write_evidence(tmp_path, [[event(1, "KE", 101, 10, "notstarted")]])
    path = tmp_path / "qualification_report.json"
    report = json.loads(path.read_text(encoding="utf-8"))
    report["schedule_audit"]["page_sampling"]["total_pages_reported"] = 2
    report["schedule_audit"]["page_sampling"]["all_pages_fetched"] = False
    path.write_text(json.dumps(report), encoding="utf-8")
    with pytest.raises(ValueError, match="all reported schedule pages"):
        load_eligible_frame(tmp_path)
