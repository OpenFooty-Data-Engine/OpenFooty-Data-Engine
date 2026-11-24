"""Read-only provenance audit of contaminated OpenLigaDB La Liga match records."""

# This audit compares persisted, season-level and provider-native single-match evidence.

from __future__ import annotations

from .source_control import require_source_operation

import argparse
import csv
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API_ROOT = "https://api.openligadb.de"
USER_AGENT = (
    "OpenFootyDataEngine/0.2 (read-only provenance audit; "
    "https://github.com/CyGhJa002/OpenFooty-Data-Engine)"
)
SEASON = 2026
SHORTCUT = "la1"
BASELINE_CSV_SHA256 = "5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6"
FOREIGN_TEAMS = {
    "AFC Ajax",
    "AZ Alkmaar",
    "Excelsior Rotterdam",
    "SC Cambuur",
}
FIELDS = (
    "league_id",
    "league_name",
    "league_shortcut",
    "league_season",
    "match_id",
    "kickoff_utc",
    "match_finished_flag",
    "team1_id",
    "team1_name",
    "team2_id",
    "team2_name",
    "match_results_json",
    "last_update_utc",
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def verify_baseline_checksum(
    baseline_path: str | Path,
    expected_sha256: str = BASELINE_CSV_SHA256,
) -> str:
    """Verify the retained CSV before any provider request is made."""
    actual_sha256 = hashlib.sha256(Path(baseline_path).read_bytes()).hexdigest()
    if actual_sha256 != expected_sha256:
        raise ValueError(
            "Baseline CSV SHA-256 mismatch: "
            f"expected {expected_sha256}, got {actual_sha256}"
        )
    return actual_sha256


def payload_hash(value: object) -> str:
    encoded = json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def fetch_json(path: str, *, opener=urlopen, sleeper=time.sleep, delay=1.1):
    """Fetch a public endpoint politely, with bounded retry for transient errors."""
    require_source_operation("openligadb", "reconciliation")
    request = Request(
        f"{API_ROOT}{path}",
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
    )
    for attempt in range(3):
        try:
            with opener(request, timeout=25) as response:
                if response.status != 200:
                    raise RuntimeError(f"HTTP {response.status} for {path}")
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            if error.code != 429 and error.code < 500:
                raise
            if attempt == 2:
                raise
            retry_after = error.headers.get("Retry-After")
            wait = (
                float(retry_after)
                if retry_after and retry_after.isdigit()
                else 2**attempt
            )
            sleeper(min(wait, 30))
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
            sleeper(2**attempt)
    raise RuntimeError(f"Unable to retrieve {path}")


def project_provider_match(match: dict) -> dict[str, str]:
    team1 = match.get("team1") if isinstance(match.get("team1"), dict) else {}
    team2 = match.get("team2") if isinstance(match.get("team2"), dict) else {}
    results = match.get("matchResults")
    if not isinstance(results, list):
        results = []
    return {
        "league_id": str(match.get("leagueId") or ""),
        "league_name": str(match.get("leagueName") or ""),
        "league_shortcut": str(match.get("leagueShortcut") or ""),
        "league_season": str(match.get("leagueSeason") or ""),
        "match_id": str(match.get("matchID") or ""),
        "kickoff_utc": str(match.get("matchDateTimeUTC") or ""),
        "match_finished_flag": str(match.get("matchIsFinished") is True).lower(),
        "team1_id": str(team1.get("teamId") or ""),
        "team1_name": str(team1.get("teamName") or ""),
        "team2_id": str(team2.get("teamId") or ""),
        "team2_name": str(team2.get("teamName") or ""),
        "match_results_json": json.dumps(
            results, sort_keys=True, ensure_ascii=False
        ),
        "last_update_utc": str(match.get("lastUpdateDateTime") or ""),
    }


def project_baseline_row(row: dict[str, str]) -> dict[str, str]:
    projected = dict(row)
    try:
        results = json.loads(projected.get("match_results_json") or "[]")
    except json.JSONDecodeError:
        results = []
    projected["match_results_json"] = json.dumps(
        results, sort_keys=True, ensure_ascii=False
    )
    return {
        field: str(projected.get(field) or "")
        for field in FIELDS
    }


def differing_fields(left: dict, right: dict) -> list[str]:
    return [
        field
        for field in FIELDS
        if str(left.get(field) or "") != str(right.get(field) or "")
    ]


def differing_payload_paths(left, right, prefix: str = "") -> list[str]:
    """Return JSON paths that differ between two raw provider payloads."""
    if isinstance(left, dict) and isinstance(right, dict):
        paths = []
        for key in sorted(set(left) | set(right)):
            path = f"{prefix}.{key}" if prefix else str(key)
            if key not in left or key not in right:
                paths.append(path)
            else:
                paths.extend(differing_payload_paths(left[key], right[key], path))
        return paths
    if isinstance(left, list) and isinstance(right, list):
        paths = []
        for index in range(max(len(left), len(right))):
            path = f"{prefix}[{index}]"
            if index >= len(left) or index >= len(right):
                paths.append(path)
            else:
                paths.extend(differing_payload_paths(left[index], right[index], path))
        return paths
    return [] if left == right else [prefix]


def run_probe(
    baseline_path: str | Path,
    *,
    fetcher=fetch_json,
    sleeper=time.sleep,
    delay_seconds: float = 1.1,
    expected_baseline_sha256: str | None = None,
) -> dict:
    """Compare every contaminated baseline row across both live API endpoints."""
    expected_sha256 = (
        BASELINE_CSV_SHA256
        if expected_baseline_sha256 is None
        else expected_baseline_sha256
    )
    baseline_csv_sha256 = verify_baseline_checksum(baseline_path, expected_sha256)
    with Path(baseline_path).open(encoding="utf-8", newline="") as handle:
        baseline_rows = list(csv.DictReader(handle))

    contaminated = [
        row
        for row in baseline_rows
        if row.get("league_shortcut") == SHORTCUT
        and row.get("league_season") == str(SEASON)
        and (
            row.get("team1_name") in FOREIGN_TEAMS
            or row.get("team2_name") in FOREIGN_TEAMS
        )
    ]
    catalogue = fetcher(f"/getavailableleagues/{SEASON}")
    league = next(
        (
            item
            for item in catalogue
            if isinstance(item, dict)
            and str(item.get("leagueShortcut", "")).casefold() == SHORTCUT
        ),
        None,
    )
    if league is None:
        raise RuntimeError("La Liga season identity absent from live catalogue")

    season_payload = fetcher(f"/getmatchdata/{SHORTCUT}/{SEASON}")
    if not isinstance(season_payload, list):
        raise TypeError("Season endpoint did not return a JSON array")
    season_by_id = {
        str(item.get("matchID")): item
        for item in season_payload
        if isinstance(item, dict) and item.get("matchID") is not None
    }

    observations = []
    for baseline in contaminated:
        match_id = str(baseline.get("match_id") or "")
        bulk_match = season_by_id.get(match_id)
        if delay_seconds > 0:
            sleeper(delay_seconds)
        try:
            single_match = fetcher(f"/getmatchdata/{match_id}")
            if not isinstance(single_match, dict):
                raise TypeError(
                    "Single-match endpoint did not return a JSON object"
                )
            single_error = None
        except Exception as error:  # retain per-ID failures without losing audit
            single_match = None
            single_error = f"{type(error).__name__}: {error}"

        baseline_projection = project_baseline_row(baseline)
        season_projection = (
            project_provider_match(bulk_match) if bulk_match else None
        )
        single_projection = (
            project_provider_match(single_match) if single_match else None
        )
        baseline_season_diffs = (
            differing_fields(baseline_projection, season_projection)
            if season_projection
            else list(FIELDS)
        )
        baseline_single_diffs = (
            differing_fields(baseline_projection, single_projection)
            if single_projection
            else list(FIELDS)
        )
        season_single_diffs = (
            differing_fields(season_projection, single_projection)
            if season_projection and single_projection
            else []
        )
        baseline_hash = baseline.get("record_hash", "")
        season_hash = payload_hash(bulk_match) if bulk_match else None
        single_hash = payload_hash(single_match) if single_match else None
        raw_payload_difference_paths = (
            differing_payload_paths(bulk_match, single_match)
            if bulk_match is not None and single_match is not None
            else []
        )

        if single_error or bulk_match is None:
            status = "RETRIEVAL_INCOMPLETE"
        elif season_single_diffs:
            status = "SEASON_SINGLE_PROJECTION_DISAGREEMENT"
        elif baseline_season_diffs or baseline_single_diffs:
            status = "BASELINE_PROJECTION_CHANGED"
        elif baseline_hash == season_hash == single_hash:
            status = "RAW_AND_PROJECTION_MATCH"
        else:
            status = "PROJECTION_MATCH_RAW_HASH_DIFFERENCE"

        observations.append(
            {
                "match_id": match_id,
                "baseline_record_hash": baseline_hash,
                "season_record_hash": season_hash,
                "single_record_hash": single_hash,
                "raw_payload_difference_paths_season_vs_single": (
                    raw_payload_difference_paths
                ),
                "baseline_projection": baseline_projection,
                "season_projection": season_projection,
                "single_projection": single_projection,
                "baseline_vs_season_differing_fields": baseline_season_diffs,
                "baseline_vs_single_differing_fields": baseline_single_diffs,
                "season_vs_single_differing_fields": season_single_diffs,
                "single_endpoint_error": single_error,
                "status": status,
            }
        )

    status_counts = {}
    for observation in observations:
        status = observation["status"]
        status_counts[status] = status_counts.get(status, 0) + 1

    completed = sum(
        row.get("match_finished_flag") == "true"
        for row in contaminated
    )
    all_endpoints_agree = (
        len(observations) == len(contaminated)
        and all(
            row["status"] != "RETRIEVAL_INCOMPLETE"
            and not row["season_vs_single_differing_fields"]
            for row in observations
        )
    )
    baseline_hash_matches_season = sum(
        row["baseline_record_hash"] == row["season_record_hash"]
        for row in observations
    )
    baseline_hash_matches_single = sum(
        row["baseline_record_hash"] == row["single_record_hash"]
        for row in observations
    )
    season_hash_matches_single = sum(
        row["season_record_hash"] == row["single_record_hash"]
        for row in observations
    )
    return {
        "probe": "openligadb_laliga_single_match_provenance",
        "observed_at_utc": utc_now(),
        "baseline": {
            "workflow_run_id": 44079406971,
            "artifact_id": 14327160033,
            "artifact_name": "openfooty-csv-44079406971",
            "artifact_sha256": (
                "594111b12c840ed49a31a3a12b00321de94243a8d5f0334047431da8ce901b78"
            ),
            "csv": "provider_match_observations.csv",
            "csv_sha256_expected": expected_sha256,
            "csv_sha256_verified": baseline_csv_sha256,
        },
        "season_identity": {
            "league_id": str(league.get("leagueId") or ""),
            "league_name": str(league.get("leagueName") or ""),
            "league_shortcut": str(league.get("leagueShortcut") or ""),
            "league_season": str(league.get("leagueSeason") or ""),
        },
        "baseline_la1_rows": sum(
            row.get("league_shortcut") == SHORTCUT
            and row.get("league_season") == str(SEASON)
            for row in baseline_rows
        ),
        "contaminated_rows_checked": len(contaminated),
        "completed_contaminated_rows": completed,
        "upcoming_contaminated_rows": len(contaminated) - completed,
        "season_endpoint_rows": len(season_payload),
        "season_endpoint_match_ids_unique": len(season_by_id),
        "status_counts": status_counts,
        "raw_hash_agreement": {
            "baseline_matches_fresh_season": baseline_hash_matches_season,
            "baseline_matches_single_match": baseline_hash_matches_single,
            "fresh_season_matches_single_match": season_hash_matches_single,
            "fresh_season_single_raw_payload_mismatch_ids": [
                row["match_id"]
                for row in observations
                if row["season_record_hash"] != row["single_record_hash"]
            ],
        },
        "all_single_and_season_endpoints_agree_on_compared_fields": (
            all_endpoints_agree
        ),
        "interpretation": (
            "Core comparison fields include league identity, match ID, kickoff, "
            "finished flag, team IDs/names, result JSON and last-update time. "
            "A core-field match does not mean the full raw payload is unchanged. "
            "The retained CSV stores a raw-payload hash but not the original "
            "full JSON, so baseline hash differences cannot be field-attributed. "
            "Current season/single raw JSON differences are reported by JSON "
            "path. Matching out-of-roster core records in both live endpoints "
            "supports provider-response contamination rather than CSV "
            "transformation, but does not establish how the records entered "
            "the provider database."
        ),
        "safety": {
            "read_only": True,
            "provider_observations_modified": False,
            "canonical_mappings_created": False,
            "scores_promoted": False,
            "prediction_ready": False,
            "training_use_authorized": True,
            "prediction_use_authorized": True,
            "private_use_permission_basis": "PUBLIC_ACCESSIBILITY_BLANKET_PERMISSION",
            "result_verification_status": "unverified",
        },
        "observations": observations,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--delay-seconds", type=float, default=1.1)
    args = parser.parse_args()

    report = run_probe(
        args.baseline,
        delay_seconds=args.delay_seconds,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "report": str(output),
                "checked": report["contaminated_rows_checked"],
                "completed": report["completed_contaminated_rows"],
                "upcoming": report["upcoming_contaminated_rows"],
                "status_counts": report["status_counts"],
                "all_single_and_season_endpoints_agree": (
                    report["all_single_and_season_endpoints_agree_on_compared_fields"]
                ),
            },
            indent=2,
        )
    )
    return 0 if report["contaminated_rows_checked"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
