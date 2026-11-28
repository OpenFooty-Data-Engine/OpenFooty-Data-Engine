"""Compare retained DataSportsAPI statistics artifact structure without provider calls."""
from __future__ import annotations
import argparse, hashlib, json, zipfile
from collections import defaultdict
from pathlib import Path

def inventory_archive(path):
    path=Path(path)
    metrics=defaultdict(lambda: {"names":set(),"kinds":set(),"groups":set(),"periods":set(),"observations":0,"fixtures":set()})
    checks=[]; fixtures=[]; total=0
    with zipfile.ZipFile(path) as archive:
        report=json.loads(archive.read("report.json"))
        manifest={x["raw_file"]:x for x in report.get("raw_response_manifest",[]) if x.get("raw_file")}
        raw_files=sorted(n for n in archive.namelist() if n.startswith("raw/") and n.endswith(".raw"))
        for raw_file in raw_files:
            raw=archive.read(raw_file); actual=hashlib.sha256(raw).hexdigest()
            expected=manifest.get(raw_file,{}).get("sha256"); verified=bool(expected) and expected==actual
            checks.append({"raw_file":raw_file,"expected_sha256":expected,"actual_sha256":actual,"verified":verified})
            payload=json.loads(raw); event_id=raw_file.rsplit("_",1)[-1].removesuffix(".raw")
            count=0; keys=set()
            for period in payload.get("data",{}).get("periods",[]):
                for group in period.get("groups",[]):
                    for item in group.get("items",[]):
                        key=item.get("key")
                        if not key: continue
                        m=metrics[key]; m["names"].add(str(item.get("name")));m["kinds"].add(str(item.get("kind")))
                        m["groups"].add(str(group.get("key")));m["periods"].add(str(period.get("period")))
                        m["observations"]+=1;m["fixtures"].add(event_id);keys.add(key);count+=1
            total+=count;fixtures.append({"provider_event_id":event_id,"observation_count":count,"distinct_metric_keys":len(keys),"raw_sha256_verified":verified})
    inventory={k:{"provider_metric_names":sorted(v["names"]),"provider_kinds":sorted(v["kinds"]),"groups":sorted(v["groups"]),"periods":sorted(v["periods"]),"observation_count":v["observations"],"fixture_count":len(v["fixtures"])} for k,v in sorted(metrics.items())}
    return {"archive_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"raw_payload_count":len(checks),"raw_hashes_verified":sum(x["verified"] for x in checks),"raw_hash_failures":sum(not x["verified"] for x in checks),"fixture_count":len(raw_files),"observation_count":total,"metric_count":len(inventory),"metrics":inventory,"fixtures":fixtures,"raw_hash_checks":checks}

def compare_archives(earlier,later):
    old=inventory_archive(earlier); new=inventory_archive(later)
    old_keys=set(old["metrics"]); new_keys=set(new["metrics"]); novel=sorted(new_keys-old_keys)
    return {"schema_version":1,"comparison_type":"RETAINED_ARTIFACT_STRUCTURAL_COMPARISON","earlier":old,"later":new,
      "summary":{"shared_metric_keys":len(old_keys&new_keys),"newly_observed_keys_in_later_sample":novel,"keys_absent_from_later_sample":sorted(old_keys-new_keys),"observation_delta":new["observation_count"]-old["observation_count"],"raw_hashes_verified_total":old["raw_hashes_verified"]+new["raw_hashes_verified"],"raw_hash_failures_total":old["raw_hash_failures"]+new["raw_hash_failures"]},
      "newly_observed_metric_details":{k:new["metrics"][k] for k in novel},
      "limitations":["Artifacts are separate samples, not paired observations of the same fixtures.","A key observed only in the later sample is not proven to be newly introduced by the provider.","Provider-native labels do not establish metric definitions or cross-provider equivalence.","No canonical writes, provider calls, feature activation, training or prediction are performed."],
      "decision":{"layer7_status":"INCOMPLETE","feature_activation":False,"prediction_use":False,"training_use":False}}

def main():
    p=argparse.ArgumentParser();p.add_argument("earlier",type=Path);p.add_argument("later",type=Path);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    result=compare_archives(a.earlier,a.later);a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return 2 if result["summary"]["raw_hash_failures_total"] else 0
if __name__=="__main__": raise SystemExit(main())
