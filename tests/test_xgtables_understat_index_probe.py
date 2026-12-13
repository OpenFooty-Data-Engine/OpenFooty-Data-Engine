from __future__ import annotations

from openfooty.xgtables_understat_index_probe import build_report, summarise_index


def test_index_summarises_2025_target_files_for_five_leagues() -> None:
    payload = {
        "files": [
            "/history/epl/2025/fixtures.csv",
            "/history/epl/2025/shots.csv",
            "/history/la-liga/2025/fixtures.csv",
            "/history/la-liga/2025/shots.csv",
            "/history/serie-a/2025/fixtures.csv",
            "/history/serie-a/2025/shots.csv",
            "/history/bundesliga/2025/fixtures.csv",
            "/history/bundesliga/2025/shots.csv",
            "/history/ligue-1/2025/fixtures.csv",
            "/history/ligue-1/2025/shots.csv",
            "/history/uefa-champions-league/2025/fixtures.csv",
        ]
    }
    summary = summarise_index(payload)
    assert summary["target_leagues_found"] == 5
    assert summary["target_path_count"] == 10
    assert all(item["fixtures_path_found"] for item in summary["coverage_by_league"].values())
    assert all(item["shots_path_found"] for item in summary["coverage_by_league"].values())


def test_unknown_index_schema_does_not_invent_target_paths() -> None:
    summary = summarise_index({"items": [{"id": "unknown", "label": "not a history path"}]})
    assert summary["target_path_count"] == 0
    assert summary["target_leagues_found"] == 0
    assert summary["schema_recognised"] is False


def test_index_report_records_hash_and_keeps_data_unpromoted() -> None:
    body = b'{"files":["/history/epl/2025/fixtures.csv"]}'
    report = build_report(
        http_status=200,
        headers={"content-type": "application/json"},
        raw_body=body,
        payload={"files": ["/history/epl/2025/fixtures.csv"]},
        retrieved_at_utc="2026-11-26T00:00:00Z",
    )
    assert report["source"]["response_sha256"]
    assert report["retrieval"]["historical_data_files_downloaded"] is False
    assert report["qualification"]["status"] == "CANDIDATE_ONLY"
    assert report["qualification"]["canonical_ingestion"] is False
