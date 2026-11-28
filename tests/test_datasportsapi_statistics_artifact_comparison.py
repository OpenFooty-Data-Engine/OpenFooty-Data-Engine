from __future__ import annotations
import hashlib,json,runpy,zipfile
from pathlib import Path
COMPARE=runpy.run_path(str(Path(__file__).parents[1]/"scripts"/"compare_datasportsapi_statistics_artifacts.py"))["compare_archives"]
def write_archive(path,event_id,keys):
    items=[{"key":k,"name":k.title(),"kind":"value","home":{"value":1,"total":None},"away":{"value":0,"total":None}} for k in keys]
    raw=json.dumps({"data":{"periods":[{"period":"all","groups":[{"key":"matchOverview","items":items}]}]}}).encode()
    raw_path=f"raw/fixture_statistics_{event_id}.raw"
    with zipfile.ZipFile(path,"w") as z:
        z.writestr("report.json",json.dumps({"raw_response_manifest":[{"raw_file":raw_path,"sha256":hashlib.sha256(raw).hexdigest()}]}))
        z.writestr(raw_path,raw)
def test_later_sample_only_metric_is_not_promoted(tmp_path):
    old=tmp_path/"old.zip";new=tmp_path/"new.zip"
    write_archive(old,"100",["passes","shots"]);write_archive(new,"200",["passes","shots","injuries"])
    r=COMPARE(old,new)
    assert r["summary"]["shared_metric_keys"]==2
    assert r["summary"]["newly_observed_keys_in_later_sample"]==["injuries"]
    assert r["newly_observed_metric_details"]["injuries"]["observation_count"]==1
    assert r["decision"]["feature_activation"] is False
def test_raw_hash_mismatch_is_reported(tmp_path):
    old=tmp_path/"old.zip";new=tmp_path/"new.zip"
    write_archive(old,"100",["passes"]);write_archive(new,"200",["passes"])
    with zipfile.ZipFile(new,"a") as z:z.writestr("raw/fixture_statistics_200.raw",b"tampered")
    assert COMPARE(old,new)["summary"]["raw_hash_failures_total"]==1
