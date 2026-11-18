#!/usr/bin/env python3
"""Read-only, bounded qualification probes for ASA and pinned Fjelstul CSVs.

This script writes evidence only. It never writes to the OpenFooty canonical store.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import pathlib
import time
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone

OUT = pathlib.Path(os.environ.get("REPORT_DIR", "qualification-evidence"))
OUT.mkdir(parents=True, exist_ok=True)
NOW = datetime.now(timezone.utc).isoformat()
ASA_BASE = "https://app.americansocceranalysis.com/api/v1"
ASA_LEAGUES = {
    "mls": "Major League Soccer",
    "nwsl": "National Women's Soccer League",
    "uslc": "USL Championship",
    "usl1": "USL League One",
    "usls": "USL Super League",
    "mlsnp": "MLS Next Pro",
    "nasl": "North American Soccer League (historical)",
}
FJELSTUL_COMMIT = "ff3c37698065476e1852243685da6b756a580b9f"
FJELSTUL_FILES = {
    "matches.csv": ("data-csv/matches.csv", "1cfdb1688c19c83716aaf9efe035af3f57efc16d", 32599845),
    "appearances.csv": ("data-csv/appearances.csv", "94697c2251c02ae2b38514194a730e0c93f21a46", 62201243),
    "seasons.csv": ("data-csv/seasons.csv", "17665bfb8ac86bb80e64ac19302d2bd59ad3c72c", 25024),
    "standings.csv": ("data-csv/standings.csv", "fcf86f075eb34723c1e756fc1b6e319d947f16a9", 869336),
    "teams.csv": ("data-csv/teams.csv", "1c5d91bbc10de84d0d1baff35b879a30f323c602", 5973),
}
REPORT = {
    "generated_at_utc": NOW,
    "mode": "read_only_qualification",
    "production_writes": False,
    "training": False,
    "prediction_ready_credit": False,
    "american_soccer_analysis": {"source": "ASA public API", "licence_claim": "CC BY-SA 4.0", "competitions": {}},
    "fjelstul": {
        "repository": "https://github.com/jfjelstul/englishfootball",
        "pinned_commit": FJELSTUL_COMMIT,
        "dataset_licence_claim": "CC BY-SA 4.0 (publisher README; share-alike obligations apply)",
        "files": {},
    },
    "limitations": [],
}

def fetch_json(url: str, params: dict | None = None):
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "OpenFooty-Qualification/1.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=35) as response:
        raw = response.read()
        return json.loads(raw.decode("utf-8")), raw

def as_records(payload):
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("data", "games", "results", "items"):
            if isinstance(payload.get(key), list):
                return payload[key]
    return []

def first_value(row, *keys):
    for key in keys:
        if key in row and row[key] not in (None, ""):
            return row[key]
    return None

def audit_asa():
    for code, name in ASA_LEAGUES.items():
        item = {
            "competition": name,
            "endpoint": f"{ASA_BASE}/{code}/games",
            "request_status": "not_attempted",
            "records": 0,
            "prematch": 0,
            "fulltime": 0,
            "abandoned": 0,
            "other_status": 0,
            "null_scores": 0,
            "missing_dates": 0,
            "missing_team_identity": 0,
            "duplicate_game_ids": 0,
            "duplicate_team_date_pairs": 0,
            "latest_completed_utc": None,
            "xg_probe": {"attempted": False, "records": 0, "non_null_xg_rows": 0, "status": "not_attempted"},
        }
        try:
            payload, raw = fetch_json(item["endpoint"])
            records = as_records(payload)
            item["request_status"] = "success"
            item["records"] = len(records)
            item["response_sha256"] = hashlib.sha256(raw).hexdigest()
            statuses, ids, pairs = Counter(), Counter(), Counter()
            completed_dates = []
            sample_ids = []
            for row in records:
                if not isinstance(row, dict):
                    continue
                status = str(first_value(row, "status", "game_status", "game_state") or "").strip().lower()
                if "prematch" in status or status in ("scheduled", "upcoming"):
                    item["prematch"] += 1
                elif "fulltime" in status or status in ("complete", "completed", "final"):
                    item["fulltime"] += 1
                elif "abandoned" in status:
                    item["abandoned"] += 1
                else:
                    item["other_status"] += 1
                statuses[status or "<missing>"] += 1
                gid = first_value(row, "game_id", "id", "match_id")
                if gid is not None:
                    ids[str(gid)] += 1
                    if len(sample_ids) < 8:
                        sample_ids.append(str(gid))
                date = first_value(row, "date_time_utc", "date_time", "game_date", "date")
                home = first_value(row, "home_team_id", "home_team", "home_team_name")
                away = first_value(row, "away_team_id", "away_team", "away_team_name")
                if not date:
                    item["missing_dates"] += 1
                if not home or not away:
                    item["missing_team_identity"] += 1
                if date and home and away:
                    pairs[(str(date), str(home), str(away))] += 1
                hs = first_value(row, "home_score", "home_goals", "score_home")
                aws = first_value(row, "away_score", "away_goals", "score_away")
                if hs is None or aws is None:
                    item["null_scores"] += 1
                if status and ("fulltime" in status or status in ("complete", "completed", "final")) and date:
                    completed_dates.append(str(date))
            item["status_distribution"] = dict(statuses)
            item["duplicate_game_ids"] = sum(n - 1 for n in ids.values() if n > 1)
            item["duplicate_team_date_pairs"] = sum(n - 1 for n in pairs.values() if n > 1)
            item["latest_completed_utc"] = max(completed_dates) if completed_dates else None
            # The unfiltered games endpoint may default to completed games.
            # Probe the documented PreMatch filter explicitly before concluding
            # whether this source exposes upcoming fixtures.
            try:
                future_payload, future_raw = fetch_json(item["endpoint"], {"status": "PreMatch"})
                future_rows = as_records(future_payload)
                future_dates = [
                    str(first_value(row, "date_time_utc", "date_time", "game_date", "date"))
                    for row in future_rows if isinstance(row, dict)
                    and first_value(row, "date_time_utc", "date_time", "game_date", "date")
                ]
                item["future_fixture_probe"] = {
                    "status": "success",
                    "prematch_records": len(future_rows),
                    "missing_dates": sum(
                        1 for row in future_rows if isinstance(row, dict)
                        and not first_value(row, "date_time_utc", "date_time", "game_date", "date")
                    ),
                    "missing_team_identity": sum(
                        1 for row in future_rows if isinstance(row, dict)
                        and not (first_value(row, "home_team_id", "home_team", "home_team_name")
                                 and first_value(row, "away_team_id", "away_team", "away_team_name"))
                    ),
                    "earliest_kickoff": min(future_dates) if future_dates else None,
                    "latest_kickoff": max(future_dates) if future_dates else None,
                    "response_sha256": hashlib.sha256(future_raw).hexdigest(),
                }
            except Exception as exc:
                item["future_fixture_probe"] = {"status": "failed", "error": str(exc)[:500]}
            if sample_ids:
                item["xg_probe"]["attempted"] = True
                xg_errors = []
                xg_result = None
                # Probe individual IDs first; the comma-separated multi-ID form
                # returned HTTP 500 in the initial qualification run.
                for gid in sample_ids[:2]:
                    try:
                        xg_payload, xg_raw = fetch_json(
                            f"{ASA_BASE}/{code}/games/xgoals", {"game_id": gid}
                        )
                        xg_rows = as_records(xg_payload)
                        xg_result = {
                            "records": len(xg_rows),
                            "non_null_xg_rows": sum(
                                1 for row in xg_rows if isinstance(row, dict)
                                and any("xg" in k.lower() and v not in (None, "") for k, v in row.items())
                            ),
                            "response_sha256": hashlib.sha256(xg_raw).hexdigest(),
                            "successful_game_id": gid,
                            "status": "success",
                        }
                        break
                    except Exception as exc:
                        xg_errors.append({"game_id": gid, "error": str(exc)[:300]})
                item["xg_probe"] = xg_result or {
                    "attempted": True, "status": "failed", "attempts": xg_errors
                }
            else:
                item["xg_probe"]["status"] = "no_game_ids_available"
        except Exception as exc:
            item["request_status"] = "failed"
            item["error"] = str(exc)[:1000]
            REPORT["limitations"].append(f"ASA {code}: live endpoint retrieval failed: {exc}")
        REPORT["american_soccer_analysis"]["competitions"][code] = item
        time.sleep(0.5)

def git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def audit_csv(name: str, relative_path: str, expected_blob: str, expected_size: int):
    url = f"https://raw.githubusercontent.com/jfjelstul/englishfootball/{FJELSTUL_COMMIT}/{relative_path}"
    item = {"url": url, "expected_git_blob_sha1": expected_blob, "expected_size_bytes": expected_size}
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "OpenFooty-Qualification/1.0"})
        with urllib.request.urlopen(req, timeout=120) as response:
            data = response.read()
        item["actual_size_bytes"] = len(data)
        item["sha256"] = hashlib.sha256(data).hexdigest()
        item["actual_git_blob_sha1"] = git_blob_sha1(data)
        item["size_match"] = len(data) == expected_size
        item["git_blob_match"] = item["actual_git_blob_sha1"] == expected_blob
        text = data.decode("utf-8-sig")
        reader = csv.DictReader(text.splitlines())
        headers = reader.fieldnames or []
        row_count = 0
        nulls = Counter()
        id_candidates = [h for h in headers if h.lower() in ("key_id", "match_id", "appearance_id", "team_id", "season_id")]
        duplicate_counts = {h: Counter() for h in id_candidates}
        season_values = []
        score_anomalies = 0
        score_string_mismatches = 0
        result_label_mismatches = 0
        outcome_flag_mismatches = 0
        for row in reader:
            row_count += 1
            for h in headers:
                if row.get(h) is None or not str(row.get(h, "")).strip() or str(row.get(h, "")).strip().lower() in ("none", "nan", "null"):
                    nulls[h] += 1
            for h in id_candidates:
                value = row.get(h)
                if value:
                    duplicate_counts[h][value] += 1
            season = row.get("season")
            if season:
                season_values.append(season)
            if name == "matches.csv":
                hs = first_value(row, "home_team_score", "home_score", "home_goals")
                aws = first_value(row, "away_team_score", "away_score", "away_goals")
                score_text = first_value(row, "score")
                try:
                    h, a = int(hs), int(aws)
                    if h < 0 or a < 0:
                        score_anomalies += 1
                    if score_text and score_text.strip() != f"{h}-{a}":
                        score_string_mismatches += 1
                    expected = "H" if h > a else "A" if a > h else "D"
                    label = str(first_value(row, "result") or "").strip().upper()
                    expected_labels = {
                        "H": {"H", "HOME", "HOME TEAM WIN"},
                        "A": {"A", "AWAY", "AWAY TEAM WIN"},
                        "D": {"D", "DRAW"},
                    }
                    if label and label not in expected_labels[expected]:
                        result_label_mismatches += 1
                    for field, expected_flag in (
                        ("home_team_win", h > a), ("away_team_win", a > h), ("draw", h == a)
                    ):
                        raw_flag = row.get(field)
                        if raw_flag not in (None, ""):
                            actual_flag = str(raw_flag).strip().lower() in ("true", "1", "yes")
                            if actual_flag != expected_flag:
                                outcome_flag_mismatches += 1
                except (TypeError, ValueError):
                    score_anomalies += 1
        item.update({
            "row_count": row_count,
            "columns": headers,
            "missing_values_by_column": dict(nulls),
            "duplicate_identifier_counts": {h: sum(n - 1 for n in counts.values() if n > 1) for h, counts in duplicate_counts.items()},
            "season_min": min(season_values) if season_values else None,
            "season_max": max(season_values) if season_values else None,
            "negative_or_non_integer_score_rows": score_anomalies,
            "score_string_mismatches": score_string_mismatches,
            "result_label_mismatches": result_label_mismatches,
            "outcome_flag_mismatches": outcome_flag_mismatches,
            "date_columns": [h for h in headers if "date" in h.lower() or "time" in h.lower()],
            "chronology_status": "match_dates_present" if any("date" in h.lower() or "time" in h.lower() for h in headers) else "unsupported_no_match_date_field",
        })
        item["status"] = "downloaded_and_hashed"
    except Exception as exc:
        item["status"] = "failed"
        item["error"] = str(exc)[:1000]
        REPORT["limitations"].append(f"Fjelstul {name}: {exc}")
    REPORT["fjelstul"]["files"][name] = item

def main():
    audit_asa()
    for name, (path, blob, size) in FJELSTUL_FILES.items():
        audit_csv(name, path, blob, size)
    audit_sean_elvidge_reference_bridge()
    asa_ok = all(v.get("request_status") == "success" for v in REPORT["american_soccer_analysis"]["competitions"].values())
    fjelstul_files = REPORT["fjelstul"]["files"]
    fjelstul_ok = len(fjelstul_files) == len(FJELSTUL_FILES) and all(
        x.get("status") == "downloaded_and_hashed" and x.get("size_match") and x.get("git_blob_match")
        for x in fjelstul_files.values()
    )
    chronology_supported = bool(fjelstul_files.get("matches.csv", {}).get("date_columns"))
    REPORT["qualification_summary"] = {
        "asa_live_payload_gate": "payloads_retrieved" if asa_ok else "blocked_or_partial",
        "asa_xg_gate": "xg_payloads_retrieved" if all(v.get("xg_probe", {}).get("status") == "success" for v in REPORT["american_soccer_analysis"]["competitions"].values()) else "blocked_or_partial",
        "fjelstul_file_integrity_gate": "all_pinned_files_verified" if fjelstul_ok else "failed_or_incomplete",
        "fjelstul_chronology_gate": "match_dates_present" if chronology_supported else "not_supported_by_pinned_match_file",
        "overall_decision": "not_approved_pending_independent_reconciliation_and_rights_review",
    }
    out = OUT / "asa_fjelstul_qualification.json"
    out.write_text(json.dumps(REPORT, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(REPORT["qualification_summary"], indent=2))
    print(f"Report: {out}")


def normalize_team_name(value):
    import re
    import unicodedata
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = value.encode("ascii", "ignore").decode("ascii").lower()
    value = value.replace("&", " and ")
    return " ".join(re.findall(r"[a-z0-9]+", value))

def season_start(value):
    import re
    match = re.search(r"(18|19|20)\d{2}", str(value or ""))
    return match.group(0) if match else None

def audit_sean_elvidge_reference_bridge():
    """Aggregate-only exact-key chronology bridge; never stores matched dates/rows."""
    sean_url = "https://raw.githubusercontent.com/seanelvidge/England-football-results/main/EnglandLeagueResults.csv"
    fjel_url = (
        "https://raw.githubusercontent.com/jfjelstul/englishfootball/"
        + FJELSTUL_COMMIT + "/data-csv/matches.csv"
    )
    result = {
        "mode": "reference_only_aggregate_matching",
        "sean_source_url": sean_url,
        "fjelstul_source_url": fjel_url,
        "sean_rows": 0,
        "fjelstul_rows_examined": 0,
        "exact_unique_matches": 0,
        "ambiguous_matches": 0,
        "unmatched_matches": 0,
        "missing_key_fields": 0,
        "matched_rows_with_missing_date": 0,
        "match_dates_written_to_report": False,
        "source_rows_written_to_report": False,
        "normalization": "Unicode ASCII-folding, lowercase alphanumeric tokens, exact home/away/score/season-start key",
        "limitations": [
            "Exact-name matching only; aliases and fuzzy matches are deliberately not guessed.",
            "A unique cross-source key is a candidate chronology bridge, not independent proof of upstream rights.",
            "No source rows, team-level match records, or reconstructed dates are retained.",
        ],
    }
    try:
        req = urllib.request.Request(sean_url, headers={"User-Agent": "OpenFooty-Qualification/1.0"})
        with urllib.request.urlopen(req, timeout=180) as response:
            sean_data = response.read()
        sean_reader = csv.DictReader(sean_data.decode("utf-8-sig").splitlines())
        candidates = {}
        for row in sean_reader:
            result["sean_rows"] += 1
            season = season_start(row.get("Season"))
            home = normalize_team_name(row.get("HomeTeam"))
            away = normalize_team_name(row.get("AwayTeam"))
            try:
                hg, ag = int(row.get("hGoal")), int(row.get("aGoal"))
            except (TypeError, ValueError):
                continue
            if not (season and home and away):
                continue
            key = (season, home, away, hg, ag)
            candidates.setdefault(key, []).append(row.get("Date"))

        req = urllib.request.Request(fjel_url, headers={"User-Agent": "OpenFooty-Qualification/1.0"})
        with urllib.request.urlopen(req, timeout=180) as response:
            fjel_data = response.read()
        fjel_reader = csv.DictReader(fjel_data.decode("utf-8-sig").splitlines())
        for row in fjel_reader:
            result["fjelstul_rows_examined"] += 1
            season = season_start(row.get("season"))
            home = normalize_team_name(row.get("home_team_name"))
            away = normalize_team_name(row.get("away_team_name"))
            try:
                hg = int(row.get("home_team_score"))
                ag = int(row.get("away_team_score"))
            except (TypeError, ValueError):
                result["missing_key_fields"] += 1
                continue
            if not (season and home and away):
                result["missing_key_fields"] += 1
                continue
            matches = candidates.get((season, home, away, hg, ag), [])
            if len(matches) == 1:
                result["exact_unique_matches"] += 1
                if not matches[0]:
                    result["matched_rows_with_missing_date"] += 1
            elif len(matches) > 1:
                result["ambiguous_matches"] += 1
            else:
                result["unmatched_matches"] += 1
        total = result["fjelstul_rows_examined"]
        result["unique_match_rate"] = round(result["exact_unique_matches"] / total, 6) if total else None
        result["ambiguous_rate"] = round(result["ambiguous_matches"] / total, 6) if total else None
        result["unmatched_rate"] = round(result["unmatched_matches"] / total, 6) if total else None
        result["status"] = "completed"
    except Exception as exc:
        result["status"] = "failed"
        result["error"] = str(exc)[:1000]
        REPORT["limitations"].append(f"Sean Elvidge reference bridge failed: {exc}")
    REPORT["sean_elvidge_reference_bridge"] = result

if __name__ == "__main__":
    main()
