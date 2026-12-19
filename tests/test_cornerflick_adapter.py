import json
from io import BytesIO

from openfooty.adapters.cornerflick import _match_urls, _parse_stats, collect


class FakeResponse:
    status = 200

    def __init__(self, body):
        self.body = body if isinstance(body, bytes) else body.encode()

    def read(self):
        return self.body

    def getcode(self):
        return 200

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None


def test_season_index_extracts_match_urls_in_publisher_order():
    raw = (
        "match,match_url\n"
        "A,https://cornerflick.com/football/serie-a/matches/a-vs-b-2026-12-01\n"
        "B,https://cornerflick.com/football/serie-a/matches/c-vs-d-2026-12-02\n"
    ).encode()
    assert _match_urls(raw) == [
        "https://cornerflick.com/football/serie-a/matches/a-vs-b-2026-12-01",
        "https://cornerflick.com/football/serie-a/matches/c-vs-d-2026-12-02",
    ]


def test_stats_csv_preserves_values_units_and_periods():
    rows = _parse_stats(
        b"statistic,home,away,unit,period\n"
        b"Possession,55,45,%,full_time\n"
        b"Shots,12,8,count,full_time\n"
    )
    assert rows == [
        {"metric": "Possession", "home": "55", "away": "45", "unit": "%", "period": "full_time"},
        {"metric": "Shots", "home": "12", "away": "8", "unit": "count", "period": "full_time"},
    ]


def test_collection_fetches_index_json_and_stats_and_retains_lineage(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "openfooty.adapters.cornerflick.require_source_operation",
        lambda source, operation: None,
    )
    monkeypatch.setattr(
        "openfooty.adapters.cornerflick.source_permission_snapshot",
        lambda source: {"source_id": source, "enabled": True},
    )
    match_url = "https://cornerflick.com/football/serie-a/matches/home-vs-away-2026-12-01"
    payloads = [
        "match,match_url\nA," + match_url + "\n",
        json.dumps({
            "match": {"id": "cornerflick:match:home-vs-away-2026-12-01"},
            "meta": {"last_updated_at": "2026-12-02T01:00:00Z"},
            "provenance": {"provider": "API-Football", "record_id": "12345"},
        }),
        "statistic,home,away,unit,period\nPossession,55,45,%,full_time\nShots,12,8,count,full_time\n",
    ]
    calls = []

    def opener(request, timeout):
        calls.append(request.full_url)
        return FakeResponse(payloads[len(calls) - 1])

    report = collect(tmp_path / "out", competitions=("serie-a",), max_matches=10,
                     gap_seconds=0, opener=opener)
    assert len(calls) == 3
    assert report["status"] == "COMPLETED"
    assert report["matches_fetched"] == 1
    assert report["statistics_rows"] == 2
    row = json.loads((tmp_path / "out" / "observations.jsonl").read_text().splitlines()[0])
    assert row["source_record_id"] == "cornerflick:match:home-vs-away-2026-12-01"
    assert row["upstream_provider"] == "API-Football"
    assert row["upstream_record_id"] == "12345"
    assert len(row["data_json_sha256"]) == 64
    assert len(row["stats_csv_sha256"]) == 64
    assert row["statistics"][0]["home"] == "55"
    assert report["canonical_match_statistics_written"] is False


def test_collection_rejects_urls_outside_cornerflick_domain():
    from openfooty.adapters.cornerflick import _fetch

    try:
        _fetch("https://example.com/football/match/data.json")
    except ValueError as exc:
        assert "Refusing non-Cornerflick URL" in str(exc)
    else:
        raise AssertionError("non-Cornerflick host should be rejected")
