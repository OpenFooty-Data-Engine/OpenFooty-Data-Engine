import json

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


def test_season_rows_strip_dataset_url_and_keep_metadata():
    from openfooty.adapters.cornerflick import _season_rows

    raw = (
        "id,kickoff_at,home_team,home_score,away_score,away_team,venue,url,dataset_url\n"
        "cornerflick:match:new,2026-12-18T19:45:00+00:00,Lecce,1,5,Inter,Stadio,"
        "https://cornerflick.com/football/serie-a/matches/new,"
        "https://cornerflick.com/football/serie-a/matches/new/data.json\n"
    ).encode()
    rows = _season_rows(raw)
    assert rows == [{
        "source_record_id": "cornerflick:match:new",
        "match_url": "https://cornerflick.com/football/serie-a/matches/new",
        "kickoff_at": "2026-12-18T19:45:00+00:00",
        "home_team": "Lecce",
        "away_team": "Inter",
        "home_score": "1",
        "away_score": "5",
        "venue": "Stadio",
        "round": "",
        "matchday": "",
    }]


def test_collection_selects_newest_match_and_writes_normalized_export(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "openfooty.adapters.cornerflick.require_source_operation",
        lambda source, operation: None,
    )
    monkeypatch.setattr(
        "openfooty.adapters.cornerflick.source_permission_snapshot",
        lambda source: {"source_id": source, "enabled": True},
    )
    old = "https://cornerflick.com/football/serie-a/matches/old-vs-away-2026-12-01"
    new = "https://cornerflick.com/football/serie-a/matches/new-vs-away-2026-12-18"
    index = (
        "id,kickoff_at,home_team,home_score,away_score,away_team,url,dataset_url\n"
        f"cornerflick:match:old,2026-12-01T19:45:00+00:00,Old,0,1,Away,{old},{old}/data.json\n"
        f"cornerflick:match:new,2026-12-18T19:45:00+00:00,Lecce,1,5,Inter,{new},{new}/data.json\n"
    )
    data = json.dumps({
        "meta": {"id": "cornerflick:match:new", "last_updated_at": "2026-12-19T08:00:00Z",
                 "source": "api-football", "license": "CC BY 4.0"},
        "match": {
            "id": "cornerflick:match:new",
            "competition": {"slug": "serie-a", "name": "Serie A - Italy"},
            "kickoff_at": "2026-12-18T19:45:00+00:00",
            "status": "finished",
            "score": {"home": 1, "away": 5},
            "venue": {"name": "Stadio Via del Mare"},
        },
        "teams": {"home": {"name": "Lecce"}, "away": {"name": "Inter"}},
    })
    stats = (
        "match_id,metric,home,away,unit\n"
        "cornerflick:match:new,Possession,32,68,percent\n"
        "cornerflick:match:new,Shots on Target,8,7,count\n"
        "cornerflick:match:new,xG,1.72,1.91,count\n"
    )
    payloads = [index, data, stats]
    calls = []

    def opener(request, timeout):
        calls.append(request.full_url)
        return FakeResponse(payloads[len(calls) - 1])

    report = collect(tmp_path / "out", competitions=("serie-a",), max_matches=1,
                     gap_seconds=0, opener=opener)
    assert report["status"] == "COMPLETED"
    assert report["matches_discovered"] == 2
    assert report["matches_fetched"] == 1
    assert calls[1] == new + "/data.json"
    export = json.loads((tmp_path / "out" / "cornerflick_statistics.json").read_text())
    observation = export["observations"][0]
    assert observation["source_record_id"] == "cornerflick:match:new"
    assert observation["competition_id"] == "it-serie-a"
    assert observation["season_id"] == "it-serie-a:2026-27"
    assert observation["home_team"] == "Lecce"
    assert observation["away_team"] == "Inter"
    assert observation["home_goals"] == 1
    assert observation["away_goals"] == 5
    assert observation["upstream_provider"] == "api-football"
    assert observation["statistics"] == [
        {"metric": "ballPossession", "source_metric": "Possession", "home": "32", "away": "68", "unit": "percent", "period": "full_time"},
        {"metric": "shotsOnGoal", "source_metric": "Shots on Target", "home": "8", "away": "7", "unit": "count", "period": "full_time"},
        {"metric": "expectedGoals", "source_metric": "xG", "home": "1.72", "away": "1.91", "unit": "decimal", "period": "full_time"},
    ]


def test_competition_config_uses_canonical_competition_ids():
    import json
    from pathlib import Path

    config = json.loads(
        (Path(__file__).resolve().parents[1] / "config" / "cornerflick_competitions.json")
        .read_text(encoding="utf-8")
    )
    mapping = {entry["slug"]: entry for entry in config["competitions"]}
    assert mapping["premier-league"]["competition_id"] == "eng-pl"
    assert mapping["la-liga"]["competition_id"] == "es-laliga"
    for entry in config["competitions"]:
        assert entry["season_id"] == f"{entry['competition_id']}:2026-27"
