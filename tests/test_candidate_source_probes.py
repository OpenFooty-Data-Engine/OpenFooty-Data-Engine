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
    # These tests exercise mocked, bounded technical probes. Public access grants
    # private-use permission; switches still gate new network requests.
    for source_id, state in payload["sources"].items():
        state["enabled"] = source_enabled
        state["status"] = "TECHNICAL_TEST_ONLY"
        state["activity_permissions"]["technical_evaluation"] = True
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
    assert report["model_use_authorized"] is True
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
    assert report["model_use_authorized"] is True


def test_football_data_local_csv_audit_is_offline_and_not_blocked_by_network_switch(tmp_path):
    config = config_for(tmp_path, global_enabled=False, source_enabled=False)
    source_file = tmp_path / "E0.csv"
    source_file.write_text("Date,HomeTeam,AwayTeam\n")
    report = candidate_source_probes.audit_football_data_csv(
        source_file, tmp_path / "audit", control_path=config
    )
    assert report["provider_requests_attempted"] == 0
    assert report["source_permissions"]["activity_permissions"]["training"] is True
    assert report["source_permissions"]["activity_permissions"]["prediction"] is True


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


def test_11footy_data_download_is_allowed_for_public_source_when_switch_is_on(tmp_path):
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
    assert {item["name"] for item in evidence} == {
        "england.premier-league.csv.zip", "SHA256SUMS", "SHA256SUMS.sig"
    }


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

