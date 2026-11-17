from __future__ import annotations
import csv, json
from openfooty.openligadb_contamination_probe import differing_fields, project_baseline_row, project_provider_match, run_probe

def match(team="AFC Ajax"):
    return {"matchID":1,"leagueId":4936,"leagueName":"LaLiga EA Sports 2026/2027","leagueShortcut":"la1","leagueSeason":2026,"matchDateTimeUTC":"2026-08-19T19:00:00Z","matchIsFinished":True,"team1":{"teamId":1135,"teamName":team},"team2":{"teamId":1133,"teamName":"Real Madrid"},"matchResults":[{"pointsTeam1":1,"pointsTeam2":0,"resultTypeID":2,"resultTypeKind":"After90Minutes"}],"lastUpdateDateTime":"2026-08-21T08:05:38.633"}

def write_baseline(path,row):
    with path.open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(row)); writer.writeheader(); writer.writerow(row)

def test_projection_preserves_identity_and_result_kind():
    p=project_provider_match(match())
    assert (p["league_id"],p["league_shortcut"],p["team1_name"])==("4936","la1","AFC Ajax")
    assert json.loads(p["match_results_json"])[0]["resultTypeKind"]=="After90Minutes"

def test_baseline_result_json_is_normalized():
    row=project_provider_match(match()); row["match_results_json"]=json.dumps(json.loads(row["match_results_json"]),indent=2)
    assert project_baseline_row(row)["match_results_json"]==project_provider_match(match())["match_results_json"]

def test_differing_fields_reports_identity_difference():
    assert differing_fields(project_provider_match(match()),project_provider_match(match("FC Barcelona")))==["team1_name"]

def test_probe_detects_matching_provider_endpoints(tmp_path):
    original=match(); row=project_provider_match(original); row["record_hash"]="old"
    path=tmp_path/"baseline.csv"; write_baseline(path,row)
    def fake(url):
        if url=="/getavailableleagues/2026": return [{"leagueId":4936,"leagueName":"LaLiga EA Sports 2026/2027","leagueShortcut":"la1","leagueSeason":2026}]
        if url=="/getmatchdata/la1/2026": return [original]
        if url=="/getmatchdata/1": return original
        raise AssertionError(url)
    report=run_probe(path,fetcher=fake,sleeper=lambda _:None,delay_seconds=0)
    assert report["status_counts"]=={"UNCHANGED_BASELINE_AND_ENDPOINTS_AGREE":1}
    assert report["all_single_and_season_endpoints_agree"] is True

def test_probe_detects_season_single_disagreement(tmp_path):
    original=match(); row=project_provider_match(original); row["record_hash"]="old"
    path=tmp_path/"baseline.csv"; write_baseline(path,row)
    def fake(url):
        if url=="/getavailableleagues/2026": return [{"leagueId":4936,"leagueName":"LaLiga EA Sports 2026/2027","leagueShortcut":"la1","leagueSeason":2026}]
        if url=="/getmatchdata/la1/2026": return [original]
        if url=="/getmatchdata/1": return match("FC Barcelona")
        raise AssertionError(url)
    report=run_probe(path,fetcher=fake,sleeper=lambda _:None,delay_seconds=0)
    assert report["status_counts"]=={"SEASON_SINGLE_ENDPOINT_DISAGREEMENT":1}
    assert report["all_single_and_season_endpoints_agree"] is False
