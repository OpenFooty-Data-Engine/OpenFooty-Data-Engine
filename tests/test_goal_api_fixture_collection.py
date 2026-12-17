import json
from datetime import date
import pytest
from openfooty.goal_api_fixture_collection import collect, normalize_fixture, resolve_league, search_text

class FakeResponse:
    status = 200
    headers = {"X-RateLimit-Limit": "1000", "X-RateLimit-Remaining": "900"}
    def __init__(self, payload): self.body = json.dumps(payload).encode()
    def read(self): return self.body

def target(name="Ligue 2", region="France", **extra):
    return {"competition_id":"fr-ligue-2","name":name,"region":region,
            "season_id":"fr-ligue-2:2026-27", **extra}

def target_file(path):
    path.write_text('[[competitions]]\ncompetition_id="fr-ligue-2"\nname="Ligue 2"\nregion="France"\nseason_id="fr-ligue-2:2026-27"\n')
    return path

def test_exact_name_and_region_resolution():
    payload={"data":[{"id":"dz","name":"Ligue 2","countryName":"Algeria"},
        {"id":"fr","name":"Ligue 2","countryName":"France"},
        {"id":"tn","name":"Ligue 2","country":{"name":"Tunisia"}}]}
    assert resolve_league(payload,target())==("fr","EXACT_NAME_AND_REGION")

def test_accented_competition_names_use_ascii_search_text():
    assert search_text("Segunda División") == "Segunda Division"

def test_ambiguous_or_region_mismatch_is_not_guessed():
    payload={"data":[{"id":"a","name":"Premier League","countryName":"Kenya"},
        {"id":"b","name":"Premier League","countryName":"Libya"}]}
    assert resolve_league(payload,target("Premier League","England"))==(None,"AMBIGUOUS_EXACT_COMPETITION_NAME")
    assert resolve_league({"data":[{"id":"a","name":"Ligue 2","countryName":"Algeria"}]},target())==(None,"REGION_NOT_CONFIRMED")

def test_provider_name_and_region_aliases_are_explicit():
    payload={"data":[{"id":"tr","name":"Süper Lig","countryName":"Turkey"}]}
    assert resolve_league(payload,target("Süper Lig","Türkiye",region_aliases=["Turkey"]))==("tr","EXACT_NAME_AND_REGION")
    payload={"data":[{"id":"sa","name":"Saudi League","countryName":"Saudi Arabia"}]}
    assert resolve_league(payload,target("Saudi Pro League","Saudi Arabia",aliases=["Saudi League"]))==("sa","EXACT_NAME_AND_REGION")

def test_fixture_preserves_native_ids_and_requires_utc():
    row={"id":"f1","homeTeam":{"id":"h","name":"Rodez"},"awayTeam":{"id":"a","name":"Reims"},
         "kickoffUtc":"2026-12-07T19:45:00Z","matchStatus":"SCHEDULED"}
    result=normalize_fixture(row,target(),"league-fr","2026-12-07")
    assert result["provider_fixture_id"]=="f1" and result["home_team_id"]=="h"
    assert result["kickoff_utc"]=="2026-12-07T19:45:00Z"
    assert result["query_date_matches_kickoff_utc"] and result["active_scheduled_candidate"]
    assert result["missing_required_fields"]==[]

def test_fixture_rejects_naive_and_non_utc_offsets():
    base={"id":"f","homeTeam":{"id":"h","name":"H"},"awayTeam":{"id":"a","name":"A"},"matchStatus":"SCHEDULED"}
    for stamp in ("2026-12-07T19:45:00","2026-12-07T20:45:00+01:00"):
        result=normalize_fixture({**base,"kickoffUtc":stamp},target(),"league-fr","2026-12-07")
        assert not result["kickoff_utc_valid"] and "kickoffUtc" in result["missing_required_fields"]

def test_missing_api_key_skips_without_requests(tmp_path):
    result=collect(None,tmp_path,start_date=date(2026,12,1))
    assert result["status"]=="SKIPPED_MISSING_API_KEY" and result["requests_attempted"]==0

def test_collect_resolves_league_and_queries_inclusive_date_window(tmp_path):
    calls=[]
    def opener(request,timeout=25):
        calls.append(request.full_url)
        if "/leagues?" in request.full_url:
            return FakeResponse({"data":[{"id":"fr-l2","name":"Ligue 2","countryName":"France"}]})
        return FakeResponse({"data":[{"id":"f1","homeTeam":{"id":"h","name":"Home"},
            "awayTeam":{"id":"a","name":"Away"},"kickoffUtc":"2026-12-01T19:00:00Z",
            "matchStatus":"SCHEDULED"}],"pagination":{"hasMore":False,"limit":100,"offset":0}})
    result=collect("key",tmp_path/"out",start_date=date(2026,12,1),days=1,
        targets_path=target_file(tmp_path/"targets.toml"),opener=opener,sleep=lambda _:None)
    assert result["status"]=="COMPLETED" and result["requests_attempted"]==3
    assert len(calls)==3 and "leagueId=fr-l2" in calls[1] and "2026-12-02" in calls[2]
    assert result["summary"]["fixture_observations"]==2
    observations=result["fixture_observations"]
    assert all("api.goal-api.com/v1/fixtures/date/" in row["source_url"] for row in observations)
    assert all(row["retrieved_at_utc"].endswith("Z") for row in observations)
    assert observations[0]["source_url"].startswith(calls[1])

def test_missing_pagination_metadata_is_not_complete(tmp_path):
    def opener(request,timeout=25):
        if "/leagues?" in request.full_url:
            return FakeResponse({"data":[{"id":"fr-l2","name":"Ligue 2","countryName":"France"}]})
        return FakeResponse({"data":[]})
    result=collect("key",tmp_path/"out",start_date=date(2026,12,1),days=1,
        targets_path=target_file(tmp_path/"targets.toml"),opener=opener,sleep=lambda _:None)
    assert result["status"]=="STOPPED" and result["stop_reason"]=="PAGINATION_METADATA_MISSING"
    assert result["summary"]["incomplete_date_queries"]==1

def test_http_429_stops_without_retry(tmp_path):
    class RateLimited(FakeResponse):
        status = 429
    calls=[]
    def opener(request,timeout=25):
        calls.append(request.full_url)
        return RateLimited({"error":"rate limited"})
    result=collect("key",tmp_path/"out",start_date=date(2026,12,1),days=1,
        targets_path=target_file(tmp_path/"targets.toml"),opener=opener,sleep=lambda _:None)
    assert result["status"]=="BLOCKED_QUOTA_EXHAUSTED" and result["stop_reason"]=="HTTP_429"
    assert result["requests_attempted"]==1 and len(calls)==1

def test_request_cap_is_enforced(tmp_path):
    calls=[]
    def opener(request,timeout=25):
        calls.append(request.full_url)
        if "/leagues?" in request.full_url:
            return FakeResponse({"data":[{"id":"fr-l2","name":"Ligue 2","countryName":"France"}]})
        return FakeResponse({"data":[],"pagination":{"hasMore":False,"limit":100,"offset":0}})
    with pytest.raises(ValueError,match="request_cap"):
        collect(None,tmp_path,request_cap=251)
    result=collect("key",tmp_path/"out",start_date=date(2026,12,1),days=7,request_cap=2,
        targets_path=target_file(tmp_path/"targets.toml"),opener=opener,sleep=lambda _:None)
    assert result["requests_attempted"]==2 and result["stop_reason"]=="LOCAL_REQUEST_CAP"
    assert len(calls)==2
