import json
from pathlib import Path

import pytest

from openfooty import candidate_source_probes, cli, source_control
from openfooty.elevenfooty_release import download_release_assets, fetch_release_metadata, request_bytes


ROOT = Path(__file__).resolve().parents[1]


class Response:
    status = 200
    headers = {"Content-Type": "application/json"}

    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.body


def config_for(tmp_path, *, global_enabled=True, source_enabled=True):
    payload = json.loads((ROOT / "config/source_controls.json").read_text())
    payload["global"]["enabled"] = global_enabled
    payload["sources"]["statsbomb"]["enabled"] = source_enabled
    payload["sources"]["openplay"]["enabled"] = source_enabled
    payload["sources"]["open-matchday"]["enabled"] = source_enabled
    payload["sources"]["worldcup26"]["enabled"] = source_enabled
    payload["sources"]["sportsapipro"]["enabled"] = source_enabled
    # Mock-only tests explicitly opt into the operation in their temporary config.
    payload["sources"]["sportsapipro"]["status"] = "TECHNICAL_TEST_ONLY"  # mock transport only
    payload["sources"]["sportsapipro"]["allowed_operations"] = (
        ["qualification"] if source_enabled else []
    )
    payload["sources"]["uefa"]["enabled"] = source_enabled
    payload["sources"]["voetbalinbelgie"]["enabled"] = source_enabled
    payload["sources"]["openligadb"]["enabled"] = source_enabled
    payload["sources"]["football-data-co-uk"]["enabled"] = source_enabled
    payload["sources"]["11footy"]["enabled"] = source_enabled
    path = tmp_path / "source_controls.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


@pytest.mark.parametrize("source_id", sorted(candidate_source_probes.SOURCE_URLS))
@pytest.mark.parametrize("global_enabled,source_enabled", [(False, True), (True, False)])
def test_candidate_source_probe_switch_off_sends_no_requests(
    tmp_path, source_id, global_enabled, source_enabled
):
    config = config_for(
        tmp_path, global_enabled=global_enabled, source_enabled=source_enabled
    )
    calls = []

    def opener(*args, **kwargs):
        calls.append((args, kwargs))
        return Response(b"{}")

    with pytest.raises(source_control.SourceControlError) as error:
        candidate_source_probes.probe_source(
            source_id, tmp_path / "out", opener=opener, control_path=config
        )
    assert error.value.status == "SKIPPED_SOURCE_SWITCH_OFF"
    assert calls == []


@pytest.mark.parametrize("source_id", sorted(candidate_source_probes.SOURCE_URLS))
def test_candidate_source_probe_on_reaches_mocked_transport(tmp_path, source_id, monkeypatch):
    config = config_for(tmp_path)
    calls = []
    if source_id == "open-matchday":
        with pytest.raises(source_control.SourceControlError, match="does not permit operation"):
            candidate_source_probes.probe_source(
                source_id,
                tmp_path / "out",
                opener=lambda *_args, **_kwargs: calls.append("unexpected request"),
                control_path=config,
            )
        assert calls == []
        return
    if source_id == "sportsapipro":
        monkeypatch.setenv("SPORTSAPI_PRO_API_KEY", "mock-key")
        monkeypatch.setattr(candidate_source_probes.time, "sleep", lambda _: None)

    def opener(request, timeout):
        calls.append(request.full_url)
        if source_id == "statsbomb":
            body = b"[]"
        elif source_id == "open-matchday" and request.full_url.endswith(".csv"):
            body = b"gw,date,time,home,away\n1,2026-08-01,15:00,Home,Away\n"
        elif source_id == "worldcup26":
            body = b'{"events":[]}'
        elif source_id == "sportsapipro":
            body = b'{"success":true,"events":[]}'
        elif source_id == "uefa":
            competition_id = "2019" if "competitionId=2019" in request.full_url else "1"
            match_id = "2050416" if competition_id == "2019" else "2049696"
            body = json.dumps([{
                "id": match_id,
                "competition": {"id": competition_id, "metaData": {"name": "UEFA match"}},
                "homeTeam": {"id": "63405", "idProvider": "FAME"},
                "awayTeam": {"id": "50064", "idProvider": "FAME"},
                "kickOffTime": {"dateTime": "2027-01-27T20:00:00Z"},
                "status": "UPCOMING",
                "seasonYear": "2027",
            }]).encode()
        elif source_id == "openligadb":
            shortcut = next(
                item for item in ("uel2026", "uecl2026", "bl1", "ucl", "pl")
                if f"/getmatchdata/{item}/2026" in request.full_url
            )
            body = json.dumps([{
                "matchID": 83156,
                "matchDateTime": "2026-11-21T15:00:00",
                "timeZoneID": "W. Europe Standard Time",
                "leagueId": 4937,
                "leagueName": f"League {shortcut}",
                "leagueSeason": 2026,
                "leagueShortcut": shortcut,
                "matchDateTimeUTC": "2026-11-21T14:00:00Z",
                "group": {"groupName": "12. Spieltag", "groupOrderID": 12, "groupID": 50633},
                "team1": {"teamId": 40, "teamName": "Home FC"},
                "team2": {"teamId": 16, "teamName": "Away FC"},
                "matchIsFinished": False,
                "matchResults": [],
                "goals": [],
                "lastUpdateDateTime": "2026-11-21T14:00:00",
            }]).encode()
        elif source_id == "voetbalinbelgie":
            if "/en/competities/2026-2027/" in request.full_url:
                body = b'<tr class="match-row"><td class="club club--home"><span class="club-comp-match-club__name">KFC Houtvenne</span></td><td class="result"><span class="match-result-pill match-result-pill--time"><time datetime="2026-11-21T20:00">20:00</time></span></td><td class="club club--away"><span class="club-comp-match-club__name">SK Roeselare</span></td><td class="actions"><a href="/en/wedstrijd/767085/21-11-2026-houtvenne-kfc-roeselare-sk/">H2H</a></td></tr>'
            elif "/en/competities/" in request.full_url:
                body = b"<p>This website is maintained by volunteer reporters and is not linked to the associations mentioned above.</p>"
            elif "/en/api/" in request.full_url:
                body = b"<p>All data is available via a REST API (JSON). Only first teams. Records kept by hand by volunteer reporters.</p>"
            else:
                body = b'<time datetime="2026-11-21T20:00:00+01:00">21/11</time> KFC Houtvenne - SK Roeselare'
        else:
            body = b"# open dataset metadata\n"
        return Response(body)

    report = candidate_source_probes.probe_source(
        source_id, tmp_path / "out", opener=opener, control_path=config
    )
    assert calls
    expected_requests = 5 if source_id == "sportsapipro" else len(candidate_source_probes.SOURCE_URLS[source_id])
    assert report["requests_attempted"] == expected_requests
    assert report["provider_requests_attempted"] == len(calls)
    assert report["canonical_ingestion"] is False
    assert report["model_use_authorized"] is False
    if source_id == "uefa":
        assert report["source_identity"]["publisher"] == "Union of European Football Associations (UEFA)"
        assert report["source_identity"]["independence_from_sportsapipro"] == "unresolved"
        assert report["results"][0]["match_summary"]["unique_match_ids"] == 1
        assert report["results"][0]["match_summary"]["team_id_providers"] == ["FAME"]
    if source_id == "voetbalinbelgie":
        assert report["source_identity"]["publisher"] == "Football in Belgium (Voetbal in België)"
        assert report["source_identity"]["collection_method"].startswith("publisher states fixtures")
        assert report["source_identity"]["independence_from_sportsapipro"] == "unresolved"
        assert len(report["source_evidence_summary"]) == 5
        assert all(item["valid"] for item in report["source_evidence_summary"])
    if source_id == "openligadb":
        assert report["source_identity"]["publisher"] == "OpenLigaDB"
        assert report["source_identity"]["publisher_states_no_third_party_database_imports"] is True
        assert report["source_identity"]["independence_from_sportsapipro"] == "unresolved"
        assert len(report["source_evidence_summary"]) == 5
        assert all(item["valid"] for item in report["source_evidence_summary"])


def test_football_data_local_csv_audit_never_calls_provider(tmp_path):
    config = config_for(tmp_path)
    source_file = tmp_path / "E0.csv"
    source_file.write_text("Date,HomeTeam,AwayTeam,FTHG,FTAG\n01/08/26,A,B,2,1\n")
    report = candidate_source_probes.audit_football_data_csv(
        source_file, tmp_path / "audit", control_path=config
    )
    assert report["row_count"] == 1
    assert report["provider_requests_attempted"] == 0
    assert report["canonical_ingestion"] is False
    assert report["model_use_authorized"] is False


def test_football_data_local_csv_is_blocked_by_switch(tmp_path):
    config = config_for(tmp_path, global_enabled=False)
    source_file = tmp_path / "E0.csv"
    source_file.write_text("Date,HomeTeam,AwayTeam\n")
    with pytest.raises(source_control.SourceControlError):
        candidate_source_probes.audit_football_data_csv(
            source_file, tmp_path / "audit", control_path=config
        )


@pytest.mark.parametrize("global_enabled,source_enabled", [(False, True), (True, False)])
def test_11footy_runtime_gate_blocks_before_transport(
    tmp_path, global_enabled, source_enabled
):
    config = config_for(
        tmp_path, global_enabled=global_enabled, source_enabled=source_enabled
    )
    calls = []

    def opener(*args, **kwargs):
        calls.append((args, kwargs))
        return Response(b'{"assets":[]}')

    with pytest.raises(source_control.SourceControlError) as error:
        request_bytes(
            "https://api.github.com/repos/fm-devlab/11footy-dataset/releases",
            opener=opener,
            control_path=config,
        )
    assert error.value.status == "SKIPPED_SOURCE_SWITCH_OFF"
    assert calls == []


def test_11footy_runtime_gate_on_reaches_mocked_transport(tmp_path):
    config = config_for(tmp_path)
    calls = []

    def opener(request, timeout):
        calls.append(request.full_url)
        return Response(b'{"assets":[]}')

    payload = fetch_release_metadata(
        "test-release", opener=opener, control_path=config
    )
    assert payload["assets"] == []
    assert calls == [
        "https://api.github.com/repos/fm-devlab/11footy-dataset/releases/tags/test-release"
    ]


def test_11footy_download_helper_gates_each_asset_and_writes_evidence(tmp_path):
    config = config_for(tmp_path)
    calls = []

    def opener(request, timeout):
        calls.append(request.full_url)
        return Response(b"test-bytes")

    evidence = download_release_assets(
        "test-release", tmp_path / "evidence", opener=opener, control_path=config
    )
    assert len(evidence) == 3
    assert len(calls) == 3
    assert all((tmp_path / "evidence" / name).is_file()
               for name in ("england.premier-league.csv.zip", "SHA256SUMS", "SHA256SUMS.sig"))


def test_candidate_probe_reports_zero_attempts_when_switch_is_off(tmp_path):
    config = config_for(tmp_path, global_enabled=False)
    with pytest.raises(source_control.SourceControlError):
        candidate_source_probes.probe_source(
            "statsbomb", tmp_path / "out", control_path=config
        )
    assert not (tmp_path / "out" / "qualification_report.json").exists()


def test_cli_candidate_probe_reports_provider_requests_attempted(tmp_path, monkeypatch, capsys):
    def probe_source(source_id, output_dir):
        return {
            "decision": "QUALIFICATION_SAMPLES_CAPTURED",
            "requests_attempted": 2,
            "provider_requests_attempted": 2,
        }

    monkeypatch.setattr(candidate_source_probes, "probe_source", probe_source)
    monkeypatch.setattr(
        "sys.argv",
        [
            "openfooty", "qualify-candidate-source", "worldcup26",
            "--output-dir", str(tmp_path / "qualification"),
        ],
    )

    cli.main()

    output = json.loads(capsys.readouterr().out)
    assert output["provider_requests_attempted"] == 2
    assert "provider_requests_sent" not in output



def test_sportsapipro_missing_key_fails_before_any_provider_request(tmp_path, monkeypatch):
    config = config_for(tmp_path)
    monkeypatch.delenv("SPORTSAPI_PRO_API_KEY", raising=False)
    calls = []

    def opener(*args, **kwargs):
        calls.append((args, kwargs))
        return Response(b'{"success":true,"events":[]}')

    with pytest.raises(ValueError, match="SPORTSAPI_PRO_API_KEY"):
        candidate_source_probes.probe_source(
            "sportsapipro", tmp_path / "sportsapipro", opener=opener,
            control_path=config
        )
    assert calls == []


def test_sportsapipro_uses_secret_header_and_bounded_schedule_samples(tmp_path, monkeypatch):
    config = config_for(tmp_path)
    monkeypatch.setenv("SPORTSAPI_PRO_API_KEY", "test-secret-never-write")
    monkeypatch.setattr(candidate_source_probes.time, "sleep", lambda _: None)
    calls = []

    def opener(request, timeout):
        calls.append((request.full_url, request.get_header("X-api-key"), timeout))
        if "search?q=" in request.full_url:
            return Response(b'{"success":true,"data":{"results":[{"type":"tournament"}]}}')
        return Response(b'{"success":true,"events":[]}')

    report = candidate_source_probes.probe_source(
        "sportsapipro", tmp_path / "sportsapipro", opener=opener,
        control_path=config, sampled_schedule_pages=True
    )
    assert len(calls) == 5
    assert all(call[1] == "test-secret-never-write" for call in calls)
    assert all(call[2] == candidate_source_probes.TIMEOUT_SECONDS for call in calls)
    assert all(call[0].startswith("https://v2.football.sportsapipro.com/api/") for call in calls)
    assert report["decision"] == "QUALIFICATION_SAMPLES_CAPTURED"
    assert report["provider_requests_attempted"] == 5
    assert report["credential_configured"] is True
    assert len(report["results"]) == 5
    assert all("response_headers" in item for item in report["results"])
    assert all("test-secret-never-write" not in json.dumps(item) for item in report["results"])
    serialized = json.dumps(report)
    assert "test-secret-never-write" not in serialized
    assert "x-api-key" not in serialized.lower()



def test_sportsapipro_schedule_summary_tracks_utc_date_boundaries_and_duplicates():
    from datetime import datetime, timezone

    target = "2026-11-21"
    payload = {
        "page": 1,
        "totalPages": 27,
        "tournaments": 50,
        "totalTournamentsOnDate": 1340,
        "timezone": {"name": "America/New_York", "utcOffset": "-05:00"},
        "events": [
            {"id": 1, "startTimestamp": int(datetime(2026, 11, 20, 23, 0, tzinfo=timezone.utc).timestamp()),
             "status": {"type": "notstarted"}},
            {"id": 2, "startTimestamp": int(datetime(2026, 11, 21, 15, 0, tzinfo=timezone.utc).timestamp()),
             "status": {"type": "notstarted"}},
            {"id": 2, "startTimestamp": int(datetime(2026, 11, 22, 1, 0, tzinfo=timezone.utc).timestamp()),
             "status": {"type": "finished"}},
        ],
    }
    summary = candidate_source_probes._schedule_summary(payload, target)
    assert summary["page"] == 1
    assert summary["total_pages"] == 27
    assert summary["event_count"] == 3
    assert summary["unique_event_ids"] == 2
    assert summary["duplicate_event_ids"] == 1
    assert summary["events_on_requested_utc_date"] == 1
    assert summary["utc_kickoff_date_counts"] == {
        "2026-11-20": 1, "2026-11-21": 1, "2026-11-22": 1
    }
    assert summary["provider_timezone"]["name"] == "America/New_York"


def test_sportsapipro_utc_day_selection_uses_half_open_utc_interval_and_deduplicates():
    from datetime import datetime

    def timestamp(value):
        return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())

    events = [
        {"id": "before", "startTimestamp": timestamp("2026-11-20T23:59:59Z")},
        {"id": "at_start", "startTimestamp": timestamp("2026-11-21T00:00:00Z"),
         "status": {"type": "notstarted"}},
        {"id": "at_end_minus", "startTimestamp": timestamp("2026-11-21T23:59:59Z"),
         "status": {"type": "notstarted"}},
        {"id": "at_end", "startTimestamp": timestamp("2026-11-22T00:00:00Z")},
        {"id": "duplicate", "startTimestamp": timestamp("2026-11-21T12:00:00Z"),
         "status": {"type": "notstarted"}},
        {"id": "duplicate", "startTimestamp": timestamp("2026-11-21T12:00:00Z"),
         "status": {"type": "finished"}},
        {"startTimestamp": timestamp("2026-11-21T18:00:00Z"),
         "status": {"type": "unknown"}},
        {"id": "bad_timestamp", "startTimestamp": None},
    ]

    summary = candidate_source_probes._utc_day_selection_summary(
        events, "2026-11-21"
    )

    assert summary["interval_start_utc_inclusive"] == "2026-11-21T00:00:00+00:00"
    assert summary["interval_end_utc_exclusive"] == "2026-11-22T00:00:00+00:00"
    assert summary["selected_event_rows"] == 5
    assert summary["selected_unique_event_ids"] == 3
    assert summary["selected_unique_event_count_including_missing_ids"] == 4
    assert summary["duplicate_selected_event_ids"] == 1
    assert summary["missing_event_ids"] == 1
    assert summary["invalid_or_missing_start_timestamps"] == 1
    assert summary["excluded_before_utc_day"] == 1
    assert summary["excluded_after_utc_day"] == 1
    assert summary["selected_status_counts"] == {
        "notstarted": 3, "unknown": 1
    }


def test_sportsapipro_utc_day_selection_rejects_invalid_date():
    with pytest.raises(ValueError, match="Invalid UTC target date"):
        candidate_source_probes._utc_day_selection_summary([], "21-11-2026")


def test_safe_response_headers_excludes_credentials_and_cookies():
    headers = {
        "Content-Type": "application/json",
        "RateLimit-Limit": "100",
        "RateLimit-Remaining": "94",
        "Retry-After": "12",
        "X-API-Key": "must-not-appear",
        "Set-Cookie": "session=secret",
    }
    safe = candidate_source_probes._safe_response_headers(headers)
    assert safe == {
        "content-type": "application/json",
        "ratelimit-limit": "100",
        "ratelimit-remaining": "94",
        "retry-after": "12",
    }
    assert "must-not-appear" not in json.dumps(safe)
    assert "session" not in json.dumps(safe)


def test_sportsapipro_probe_fetches_all_reported_pages_and_respects_rate_limit(
    tmp_path, monkeypatch
):
    config = config_for(tmp_path)
    monkeypatch.setenv("SPORTSAPI_PRO_API_KEY", "mock-key")
    calls = []
    clock = {"now": 0.0}
    sleeps = []

    def fake_sleep(seconds):
        sleeps.append(seconds)
        clock["now"] += seconds

    monkeypatch.setattr(candidate_source_probes.time, "monotonic", lambda: clock["now"])
    monkeypatch.setattr(candidate_source_probes.time, "sleep", fake_sleep)

    def opener(request, timeout):
        calls.append(request.full_url)
        if "/api/schedule/" in request.full_url and "page=" not in request.full_url:
            body = b'{"success":true,"page":1,"totalPages":4,"events":[]}'
        elif "page=2" in request.full_url:
            body = b'{"success":true,"page":2,"totalPages":4,"events":[]}'
        elif "page=3" in request.full_url:
            body = b'{"success":true,"page":3,"totalPages":4,"events":[]}'
        elif "page=4" in request.full_url:
            body = b'{"success":true,"page":4,"totalPages":4,"events":[]}'
        else:
            body = b'{"success":true,"data":{"results":[]}}'
        return Response(body)

    report = candidate_source_probes.probe_source(
        "sportsapipro", tmp_path / "sportsapipro", opener=opener,
        control_path=config
    )
    assert len(calls) == 7
    assert any(url.endswith("?page=4") for url in calls)
    assert any(url.endswith("?page=3") for url in calls)
    assert len(sleeps) == 6
    assert all(wait >= candidate_source_probes.SPORTSAPI_MIN_REQUEST_INTERVAL_SECONDS
               for wait in sleeps)
    audit = report["schedule_audit"]["page_sampling"]
    assert audit["sampled_pages"] == [1, 2, 3, 4]
    assert audit["total_pages_reported"] == 4
    assert audit["all_pages_fetched"] is True
    assert report["request_policy"]["maximum_schedule_pages"] == 30
    assert report["pagination_integrity"]["mode"] == "full"
    assert report["pagination_integrity"]["passed"] is True


def test_sportsapipro_full_pagination_fails_closed_on_wrong_page_metadata(
    tmp_path, monkeypatch
):
    config = config_for(tmp_path)
    monkeypatch.setenv("SPORTSAPI_PRO_API_KEY", "mock-key")
    monkeypatch.setattr(candidate_source_probes.time, "sleep", lambda _: None)

    def opener(request, timeout):
        url = request.full_url
        if "search?q=" in url:
            body = b'{"success":true,"data":{"results":[]}}'
        elif "page=2" in url:
            body = b'{"success":true,"page":99,"totalPages":3,"events":[]}'
        elif "page=3" in url:
            body = b'{"success":true,"page":3,"totalPages":3,"events":[]}'
        else:
            body = b'{"success":true,"page":1,"totalPages":3,"events":[]}'
        return Response(body)

    report = candidate_source_probes.probe_source(
        "sportsapipro", tmp_path / "sportsapipro", opener=opener,
        control_path=config
    )

    assert report["decision"] == "QUALIFICATION_INCOMPLETE"
    assert report["pagination_integrity"]["passed"] is False
    assert any("expected page=2" in issue for issue in report["pagination_integrity"]["issues"])




def test_sportsapipro_full_pagination_respects_page_cap_without_fetching_overflow_page(
    tmp_path, monkeypatch
):
    config = config_for(tmp_path)
    monkeypatch.setenv("SPORTSAPI_PRO_API_KEY", "mock-key")
    monkeypatch.setattr(candidate_source_probes.time, "sleep", lambda _: None)
    calls = []

    def opener(request, timeout):
        url = request.full_url
        calls.append(url)
        if "search?q=" in url:
            body = b'{"success":true,"data":{"results":[]}}'
        elif "page=" in url:
            page = int(url.rsplit("page=", 1)[1])
            body = json.dumps({
                "success": True, "page": page, "totalPages": 31, "events": []
            }).encode()
        else:
            body = b'{"success":true,"page":1,"totalPages":31,"events":[]}'
        return Response(body)

    report = candidate_source_probes.probe_source(
        "sportsapipro", tmp_path / "sportsapipro", opener=opener,
        control_path=config
    )

    schedule_page_urls = [url for url in calls if "page=" in url]
    assert len(schedule_page_urls) == 29  # page 2 plus pages 3–30
    assert any(url.endswith("?page=30") for url in schedule_page_urls)
    assert not any(url.endswith("?page=31") for url in schedule_page_urls)
    assert report["decision"] == "QUALIFICATION_INCOMPLETE"
    assert report["pagination_integrity"]["passed"] is False
    assert any("exceeds the configured full-audit cap" in issue
               for issue in report["pagination_integrity"]["issues"])


def test_sportsapipro_sampled_pagination_fetches_page_one_two_and_final_only(
    tmp_path, monkeypatch
):
    config = config_for(tmp_path)
    monkeypatch.setenv("SPORTSAPI_PRO_API_KEY", "mock-key")
    monkeypatch.setattr(candidate_source_probes.time, "sleep", lambda _: None)
    calls = []

    def opener(request, timeout):
        url = request.full_url
        calls.append(url)
        if "search?q=" in url:
            body = b'{"success":true,"data":{"results":[]}}'
        elif "page=2" in url:
            body = b'{"success":true,"page":2,"totalPages":4,"events":[]}'
        elif "page=4" in url:
            body = b'{"success":true,"page":4,"totalPages":4,"events":[]}'
        else:
            body = b'{"success":true,"page":1,"totalPages":4,"events":[]}'
        return Response(body)

    report = candidate_source_probes.probe_source(
        "sportsapipro", tmp_path / "sampled", opener=opener,
        control_path=config, sampled_schedule_pages=True
    )

    assert len(calls) == 6
    assert any(url.endswith("?page=2") for url in calls)
    assert any(url.endswith("?page=4") for url in calls)
    assert not any(url.endswith("?page=3") for url in calls)
    assert report["request_policy"]["pagination_mode"] == "sampled_key_pages"
    assert report["schedule_audit"]["page_sampling"]["sampled_pages"] == [1, 2, 4]
    assert report["schedule_audit"]["page_sampling"]["all_pages_fetched"] is False
    assert report["provider_requests_attempted"] == 6


def test_sportsapipro_schedule_audit_reports_page_and_date_overlaps(tmp_path):
    samples = {
        "next_day_schedule": [1, 2, 3],
        "next_day_schedule_page_2": [4, 5],
        "next_day_schedule_last_page": [6],
        "previous_day_schedule": [1, 2, 7],
        "following_day_schedule": [2, 3, 8],
    }
    results = []
    for name, ids in samples.items():
        filename = f"{name}.raw"
        (tmp_path / filename).write_text(
            json.dumps({"events": [{"id": value} for value in ids]}),
            encoding="utf-8",
        )
        page = (
            1 if name in {"next_day_schedule", "previous_day_schedule"}
            else 2 if name == "next_day_schedule_page_2"
            else 3 if name == "next_day_schedule_last_page"
            else 1
        )
        results.append({
            "name": name,
            "raw_file": filename,
            "schedule_summary": {
                "page": page,
                "total_pages": 27,
                "requested_date_utc": (
                    "2026-11-20" if name == "previous_day_schedule"
                    else "2026-11-22" if name == "following_day_schedule"
                    else "2026-11-21"
                ),
            },
        })

    audit = candidate_source_probes._audit_schedule_results(results, tmp_path)
    page_audit = audit["page_sampling"]
    assert page_audit["sampled_pages"] == [1, 2, 3]
    assert page_audit["total_pages_reported"] == 27
    assert page_audit["all_pages_fetched"] is False
    assert page_audit["sampled_event_rows"] == 6
    assert page_audit["sampled_unique_event_ids"] == 6
    assert page_audit["duplicate_event_ids_across_sampled_pages"] == 0
    assert page_audit["pairwise_event_id_overlaps"] == {
        "next_day_schedule::next_day_schedule_page_2": 0,
        "next_day_schedule::next_day_schedule_last_page": 0,
        "next_day_schedule_page_2::next_day_schedule_last_page": 0,
    }
    date_audit = audit["date_endpoint_sampling"]
    assert date_audit["requested_dates"] == {
        "previous_day_schedule": "2026-11-20",
        "next_day_schedule": "2026-11-21",
        "following_day_schedule": "2026-11-22",
    }
    assert date_audit["pairwise_event_id_overlaps"] == {
        "previous_day_schedule::next_day_schedule": 2,
        "previous_day_schedule::following_day_schedule": 1,
        "next_day_schedule::following_day_schedule": 2,
    }


def test_cli_sampled_schedule_pages_flag_reaches_probe(tmp_path, monkeypatch, capsys):
    calls = []

    def fake_probe(source_id, output_dir, **kwargs):
        calls.append((source_id, kwargs))
        return {
            "decision": "QUALIFICATION_SAMPLES_CAPTURED",
            "requests_attempted": 6,
            "provider_requests_attempted": 6,
        }

    monkeypatch.setattr(candidate_source_probes, "probe_source", fake_probe)
    monkeypatch.setattr(
        "sys.argv",
        [
            "openfooty", "qualify-candidate-source", "sportsapipro",
            "--sampled-schedule-pages", "--output-dir", str(tmp_path / "sampled"),
        ],
    )

    cli.main()

    assert calls == [("sportsapipro", {"sampled_schedule_pages": True})]
    assert json.loads(capsys.readouterr().out)["provider_requests_attempted"] == 6

