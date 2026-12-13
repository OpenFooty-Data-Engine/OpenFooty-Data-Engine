"""Fixtures-only quarantine adapter for the public TopMarx SPL mirror."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from ..source_control import require_source_operation, source_permission_snapshot

SOURCE_ID = "spl-fantasy-mirror"
BASE = "https://raw.githubusercontent.com/TopMarx/spl/main"
FIXTURES_URL = f"{BASE}/data/2026/csv/fixtures.csv"
MANIFEST_URL = f"{BASE}/latest/fetch-manifest.json"
USER_AGENT = "OpenFooty-Data-Engine/0.1"
TIMEOUT_SECONDS = 25
MAX_BYTES = 2_000_000
REQUIRED_COLUMNS = {
    "fixture_id", "fixture_opta_id", "gameweek", "team_h_id", "team_h_opta_id",
    "team_h_name", "team_a_id", "team_a_opta_id", "team_a_name",
    "kickoff_time", "finished", "started",
}


def _request(url: str, *, opener=urlopen) -> tuple[bytes, dict]:
    require_source_operation(SOURCE_ID, "quarantine_collection")
    request = Request(url, headers={"Accept": "text/csv, application/json", "User-Agent": USER_AGENT})
    try:
        with opener(request, timeout=TIMEOUT_SECONDS) as response:
            status = getattr(response, "status", None) or response.getcode()
            if status != 200:
                raise RuntimeError(f"HTTP {status} from {url}")
            body = response.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                raise ValueError(f"Response exceeded {MAX_BYTES} bytes: {url}")
            headers = {key.lower(): value for key, value in response.headers.items()}
    except HTTPError:
        raise
    if not body:
        raise ValueError(f"Empty response from {url}")
    return body, headers


def _manifest_freshness(manifest: dict, *, retrieved_at: datetime) -> dict:
    raw = manifest.get("last_run")
    if not isinstance(raw, str) or not raw.strip():
        return {"status": "unknown", "last_run_utc": None, "age_hours": None}
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return {"status": "invalid", "last_run_utc": raw, "age_hours": None}
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return {"status": "invalid", "last_run_utc": raw, "age_hours": None}
    age_hours = (
        retrieved_at.astimezone(timezone.utc) - parsed.astimezone(timezone.utc)
    ).total_seconds() / 3600
    if age_hours < 0:
        status = "invalid"
    elif age_hours <= 24:
        status = "fresh"
    else:
        status = "stale"
    return {
        "status": status,
        "last_run_utc": parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "age_hours": round(age_hours, 3),
    }


def _bool(value: str, field: str) -> bool:
    if value not in {"True", "False"}:
        raise ValueError(f"Invalid boolean in {field}: {value!r}")
    return value == "True"


def _utc(value: str) -> str:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("kickoff_time must include an explicit timezone")
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def normalize_rows(csv_text: str, *, retrieved_at: datetime) -> list[dict]:
    if retrieved_at.tzinfo is None or retrieved_at.utcoffset() is None:
        raise ValueError("retrieved_at must be timezone-aware")
    reader = csv.DictReader(io.StringIO(csv_text))
    if not reader.fieldnames or not REQUIRED_COLUMNS.issubset(set(reader.fieldnames)):
        raise ValueError("SPL fixture CSV is missing required columns")
    retrieved_utc = retrieved_at.astimezone(timezone.utc)
    fixtures = []
    for row in reader:
        fixture_id = row.get("fixture_id", "").strip()
        home_id = row.get("team_h_id", "").strip()
        away_id = row.get("team_a_id", "").strip()
        if not fixture_id or not home_id or not away_id:
            raise ValueError("Fixture row is missing source or team IDs")
        kickoff = _utc(row.get("kickoff_time", "").strip())
        kickoff_dt = datetime.fromisoformat(kickoff.replace("Z", "+00:00"))
        finished = _bool(row.get("finished", ""), "finished")
        started = _bool(row.get("started", ""), "started")
        fixtures.append({
            "source_id": SOURCE_ID,
            "source_fixture_id": fixture_id,
            "source_fixture_opta_id": row.get("fixture_opta_id") or None,
            "gameweek": int(row["gameweek"]) if row.get("gameweek") else None,
            "home_team_id": home_id,
            "home_team_opta_id": row.get("team_h_opta_id") or None,
            "home_team": row.get("team_h_name", "").strip(),
            "away_team_id": away_id,
            "away_team_opta_id": row.get("team_a_opta_id") or None,
            "away_team": row.get("team_a_name", "").strip(),
            "kickoff_utc": kickoff,
            "home_score": int(row["team_h_score"]) if row.get("team_h_score", "").strip() else None,
            "away_score": int(row["team_a_score"]) if row.get("team_a_score", "").strip() else None,
            "finished": finished,
            "started": started,
            "status": "completed" if finished else "unknown",
            "future_dated_candidate": kickoff_dt > retrieved_utc,
            "retrieved_at_utc": retrieved_utc.isoformat().replace("+00:00", "Z"),
        })
    if not fixtures:
        raise ValueError("SPL fixture CSV contained no data rows")
    ids = [row["source_fixture_id"] for row in fixtures]
    keys = [(row["home_team_id"], row["away_team_id"], row["kickoff_utc"]) for row in fixtures]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate SPL source fixture IDs detected")
    if len(keys) != len(set(keys)):
        raise ValueError("Duplicate SPL natural fixture keys detected")
    return fixtures


def collect(output_dir: str | Path, *, opener=urlopen, retrieved_at: datetime | None = None) -> dict:
    require_source_operation(SOURCE_ID, "quarantine_collection")
    retrieved_at = retrieved_at or datetime.now(timezone.utc)
    if retrieved_at.tzinfo is None or retrieved_at.utcoffset() is None:
        raise ValueError("retrieved_at must be timezone-aware")
    csv_bytes, csv_headers = _request(FIXTURES_URL, opener=opener)
    manifest_bytes, manifest_headers = _request(MANIFEST_URL, opener=opener)
    manifest = json.loads(manifest_bytes.decode("utf-8"))
    if manifest.get("season") != 2026:
        raise ValueError("SPL manifest is not for the configured 2026/27 season")
    if manifest.get("completed") is not True:
        raise ValueError("SPL manifest does not confirm a completed source fetch")
    manifest_freshness = _manifest_freshness(manifest, retrieved_at=retrieved_at)
    permissions = source_permission_snapshot(SOURCE_ID)
    fixtures = normalize_rows(csv_bytes.decode("utf-8-sig"), retrieved_at=retrieved_at)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "spl_fixtures_raw.csv").write_bytes(csv_bytes)
    (output / "spl_fetch_manifest_raw.json").write_bytes(manifest_bytes)
    report = {
        "report_id": "spl_fantasy_mirror_fixture_quarantine",
        "source_id": SOURCE_ID,
        "generated_at_utc": retrieved_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "season": "2026/27",
        "source_urls": {"fixtures": FIXTURES_URL, "manifest": MANIFEST_URL},
        "payload_sha256": {
            "fixtures_csv": hashlib.sha256(csv_bytes).hexdigest(),
            "fetch_manifest": hashlib.sha256(manifest_bytes).hexdigest(),
        },
        "response_headers": {"fixtures": csv_headers, "manifest": manifest_headers},
        "manifest": manifest,
        "manifest_freshness": manifest_freshness,
        "project_use_permission_snapshot": permissions,
        "redistribution_authorized": permissions["activity_permissions"]["redistribution"],
        "commercial_use_authorized": permissions["activity_permissions"]["commercial_use"],
        "redistribution_performed": False,
        "analytics_performed": False,
        "training_performed": False,
        "prediction_performed": False,
        "fixture_count": len(fixtures),
        "future_dated_candidate_count": sum(row["future_dated_candidate"] for row in fixtures),
        "finished_count": sum(row["finished"] for row in fixtures),
        "unknown_status_count": sum(row["status"] == "unknown" for row in fixtures),
        "fixtures": fixtures,
        "storage_boundary": "private_quarantine_only",
        "canonical_ingestion": False,
        "redistribution": False,
        "analytics": False,
        "training_use": False,
        "prediction_use": False,
    }
    report_path = output / "spl_fixtures.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {
        "source_id": SOURCE_ID,
        "decision": "QUARANTINE_COLLECTION_CAPTURED",
        "fixture_count": len(fixtures),
        "future_dated_candidate_count": report["future_dated_candidate_count"],
        "finished_count": report["finished_count"],
        "payload_sha256": report["payload_sha256"],
        "output": str(report_path),
        "canonical_ingestion": False,
        "training_use": False,
        "prediction_use": False,
        "manifest_freshness": manifest_freshness,
        "redistribution_authorized": permissions["activity_permissions"]["redistribution"],
        "commercial_use_authorized": permissions["activity_permissions"]["commercial_use"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(collect(args.output_dir), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
