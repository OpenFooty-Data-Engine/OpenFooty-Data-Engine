#!/usr/bin/env python3
# ruff: noqa
"""Offline importer for supplied Cornerflick match statistics."""
from __future__ import annotations
import argparse, csv, hashlib, json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PARSER_VERSION = "cornerflick-statistics-v1"
FIELDS = ["source_id","source_record_id","canonical_fixture_id","competition_slug","season_id","statistic","home_value","away_value","unit","period","upstream_provider","upstream_record_id","source_url","retrieved_at_utc","source_file","source_file_sha256","parser_version","attribution"]

def clean(v: Any) -> str:
    if v is None: return ""
    if isinstance(v,(dict,list)): return json.dumps(v,sort_keys=True,ensure_ascii=False)
    return str(v).strip()

def first(obj,*keys):
    for key in keys:
        if isinstance(obj,dict) and obj.get(key) not in (None,""): return obj[key]
    return None

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1048576),b""): h.update(chunk)
    return h.hexdigest()

def metadata(path):
    try: payload=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,UnicodeDecodeError,json.JSONDecodeError): return {}
    if not isinstance(payload,dict): return {}
    meta=payload.get("meta") if isinstance(payload.get("meta"),dict) else {}
    match=payload.get("match") if isinstance(payload.get("match"),dict) else {}
    prov=payload.get("provenance") or meta.get("provenance") or {}
    if not isinstance(prov,dict): prov={"raw":prov}
    return {"payload":payload,
      "match_id":clean(first(match,"id","match_id","slug") or first(payload,"id","match_id","slug")),
      "competition_slug":clean(first(payload,"competition","competition_slug") or first(match,"competition","competition_slug")),
      "season_id":clean(first(payload,"season_id","season") or first(match,"season_id","season")),
      "source_url":clean(first(meta,"url","source_url") or first(payload,"url","source_url")),
      "upstream_provider":clean(first(prov,"provider","source","upstream_provider","name")),
      "upstream_record_id":clean(first(prov,"record_id","match_id","event_id","upstream_record_id"))}

def row_for(match_id,metric,home,away,unit,period,meta,path,retrieved,crosswalk):
    match_id=clean(match_id)
    return {"source_id":"cornerflick","source_record_id":match_id,
      "canonical_fixture_id":crosswalk.get(match_id,""),
      "competition_slug":clean(meta.get("competition_slug")),"season_id":clean(meta.get("season_id")),
      "statistic":clean(metric),"home_value":clean(home),"away_value":clean(away),
      "unit":clean(unit),"period":clean(period),"upstream_provider":clean(meta.get("upstream_provider")),
      "upstream_record_id":clean(meta.get("upstream_record_id")),"source_url":clean(meta.get("source_url")),
      "retrieved_at_utc":retrieved,"source_file":str(path),"source_file_sha256":digest(path),
      "parser_version":PARSER_VERSION,"attribution":"Data by Cornerflick — cornerflick.com"}

def parse_csv(path,meta,retrieved,crosswalk):
    result=[]
    with path.open(newline="",encoding="utf-8-sig") as f:
      reader=csv.DictReader(f)
      for raw in reader:
        item={str(k or "").strip().casefold().replace(" ","_"):v for k,v in raw.items()}
        metric=first(item,"statistic","stat","metric","name","measure","type")
        home=first(item,"home","home_value","home_stat","home_total")
        away=first(item,"away","away_value","away_stat","away_total")
        if metric is None or (home in (None,"") and away in (None,"")): continue
        result.append(row_for(meta.get("match_id") or path.parent.name,metric,home,away,
          first(item,"unit","units"),first(item,"period","phase","segment"),meta,path,retrieved,crosswalk))
    return result

def nested_stats(value):
    if isinstance(value,dict):
      keys={str(k).casefold() for k in value}
      if ({"home","away"}<=keys or {"home_value","away_value"}<=keys) and any(k in keys for k in ("statistic","stat","metric","name","measure","type")):
        yield value
      for child in value.values(): yield from nested_stats(child)
    elif isinstance(value,list):
      for child in value: yield from nested_stats(child)

def parse_json(path,meta,retrieved,crosswalk):
    result=[]
    for item in nested_stats(meta.get("payload")):
      v={str(k).casefold().replace(" ","_"):x for k,x in item.items()}
      result.append(row_for(meta.get("match_id") or path.parent.name,
        first(v,"statistic","stat","metric","name","measure","type"),
        first(v,"home","home_value"),first(v,"away","away_value"),
        first(v,"unit","units"),first(v,"period","phase","segment"),meta,path,retrieved,crosswalk))
    return result

def read_crosswalk(path):
    out={}
    if not path:return out
    with Path(path).open(newline="",encoding="utf-8-sig") as f:
      for r in csv.DictReader(f):
        sid=clean(r.get("source_record_id") or r.get("cornerflick_match_id"))
        fid=clean(r.get("canonical_fixture_id") or r.get("fixture_id"))
        if sid and fid:out[sid]=fid
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True,help="Directory containing supplied data.json and stats.csv files")
    p.add_argument("--output",required=True,help="Quarantine CSV output path")
    p.add_argument("--retrieved-at-utc",default="",help="Actual UTC acquisition timestamp")
    p.add_argument("--crosswalk",default="",help="Reviewed source_record_id to canonical_fixture_id CSV")
    a=p.parse_args(); root=Path(a.input)
    if not root.exists():p.error("input directory does not exist")
    retrieved=a.retrieved_at_utc or datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
    crosswalk=read_crosswalk(a.crosswalk); jsons=sorted(root.rglob("data.json")); csvs=sorted(root.rglob("stats.csv"))
    metas={x.parent:metadata(x) for x in jsons}; rows=[]; errors=[]
    for path in csvs:
      try:rows.extend(parse_csv(path,metas.get(path.parent) or {},retrieved,crosswalk))
      except (OSError,UnicodeDecodeError,csv.Error) as e:errors.append({"file":str(path),"error":type(e).__name__})
    for path in jsons:
      try:rows.extend(parse_json(path,metas[path.parent],retrieved,crosswalk))
      except (OSError,UnicodeDecodeError,json.JSONDecodeError) as e:errors.append({"file":str(path),"error":type(e).__name__})
    unique={}
    for r in rows:
      key=(r["source_record_id"],r["statistic"],r["period"],r["home_value"],r["away_value"],r["source_file"])
      unique[key]=r
    out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("w",newline="",encoding="utf-8") as f:
      w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(unique.values())
    report={"source_id":"cornerflick","parser_version":PARSER_VERSION,"input_files":len(csvs)+len(jsons),
      "stats_csv_files":len(csvs),"match_json_files":len(jsons),"statistics_rows":len(unique),
      "rows_with_canonical_fixture_mapping":sum(bool(x["canonical_fixture_id"]) for x in unique.values()),
      "rows_without_canonical_fixture_mapping":sum(not x["canonical_fixture_id"] for x in unique.values()),
      "canonical_match_statistics_written":False,"network_requests":0,"errors":errors,"output":str(out)}
    out.with_name(out.stem+"_report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2,ensure_ascii=False))
    return 1 if errors else 0
if __name__=="__main__":raise SystemExit(main())
