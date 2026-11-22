from __future__ import annotations

from copy import deepcopy

import pytest

from openfooty.openligadb_match_detail_audit import (
    canonical_hash,
    differing_paths,
    run_audit,
)


def match_payload() -> dict:
    return {
        "matchID": 85382,
        "leagueShortcut": "la1",
        "goals": [
            {"goalID": 1, "goalGetterName": "Player A", "scoreTeam2": 1},
            {"goalID": 2, "goalGetterName": "Player B", "scoreTeam2": 2},
            {"goalID": 3, "goalGetterName": "Player C", "scoreTeam2": 3},
        ],
    }


def response(payload: dict | list, stamp: str) -> dict:
    return {
        "_transport": {
            "http_status": 200,
            "content_type": "application/json",
            "retrieved_at_utc": stamp,
            "body_sha256": "transport-hash",
        },
        "_payload": payload,
    }


def test_canonical_hash_is_stable_for_key_order():
    assert canonical_hash({"a": 1, "b": 2}) == canonical_hash({"b": 2, "a": 1})


def test_differing_paths_identifies_goal_event_fields():
    left = {"goals": [{"goalID": 2, "goalGetterName": "Player A"}]}
    right = {"goals": [{"goalID": 3, "goalGetterName": "Player B"}]}
    assert differing_paths(left, right) == [
        "goals[0].goalGetterName",
        "goals[0].goalID",
    ]


def test_audit_preserves_both_raw_payloads_and_repeats():
    original = match_payload()
    changed = deepcopy(original)
    changed["goals"][1]["goalGetterName"] = "Different player"
    calls = []

    def fetcher(path: str):
        calls.append(path)
        if path.endswith("/2026"):
            return response([original], f"2026-11-17T00:00:0{len(calls)}Z")
        return response(changed, f"2026-11-17T00:00:0{len(calls)}Z")

    report = run_audit(
        repetitions=2,
        delay_seconds=0,
        fetcher=fetcher,
        sleeper=lambda _: None,
    )
    assert calls == [
        "/getmatchdata/la1/2026",
        "/getmatchdata/85382",
        "/getmatchdata/la1/2026",
        "/getmatchdata/85382",
    ]
    assert report["all_endpoint_pairs_match"] is False
    assert report["runs"][0]["differing_json_paths"] == [
        "goals[1].goalGetterName"
    ]
    assert report["runs"][0]["season_match_payload"] == original
    assert report["runs"][0]["single_match_payload"] == changed


def test_audit_rejects_missing_match_id():
    def fetcher(path: str):
        if path.endswith("/2026"):
            return response([], "2026-11-17T00:00:00Z")
        return response({}, "2026-11-17T00:00:01Z")

    with pytest.raises(ValueError, match="Expected exactly one"):
        run_audit(
            repetitions=1,
            delay_seconds=0,
            fetcher=fetcher,
            sleeper=lambda _: None,
        )



def test_audit_spaces_every_request_by_configured_delay():
    original = match_payload()
    calls = []
    delays = []

    def fetcher(path: str):
        calls.append(path)
        payload = [original] if path.endswith("/2026") else original
        return response(payload, f"2026-11-17T00:00:{len(calls):02d}Z")

    run_audit(
        repetitions=3,
        delay_seconds=60,
        fetcher=fetcher,
        sleeper=delays.append,
    )

    assert calls == [
        "/getmatchdata/la1/2026",
        "/getmatchdata/85382",
        "/getmatchdata/la1/2026",
        "/getmatchdata/85382",
        "/getmatchdata/la1/2026",
        "/getmatchdata/85382",
    ]
    assert delays == [60, 60, 60, 60, 60]


def test_goal_order_does_not_create_semantic_payload_mismatch():
    season = match_payload()
    single = deepcopy(season)
    single["goals"] = [season["goals"][0], season["goals"][2], season["goals"][1]]
    calls = []

    def fetcher(path: str):
        calls.append(path)
        payload = [season] if path.endswith("/2026") else single
        return response(payload, f"2026-11-17T00:00:0{len(calls)}Z")

    report = run_audit(
        repetitions=1,
        delay_seconds=0,
        fetcher=fetcher,
        sleeper=lambda _: None,
    )
    run = report["runs"][0]
    assert run["payloads_match"] is False
    assert run["semantic_payloads_match"] is True
    assert run["semantic_differing_json_paths"] == []
    assert report["all_endpoint_pairs_match"] is False
    assert report["all_endpoint_pairs_semantically_match"] is True
