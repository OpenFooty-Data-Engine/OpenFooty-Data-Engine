"""Read-only provenance audit of contaminated OpenLigaDB La Liga match records."""
from __future__ import annotations
import argparse, csv, hashlib, json, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API_ROOT="https://api.openligadb.de"
USER_AGENT="OpenFootyDataEngine/0.2 (read-only provenance audit; https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine)"
SEASON=2026
SHORTCUT="la1"
FOREIGN_TEAMS={"AFC Ajax","AZ Alkmaar","Excelsior Rotterdam","SC Cambuur"}
FIELDS=("league_id","league_name","league_shortcut","league_season","match_id","kickoff_utc","match_finished_flag","team1_id","team1_name","team2_id","team2_name","match_results_json","last_update_utc")

def utc_now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00","Z")

def payload_hash(value):
    raw=json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()
    return hashlib.sha256(raw).hexdigest()

def fetch_json(path, *, opener=urlopen, sleeper=time.sleep, delay=1.1):
    req=Request(f"{API_ROOT}{path}",headers={"Accept":"application/json","User-Agent":USER_AGENT})
    for attempt in range(3):
        try:
            with opener(req,timeout=25) as response:
                if response.status!=200: raise RuntimeError(f"HTTP {response.status} for {path}")
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            if error.code!=429 and error.code<500: raise
            if attempt==2: raise
            retry=error.headers.get("Retry-After")
            sleeper(min(float(retry) if retry and retry.isdigit() else 2**attempt,30))
        except (URLError,TimeoutError):
            if attempt==2: raise
            sleeper(2**attempt)
    raise RuntimeError(f"Unable to retrieve {path}")

def project_provider_match(match):
    t1=match.get("team1") if isinstance(match.get("team1"),dict) else {}
    t2=match.get("team2") if isinstance(match.get("team2"),dict) else {}
    results=match.get("matchResults")
    if not isinstance(results,list): results=[]
    return {
      "league_id":str(match.get("leagueId") or ""),"league_name":str(match.get("leagueName") or ""),
      "league_shortcut":str(match.get("leagueShortcut") or ""),"league_season":str(match.get("leagueSeason") or ""),
      "match_id":str(match.get("matchID") or ""),"kickoff_utc":str(match.get("matchDateTimeUTC") or ""),
      "match_finished_flag":str(match.get("matchIsFinished") is True).lower(),
      "team1_id":str(t1.get("teamId") or ""),"team1_name":str(t1.get("teamName") or ""),
      "team2_id":str(t2.get("teamId") or ""),"team2_name":str(t2.get("teamName") or ""),
      "match_results_json":json.dumps(results,sort_keys=True,ensure_ascii=False),
      "last_update_utc":str(match.get("lastUpdateDateTime") or "")
    }

def project_baseline_row(row):
    out=dict(row)
    try: results=json.loads(out.get("match_results_json") or "[]")
    except json.JSONDecodeError: results=[]
    out["match_results_json"]=json.dumps(results,sort_keys=True,ensure_ascii=False)
    return {field:str(out.get(field) or "") for field in FIELDS}

def differing_fields(left,right):
    return [f for f in FIELDS if str(left.get(f) or "")!=str(right.get(f) or "")]

def run_probe(baseline_path, *, fetcher=fetch_json, sleeper=time.sleep, delay_seconds=1.1):
    with Path(baseline_path).open(encoding="utf-8",newline="") as f:
        baseline_rows=list(csv.DictReader(f))
    contaminated=[r for r in baseline_rows if r.get("league_shortcut")==SHORTCUT and r.get("league_season")==str(SEASON) and (r.get("team1_name") in FOREIGN_TEAMS or r.get("team2_name") in FOREIGN_TEAMS)]
    catalogue=fetcher(f"/getavailableleagues/{SEASON}")
    league=next((x for x in catalogue if isinstance(x,dict) and str(x.get("leagueShortcut","")).casefold()==SHORTCUT),None)
    if league is None: raise RuntimeError("La Liga season identity absent from live catalogue")
    season_payload=fetcher(f"/getmatchdata/{SHORTCUT}/{SEASON}")
    if not isinstance(season_payload,list): raise TypeError("Season endpoint did not return a JSON array")
    by_id={str(x.get("matchID")):x for x in season_payload if isinstance(x,dict) and x.get("matchID") is not None}
    observations=[]
    for base in contaminated:
        match_id=str(base.get("match_id") or "")
        bulk=by_id.get(match_id)
        if delay_seconds>0: sleeper(delay_seconds)
        try:
            single=fetcher(f"/getmatchdata/{match_id}")
            if not isinstance(single,dict): raise TypeError("Single-match endpoint did not return a JSON object")
            error=None
        except Exception as exc:
            single=None; error=f"{type(exc).__name__}: {exc}"
        bp=project_baseline_row(base)
        sp=project_provider_match(bulk) if bulk else None
        ip=project_provider_match(single) if single else None
        bs=differing_fields(bp,sp) if sp else list(FIELDS)
        bi=differing_fields(bp,ip) if ip else list(FIELDS)
        si=differing_fields(sp,ip) if sp and ip else []
        if error or bulk is None: status="RETRIEVAL_INCOMPLETE"
        elif si: status="SEASON_SINGLE_ENDPOINT_DISAGREEMENT"
        elif not bs and not bi: status="UNCHANGED_BASELINE_AND_ENDPOINTS_AGREE"
        else: status="PROVIDER_RECORD_CHANGED_SINCE_BASELINE"
        observations.append({
          "match_id":match_id,"baseline_record_hash":base.get("record_hash",""),
          "season_record_hash":payload_hash(bulk) if bulk else None,
          "single_record_hash":payload_hash(single) if single else None,
          "baseline_projection":bp,"season_projection":sp,"single_projection":ip,
          "baseline_vs_season_differing_fields":bs,"baseline_vs_single_differing_fields":bi,
          "season_vs_single_differing_fields":si,"single_endpoint_error":error,"status":status
        })
    counts={}
    for row in observations: counts[row["status"]]=counts.get(row["status"],0)+1
    finished=sum(r.get("match_finished_flag")=="true" for r in contaminated)
    all_agree=(len(observations)==len(contaminated) and all(r["status"] in {"UNCHANGED_BASELINE_AND_ENDPOINTS_AGREE","PROVIDER_RECORD_CHANGED_SINCE_BASELINE"} and not r["season_vs_single_differing_fields"] for r in observations))
    return {
      "probe":"openligadb_laliga_single_match_provenance","observed_at_utc":utc_now(),
      "baseline":{"workflow_run_id":44079406971,"artifact_id":14327160033,"artifact_name":"openfooty-csv-44079406971","artifact_sha256":"594111b12c840ed49a31a3a12b00321de94243a8d5f0334047431da8ce901b78","csv":"provider_match_observations.csv"},
      "season_identity":{"league_id":str(league.get("leagueId") or ""),"league_name":str(league.get("leagueName") or ""),"league_shortcut":str(league.get("leagueShortcut") or ""),"league_season":str(league.get("leagueSeason") or "")},
      "baseline_la1_rows":sum(r.get("league_shortcut")==SHORTCUT and r.get("league_season")==str(SEASON) for r in baseline_rows),
      "contaminated_rows_checked":len(contaminated),"completed_contaminated_rows":finished,
      "upcoming_contaminated_rows":len(contaminated)-finished,"season_endpoint_rows":len(season_payload),
      "season_endpoint_match_ids_unique":len(by_id),"status_counts":counts,
      "all_single_and_season_endpoints_agree":all_agree,
      "interpretation":"If fresh season and single-match endpoints agree on the same out-of-roster records, the contamination is present in provider-native responses, not introduced by our CSV parsing/upsert path. If they disagree, endpoint inconsistency requires investigation. This does not establish how records entered the provider database.",
      "safety":{"read_only":True,"provider_observations_modified":False,"canonical_mappings_created":False,"scores_promoted":False,"prediction_ready":False,"result_verification_status":"unverified"},
      "observations":observations
    }

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline",required=True); p.add_argument("--output",required=True)
    p.add_argument("--delay-seconds",type=float,default=1.1); a=p.parse_args()
    report=run_probe(a.baseline,delay_seconds=a.delay_seconds)
    out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps({"report":str(out),"checked":report["contaminated_rows_checked"],"completed":report["completed_contaminated_rows"],"upcoming":report["upcoming_contaminated_rows"],"status_counts":report["status_counts"],"all_single_and_season_endpoints_agree":report["all_single_and_season_endpoints_agree"]},indent=2))
    return 0 if report["contaminated_rows_checked"] else 1

if __name__=="__main__": raise SystemExit(main())
