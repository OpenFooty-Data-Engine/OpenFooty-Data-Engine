from openfooty.openligadb_stale_status_probe import EXPECTED, configured_delay_seconds, project, run_probe


def _match(match_id=85452, finished=False, update="2026-10-17T12:00:00Z"):
    return {
        "matchID": match_id,
        "leagueId": 4936,
        "leagueName": "La Liga",
        "leagueShortcut": "la1",
        "leagueSeason": 2026,
        "matchDateTimeUTC": "2026-11-06T20:00:00Z",
        "matchIsFinished": finished,
        "lastUpdateDateTime": update,
        "team1": {"teamId": 1, "teamName": "FC Sevilla"},
        "team2": {"teamId": 2, "teamName": "Deportivo Alaves"},
        "matchResults": [{
            "resultTypeID": 2,
            "resultTypeKind": "After90Minutes",
            "resultName": "Endergebnis",
            "pointsTeam1": 0,
            "pointsTeam2": 0,
        }] if finished else [],
    }


def test_expected_ids_keep_eight_official_fixtures_separate_from_two_contaminants():
    assert len(EXPECTED) == 10
    assert sum(item["official_score"] is not None for item in EXPECTED.values()) == 8
    assert EXPECTED[85450]["official_score"] is None
    assert EXPECTED[85445]["official_score"] is None
    assert EXPECTED[85454]["home"] == "FC Villareal"
    assert EXPECTED[85454]["home_id"] == 1209


def test_project_preserves_status_update_and_result_kind():
    row = project(_match(finished=True, update="2026-11-18T09:00:00Z"))
    assert row["finished_flag"] is True
    assert row["last_update_utc"] == "2026-11-18T09:00:00Z"
    assert row["results"][0]["result_type_kind"] == "After90Minutes"
    assert row["results"][0]["home_score"] == 0
    assert row["results"][0]["away_score"] == 0


def test_probe_rechecks_all_ids_and_keeps_failures_per_id():
    calls = []

    def fake_fetch(path):
        calls.append(path)
        if path == "/getmatchdata/la1/2026":
            return [_match()]
        match_id = int(path.rsplit("/", 1)[1])
        if match_id == 85449:
            raise RuntimeError("temporary failure")
        return _match(match_id=match_id, finished=False)

    report = run_probe(fetcher=fake_fetch, sleeper=lambda _: None, delay_seconds=0)
    assert calls[0] == "/getmatchdata/la1/2026"
    assert len(calls) == 11
    assert report["retrieved_match_count"] == 9
    assert report["retrieval_error_count"] == 1
    assert report["genuine_laliga_rows_now_finished"] == 0
    assert report["genuine_laliga_rows_missing_after90_scores"] == 7
    assert report["observations"][0]["provider_score_matches_official"] is None
    assert report["safety"]["provider_data_modified"] is False
    assert report["safety"]["training_use_authorized"] is True
    assert report["safety"]["prediction_use_authorized"] is True


def test_configured_delay_is_bounded_and_defaults_to_1_1(monkeypatch):
    monkeypatch.delenv("OPENLIGADB_PROBE_DELAY_SECONDS", raising=False)
    assert configured_delay_seconds() == 1.1
    monkeypatch.setenv("OPENLIGADB_PROBE_DELAY_SECONDS", "2.5")
    assert configured_delay_seconds() == 2.5
    monkeypatch.setenv("OPENLIGADB_PROBE_DELAY_SECONDS", "11")
    try:
        configured_delay_seconds()
    except ValueError as error:
        assert "between 0 and 10" in str(error)
    else:
        raise AssertionError("out-of-range delay must be rejected")
