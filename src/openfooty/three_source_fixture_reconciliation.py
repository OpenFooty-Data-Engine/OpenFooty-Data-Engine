"""Offline three-source fixture reconciliation; all links remain candidate-only."""
from __future__ import annotations
import argparse, csv, hashlib, io, json, re, unicodedata, zipfile
from collections import Counter, defaultdict
from pathlib import Path

START, END = "2026-11-29", "2026-12-06"
FD_COMP = {"Premier League":"eng-pl","Championship":"eng-championship","Bundesliga":"de-bundesliga",
           "Ligue 1":"fr-ligue-1","La Liga":"es-laliga","Serie A":"it-serie-a",
           "Eredivisie":"nl-eredivisie","Primeira Liga":"pt-primeira-liga"}
FC_COMP = {"premier":"eng-pl","cha":"eng-championship","germany1":"de-bundesliga",
           "france1":"fr-ligue-1","spain1":"es-laliga","italy1":"it-serie-a",
           "holland1":"nl-eredivisie","portugal1":"pt-primeira-liga"}
DESIGNATORS = {"fc","afc","cf","sc","ac","sv","fk"}

def normalize_team(value):
    value = unicodedata.normalize("NFKD", value or "").casefold()
    value = "".join(c for c in value if not unicodedata.combining(c))
    return " ".join(t for t in re.sub(r"[^a-z0-9]+", " ", value).split() if t not in DESIGNATORS)

def file_hash(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""): h.update(chunk)
    return h.hexdigest()

def read_csv(archive, name):
    with archive.open(name) as stream:
        return list(csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8")))

def load_openfootball(path):
    with zipfile.ZipFile(path) as z:
        fixtures = read_csv(z, "processed/fixtures.csv")
        teams = {r["team_id"]: r["name"] for r in read_csv(z, "processed/teams.csv")}
    rows = [{"competition_id":r["competition_id"],"date":r["kickoff_date"],
             "home":teams[r["home_team_id"]],"away":teams[r["away_team_id"]],
             "event_id":r["fixture_id"],"clock":r.get("kickoff_time_local") or "",
             "timezone":r.get("kickoff_timezone") or "","lifecycle":r.get("status") or "unknown"}
            for r in fixtures if START <= r.get("kickoff_date","") <= END]
    return rows, {"run_id":46219666784,"artifact_id":15293800014,
                  "artifact_sha256":file_hash(path),"records":len(rows)}

def load_football_data(path):
    with zipfile.ZipFile(path) as z: report=json.loads(z.read("probe_report.json"))
    rows=[]
    for r in report["provider_result"]["records"]:
        comp,kickoff=FD_COMP.get(r.get("target_competition","")),r.get("kickoff_utc","")
        if comp and START <= kickoff[:10] <= END:
            rows.append({"competition_id":comp,"date":kickoff[:10],"home":r["home_team"],
                         "away":r["away_team"],"event_id":str(r["provider_event_id"]),
                         "clock":kickoff[11:16],"timezone":"UTC" if kickoff.endswith("Z") else "",
                         "lifecycle":r.get("lifecycle_raw") or "unknown"})
    return rows, {"run_id":46229697621,"artifact_id":15297102774,
                  "artifact_sha256":file_hash(path),"records":len(rows),
                  "requests_attempted":report["provider_result"].get("requests_attempted"),
                  "pagination_truncated":report["provider_result"].get("pagination_truncated",{}).get("upcoming")}

def load_football_charts(path):
    rows,checks=[],[]
    with zipfile.ZipFile(path) as z:
        report=json.loads(z.read("probe_report.json"))
        for result in report.get("league_results",{}).values():
            response=result.get("response",{}); name,expected=response.get("raw_file"),response.get("sha256")
            if name and expected: checks.append(hashlib.sha256(z.read("raw/"+name)).hexdigest()==expected)
        for league,comp in FC_COMP.items():
            payload=json.loads(z.read(f"raw/{league}.json"))
            for r in payload.get("matches",[]):
                date=r.get("match_date","")
                if START <= date <= END:
                    rows.append({"competition_id":comp,"date":date,"home":r.get("home_team",""),
                                 "away":r.get("away_team",""),"event_id":r.get("slug",""),
                                 "clock":r.get("time") or "",
                                 "timezone":"DOCUMENTED_UTC_NOT_EMPIRICALLY_VERIFIED",
                                 "lifecycle":r.get("status") or "unknown"})
    return rows, {"run_id":46120703887,"artifact_id":15253072821,
                  "artifact_sha256":file_hash(path),"records":len(rows),
                  "requests_attempted":report["source"].get("requests_attempted"),
                  "requests_succeeded":report["source"].get("requests_succeeded"),
                  "raw_payload_hashes_checked":len(checks),
                  "raw_payload_hashes_verified":bool(checks) and all(checks)}

def row_key(r):
    return (r["competition_id"],r["date"],normalize_team(r["home"]),normalize_team(r["away"]))

def index(rows):
    result=defaultdict(list)
    for row in rows: result[row_key(row)].append(row)
    return result

def pair_summary(left,right):
    li,ri=index(left),index(right); matches=[]; unmatched=[]; ambiguous=[]; used=set()
    for key,rows in li.items():
        candidates=ri.get(key,[])
        if len(rows)==len(candidates)==1:
            matches.append((rows[0],candidates[0])); used.add(id(candidates[0]))
        elif len(rows)>1 or len(candidates)>1: ambiguous.extend(rows)
        else: unmatched.extend(rows)
    return {"candidate_matches":len(matches),"unmatched_left_records":len(unmatched),
            "ambiguous_left_records":len(ambiguous),
            "unmatched_right_records":sum(id(r) not in used for r in right),
            "matched_by_competition":dict(sorted(Counter(a["competition_id"] for a,_ in matches).items())),
            "pairs":matches}

def reconcile(openfootball,football_data,football_charts,metadata):
    pairs={"football_data_org_vs_openfootball":pair_summary(football_data,openfootball),
           "football_charts_vs_openfootball":pair_summary(football_charts,openfootball),
           "football_charts_vs_football_data_org":pair_summary(football_charts,football_data)}
    ix={"openfootball":index(openfootball),"football_data_org":index(football_data),
        "football_charts":index(football_charts)}
    triples=[]
    common=set(ix["openfootball"]) & set(ix["football_data_org"]) & set(ix["football_charts"])
    for key in sorted(common):
        groups=[ix[n][key] for n in ix]
        if all(len(g)==1 for g in groups):
            of,fd,fc=(g[0] for g in groups)
            triples.append({"competition_id":key[0],"date":key[1],"home":of["home"],"away":of["away"],
                "openfootball_fixture_id":of["event_id"],"football_data_event_id":fd["event_id"],
                "football_charts_slug":fc["event_id"],"openfootball_local_clock":of["clock"] or None,
                "openfootball_timezone":of["timezone"] or None,"openfootball_lifecycle":of["lifecycle"],
                "football_data_utc_clock":fd["clock"],"football_charts_clock":fc["clock"],
                "clock_strings_equal":bool(fd["clock"] and fd["clock"]==fc["clock"]),
                "football_data_lifecycle":fd["lifecycle"],"football_charts_lifecycle":fc["lifecycle"],
                "candidate_only":True})
    clock_rows=[r for r in triples if r["football_data_utc_clock"] and r["football_charts_clock"]]
    return {"report_id":"openfooty_three_source_fixture_candidate_reconciliation",
        "window":{"start_date":START,"end_date":END,"inclusive_days":8,
                  "date_basis":"source-reported calendar date; no timezone conversion"},
        "inputs":metadata,"record_counts":{"openfootball":len(openfootball),
        "football_data_org":len(football_data),"football_charts":len(football_charts)},
        "pairwise":{k:{a:b for a,b in v.items() if a!="pairs"} for k,v in pairs.items()},
        "three_source_candidate_matches":len(triples),
        "three_source_matches_by_competition":dict(sorted(Counter(r["competition_id"] for r in triples).items())),
        "clock_comparison":{"equal":sum(r["clock_strings_equal"] for r in clock_rows),
          "compared":len(clock_rows),"meaning":"HH:MM string equality only; Football Charts UTC contract is not empirically validated."},
        "openfootball_fields":{"local_clock_present":sum(bool(r["openfootball_local_clock"]) for r in triples),
          "timezone_present":sum(bool(r["openfootball_timezone"]) for r in triples),
          "lifecycle_unknown":sum(r["openfootball_lifecycle"]=="unknown" for r in triples)},
        "candidate_pairs":triples,
        "interpretation":{"canonical_identity_established":False,"source_independence_established":False,
          "kickoff_equivalence_established":False,"lifecycle_equivalence_established":False,
          "timezone_inferred":False,"lifecycle_inferred":False,"provider_predictions_used":False,
          "canonical_ingestion":False,"prediction_use_enabled":False}}

def render_markdown(r):
    lines=["# Three-source fixture candidate reconciliation — 29 November 2026","",
      "**Scope:** 29 November–6 December 2026 inclusive. Offline artifact analysis; no provider requests.","","## Inputs",""]
    for source,m in r["inputs"].items():
        lines.append(f"- {source}: run #{m['run_id']}, artifact #{m['artifact_id']}, SHA-256 {m['artifact_sha256']}")
    lines += ["","## Counts",""]+[f"- {k}: {v}" for k,v in r["record_counts"].items()]
    lines += ["","| Pair | Candidate links | Unmatched left | Ambiguous left |","|---|---:|---:|---:|"]
    for name,v in r["pairwise"].items():
        lines.append(f"| {name.replace('_',' ')} | {v['candidate_matches']} | {v['unmatched_left_records']} | {v['ambiguous_left_records']} |")
    lines += ["",f"## Three-source intersection: {r['three_source_candidate_matches']} candidate links","","| Competition | Links |","|---|---:|"]
    lines += [f"| {k} | {v} |" for k,v in r["three_source_matches_by_competition"].items()]
    c,o=r["clock_comparison"],r["openfootball_fields"]
    lines += ["","## Kickoff and lifecycle","",
      f"- football-data.org / Football Charts HH:MM strings equal: {c['equal']}/{c['compared']}.",
      f"- OpenFootball local clocks present: {o['local_clock_present']}/{r['three_source_candidate_matches']}.",
      f"- OpenFootball explicit timezones present: {o['timezone_present']}/{r['three_source_candidate_matches']}.",
      f"- OpenFootball lifecycle unknown: {o['lifecycle_unknown']}/{r['three_source_candidate_matches']}.",
      "- Clock equality is not proof of UTC correctness; Football Charts UTC semantics remain empirically unverified.",
      "- OpenFootball local clocks were not converted because no timezone was supplied; source lifecycle values remain separate.",
      "","## Candidate rows","","| Competition | Date | Fixture | football-data.org UTC clock | Football Charts clock | OpenFootball local clock |",
      "|---|---|---|---:|---:|---:|"]
    for x in r["candidate_pairs"]:
        lines.append(f"| {x['competition_id']} | {x['date']} | {x['home']} vs {x['away']} | {x['football_data_utc_clock']} | {x['football_charts_clock']} | {x['openfootball_local_clock'] or '—'} |")
    lines += ["","**Decision: Layer 4 remains IN PROGRESS.** Candidate links only. The 90-unique-fixtures/day target, 20-competition coverage, empirical timezone checks, lifecycle verification and official schedule reconciliation remain open. No source promotion, canonical write, model feature activation, training or prediction occurred.",""]
    return "\\n".join(lines)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--openfootball-zip",type=Path,required=True)
    p.add_argument("--football-data-zip",type=Path,required=True)
    p.add_argument("--football-charts-zip",type=Path,required=True)
    p.add_argument("--output-json",type=Path,required=True)
    p.add_argument("--output-md",type=Path,required=True)
    a=p.parse_args()
    of,om=load_openfootball(a.openfootball_zip); fd,fm=load_football_data(a.football_data_zip)
    fc,cm=load_football_charts(a.football_charts_zip)
    report=reconcile(of,fd,fc,{"openfootball":om,"football_data_org":fm,"football_charts":cm})
    a.output_json.parent.mkdir(parents=True,exist_ok=True); a.output_md.parent.mkdir(parents=True,exist_ok=True)
    a.output_json.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\\n",encoding="utf-8")
    a.output_md.write_text(render_markdown(report),encoding="utf-8")
    print(json.dumps({"record_counts":report["record_counts"],"pairwise":report["pairwise"],
                      "three_source_candidate_matches":report["three_source_candidate_matches"]},indent=2))

if __name__=="__main__": main()
