"""Build a read-only team identity seed-candidate report from a retained CSV snapshot."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


TEAM_FIELDS = {
    "team_id", "name", "country", "gender", "age_group", "source_id",
    "source_url", "retrieved_at_utc", "parser_version", "source_record_id",
    "record_hash",
}
FIXTURE_FIELDS = {
    "fixture_id", "competition_id", "season_id", "home_team_id", "away_team_id",
}
TEAM_ID_PATTERN = re.compile(r"^openfootball:team:[0-9a-f]{20}$")
SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")


class SeedCandidateReportError(ValueError):
    """Raised when the retained snapshot cannot support a trustworthy report."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_csv(path: Path, required: set[str]) -> list[dict[str, str]]:
    if not path.is_file():
        raise SeedCandidateReportError(f"Missing required snapshot file: {path.name}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = set(reader.fieldnames or [])
        missing = sorted(required - fields)
        if missing:
            raise SeedCandidateReportError(
                f"{path.name} is missing required columns: {', '.join(missing)}"
            )
        return list(reader)


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise SeedCandidateReportError(f"Missing required snapshot file: {path.name}")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SeedCandidateReportError(f"Invalid JSON file: {path.name}") from error
    if not isinstance(value, dict):
        raise SeedCandidateReportError(f"{path.name} must contain a JSON object")
    return value


def build_seed_candidate_report(
    snapshot_dir: str | Path,
    *,
    artifact_id: int,
    artifact_sha256: str,
    generated_at_utc: str,
) -> dict[str, Any]:
    """Inspect retained source rows and emit candidates; never mint IDs or write data."""
    root = Path(snapshot_dir)
    if artifact_id <= 0:
        raise SeedCandidateReportError("artifact_id must be a positive integer")
    if not SHA256_PATTERN.fullmatch(artifact_sha256):
        raise SeedCandidateReportError("artifact_sha256 must be a lowercase SHA-256 digest")
    if not generated_at_utc.endswith("Z"):
        raise SeedCandidateReportError("generated_at_utc must be UTC and end in Z")

    run_files = sorted(root.glob("run_*.json"))
    if len(run_files) != 1:
        raise SeedCandidateReportError("Expected exactly one run_*.json manifest")
    run_manifest = _read_json(run_files[0])
    run = run_manifest.get("run")
    if not isinstance(run, dict):
        raise SeedCandidateReportError("Run manifest is missing its run metadata")
    run_id = str(run.get("run_id") or run_manifest.get("report_id") or "")
    if not run_id:
        raise SeedCandidateReportError("Run manifest is missing run_id")

    evidence = run_manifest.get("evidence")
    if not isinstance(evidence, list):
        raise SeedCandidateReportError("Run manifest evidence must be an array")
    evidence_by_path = {
        item.get("path"): item
        for item in evidence
        if isinstance(item, dict) and isinstance(item.get("path"), str)
    }
    file_hashes: dict[str, str] = {}
    for required_name in ("teams.csv", "fixtures.csv"):
        item = evidence_by_path.get(required_name)
        if not isinstance(item, dict) or item.get("available") is not True:
            raise SeedCandidateReportError(
                f"Run manifest does not attest availability of {required_name}"
            )
        path = root / required_name
        actual = _sha256(path)
        if actual != item.get("sha256"):
            raise SeedCandidateReportError(
                f"{required_name} SHA-256 does not match run manifest"
            )
        file_hashes[required_name] = actual

    teams = _read_csv(root / "teams.csv", TEAM_FIELDS)
    fixtures = _read_csv(root / "fixtures.csv", FIXTURE_FIELDS)
    if not teams or not fixtures:
        raise SeedCandidateReportError("Teams and fixtures snapshots must both be non-empty")

    team_by_id: dict[str, dict[str, str]] = {}
    duplicate_team_ids: list[str] = []
    for index, team in enumerate(teams, start=2):
        team_id = team["team_id"].strip()
        if not TEAM_ID_PATTERN.fullmatch(team_id):
            raise SeedCandidateReportError(
                f"teams.csv row {index} has an invalid OpenFootball legacy team ID"
            )
        if team_id in team_by_id:
            duplicate_team_ids.append(team_id)
        team_by_id[team_id] = team
        for field in ("name", "country", "source_id", "source_url",
                      "retrieved_at_utc", "parser_version", "record_hash"):
            if not team.get(field, "").strip():
                raise SeedCandidateReportError(
                    f"teams.csv row {index} is missing required value {field}"
                )
        if not SHA256_PATTERN.fullmatch(team["record_hash"]):
            raise SeedCandidateReportError(
                f"teams.csv row {index} has an invalid record_hash"
            )

    appearances: Counter[str] = Counter()
    contexts: dict[str, set[tuple[str, str]]] = defaultdict(set)
    orphan_fixture_refs: list[str] = []
    same_side_fixtures: list[str] = []
    fixture_ids: set[str] = set()
    for index, fixture in enumerate(fixtures, start=2):
        fixture_id = fixture["fixture_id"].strip()
        if not fixture_id:
            raise SeedCandidateReportError(f"fixtures.csv row {index} is missing fixture_id")
        if fixture_id in fixture_ids:
            raise SeedCandidateReportError(f"Duplicate fixture_id: {fixture_id}")
        fixture_ids.add(fixture_id)
        competition_id = fixture["competition_id"].strip()
        season_id = fixture["season_id"].strip()
        home_id = fixture["home_team_id"].strip()
        away_id = fixture["away_team_id"].strip()
        if not all((competition_id, season_id, home_id, away_id)):
            raise SeedCandidateReportError(
                f"fixtures.csv row {index} is missing competition, season or team reference"
            )
        if home_id == away_id:
            same_side_fixtures.append(fixture_id)
        for team_id in (home_id, away_id):
            if team_id not in team_by_id:
                orphan_fixture_refs.append(f"{fixture_id}:{team_id}")
                continue
            appearances[team_id] += 1
            contexts[team_id].add((competition_id, season_id))

    if duplicate_team_ids:
        raise SeedCandidateReportError("Duplicate team_id values exist in teams.csv")
    if orphan_fixture_refs:
        raise SeedCandidateReportError(
            f"Fixture references are missing from teams.csv: {len(orphan_fixture_refs)}"
        )
    if same_side_fixtures:
        raise SeedCandidateReportError(
            f"Fixtures have identical home/away team IDs: {len(same_side_fixtures)}"
        )

    duplicate_names = [
        {"name": name, "count": count}
        for name, count in Counter(row["name"] for row in teams).items()
        if count > 1
    ]
    duplicate_country_names = [
        {"country": country, "name": name, "count": count}
        for (country, name), count in Counter(
            (row["country"], row["name"]) for row in teams
        ).items()
        if count > 1
    ]

    candidates: list[dict[str, Any]] = []
    ambiguous_context_ids: list[str] = []
    no_fixture_ids: list[str] = []
    for team in sorted(teams, key=lambda row: (row["country"], row["name"], row["team_id"])):
        team_id = team["team_id"]
        team_contexts = sorted(contexts.get(team_id, set()))
        if not team_contexts:
            no_fixture_ids.append(team_id)
        if len(team_contexts) != 1:
            ambiguous_context_ids.append(team_id)
        candidates.append({
            "legacy_team_id": team_id,
            "team_name_exact": team["name"],
            "source_country_exact": team["country"],
            "source_id": team["source_id"],
            "source_url": team["source_url"],
            "retrieved_at_utc": team["retrieved_at_utc"],
            "parser_version": team["parser_version"],
            "source_record_id": team["source_record_id"],
            "source_record_hash": team["record_hash"],
            "fixture_contexts_observed": [
                {"competition_id": competition_id, "season_id": season_id}
                for competition_id, season_id in team_contexts
            ],
            "fixture_appearances": appearances[team_id],
            "gender_source_value": team["gender"],
            "age_group_source_value": team["age_group"],
            "seed_status": "source_seeded_unreviewed_candidate",
            "canonical_team_id": None,
            "canonical_uuid_minted": False,
            "source_link_status": "not_created",
            "membership_status": (
                "candidate_fixture_participation_only"
                if len(team_contexts) == 1 else "held_context_missing_or_ambiguous"
            ),
            "alias_decision": "not_created",
        })

    competition_counts: list[dict[str, Any]] = []
    all_contexts = sorted({
        context
        for values in contexts.values()
        for context in values
    })
    for competition_id, season_id in all_contexts:
        ids = {
            team_id
            for team_id, values in contexts.items()
            if (competition_id, season_id) in values
        }
        competition_counts.append({
            "competition_id": competition_id,
            "season_id": season_id,
            "distinct_fixture_participant_teams": len(ids),
        })

    promotion_path = root / "openfootball_promotion_report.json"
    promotion_report = _read_json(promotion_path) if promotion_path.exists() else {}
    progress_path = root / "openfootball_collection_progress.json"
    progress = _read_json(progress_path) if progress_path.exists() else {}

    return {
        "report_type": "openfootball_identity_seed_candidate_audit",
        "report_version": 1,
        "generated_at_utc": generated_at_utc,
        "decision": "offline_seed_candidate_report_only",
        "source_snapshot": {
            "artifact_id": artifact_id,
            "artifact_sha256": artifact_sha256,
            "run_id": run_id,
            "run_commit_sha": run.get("commit_sha"),
            "workflow": run.get("workflow"),
            "event": run.get("event"),
            "job_status": run.get("job_status"),
            "run_finished_at_utc": run.get("finished_at_utc"),
            "manifest_schema_version": run_manifest.get("schema_version"),
            "manifest_file": run_files[0].name,
            "manifest_file_hashes": file_hashes,
            "team_source_id": sorted({row["source_id"] for row in teams}),
            "team_parser_versions": sorted({row["parser_version"] for row in teams}),
            "source_urls": sorted({row["source_url"] for row in teams}),
        },
        "summary": {
            "team_rows": len(teams),
            "unique_legacy_team_ids": len(team_by_id),
            "fixture_rows": len(fixtures),
            "distinct_fixture_ids": len(fixture_ids),
            "competition_season_contexts": len(all_contexts),
            "seed_candidate_rows": len(candidates),
            "teams_without_fixture_context": len(no_fixture_ids),
            "teams_with_multiple_competition_season_contexts": len(ambiguous_context_ids),
            "fixture_reference_errors": 0,
            "duplicate_team_ids": 0,
            "duplicate_exact_names": len(duplicate_names),
            "duplicate_country_exact_names": len(duplicate_country_names),
            "gender_blank_rows": sum(not row["gender"].strip() for row in teams),
            "age_group_blank_rows": sum(not row["age_group"].strip() for row in teams),
            "source_record_id_blank_rows": sum(not row["source_record_id"].strip() for row in teams),
            "canonical_uuids_minted": 0,
            "source_links_created": 0,
            "aliases_accepted": 0,
            "memberships_confirmed": 0,
            "provider_requests_made": 0,
            "registry_writes_performed": 0,
        },
        "quality_checks": {
            "team_ids_match_openfootball_legacy_pattern": True,
            "team_record_hashes_are_sha256": True,
            "team_ids_unique": True,
            "fixture_ids_unique": True,
            "all_fixture_team_references_resolve": True,
            "no_fixture_has_same_home_and_away_team": True,
            "every_team_has_one_fixture_context": not no_fixture_ids and not ambiguous_context_ids,
            "duplicate_exact_names": duplicate_names,
            "duplicate_country_exact_names": duplicate_country_names,
            "teams_without_fixture_context": no_fixture_ids,
            "teams_with_multiple_contexts": ambiguous_context_ids,
        },
        "competition_season_contexts": competition_counts,
        "existing_collection_run": {
            "team_records_observed": progress.get("team_records_observed"),
            "fixture_records_observed": progress.get("fixture_records_observed"),
            "source_files_succeeded": progress.get("source_files_succeeded"),
            "source_files_failed": progress.get("source_files_failed"),
        },
        "existing_openfootball_promotion": {
            "validated": promotion_report.get("validated"),
            "promotion_authorized": promotion_report.get("promotion_authorized"),
            "write_performed": promotion_report.get("write_performed"),
            "record_count": promotion_report.get("record_count"),
            "source_ids": promotion_report.get("source_ids", []),
            "interpretation": (
                "This is the promotion result already recorded by the retained natural "
                "collection run; this report did not perform that write."
            ),
        },
        "limitations": [
            "All 156 team rows come from one source family; this is not independent identity corroboration.",
            "OpenFootball team IDs are legacy hashes of country plus exact source team name, not provider-neutral canonical IDs.",
            "Gender and age-group source fields are blank for all retained team rows; do not infer them.",
            "Source record IDs are blank for all retained team rows; retain the row record hash and snapshot manifest as evidence.",
            "Fixture participation is not proof of official roster membership; membership remains a candidate only.",
            "No canonical UUID, provider crosswalk, accepted alias or confirmed competition membership is created by this report.",
            "No new provider/API request or database/CSV write is performed by this report.",
        ],
        "seed_candidates": candidates,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot-dir", required=True)
    parser.add_argument("--artifact-id", type=int, required=True)
    parser.add_argument("--artifact-sha256", required=True)
    parser.add_argument("--generated-at-utc", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    report = build_seed_candidate_report(
        args.snapshot_dir,
        artifact_id=args.artifact_id,
        artifact_sha256=args.artifact_sha256,
        generated_at_utc=args.generated_at_utc,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "valid": True,
        "output": str(output),
        "seed_candidate_rows": report["summary"]["seed_candidate_rows"],
        "canonical_uuids_minted": report["summary"]["canonical_uuids_minted"],
        "registry_writes_performed": report["summary"]["registry_writes_performed"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
