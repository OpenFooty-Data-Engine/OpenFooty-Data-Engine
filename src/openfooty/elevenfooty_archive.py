"""Parse the public 11footy EPL archive into a provenance-preserving fixture snapshot."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import zipfile
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from .source_control import require_source_operation, source_permission_snapshot

SOURCE_ID = "11footy"
RELEASE_TAG = "11footy-2026-11-10"
ASSET_NAME = "england.premier-league.csv.zip"
ASSET_URL = f"https://github.com/fm-devlab/11footy-dataset/releases/download/{RELEASE_TAG}/{ASSET_NAME}"
EXPECTED_SHA256 = "1611ac251fbb98f1abe4ea1a4e7b5f8dcd77906f7a6c1b57f62108d7b1c08d7f"
EXPECTED_SIZE = 33_832_010
PARSER_VERSION = "2"
REQUIRED_MATCH_FIELDS = (
    "match_id", "season_id", "competition_code", "kickoff_utc",
    "home_team_id", "away_team_id", "status",
)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read_csv(zf: zipfile.ZipFile, basename: str) -> list[dict[str, str]]:
    member = next(
        (name for name in zf.namelist() if name.rsplit("/", 1)[-1].casefold() == basename.casefold()),
        None,
    )
    if member is None:
        raise ValueError(f"Required 11footy table is missing: {basename}")
    with zf.open(member) as binary:
        reader = csv.DictReader(io.TextIOWrapper(binary, encoding="utf-8-sig", newline=""))
        if not reader.fieldnames:
            raise ValueError(f"11footy table has no header: {basename}")
        return [dict(row) for row in reader]


def _parse_utc(value: str) -> str:
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except (AttributeError, ValueError) as error:
        raise ValueError(f"Invalid 11footy kickoff_utc: {value!r}") from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"11footy kickoff_utc must include an explicit UTC offset: {value!r}")
    if parsed.utcoffset().total_seconds() != 0:
        raise ValueError(f"11footy kickoff_utc must be UTC: {value!r}")
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _in_scope_seasons(seasons: list[dict[str, str]], as_of: date) -> tuple[str, str | None]:
    """Resolve the current and immediately preceding season from source dates."""
    dated = []
    for row in seasons:
        season_id = row.get("season_id", "")
        try:
            first = date.fromisoformat(row["first_match_on"])
            last = date.fromisoformat(row["last_match_on"])
        except (KeyError, TypeError, ValueError):
            continue
        if season_id and first <= last:
            dated.append((first, last, season_id))
    current = [item for item in dated if item[0] <= as_of <= item[1]]
    if len(current) != 1:
        raise ValueError(
            "11footy season metadata must identify exactly one current season "
            f"for {as_of.isoformat()}; found {len(current)}."
        )
    current_start, _, current_id = current[0]
    previous = [item for item in dated if item[1] < current_start]
    previous_id = max(previous, key=lambda item: item[1])[2] if previous else None
    return current_id, previous_id


def _row_hash(row: dict[str, str]) -> str:
    encoded = json.dumps(
        row, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return _sha256(encoded)


def parse_archive(
    archive_path: str | Path,
    output_dir: str | Path,
    *,
    retrieved_at_utc: str,
    expected_sha256: str | None = EXPECTED_SHA256,
    expected_size: int | None = EXPECTED_SIZE,
    control_path: str | Path | None = None,
) -> dict[str, Any]:
    """Parse source-native matches/teams only within an approved technical-retention scope."""
    require_source_operation(SOURCE_ID, "local_audit", path=control_path)
    require_source_operation(SOURCE_ID, "quarantine_retention", path=control_path)
    retrieved = datetime.fromisoformat(retrieved_at_utc.replace("Z", "+00:00"))
    if retrieved.tzinfo is None or retrieved.utcoffset() is None:
        raise ValueError("retrieved_at_utc must be timezone-aware")
    retrieved = retrieved.astimezone(timezone.utc)
    retrieved_text = retrieved.isoformat(timespec="seconds").replace("+00:00", "Z")
    source_path = Path(archive_path)
    payload = source_path.read_bytes()
    digest = _sha256(payload)
    if expected_size is not None and len(payload) != expected_size:
        raise ValueError(f"11footy archive size mismatch: {len(payload)} != {expected_size}")
    if expected_sha256 is not None and digest != expected_sha256:
        raise ValueError(f"11footy archive SHA-256 mismatch: {digest}")

    with zipfile.ZipFile(io.BytesIO(payload)) as zf:
        bad_member = zf.testzip()
        if bad_member is not None:
            raise ValueError(f"11footy ZIP CRC failed for {bad_member}")
        teams = _read_csv(zf, "teams.csv")
        competitions = _read_csv(zf, "competitions.csv")
        seasons = _read_csv(zf, "seasons.csv")
        matches = _read_csv(zf, "matches.csv")

    current_season_id, previous_season_id = _in_scope_seasons(seasons, retrieved.date())
    in_scope_season_ids = {current_season_id}
    if previous_season_id is not None:
        in_scope_season_ids.add(previous_season_id)

    team_names = {
        row.get("team_id", ""): row.get("name", "")
        for row in teams if row.get("team_id")
    }
    competition_by_code = {
        row.get("code", ""): row for row in competitions if row.get("code")
    }
    season_by_id = {
        row.get("season_id", ""): row for row in seasons if row.get("season_id")
    }
    if len(team_names) != len([row for row in teams if row.get("team_id")]):
        raise ValueError("11footy teams.csv contains duplicate team IDs")
    if len(competition_by_code) != len(competitions):
        raise ValueError("11footy competitions.csv contains duplicate competition codes")
    if len(season_by_id) != len(seasons):
        raise ValueError("11footy seasons.csv contains duplicate season IDs")

    seen_ids: set[str] = set()
    seen_natural: set[tuple[str, ...]] = set()
    missing = Counter()
    status_counts = Counter()
    records: list[dict[str, Any]] = []
    duplicate_ids = 0
    duplicate_natural = 0
    future_rows = 0
    past_dated_scheduled = 0
    current_season_rows = 0
    current_season_status = Counter()
    in_scope_rows = 0
    out_of_scope_rows = 0
    missing_played_scores = 0
    historical_training_candidates = 0
    unknown_team_ids = 0
    unmapped_season_ids = 0

    for index, row in enumerate(matches):
        absent = [field for field in REQUIRED_MATCH_FIELDS if not row.get(field)]
        for field in absent:
            missing[field] += 1
        if absent:
            raise ValueError(f"11footy matches.csv row {index + 2} missing required fields: {absent}")

        match_id = row["match_id"]
        if row["competition_code"] not in competition_by_code:
            raise ValueError(f"11footy match {match_id} has an unmapped competition code")
        if row["season_id"] not in season_by_id:
            unmapped_season_ids += 1
            raise ValueError(f"11footy match {match_id} has an unmapped season ID")
        if row["home_team_id"] not in team_names or row["away_team_id"] not in team_names:
            unknown_team_ids += 1
            raise ValueError(f"11footy match {match_id} has an unknown team ID")

        if match_id in seen_ids:
            duplicate_ids += 1
        seen_ids.add(match_id)
        natural_key = tuple(
            row[field] for field in (
                "season_id", "competition_code", "kickoff_utc", "home_team_id", "away_team_id"
            )
        )
        if natural_key in seen_natural:
            duplicate_natural += 1
        seen_natural.add(natural_key)

        kickoff = _parse_utc(row["kickoff_utc"])
        kickoff_dt = datetime.fromisoformat(kickoff.replace("Z", "+00:00"))
        status = row["status"].strip().casefold()
        status_counts[status or "unknown"] += 1
        in_scope = row["season_id"] in in_scope_season_ids
        if not in_scope:
            out_of_scope_rows += 1
        else:
            in_scope_rows += 1
        if row["season_id"] == current_season_id and row["competition_code"] == "PL":
            current_season_rows += 1
            current_season_status[status or "unknown"] += 1
        if row["season_id"] == current_season_id and status == "scheduled" and kickoff_dt > retrieved:
            future_rows += 1
        if row["season_id"] == current_season_id and status == "scheduled" and kickoff_dt.date() < retrieved.date():
            past_dated_scheduled += 1

        competition = competition_by_code[row["competition_code"]]
        season = season_by_id[row["season_id"]]
        score_present = bool(row.get("home_goals")) and bool(row.get("away_goals"))
        if status == "played" and not score_present:
            missing_played_scores += 1
        if in_scope and status == "played" and score_present:
            historical_training_candidates += 1

        normalized = {
            "source_id": SOURCE_ID,
            "source_table": "matches.csv",
            "source_record_id": match_id,
            "source_record_id_kind": "publisher_native_match_id",
            "source_url": ASSET_URL,
            "retrieved_at_utc": retrieved_text,
            "parser_version": PARSER_VERSION,
            "archive_sha256": digest,
            "raw_record_sha256": _row_hash(row),
            "competition_id": competition.get("competition_id"),
            "competition_code": row["competition_code"],
            "competition_name": competition.get("name") or row.get("competition_name"),
            "competition_country": competition.get("country"),
            "competition_timezone": competition.get("time_zone"),
            "season_id": row["season_id"],
            "season_name": season.get("name"),
            "season_first_match_on": season.get("first_match_on"),
            "season_last_match_on": season.get("last_match_on"),
            "kickoff_utc": kickoff,
            "kickoff_precision": row.get("kickoff_precision"),
            "local_date": row.get("local_date"),
            "home_team_id": row["home_team_id"],
            "home_team_name": team_names.get(row["home_team_id"]) or None,
            "away_team_id": row["away_team_id"],
            "away_team_name": team_names.get(row["away_team_id"]) or None,
            "neutral_venue": row.get("neutral_venue"),
            "venue_id": row.get("venue_id"),
            "attendance": row.get("attendance"),
            "status": status,
            "home_goals": row.get("home_goals") if status == "played" else None,
            "away_goals": row.get("away_goals") if status == "played" else None,
            "matchday": row.get("matchday"),
            "stage": row.get("stage"),
            "group_name": row.get("group_name"),
            "winner_team_id": row.get("winner_team_id") if status == "played" else None,
            "historical_training_candidate": status == "played" and score_present,
            "training_review_required": status == "played",
            "future_prediction_candidate": False,
            "prediction_review_required": status == "scheduled",
            "lifecycle_status_basis": "source_native_status_field",
        }
        if in_scope:
            records.append(normalized)

    if duplicate_ids:
        raise ValueError(f"11footy archive contains {duplicate_ids} duplicate match IDs")
    if duplicate_natural:
        raise ValueError(f"11footy archive contains {duplicate_natural} duplicate natural keys")

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    retained_archive = output / ASSET_NAME
    if retained_archive.resolve() != source_path.resolve():
        retained_archive.write_bytes(payload)
    matches_path = output / "matches.json"
    matches_path.write_text(json.dumps({
        "schema_version": 1,
        "source_id": SOURCE_ID,
        "release_tag": RELEASE_TAG,
        "retrieved_at_utc": retrieved_text,
        "archive_sha256": digest,
        "parser_version": PARSER_VERSION,
        "record_count": len(records),
        "records": records,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    report = {
        "schema_version": 1,
        "report_type": "11footy_epl_archive_parse",
        "source_id": SOURCE_ID,
        "release_tag": RELEASE_TAG,
        "retrieved_at_utc": retrieved_text,
        "archive": {"name": ASSET_NAME, "bytes": len(payload), "sha256": digest, "zip_crc": "PASS"},
        "parser_version": PARSER_VERSION,
        "archive_match_rows": len(matches),
        "match_rows": len(records),
        "in_scope_match_rows": in_scope_rows,
        "out_of_scope_match_rows_excluded": out_of_scope_rows,
        "active_season_scope": {
            "current_season_id": current_season_id,
            "previous_season_id": previous_season_id,
            "included_season_ids": sorted(in_scope_season_ids),
            "maximum_active_seasons": 2,
        },
        "team_rows": len(teams),
        "competition_rows": len(competitions),
        "season_rows": len(seasons),
        "duplicate_match_ids": duplicate_ids,
        "duplicate_natural_keys": duplicate_natural,
        "unknown_team_ids": unknown_team_ids,
        "unmapped_season_ids": unmapped_season_ids,
        "missing_played_scores": missing_played_scores,
        "missing_critical_fields": dict(missing),
        "status_counts": dict(status_counts),
        "current_season_epl": {
            "season_id": current_season_id,
            "rows": current_season_rows,
            "status_counts": dict(current_season_status),
            "future_scheduled_rows": future_rows,
            "past_dated_scheduled_rows": past_dated_scheduled,
            "prediction_ready_rows": 0,
        },
        "source_permissions": source_permission_snapshot(SOURCE_ID, path=control_path),
        "historical_training_candidate_rows": historical_training_candidates,
        "historical_training_feature_review_required": True,
        "private_use_policy_applied": True,
        "record_quality_gate_required": True,
        "model_use_note": (
            "Private internal use follows the project-owner public-access rule. "
            "Record-level feature quality, temporal leakage, source lineage and "
            "prediction readiness remain separate validation gates."
        ),
        "matches_output": str(matches_path),
        "retained_archive": str(retained_archive),
    }
    (output / "parse_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--retrieved-at-utc", required=True)
    args = parser.parse_args()
    report = parse_archive(
        args.archive, args.output_dir, retrieved_at_utc=args.retrieved_at_utc
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
