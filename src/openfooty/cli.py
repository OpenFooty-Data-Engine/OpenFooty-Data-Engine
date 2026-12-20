"""Command-line entry point."""

import argparse
import json
import os
import sys
from pathlib import Path


def _derive_performance(store, catalogue) -> dict[str, list[dict[str, str]]]:
    from .derived import derive_standings_and_performance

    derived = derive_standings_and_performance(
        store.read("fixtures"),
        store.read("results"),
        store.read("teams"),
    )
    for dataset, records in derived.items():
        store.write(dataset, records)
    return derived


def _recovery_observations(store, fixtures):
    from .completion_queue import load_team_aliases, map_external_observations
    from .observation_contract import observations_from_ledger

    ledger = store.read("source_observations")
    wide = observations_from_ledger(ledger)
    mapped, _, stats = map_external_observations(
        store,
        fixtures,
        wide,
        aliases=load_team_aliases(),
        max_date_shift_days=0,
    )
    from .kickoff_publication_audit import publication_states_from_observations

    date_only_keys = {
        (str(row.get("source_id") or "").strip(), str(row.get("source_record_id") or "").strip())
        for row in ledger
        if str(row.get("field_name") or "").strip() == "kickoff_date"
    }
    publication_states = publication_states_from_observations(
        mapped, date_only_keys=date_only_keys
    )
    lifecycle_observations: list[dict[str, str]] = []
    for row in mapped:
        fixture_id = row.get("entity_key", "")
        if fixture_id and row.get("field_name") == "status":
            lifecycle_observations.append({
                "fixture_id": fixture_id,
                "observed_value": row.get("observed_value", ""),
                "source_id": row.get("source_id", ""),
                "source_url": row.get("source_url", ""),
                "retrieved_at_utc": row.get("retrieved_at_utc", ""),
            })
    return publication_states, lifecycle_observations, stats

def _wide_observations(store):
    from .observation_contract import observations_from_ledger

    return observations_from_ledger(store.read("source_observations"))

def _load_crosswalk(path: str, kind: str) -> dict[tuple[str, str], str]:
    if not path:
        return {}
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = payload.get("mappings", payload) if isinstance(payload, dict) else payload
    crosswalk: dict[tuple[str, str], str] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        source_id = str(row.get("source_id") or "").strip()
        if kind == "team":
            native_id = str(row.get("source_team_id") or "").strip()
            canonical_id = str(row.get("canonical_team_id") or "").strip()
        else:
            native_id = str(row.get("source_record_id") or "").strip()
            canonical_id = str(row.get("fixture_id") or "").strip()
        if source_id and native_id and canonical_id:
            crosswalk[(source_id, native_id)] = canonical_id
    return crosswalk


def _unmatched_observations(store, fixtures):
    from .completion_queue import load_team_aliases, map_external_observations

    unmatched: list[dict[str, str]] = []
    map_external_observations(
        store,
        fixtures,
        _wide_observations(store),
        aliases=load_team_aliases(),
        max_date_shift_days=0,
        unmatched_out=unmatched,
    )
    return unmatched


def _official_source_context(config_path, data_dir):
    covered: set[str] = set()
    windows: dict[str, int] = {}
    authorizations: dict[str, str] = {}
    official_source_ids: set[str] = set()
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    for source in config.get("sources", []):
        competition = str(source.get("competition_id") or "")
        if not competition:
            continue
        covered.add(competition)
        official_source_ids.add(str(source.get("source_id") or ""))
        windows[competition] = int(source.get("publication_lag_days") or 14)
        authorizations[competition] = str(
            source.get("automation_authorization") or "PROJECT_OWNER_PUBLIC_ACCESS_AUTHORIZED_ADP_08"
        )
    statuses: dict[str, str] = {}
    report_path = Path(data_dir) / "official_schedule_collection.json"
    if report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        for source in report.get("sources", []):
            competition = str(source.get("competition_id") or "")
            if competition:
                statuses[competition] = str(source.get("source_status") or "")
    return covered, windows, statuses, authorizations, official_source_ids


def _write_audit(store, catalogue, data_dir: str) -> dict:
    from .audit import audit_collection

    report = audit_collection(store, catalogue)
    report_path = Path(data_dir) / "collection_audit.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], sort_keys=True))
    if not report["summary"]["passed"]:
        for error in report["errors"]:
            print(f"AUDIT ERROR: {error}")
        raise SystemExit(1)
    return report


def _write_json_report(output: str, report: dict) -> None:
    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "report": str(output_path),
        "summary": report["summary"],
    }, sort_keys=True))


def _load_catalogue(config_path: str | Path | None = None):
    from .catalogue import load_competitions

    config = (
        Path(config_path)
        if config_path
        else Path(__file__).resolve().parents[2] / "config" / "openfootball_competitions.toml"
    )
    return load_competitions(config)


def main() -> None:
    parser = argparse.ArgumentParser(prog="openfooty", description="Independent football data engine")
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("status", help="Show the current engine foundation status")
    subparsers.add_parser("datasets", help="List the supported CSV dataset schemas")
    subparsers.add_parser("catalogue", help="List candidate OpenFootball competitions")

    subparsers.add_parser("source-status", help="Show every source's manual switch and rights gate")
    switch_parser = subparsers.add_parser(
        "source-switch", help="Switch one source, or toggle the global master switch with source_id=all-sources"
    )
    switch_parser.add_argument("source_id")
    switch_parser.add_argument("state", choices=("on", "off"))
    check_parser = subparsers.add_parser(
        "source-check", help="Check whether a source is enabled for a specific operation"
    )
    check_parser.add_argument("source_id")
    check_parser.add_argument("operation")

    qualify_parser = subparsers.add_parser(
        "qualify-candidate-source",
        help="Run a bounded read-only probe or qualify a local Football-Data.co.uk CSV",
    )
    qualify_parser.add_argument(
        "source_id",
        choices=("statsbomb", "football-data-co-uk", "openplay", "open-matchday", "worldcup26", "sportsapipro", "uefa", "voetbalinbelgie"),
    )
    qualify_parser.add_argument("--output-dir")
    qualify_parser.add_argument("--local-csv")
    qualify_parser.add_argument(
        "--sampled-schedule-pages", action="store_true",
        help="For SportsAPI Pro freshness checks, fetch page 1, page 2 and the reported final page only.",
    )
    qualify_parser.add_argument(
        "--allow-incomplete", action="store_true",
        help="Return success while preserving an explicit incomplete qualification report (diagnostic workflows only).",
    )

    collect_parser = subparsers.add_parser(
        "collect-openfootball",
        help="Collect exact OpenFootball payloads into source-specific quarantine; never writes canonical datasets",
    )
    collect_parser.add_argument("--cache-dir", default="data/cache/sources")
    collect_parser.add_argument("--data-dir", default="data/quarantine/openfootball")
    collect_parser.add_argument("--progress-file", default="data/processed/openfootball_collection_progress.json")
    collect_parser.add_argument(
        "--config", default="", help="Optional catalogue path; defaults to the 2026-27 catalogue"
    )

    promote_parser = subparsers.add_parser(
        "promote-staged-openfootball",
        help="Attempt explicit, rights-gated promotion of retained OpenFootball observations",
    )
    promote_parser.add_argument("--staging-dir", default="data/quarantine/openfootball")
    promote_parser.add_argument("--data-dir", default="data/processed")
    promote_parser.add_argument(
        "--datasets", default="", help="Optional comma-separated dataset filter"
    )
    promote_parser.add_argument(
        "--reuse-existing-entities",
        action="store_true",
        help="Keep identical existing competition/team/result rows when the historical batch repeats them",
    )

    text_collect_parser = subparsers.add_parser(
        "collect-openfootball-text",
        help="Collect candidate Football.TXT data into a separate quarantine CSV store",
    )
    text_collect_parser.add_argument(
        "--config", default="config/openfootball_text_candidates.toml"
    )
    text_collect_parser.add_argument("--cache-dir", default="data/cache/sources")
    text_collect_parser.add_argument(
        "--data-dir", default="data/candidates/openfootball_text"
    )

    derive_parser = subparsers.add_parser(
        "derive-performance",
        help="Rebuild provisional standings and team-performance CSVs from stored results",
    )
    derive_parser.add_argument("--data-dir", default="data/processed")

    reconcile_status_parser = subparsers.add_parser(
        "reconcile-fixture-status",
        help="Mark fixtures completed when a final canonical result exists",
    )
    reconcile_status_parser.add_argument("--data-dir", default="data/processed")

    merge_completion_parser = subparsers.add_parser(
        "merge-completion-snapshot",
        help="Fill empty canonical fixture fields from a verified completion snapshot",
    )
    merge_completion_parser.add_argument("--data-dir", default="data/processed")
    merge_completion_parser.add_argument("--snapshot-dir", required=True)
    merge_completion_parser.add_argument("--output", default="data/processed")
    backfill_kickoff_parser = subparsers.add_parser(
        "backfill-kickoff-time",
        help="Fill missing local kickoff clocks from unique provider UTC observations",
    )
    backfill_kickoff_parser.add_argument("--data-dir", default="data/processed")
    backfill_kickoff_parser.add_argument("--output", default="data/processed")
    backfill_kickoff_parser.add_argument("--dry-run", action="store_true")
    backfill_kickoff_parser.add_argument(
        "--adjudicate-date-conflicts",
        action="store_true",
        help="Correct a canonical date only when grounded providers agree on one UTC instant.",
    )
    backfill_kickoff_parser.add_argument(
        "--allow-single-provider-date-correction",
        action="store_true",
        help="Allow a small correction from football-data.org alone when no second provider maps.",
    )
    backfill_venue_parser = subparsers.add_parser(
        "backfill-venue",
        help="Fill missing venues from unique grounded official observations",
    )
    backfill_venue_parser.add_argument("--data-dir", default="data/processed")
    backfill_venue_parser.add_argument("--output", default="data/processed")
    backfill_venue_parser.add_argument("--dry-run", action="store_true")
    reconcile_status_parser.add_argument("--output", default="data/processed")

    kickoff_reconciliation_parser = subparsers.add_parser(
        "reconcile-kickoff-readiness",
        help="Explain differences between kickoff backfill outcomes and readiness blockers",
    )
    kickoff_reconciliation_parser.add_argument(
        "--backfill", default="data/processed/kickoff_time_backfill_report.json"
    )
    kickoff_reconciliation_parser.add_argument(
        "--readiness", default="data/processed/prediction_readiness_diagnostics.json"
    )
    kickoff_reconciliation_parser.add_argument("--output", default="data/processed")

    kickoff_recovery_parser = subparsers.add_parser(
        "kickoff-recovery-queue",
        help="Create a fixture-level queue for unresolved kickoff clocks",
    )
    kickoff_recovery_parser.add_argument("--data-dir", default="data/processed")
    kickoff_recovery_parser.add_argument(
        "--backfill", default="data/processed/kickoff_time_backfill_report.json"
    )
    kickoff_recovery_parser.add_argument(
        "--readiness", default="data/processed/prediction_readiness_diagnostics.json"
    )
    kickoff_recovery_parser.add_argument("--output", default="data/processed")

    coverage_parser = subparsers.add_parser(
        "coverage-report",
        help="Write an evidence-based current-season provider and dataset coverage inventory",
    )
    coverage_parser.add_argument("--data-dir", default="data/processed")
    coverage_parser.add_argument("--output", default="data/processed/current_season_coverage.json")
    coverage_parser.add_argument("--season", default="2026-27")
    coverage_parser.add_argument("--freshness-days", type=int, default=21)

    target_coverage_parser = subparsers.add_parser(
        "target-coverage-report",
        help="Report configured target competitions separately from observed current-season data",
    )
    target_coverage_parser.add_argument("--data-dir", default="data/processed")
    target_coverage_parser.add_argument(
        "--output", default="data/processed/target_competition_coverage.json"
    )
    target_coverage_parser.add_argument("--season", default="2026-27")
    target_coverage_parser.add_argument("--freshness-days", type=int, default=21)

    ande_market_parser = subparsers.add_parser(
        "ande-market-readiness",
        help="Write per-market prediction readiness for the current season",
    )
    ande_market_parser.add_argument("--data-dir", default="data/processed")
    ande_market_parser.add_argument(
        "--output", default="data/processed/ande_market_readiness.json"
    )
    ande_market_parser.add_argument("--season", default="2026-27")
    ande_market_parser.add_argument(
        "--contract",
        default="docs/ande/contracts/ande_market_requirements.v1.example.json",
    )
    ande_market_parser.add_argument("--freshness-hours", type=int, default=24)
    ande_market_parser.add_argument("--generated-at", default=None)

    ande_coverage_parser = subparsers.add_parser(
        "ande-field-coverage",
        help="Write raw/verified/fresh/model-eligible field coverage",
    )
    ande_coverage_parser.add_argument("--data-dir", default="data/processed")
    ande_coverage_parser.add_argument(
        "--output", default="data/processed/ande_field_coverage.json"
    )
    ande_coverage_parser.add_argument("--season", default="2026-27")
    ande_coverage_parser.add_argument("--cutoff-hours", type=int, default=168)
    ande_coverage_parser.add_argument("--generated-at", default=None)
    ande_coverage_parser.add_argument("--as-of", default=None)
    ande_coverage_parser.add_argument(
        "--field",
        action="append",
        default=None,
        help="dataset.field to report; repeatable. Defaults to the curated field list.",
    )

    run_report_parser = subparsers.add_parser(
        "run-report",
        help="Write a deterministic per-run JSON manifest and Markdown diagnostics summary",
    )
    run_report_parser.add_argument("--data-dir", default="data/processed")
    run_report_parser.add_argument("--output-dir", default="data/processed")

    schedule_diff_parser = subparsers.add_parser(
        "schedule-diff",
        help="Compare two local raw schedule snapshots without making provider requests",
    )
    schedule_diff_parser.add_argument("previous_snapshot")
    schedule_diff_parser.add_argument("current_snapshot")
    schedule_diff_parser.add_argument("--requested-date-utc")
    schedule_diff_parser.add_argument("--previous-captured-at-utc")
    schedule_diff_parser.add_argument("--current-captured-at-utc")
    schedule_diff_parser.add_argument("--output")

    completion_queue_parser = subparsers.add_parser(
        "completion-queue",
        help="Build an offline field-level queue of incomplete or conflicting records",
    )
    completion_queue_parser.add_argument("--data-dir", default="data/processed")
    completion_queue_parser.add_argument("--output", default="data/processed")
    completion_queue_parser.add_argument("--season", default="2026-27")
    completion_queue_parser.add_argument(
        "--observation-dir", action="append", default=[],
        help=(
            "Quarantine file or directory of provider observations to include. "
            "Prefix with SOURCE_ID= to preserve provider identity."
        ),
    )
    completion_queue_parser.add_argument(
        "--team-alias-path",
        help="Reviewed provider team-name alias register (defaults to the committed register)",
    )

    bootstrap_fixtures_parser = subparsers.add_parser(
        "bootstrap-official-fixtures",
        help=(
            "Bootstrap canonical fixtures for identity-qualified competitions "
            "that have no canonical fixtures yet; dry-run unless --apply is set"
        ),
    )
    bootstrap_fixtures_parser.add_argument("--data-dir", default="data/processed")
    bootstrap_fixtures_parser.add_argument("--output-dir", default="data/processed")
    bootstrap_fixtures_parser.add_argument(
        "--profiles", default="config/federation_source_profiles.json"
    )
    bootstrap_fixtures_parser.add_argument(
        "--source-id", action="append", default=[],
        help="Limit to a qualified source ID; repeat for multiple sources",
    )
    bootstrap_fixtures_parser.add_argument(
        "--competition-id", action="append", default=[],
        help="Limit to a competition ID; repeat for multiple competitions",
    )
    bootstrap_fixtures_parser.add_argument(
        "--apply", action="store_true",
        help="Write canonical fixtures, teams, competitions, seasons and results",
    )

    discover_evidence_parser = subparsers.add_parser(
        "discover-evidence",
        help="Find registered public pages and attach verified quotable evidence to queue items",
    )
    discover_evidence_parser.add_argument("--queue", required=True)
    discover_evidence_parser.add_argument("--sources", default="config/evidence_sources.json")
    discover_evidence_parser.add_argument("--output", default="data/processed")
    discover_evidence_parser.add_argument("--evidence-dir", default="data/processed/evidence")
    discover_evidence_parser.add_argument("--max-items", type=int)
    discover_evidence_parser.add_argument("--max-passages-per-page", type=int, default=3)

    completion_validate_parser = subparsers.add_parser(
        "completion-validate",
        help="Validate completion candidates against the strict evidence contract (offline)",
    )
    completion_validate_parser.add_argument("candidates")
    completion_validate_parser.add_argument("--output", default="data/processed")
    completion_validate_parser.add_argument("--queue")

    csv_export_parser = subparsers.add_parser(
        "csv-export",
        help="Export an ANDE CSV research batch from a completion queue",
    )
    csv_export_parser.add_argument("--queue", required=True)
    csv_export_parser.add_argument("--output", default="data/processed")
    csv_export_parser.add_argument("--batch-id")
    csv_export_parser.add_argument("--competition", default="")
    csv_export_parser.add_argument("--season", default="")
    csv_export_parser.add_argument("--max-items", type=int)

    csv_import_parser = subparsers.add_parser(
        "csv-import",
        help="Import a returned ANDE CSV batch as completion candidates",
    )
    csv_import_parser.add_argument("package")
    csv_import_parser.add_argument("--output", default="data/processed")

    roster_parser = subparsers.add_parser(
        "espn-rosters",
        help="Normalize one ESPN roster payload into canonical players",
    )
    roster_parser.add_argument("--payload", required=True)
    roster_parser.add_argument("--team-id", required=True)
    roster_parser.add_argument("--season", required=True)
    roster_parser.add_argument("--source-url", required=True)
    roster_parser.add_argument("--retrieved-at-utc", required=True)
    roster_parser.add_argument("--output", default="data/processed")
    roster_parser.add_argument("--strict", action="store_true")

    availability_parser = subparsers.add_parser(
        "espn-availability",
        help="Write canonical player availability from one ESPN team-sheet summary",
    )
    availability_parser.add_argument("--summary", required=True)
    availability_parser.add_argument("--team-registry", required=True)
    availability_parser.add_argument("--fixture-id", required=True)
    availability_parser.add_argument("--source-url", required=True)
    availability_parser.add_argument("--retrieved-at-utc", required=True)
    availability_parser.add_argument("--data-dir", default="data/processed")
    availability_parser.add_argument("--output", default="data/processed")

    chatgpt_data_parser = subparsers.add_parser(
        "chatgpt-data",
        help="Authenticated read/write interface for direct ChatGPT data submissions",
    )
    chatgpt_data_sub = chatgpt_data_parser.add_subparsers(
        dest="chatgpt_data_command", required=True
    )
    chatgpt_serve = chatgpt_data_sub.add_parser("serve", help="Run the HTTPS/JSON API")
    chatgpt_serve.add_argument("--data-dir", default="data/processed")
    chatgpt_serve.add_argument("--host", default="127.0.0.1")
    chatgpt_serve.add_argument("--port", type=int, default=8765)
    chatgpt_read = chatgpt_data_sub.add_parser("read", help="Read canonical records")
    chatgpt_read.add_argument("--data-dir", default="data/processed")
    chatgpt_read.add_argument("--dataset", required=True)
    chatgpt_read.add_argument("--filters", default="{}", help="JSON object of exact-match filters")
    chatgpt_read.add_argument("--as-of-utc", default=None)
    chatgpt_read.add_argument("--limit", type=int, default=100)
    chatgpt_read.add_argument("--offset", type=int, default=0)
    chatgpt_missing = chatgpt_data_sub.add_parser("missing", help="Report missing canonical data")
    chatgpt_missing.add_argument("--data-dir", default="data/processed")
    chatgpt_missing.add_argument("--competition-id", default="")
    chatgpt_missing.add_argument("--season-id", default="")
    chatgpt_submit = chatgpt_data_sub.add_parser("submit", help="Submit a JSON batch")
    chatgpt_submit.add_argument("--data-dir", default="data/processed")
    chatgpt_submit.add_argument("--file", required=True)
    chatgpt_reconcile = chatgpt_data_sub.add_parser("reconcile", help="Dry-run a JSON batch")
    chatgpt_reconcile.add_argument("--data-dir", default="data/processed")
    chatgpt_reconcile.add_argument("--file", required=True)
    chatgpt_verify = chatgpt_data_sub.add_parser("verify", help="Verify a submitted batch")
    chatgpt_verify.add_argument("--data-dir", default="data/processed")
    chatgpt_verify.add_argument("--batch-id", required=True)

    source_plan_parser = subparsers.add_parser(
        "ande-source-plan",
        help="Plan multi-source research for one missing ANDE field",
    )
    source_plan_parser.add_argument("--field", required=True)
    source_plan_parser.add_argument("--competition", required=True)
    source_plan_parser.add_argument("--season", required=True)
    source_plan_parser.add_argument("--perimeter", default="")
    source_plan_parser.add_argument("--entity", default="")
    source_plan_parser.add_argument("--evidence-standard", default="PRIMARY_OR_INDEPENDENT")
    source_plan_parser.add_argument("--cutoff", default="")
    source_plan_parser.add_argument("--output")

    completion_report_parser = subparsers.add_parser(
        "completion-report",
        help="Write a before/after completeness report from a queue and candidate artifact",
    )
    completion_report_parser.add_argument("--queue")
    completion_report_parser.add_argument("--candidates")
    completion_report_parser.add_argument(
        "--investigated-items",
        type=int,
        help="Items actually investigated; defaults to the queue length",
    )
    completion_report_parser.add_argument("--output", default="data/processed")

    provider_state_parser = subparsers.add_parser(
        "provider-state",
        help="Show the durable provider operational state ledger",
    )
    provider_state_parser.add_argument("--state-path", default="data/provider_state/provider_state.jsonl")
    provider_state_parser.add_argument("--provider")

    provider_candidates_parser = subparsers.add_parser(
        "provider-candidates",
        help="Show screened provider replacements without activating them",
    )
    provider_candidates_parser.add_argument("--path")

    evidence_verify_parser = subparsers.add_parser(
        "evidence-verify",
        help="Fetch cited evidence, hash it and verify the quoted passage",
    )
    evidence_verify_parser.add_argument("candidates")
    evidence_verify_parser.add_argument("--output", default="data/processed/evidence")
    evidence_verify_parser.add_argument("--timeout", type=int, default=20)
    evidence_verify_parser.add_argument("--max-bytes", type=int, default=2_000_000)

    promotion_decide_parser = subparsers.add_parser(
        "promotion-decide",
        help="Apply the field-specific promotion policy to one validated candidate",
    )
    promotion_decide_parser.add_argument("candidate")
    promotion_decide_parser.add_argument("--cutoff-utc", required=True)
    promotion_decide_parser.add_argument("--evidence-verification")
    promotion_decide_parser.add_argument("--corroboration-count", type=int, default=0)
    promotion_decide_parser.add_argument("--output", default="data/processed")

    promotion_apply_parser = subparsers.add_parser(
        "promotion-apply",
        help="Atomically apply one PROMOTION_READY candidate and write a rollback audit",
    )
    promotion_apply_parser.add_argument("decision")
    promotion_apply_parser.add_argument("candidate")
    promotion_apply_parser.add_argument("--data-dir", default="data/processed")
    promotion_apply_parser.add_argument("--promotion-dir", default="data/promotions")
    promotion_apply_parser.add_argument("--expected-previous", default="")

    promotion_run_parser = subparsers.add_parser(
        "promotion-run",
        help="Evaluate a candidate batch and optionally apply every policy-approved promotion",
    )
    promotion_run_parser.add_argument("candidates")
    promotion_run_parser.add_argument("--evidence-verification")
    promotion_run_parser.add_argument("--queue")
    promotion_run_parser.add_argument("--cutoff-utc", required=True)
    promotion_run_parser.add_argument("--data-dir", default="data/processed")
    promotion_run_parser.add_argument("--promotion-dir", default="data/promotions")
    promotion_run_parser.add_argument("--output", default="data/processed")
    promotion_run_parser.add_argument("--max-promotions", type=int)
    promotion_run_parser.add_argument("--apply", action="store_true")

    promotion_rollback_parser = subparsers.add_parser(
        "promotion-rollback",
        help="Restore the previous canonical value recorded in a promotion audit",
    )
    promotion_rollback_parser.add_argument("audit")
    promotion_rollback_parser.add_argument("--data-dir", default="data/processed")

    fetch_football_data_history_parser = subparsers.add_parser(
        "fetch-football-data-history",
        help="Fetch bounded recent football-data.org matches for kickoff-clock completion",
    )
    fetch_football_data_history_parser.add_argument("--days", type=int, default=60)
    fetch_football_data_history_parser.add_argument("--days-ahead", type=int, default=0)
    fetch_football_data_history_parser.add_argument("--output", required=True)

    recovery_diagnostics_parser = subparsers.add_parser(
        "recovery-diagnostics",
        help="Report kickoff, past-fixture, lifecycle and readiness recovery states",
    )
    recovery_diagnostics_parser.add_argument("--data-dir", default="data/processed")
    recovery_diagnostics_parser.add_argument("--output", default="data/processed")
    recovery_diagnostics_parser.add_argument("--require-venue", action="store_true")

    identity_review_parser = subparsers.add_parser(
        "identity-review",
        help="Build read-only identity dispositions for provider observations",
    )
    identity_review_parser.add_argument("--data-dir", default="data/processed")
    identity_review_parser.add_argument("--output", default="data/processed")
    identity_review_parser.add_argument("--team-crosswalk", default="")
    identity_review_parser.add_argument("--event-crosswalk", default="")

    kickoff_audit_parser = subparsers.add_parser(
        "kickoff-publication-audit",
        help="Classify every missing kickoff clock by publication and identity cause",
    )
    kickoff_audit_parser.add_argument("--data-dir", default="data/processed")
    kickoff_audit_parser.add_argument("--output", default="data/processed")
    kickoff_audit_parser.add_argument(
        "--config", default="config/official_competition_sources.json"
    )
    kickoff_audit_parser.add_argument("--team-crosswalk", default="")
    kickoff_audit_parser.add_argument("--event-crosswalk", default="")

    promotion_trace_parser = subparsers.add_parser(
        "kickoff-promotion-trace",
        help="Trace why a published official kickoff did not reach canonical data",
    )
    promotion_trace_parser.add_argument("--data-dir", default="data/processed")
    promotion_trace_parser.add_argument("--output", default="data/processed")
    promotion_trace_parser.add_argument(
        "--audit", default="data/processed/kickoff_publication_audit.json"
    )

    publication_watch_parser = subparsers.add_parser(
        "kickoff-publication-watch",
        help="Schedule deterministic follow-up checks for date-only kickoffs",
    )
    publication_watch_parser.add_argument("--output", default="data/processed")
    publication_watch_parser.add_argument(
        "--audit", default="data/processed/kickoff_publication_audit.json"
    )

    date_conflict_parser = subparsers.add_parser(
        "date-conflict-investigation",
        help="Classify canonical date conflicts without changing fixture dates",
    )
    date_conflict_parser.add_argument("--data-dir", default="data/processed")
    date_conflict_parser.add_argument("--output", default="data/processed")
    date_conflict_parser.add_argument(
        "--audit", default="data/processed/kickoff_publication_audit.json"
    )

    collect_official_schedules_parser = subparsers.add_parser(
        "collect-official-schedules",
        help="Collect official competition schedules into the observation ledger",
    )
    collect_official_schedules_parser.add_argument(
        "--config", default="config/official_competition_sources.json"
    )
    collect_official_schedules_parser.add_argument("--data-dir", default="data/processed")
    collect_official_schedules_parser.add_argument("--raw-dir", default="data/raw/official_schedules")
    collect_official_schedules_parser.add_argument("--output", default="data/processed")
    collect_official_schedules_parser.add_argument("--source", action="append", default=[])
    collect_official_schedules_parser.add_argument("--federation-profiles", default="")
    collect_official_schedules_parser.add_argument("--dry-run", action="store_true")
    collect_official_schedules_parser.add_argument("--require-all-sources", action="store_true")

    federation_qualify_parser = subparsers.add_parser(
        "federation-schedule-qualify",
        help="Dry-run every federation source profile without canonical writes",
    )
    federation_qualify_parser.add_argument(
        "--profiles", default="config/federation_source_profiles.json"
    )
    federation_qualify_parser.add_argument("--raw-dir", default="data/raw/federation_qualification")
    federation_qualify_parser.add_argument("--output", default="data/processed")
    federation_qualify_parser.add_argument("--profile", action="append", default=[])

    federation_discovery_parser = subparsers.add_parser(
        "discover-federation-sources",
        help="Discover embedded schedule data and same-site public endpoints",
    )
    federation_discovery_parser.add_argument(
        "--profiles", default="config/federation_source_profiles.json"
    )
    federation_discovery_parser.add_argument("--source", action="append", default=[])
    federation_discovery_parser.add_argument("--output", default="data/processed")
    federation_discovery_parser.add_argument("--timeout", type=float, default=15.0)
    federation_discovery_parser.add_argument("--max-requests", type=int, default=8)
    federation_discovery_parser.add_argument("--max-bytes", type=int, default=2_000_000)

    source_discovery_parser = subparsers.add_parser(
        "official-source-discovery",
        help="Inventory official source coverage for every target competition",
    )
    source_discovery_parser.add_argument("--data-dir", default="data/processed")
    source_discovery_parser.add_argument("--output", default="data/processed")
    source_discovery_parser.add_argument(
        "--targets", default="config/target_competitions.toml"
    )
    source_discovery_parser.add_argument(
        "--official-sources", default="config/official_competition_sources.json"
    )
    source_discovery_parser.add_argument(
        "--candidates", default="config/official_source_candidates.json"
    )
    source_discovery_parser.add_argument("--probe", action="store_true")
    source_discovery_parser.add_argument("--probe-timeout", type=float, default=15.0)

    backfill_field_provenance_parser = subparsers.add_parser(
        "backfill-field-provenance",
        help="Backfill append-only field provenance from promotion audits",
    )
    backfill_field_provenance_parser.add_argument("--data-dir", default="data/processed")
    backfill_field_provenance_parser.add_argument("--promotions", default="data/processed")
    backfill_field_provenance_parser.add_argument("--output", default="data/processed")
    backfill_field_provenance_parser.add_argument(
        "--write-legacy",
        action="store_true",
        help="Record explicit LEGACY row-source lineage for fields without stronger evidence",
    )
    field_lineage_parser = subparsers.add_parser(
        "field-lineage-audit",
        help="Audit current field provenance and report missing, stale or orphaned lineage",
    )
    field_lineage_parser.add_argument("--data-dir", default="data/processed")
    field_lineage_parser.add_argument("--output", default="data/processed")
    field_lineage_parser.add_argument("--fail-on-findings", action="store_true")

    extract_football_data_parser = subparsers.add_parser(
        "extract-football-data-observations",
        help="Convert football-data.org raw qualification artifacts into observation records",
    )
    extract_football_data_parser.add_argument("--artifact", required=True)
    extract_football_data_parser.add_argument("--output", required=True)

    ingest_parser = subparsers.add_parser(
        "ingest-observations",
        help="Normalize quarantine provider observations into the shared source-observation ledger",
    )
    ingest_parser.add_argument("--input", action="append", required=True)
    ingest_parser.add_argument("--data-dir", default="data/processed")
    ingest_parser.add_argument("--output", default="data/processed")
    ingest_parser.add_argument("--source-id", default="")
    ingest_parser.add_argument("--retrieved-at-utc", default="")
    ingest_parser.add_argument("--dry-run", action="store_true")

    espn_stats_parser = subparsers.add_parser(
        "ingest-espn-statistics",
        help="Promote exact-matched archived ESPN team summaries into canonical match statistics",
    )
    espn_stats_parser.add_argument("--artifact", required=True)
    espn_stats_parser.add_argument("--data-dir", default="data/processed")
    espn_stats_parser.add_argument("--output", default="data/processed")
    espn_stats_parser.add_argument(
        "--scope", default="config/espn_statistics_canonical_scope.v1.json"
    )
    espn_stats_parser.add_argument(
        "--approval", default="config/espn_statistics_canonical_scope.approval.v1.json"
    )
    espn_stats_parser.add_argument(
        "--identity-registry",
        default="data/identity/openfootball_seed_2026-11-29/identity_registry.v1.snapshot.json",
    )
    espn_stats_parser.add_argument(
        "--metric-registry", default="config/match_statistic_metrics.v1.json"
    )
    espn_stats_parser.add_argument("--dry-run", action="store_true")

    approve_scope_parser = subparsers.add_parser(
        "approve-espn-statistics-scope",
        help="Record an explicit owner approval for a non-empty ESPN statistics scope",
    )
    approve_scope_parser.add_argument(
        "--scope", default="config/espn_statistics_canonical_scope.v1.json"
    )
    approve_scope_parser.add_argument(
        "--approval", default="config/espn_statistics_canonical_scope.approval.v1.json"
    )
    approve_scope_parser.add_argument("--approver", required=True)
    approve_scope_parser.add_argument("--approved-at-utc", default="")
    approve_scope_parser.add_argument(
        "--metric-registry", default="config/match_statistic_metrics.v1.json"
    )
    approve_scope_parser.add_argument(
        "--target-competitions", default="config/target_competitions.toml"
    )

    pitchapi_stats_parser = subparsers.add_parser(
        "ingest-pitchapi-statistics",
        help="Promote exact-matched archived PitchAPI team statistics into canonical match statistics",
    )
    pitchapi_stats_parser.add_argument("--artifact", required=True)
    pitchapi_stats_parser.add_argument("--data-dir", default="data/processed")
    pitchapi_stats_parser.add_argument("--output", default="data/processed")
    pitchapi_stats_parser.add_argument("--dry-run", action="store_true")

    cornerflick_stats_parser = subparsers.add_parser(
        "ingest-cornerflick-statistics",
        help="Promote exact-matched archived Cornerflick team statistics into canonical match statistics",
    )
    cornerflick_stats_parser.add_argument("--artifact", required=True)
    cornerflick_stats_parser.add_argument("--data-dir", default="data/processed")
    cornerflick_stats_parser.add_argument("--output", default="data/processed")
    cornerflick_stats_parser.add_argument("--dry-run", action="store_true")

    football_data_org_parser = subparsers.add_parser(
        "collect-football-data-org",
        help="Collect bounded football-data.org fixtures, results and standings",
    )
    football_data_org_parser.add_argument("--archive-dir", default="data/quarantine/football-data-org")
    football_data_org_parser.add_argument(
        "--export-path",
        default="data/quarantine/football-data-org/football_data_org_fixture_export.json",
    )
    football_data_org_parser.add_argument("--max-requests", type=int, default=18)
    football_data_org_parser.add_argument("--config", default="config/football_data_org_competitions.json")

    statsbomb_parser = subparsers.add_parser(
        "collect-statsbomb-open-data",
        help="Collect pinned StatsBomb Open Data matches and bounded event statistics",
    )
    statsbomb_parser.add_argument("--archive-dir", default="data/quarantine/statsbomb")
    statsbomb_parser.add_argument(
        "--export-path", default="data/quarantine/statsbomb/statsbomb_fixture_export.json"
    )
    statsbomb_parser.add_argument("--max-requests", type=int, default=80)
    statsbomb_parser.add_argument("--max-matches", type=int, default=600)
    statsbomb_parser.add_argument("--max-event-matches", type=int, default=20)
    statsbomb_parser.add_argument("--config", default="config/statsbomb_open_data.json")

    thesportsdb_parser = subparsers.add_parser(
        "collect-thesportsdb",
        help="Collect bounded TheSportsDB fixtures, results and tables",
    )
    thesportsdb_parser.add_argument("--archive-dir", default="data/quarantine/thesportsdb")
    thesportsdb_parser.add_argument(
        "--export-path", default="data/quarantine/thesportsdb/thesportsdb_fixture_export.json"
    )
    thesportsdb_parser.add_argument("--max-requests", type=int, default=20)
    thesportsdb_parser.add_argument("--config", default="config/thesportsdb_competitions.json")

    provider_fixture_parser = subparsers.add_parser(
        "ingest-provider-fixtures",
        help="Promote an approved provider fixture export into canonical datasets",
    )
    provider_fixture_parser.add_argument("--artifact", required=True)
    provider_fixture_parser.add_argument("--data-dir", default="data/processed")
    provider_fixture_parser.add_argument("--output", default="data/processed")
    provider_fixture_parser.add_argument("--dry-run", action="store_true")

    serie_b_parser = subparsers.add_parser(
        "reconcile-serie-b-history",
        help="Reconcile the pinned Football Charts Serie B history into a review overlay",
    )
    serie_b_parser.add_argument("--football-charts-csv", required=True)
    serie_b_parser.add_argument("--data-dir", default="data/processed")
    serie_b_parser.add_argument("--output", default="data/processed")
    serie_b_parser.add_argument("--competition-id", default="it-serie-b")
    serie_b_parser.add_argument("--season-id", default="it-serie-b:2025-26")
    serie_b_parser.add_argument("--country", default="Italy")
    serie_b_parser.add_argument("--league", default="Serie B")
    serie_b_parser.add_argument(
        "--observations-dir",
        default="data/quarantine/openfootball_2025_26_all/observations",
    )
    serie_b_parser.add_argument("--espn-crosscheck", action="store_true")
    serie_b_parser.add_argument("--espn-cache-dir", default="diagnostics/espn_cache")

    serie_b_identity_parser = subparsers.add_parser(
        "repair-serie-b-identity",
        help="Close exact-scope Serie B canonical-team, source-link and membership gaps",
    )
    serie_b_identity_parser.add_argument(
        "--registry",
        default="data/identity/forward_owner_approved_2026-12-19/identity_registry.v1.snapshot.json",
    )
    serie_b_identity_parser.add_argument(
        "--observations-dir",
        default="data/quarantine/openfootball_2025_26_all",
    )
    serie_b_identity_parser.add_argument("--data-dir", default="data/processed")
    serie_b_identity_parser.add_argument("--output", default="diagnostics/serie_b_identity_repair")
    serie_b_identity_parser.add_argument("--now-utc", default=None)
    serie_b_identity_parser.add_argument("--apply", action="store_true")

    serie_b_promotion_parser = subparsers.add_parser(
        "promote-serie-b-history",
        help="Promote reviewed Serie B kickoff and result evidence through the completion gate",
    )
    serie_b_promotion_parser.add_argument("--reconciliation", required=True)
    serie_b_promotion_parser.add_argument("--kickoff-review", required=True)
    serie_b_promotion_parser.add_argument("--data-dir", default="data/processed")
    serie_b_promotion_parser.add_argument("--output", default="diagnostics/serie_b_promotion")
    serie_b_promotion_parser.add_argument("--promotion-dir", default="data/promotions/audits")
    serie_b_promotion_parser.add_argument("--decision-dir", default="data/promotions/decisions")
    serie_b_promotion_parser.add_argument("--espn-cache-dir", default="diagnostics/espn_cache")
    serie_b_promotion_parser.add_argument("--cutoff-utc", default="2026-12-19T23:59:59Z")
    serie_b_promotion_parser.add_argument("--now-utc", default=None)
    serie_b_promotion_parser.add_argument("--max-promotions", type=int, default=None)
    serie_b_promotion_parser.add_argument("--apply", action="store_true")

    sos_parser = subparsers.add_parser(
        "sos-eligibility-report",
        help="Report opponent-history shortfalls behind strength-of-schedule features",
    )
    sos_parser.add_argument("--data-dir", default="data/processed")
    sos_parser.add_argument("--team-registry", required=True)
    sos_parser.add_argument("--competition", default="it-serie-b")
    sos_parser.add_argument("--season", default="it-serie-b:2026-27")
    sos_parser.add_argument("--previous-season", default="it-serie-b:2025-26")
    sos_parser.add_argument("--as-of-utc", default=None)
    sos_parser.add_argument("--output", default="diagnostics/sos")

    completeness_parser = subparsers.add_parser(
        "completeness-report",
        help="Measure field-level completeness per competition, dataset, field and provider",
    )
    completeness_parser.add_argument("--data-dir", default="data/processed")
    completeness_parser.add_argument("--output", default="data/processed")
    completeness_parser.add_argument("--season", default="2026-27")
    completeness_parser.add_argument("--freshness-days", type=int, default=21)

    backtest_universe_parser = subparsers.add_parser(
        "backtest-universe",
        help="Measure the leakage-safe backtest universe before building a corpus",
    )
    backtest_universe_parser.add_argument("--data-dir", default="data/processed")
    backtest_universe_parser.add_argument("--output", default="diagnostics")
    backtest_universe_parser.add_argument(
        "--identity-registry",
        default="data/identity/openfootball_2025_26_owner_approved_2026-12-19/identity_registry.v1.snapshot.json",
    )
    backtest_universe_parser.add_argument(
        "--target-competitions", default="config/target_competitions.toml"
    )
    backtest_universe_parser.add_argument("--min-history", type=int, default=10)

    backtest_corpus_parser = subparsers.add_parser(
        "build-backtest-corpus",
        help="Build a deterministic T-7 backtest corpus from completed fixtures",
    )
    backtest_corpus_parser.add_argument("--data-dir", default="data/processed")
    backtest_corpus_parser.add_argument("--output", default="diagnostics")
    backtest_corpus_parser.add_argument(
        "--identity-registry",
        default="data/identity/openfootball_2025_26_owner_approved_2026-12-19/identity_registry.v1.snapshot.json",
    )
    backtest_corpus_parser.add_argument("--competition", default="de-bundesliga")
    backtest_corpus_parser.add_argument(
        "--seasons", default="de-bundesliga:2025-26,de-bundesliga:2026-27"
    )
    backtest_corpus_parser.add_argument("--horizon-days", type=int, default=7)
    backtest_corpus_parser.add_argument("--generated-at-utc", default=None)

    baseline_parser = subparsers.add_parser(
        "class-frequency-baseline",
        help="Report the class-frequency reference point without claiming model skill",
    )
    baseline_parser.add_argument("--corpus", required=True)
    baseline_parser.add_argument("--data-dir", default="data/processed")
    baseline_parser.add_argument("--output", default="diagnostics")
    baseline_parser.add_argument("--generated-at-utc", default=None)
    baseline_parser.add_argument("--minimum-baseline-matches", type=int, default=30)

    result_repair_parser = subparsers.add_parser(
        "repair-results",
        help="Repair canonical result-status gaps from explicit retained evidence",
    )
    result_repair_parser.add_argument("--evidence", required=True)
    result_repair_parser.add_argument("--data-dir", default="data/processed")
    result_repair_parser.add_argument("--output", default="diagnostics")
    result_repair_parser.add_argument("--now", required=True)

    forward_parser = subparsers.add_parser(
        "build-forward-corpus",
        help="Freeze a daily seven-day forward corpus with explicit block reasons",
    )
    forward_parser.add_argument("--data-dir", default="data/processed")
    forward_parser.add_argument("--output", default="diagnostics")
    forward_parser.add_argument("--now", required=True)
    forward_parser.add_argument("--horizon-days", type=int, default=7)
    forward_parser.add_argument("--team-registry", required=True)
    forward_parser.add_argument("--fixture-registry", required=True)
    forward_parser.add_argument("--schedule-evidence", required=True)
    forward_parser.add_argument("--freshness-limit-hours", type=float, default=24)

    forward_evidence_parser = subparsers.add_parser(
        "build-forward-evidence",
        help="Emit owner-approved fixture identity and schedule evidence registries",
    )
    forward_evidence_parser.add_argument("--data-dir", default="data/processed")
    forward_evidence_parser.add_argument("--team-registry", required=True)
    forward_evidence_parser.add_argument("--history-staging-dir", default=None)
    forward_evidence_parser.add_argument("--now", required=True)
    forward_evidence_parser.add_argument("--horizon-days", type=int, default=7)
    forward_evidence_parser.add_argument("--competitions", default=None)
    forward_evidence_parser.add_argument("--output", required=True)

    readiness_report_parser = subparsers.add_parser(
        "readiness-report",
        help="Publish one backtest and forward readiness table",
    )
    readiness_report_parser.add_argument("--corpus", required=True)
    readiness_report_parser.add_argument("--forward", required=True)
    readiness_report_parser.add_argument("--output", default="diagnostics")
    readiness_report_parser.add_argument("--generated-at-utc", default=None)

    horizon_parser = subparsers.add_parser(
        "horizon-sensitivity",
        help="Compare the T-7 and T-1 corpora without merging them",
    )
    horizon_parser.add_argument("--t7", required=True)
    horizon_parser.add_argument("--t1", required=True)
    horizon_parser.add_argument("--output", default="diagnostics")
    horizon_parser.add_argument("--generated-at-utc", default=None)

    readiness_parser = subparsers.add_parser(
        "prediction-readiness",
        help="Apply the identity, completeness, provenance, freshness and chronology gate",
    )
    readiness_parser.add_argument("--data-dir", default="data/processed")
    readiness_parser.add_argument("--output", default="data/processed")
    readiness_parser.add_argument("--season", default="2026-27")
    readiness_parser.add_argument("--freshness-hours", type=int, default=168)
    readiness_parser.add_argument("--min-historical-matches", type=int, default=1)

    args = parser.parse_args()

    if args.command == "source-status":
        from .source_control import load_source_controls

        controls = load_source_controls()
        global_switch = "ON" if controls.get("global", {}).get("enabled", True) else "OFF"
        print(f"GLOBAL SOURCE SWITCH: {global_switch}")
        for source_id, state in sorted(controls["sources"].items()):
            switch = "ON" if state["enabled"] and controls.get("global", {}).get("enabled", True) else "OFF"
            permissions = state.get("activity_permissions", {})
            allowed = ",".join(
                key for key, value in permissions.items() if value is True
            ) or "none"
            print(
                f"{source_id}: {switch} | status={state.get('status', 'UNSPECIFIED')} | "
                f"rights={state.get('rights_status', 'UNSPECIFIED')} | "
                f"approved_activities={allowed}"
            )
    elif args.command == "source-switch":
        from .source_control import set_global_source_enabled, set_source_enabled

        if args.source_id == "all-sources":
            state = set_global_source_enabled(args.state == "on")
            print(json.dumps({"scope": "all-sources", **state}, indent=2))
        else:
            state = set_source_enabled(args.source_id, args.state == "on")
            print(json.dumps({"source_id": args.source_id, **state}, indent=2))
    elif args.command == "source-check":
        from .source_control import require_source_operation, SourceControlError

        try:
            require_source_operation(args.source_id, args.operation)
        except (SourceControlError, KeyError) as error:
            print(f"SOURCE BLOCKED: {error}")
            raise SystemExit(2) from error
        print(f"SOURCE ALLOWED: {args.source_id} / {args.operation}")
    elif args.command == "qualify-candidate-source":
        from .candidate_source_probes import audit_football_data_csv, probe_source
        from .source_control import SourceControlError

        output = Path(args.output_dir or f"data/qualification/{args.source_id}")
        try:
            if args.source_id == "football-data-co-uk":
                if not args.local_csv:
                    print("ERROR: --local-csv is required; automated provider downloads are not implemented.")
                    raise SystemExit(2)
                report = audit_football_data_csv(Path(args.local_csv), output)
            else:
                probe_options = (
                    {"sampled_schedule_pages": True}
                    if args.sampled_schedule_pages else {}
                )
                report = probe_source(args.source_id, output, **probe_options)
        except (SourceControlError, OSError, ValueError) as error:
            print(json.dumps({
                "source_id": args.source_id, "decision": "BLOCKED_OR_FAILED",
                "error": str(error), "provider_requests_attempted": 0,
            }, indent=2))
            raise SystemExit(2) from error
        print(json.dumps({
            "source_id": args.source_id, "decision": report["decision"],
            "requests_attempted": report.get("requests_attempted", 0),
            "provider_requests_attempted": report.get("provider_requests_attempted", 0),
            "report": str(output / "qualification_report.json"),
        }, indent=2))
        if report["decision"] not in {"QUALIFICATION_SAMPLES_CAPTURED", "LOCAL_FILE_STRUCTURALLY_READ"}:
            if args.allow_incomplete:
                print("WARNING: qualification remains incomplete; no data was promoted.")
            else:
                raise SystemExit(1)
    elif args.command == "datasets":
        from .schemas import SCHEMAS
        for name, columns in SCHEMAS.items():
            print(f"{name}: {', '.join(columns)}")
    elif args.command == "catalogue":
        catalogue = _load_catalogue()
        for item in catalogue["competitions"]:
            print(f"{item['competition_id']}: {item['name']} ({item['season_id']}; {item['path']})")
    elif args.command == "collect-openfootball":
        from datetime import datetime, timezone
        import hashlib

        from .adapters.openfootball import OpenFootballAdapter
        from .adapters.openfootball_git import OpenFootballGitSource
        from .quarantine import QuarantineStore
        from .source_control import require_source_operation, SourceControlError

        try:
            require_source_operation("openfootball", "collection")
        except (SourceControlError, KeyError) as error:
            print(json.dumps({"source_id": "openfootball", "status": getattr(error, "status", "SOURCE_OPERATION_BLOCKED"), "provider_requests_attempted": 0, "decision": "SKIPPED_OR_BLOCKED"}))
            raise SystemExit(2) from error

        catalogue = _load_catalogue(args.config) if args.config else _load_catalogue()
        source = OpenFootballGitSource(args.cache_dir)
        staging = QuarantineStore(args.data_dir)
        adapter = OpenFootballAdapter()
        progress_path = Path(args.progress_file)
        progress_path.parent.mkdir(parents=True, exist_ok=True)
        progress = {
            "schema_version": 1,
            "source_id": "openfootball",
            "operation": "quarantine_collection",
            "status": "RUNNING",
            "started_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "source_files_attempted": 0,
            "source_files_succeeded": 0,
            "source_files_failed": 0,
            "competitions_staged": 0,
            "fixture_records_observed": 0,
            "result_records_observed": 0,
            "team_records_observed": 0,
            "records_observed": 0,
            "raw_bytes_observed": 0,
            "payloads": [],
            "errors": [],
        }

        def persist_progress():
            progress_path.write_text(
                json.dumps(progress, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )

        staged = 0
        current_source_path = None
        try:
            for item in catalogue["competitions"]:
                current_source_path = item["path"]
                progress["source_files_attempted"] += 1
                persist_progress()
                try:
                    raw_payload = source.fetch_raw_file(item["path"], ref=catalogue["ref"])
                except Exception as error:
                    progress["source_files_failed"] += 1
                    progress["errors"].append({
                        "path": item["path"],
                        "error_type": type(error).__name__,
                        "message": str(error),
                    })
                    persist_progress()
                    raise

                payload = json.loads(raw_payload.decode("utf-8"))
                retrieved_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
                source_url = source.source_url(item["path"], ref=catalogue["ref"])
                rows = adapter.parse_season(
                    payload, competition_id=item["competition_id"], season_id=item["season_id"],
                    country=item["country"], source_url=source_url, retrieved_at_utc=retrieved_at,
                    timezone_name=item.get("timezone", ""),
                )
                envelope = staging.retain(
                    provider_source_id=source.SOURCE_ID,
                    source_url=source_url,
                    retrieved_at_utc=retrieved_at,
                    competition_id=item["competition_id"],
                    season_id=item["season_id"],
                    raw_payload=raw_payload,
                    normalized_records=rows,
                )
                fixture_count = len(rows["fixtures"])
                result_count = len(rows["results"])
                team_count = len(rows["teams"])
                normalized_count = sum(len(records) for records in rows.values())
                progress["source_files_succeeded"] += 1
                progress["competitions_staged"] += 1
                progress["fixture_records_observed"] += fixture_count
                progress["result_records_observed"] += result_count
                progress["team_records_observed"] += team_count
                progress["records_observed"] += normalized_count
                progress["raw_bytes_observed"] += len(raw_payload)
                progress["payloads"].append({
                    "path": item["path"],
                    "payload_sha256": envelope["payload_sha256"],
                    "bytes": len(raw_payload),
                    "fixtures": fixture_count,
                    "results": result_count,
                    "teams": team_count,
                })
                staged += 1
                persist_progress()
                print(
                    f"Quarantined {item['name']} ({item['season_id']}); "
                    f"payload_sha256={envelope['payload_sha256']}; canonical_ingestion=false"
                )
        except Exception as error:
            if progress["source_files_attempted"] > (
                progress["source_files_succeeded"] + progress["source_files_failed"]
            ):
                progress["source_files_failed"] += 1
                progress["errors"].append({
                    "path": current_source_path,
                    "error_type": type(error).__name__,
                    "message": str(error),
                })
            progress["status"] = "FAILED"
            progress["finished_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            progress["errors"].append({
                "error_type": type(error).__name__,
                "message": str(error),
            })
            persist_progress()
            raise

        progress["status"] = "SUCCEEDED"
        progress["finished_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        persist_progress()
        print(json.dumps({
            "source_id": "openfootball",
            "provider_source_id": source.SOURCE_ID,
            "decision": "OBSERVATIONS_STAGED_ONLY",
            "competitions_staged": staged,
            "progress_report": str(progress_path),
            "staging_dir": str(Path(args.data_dir)),
            "canonical_ingestion": False,
        }, sort_keys=True))
    elif args.command == "promote-staged-openfootball":
        from .csv_store import CsvStore
        from .promotion import PromotionError, promote_staged_observations

        staging_root = Path(args.staging_dir)
        envelopes = []
        for observation_path in sorted((staging_root / "observations").glob("*.json")):
            envelopes.append(json.loads(observation_path.read_text(encoding="utf-8")))
        try:
            report = promote_staged_observations(
                envelopes,
                CsvStore(args.data_dir),
                staging_root=staging_root,
                datasets=[
                    item.strip() for item in args.datasets.split(",") if item.strip()
                ] or None,
                reuse_existing_entities=args.reuse_existing_entities,
            )
        except (PromotionError, OSError, ValueError) as error:
            print(json.dumps({
                "decision": "PROMOTION_BLOCKED",
                "error": str(error),
                "canonical_writes": 0,
                "staged_observations": len(envelopes),
            }, sort_keys=True))
            raise SystemExit(2) from error
        print(json.dumps(report, sort_keys=True))
    elif args.command == "collect-openfootball-text":
        from .source_control import (
            SourceControlError,
            require_source_operation,
            source_permission_snapshot,
        )

        try:
            require_source_operation("openfootball_football_txt", "quarantine_collection")
        except (SourceControlError, KeyError) as error:
            print(json.dumps({
                "source_id": "openfootball_football_txt",
                "status": getattr(error, "status", "SOURCE_OPERATION_BLOCKED"),
                "provider_requests_attempted": 0,
                "decision": "SKIPPED_OR_BLOCKED",
                "source_permissions": source_permission_snapshot("openfootball_football_txt"),
            }))
            raise SystemExit(2) from error

        import hashlib
        from datetime import date, datetime, timezone

        from .adapters.openfootball_text import OpenFootballTextAdapter
        from .adapters.openfootball_text_git import OpenFootballTextGitSource
        from .csv_store import CsvStore
        from .football_txt_catalogue import load_text_competitions

        catalogue = load_text_competitions(args.config)
        source = OpenFootballTextGitSource(args.cache_dir)
        store = CsvStore(args.data_dir)
        adapter = OpenFootballTextAdapter()
        report = {
            "source_family_id": catalogue["source_family_id"],
            "source_id": catalogue["source_id"],
            "source_permissions": source_permission_snapshot("openfootball_football_txt"),
            "collection_started_at_utc": datetime.now(timezone.utc).isoformat(),
            "qualification_status": "candidate_quarantine",
            "competitions": [],
        }
        for item in catalogue["competitions"]:
            retrieved_at = source.retrieved_at_utc()
            text_payload = source.fetch_text_file(
                item["repository"], item["path"], ref=catalogue["ref"]
            )
            payload_sha256 = hashlib.sha256(text_payload.encode("utf-8")).hexdigest()
            raw_dir = Path(args.data_dir) / "raw"
            raw_dir.mkdir(parents=True, exist_ok=True)
            raw_name = (
                f"{item['competition_id']}_{item['season_id'].replace(':', '_')}_"
                f"{payload_sha256[:12]}.txt"
            )
            raw_path = raw_dir / raw_name
            raw_path.write_text(text_payload, encoding="utf-8")
            rows = adapter.parse_season(
                text_payload,
                competition_id=item["competition_id"],
                competition_name=item["name"],
                country=item["country"],
                season_id=item["season_id"],
                season_start_year=item["season_start_year"],
                source_url=source.source_url(
                    item["repository"], item["path"], ref=catalogue["ref"]
                ),
                retrieved_at_utc=retrieved_at,
            )
            keys = {
                "competitions": ("competition_id",),
                "seasons": ("season_id",),
                "teams": ("team_id",),
                "fixtures": ("fixture_id",),
                "results": ("fixture_id",),
            }
            written = {}
            for dataset, records in rows.items():
                written[dataset] = store.upsert(dataset, records, keys[dataset])
            source_file_modified = source.file_last_commit_at(
                item["repository"], item["path"], ref=catalogue["ref"]
            )
            source_file_modified_dt = datetime.fromisoformat(source_file_modified).astimezone(timezone.utc)
            source_file_modified_utc = source_file_modified_dt.isoformat(timespec="seconds").replace("+00:00", "Z")
            source_age_days = (datetime.now(timezone.utc) - source_file_modified_dt).days
            fixture_dates = [row["kickoff_date"] for row in rows["fixtures"]]
            fixture_date_by_id = {
                row["fixture_id"]: row["kickoff_date"] for row in rows["fixtures"]
            }
            result_dates = [
                fixture_date_by_id[row["fixture_id"]]
                for row in rows["results"]
                if row["fixture_id"] in fixture_date_by_id
            ]
            latest_result_date = max(result_dates) if result_dates else ""
            latest_result_age_days = (
                (datetime.now(timezone.utc).date() - date.fromisoformat(latest_result_date)).days
                if latest_result_date else None
            )
            fixture_schedule_freshness_status = (
                "fresh"
                if source_age_days <= catalogue["freshness_max_age_days"]
                else "stale"
            )
            results_freshness_status = (
                "fresh"
                if latest_result_age_days is not None
                and latest_result_age_days <= catalogue["freshness_max_age_days"]
                else "stale" if latest_result_age_days is not None else "no_results"
            )
            freshness_status = (
                "fresh"
                if fixture_schedule_freshness_status == "fresh"
                and results_freshness_status == "fresh"
                else "stale"
            )
            report["competitions"].append({
                "competition_id": item["competition_id"],
                "season_id": item["season_id"],
                "repository": item["repository"],
                "path": item["path"],
                "licence": item["licence"],
                "source_commit": source.commit_sha(item["repository"]),
                "source_file_last_modified_at_utc": source_file_modified_utc,
                "source_age_days": source_age_days,
                "freshness_max_age_days": catalogue["freshness_max_age_days"],
                "freshness_status": freshness_status,
                "fixture_schedule_freshness_status": fixture_schedule_freshness_status,
                "results_freshness_status": results_freshness_status,
                "source_url": source.source_url(
                    item["repository"], item["path"], ref=catalogue["ref"]
                ),
                "payload_sha256": payload_sha256,
                "raw_file": raw_path.relative_to(Path(args.data_dir)).as_posix(),
                "retrieved_at_utc": retrieved_at,
                "rows_written": written,
                "expected_fixture_count": item["expected_match_count"],
                "fixtures_parsed": len(rows["fixtures"]),
                "fixture_count_matches_expected": (
                    len(rows["fixtures"]) == item["expected_match_count"]
                ),
                "fixture_date_start": min(fixture_dates) if fixture_dates else "",
                "fixture_date_end": max(fixture_dates) if fixture_dates else "",
                "results_parsed": len(rows["results"]),
                "result_date_start": min(result_dates) if result_dates else "",
                "result_date_end": latest_result_date,
                "latest_result_age_days": latest_result_age_days,
                "completed_fixtures": sum(
                    row["status"] == "completed" for row in rows["fixtures"]
                ),
                "unknown_status_fixtures": sum(
                    row["status"] == "unknown" for row in rows["fixtures"]
                ),
                "future_kickoff_candidates": sum(
                    row["status"] == "unknown"
                    and row["kickoff_date"] > datetime.now(timezone.utc).date().isoformat()
                    for row in rows["fixtures"]
                ),
                "qualification_status": "candidate_quarantine",
            })
            print(
                f"Candidate collected: {item['name']} "
                f"fixtures={len(rows['fixtures'])} results={len(rows['results'])}"
            )
        report["collection_finished_at_utc"] = datetime.now(timezone.utc).isoformat()
        report_path = Path(args.data_dir) / "openfootball_text_collection_report.json"
        report_path.write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        print(json.dumps({
            "competitions": len(report["competitions"]),
            "fixtures": sum(row["fixtures_parsed"] for row in report["competitions"]),
            "results": sum(row["results_parsed"] for row in report["competitions"]),
            "report": str(report_path),
            "qualification_status": report["qualification_status"],
        }, sort_keys=True))
    elif args.command == "reconcile-fixture-status":
        from .csv_store import CsvStore
        from .fixture_status_reconciliation import reconcile_fixture_statuses

        store = CsvStore(args.data_dir)
        report = reconcile_fixture_statuses(store.read("fixtures"), store.read("results"))
        if report["changes"]:
            store.write_many_atomic({"fixtures": report["fixtures"]})
        output = Path(args.output)
        output.mkdir(parents=True, exist_ok=True)
        report_path = output / "fixture_status_reconciliation.json"
        report_path.write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        print(json.dumps({**report["summary"], "report": str(report_path)}, sort_keys=True))
    elif args.command == "merge-completion-snapshot":
        from .completion_snapshot_merge import merge_completion_snapshot

        report = merge_completion_snapshot(
            args.data_dir, args.snapshot_dir, output_dir=args.output
        )
        print(json.dumps(report["summary"], sort_keys=True))
    elif args.command == "backfill-kickoff-time":
        from .csv_store import CsvStore
        from .kickoff_time_backfill import backfill_kickoff_times, write_backfill_report

        store = CsvStore(args.data_dir)
        report = backfill_kickoff_times(
            store,
            dry_run=args.dry_run,
            adjudicate_date_conflicts=args.adjudicate_date_conflicts,
            allow_single_provider_date_correction=args.allow_single_provider_date_correction,
        )
        report_path = write_backfill_report(report, args.output)
        print(json.dumps({**report["summary"], "report": str(report_path)}, sort_keys=True))
    elif args.command == "backfill-venue":
        from .csv_store import CsvStore
        from .venue_backfill import backfill_official_venues, write_venue_backfill_report

        store = CsvStore(args.data_dir)
        report = backfill_official_venues(store, dry_run=args.dry_run)
        report_path = write_venue_backfill_report(report, args.output)
        print(json.dumps({**report["summary"], "report": str(report_path)}, sort_keys=True))
    elif args.command == "reconcile-kickoff-readiness":
        from .kickoff_reconciliation import (
            reconcile_kickoff_files,
            write_kickoff_reconciliation,
        )

        report = reconcile_kickoff_files(args.backfill, args.readiness)
        report_path = write_kickoff_reconciliation(report, args.output)
        print(json.dumps({**report["counts"], "status": report["status"], "report": str(report_path)}, sort_keys=True))
    elif args.command == "kickoff-recovery-queue":
        from .csv_store import CsvStore
        from .kickoff_recovery_queue import (
            build_kickoff_recovery_queue,
            write_kickoff_recovery_queue,
        )

        store = CsvStore(args.data_dir)
        report = build_kickoff_recovery_queue(
            store,
            json.loads(Path(args.backfill).read_text(encoding="utf-8"))
            if Path(args.backfill).is_file()
            else {},
            json.loads(Path(args.readiness).read_text(encoding="utf-8"))
            if Path(args.readiness).is_file()
            else {},
        )
        report_path = write_kickoff_recovery_queue(report, args.output)
        print(json.dumps({**report["summary"], "report": str(report_path)}, sort_keys=True))
    elif args.command == "derive-performance":
        from .csv_store import CsvStore
        catalogue = _load_catalogue()
        store = CsvStore(args.data_dir)
        derived = _derive_performance(store, catalogue)
        print("Derived CSV row counts: " + ", ".join(f"{name}={len(rows)}" for name, rows in sorted(derived.items())))
        _write_audit(store, catalogue, args.data_dir)
    elif args.command == "coverage-report":
        from .coverage import build_current_season_coverage
        from .csv_store import CsvStore

        report = build_current_season_coverage(
            CsvStore(args.data_dir),
            current_season=args.season,
            freshness_days=args.freshness_days,
        )
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        print(json.dumps({
            "report": str(output_path),
            "summary": report["summary"],
        }, sort_keys=True))
    elif args.command == "target-coverage-report":
        from .coverage import build_current_season_coverage
        from .csv_store import CsvStore
        from .target_coverage import build_target_coverage_report

        observed = build_current_season_coverage(
            CsvStore(args.data_dir),
            current_season=args.season,
            freshness_days=args.freshness_days,
        )
        report = build_target_coverage_report(observed)
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        print(json.dumps({
            "report": str(output_path),
            "summary": report["summary"],
        }, sort_keys=True))
    elif args.command == "ande-market-readiness":
        from .csv_store import CsvStore
        from .readiness.model_requirements import (
            build_market_readiness_report,
            load_market_requirements,
        )

        requirements = load_market_requirements(args.contract)
        report = build_market_readiness_report(
            CsvStore(args.data_dir),
            requirements,
            current_season=args.season,
            generated_at_utc=args.generated_at,
            freshness_hours=args.freshness_hours,
        )
        _write_json_report(args.output, report)
    elif args.command == "ande-field-coverage":
        from .csv_store import CsvStore
        from .field_coverage import build_field_coverage_report

        fields = None
        if args.field:
            fields = []
            for item in args.field:
                dataset, _, field = item.partition(".")
                if not dataset or not field:
                    raise SystemExit(
                        f"Invalid --field value: {item!r}; expected dataset.field"
                    )
                fields.append((dataset, field))
        report = build_field_coverage_report(
            CsvStore(args.data_dir),
            current_season=args.season,
            generated_at_utc=args.generated_at,
            cutoff_hours=args.cutoff_hours,
            fields=fields,
            as_of_utc=args.as_of,
        )
        _write_json_report(args.output, report)
    elif args.command == "run-report":
        from datetime import datetime, timezone

        from . import __version__
        from .run_reporting import build_run_report, write_run_report

        controls_path = Path("config/source_controls.json")
        controls = json.loads(controls_path.read_text(encoding="utf-8"))
        openfootball_enabled = os.environ.get("OPENFOOTBALL_ENABLED", "true").lower() == "true"

        def step_state(enabled: bool, outcome: str) -> str:
            return outcome.lower() if enabled else "skipped"

        openfootball_progress_path = Path(args.data_dir) / "openfootball_collection_progress.json"
        try:
            openfootball_metrics = (
                json.loads(openfootball_progress_path.read_text(encoding="utf-8"))
                if openfootball_enabled and os.environ.get("OPENFOOTBALL_OUTCOME", "unknown").lower() == "success"
                else {}
            )
        except (FileNotFoundError, json.JSONDecodeError):
            openfootball_metrics = {}

        steps = [
            {
                "step_id": "openfootball_collection",
                "status": step_state(openfootball_enabled, os.environ.get("OPENFOOTBALL_OUTCOME", "unknown")),
                "source_id": "openfootball",
                "operation": "collection",
                "source_files_attempted": openfootball_metrics.get("source_files_attempted"),
                "source_files_succeeded": openfootball_metrics.get("source_files_succeeded"),
                "source_files_failed": openfootball_metrics.get("source_files_failed"),
                "fixture_records_observed": openfootball_metrics.get("fixture_records_observed"),
                "result_records_observed": openfootball_metrics.get("result_records_observed"),
                "team_records_observed": openfootball_metrics.get("team_records_observed"),
                "records_observed": openfootball_metrics.get("records_observed"),
                "raw_bytes_observed": openfootball_metrics.get("raw_bytes_observed"),
            },
            {
                "step_id": "openfootball_canonical_promotion",
                "status": step_state(
                    openfootball_enabled,
                    os.environ.get("OPENFOOTBALL_PROMOTION_OUTCOME", "unknown"),
                ),
                "source_id": "openfootball",
                "operation": "canonical_ingestion",
            },
            {
                "step_id": "current_season_coverage",
                "status": os.environ.get("COVERAGE_OUTCOME", "unknown").lower(),
                "source_id": None,
                "operation": "reporting",
            },
        ]
        metadata = {
            "run_id": os.environ.get("GITHUB_RUN_ID", "local"),
            "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT", "1"),
            "workflow": os.environ.get("GITHUB_WORKFLOW", "local"),
            "event": os.environ.get("GITHUB_EVENT_NAME", "local"),
            "commit_sha": os.environ.get("GITHUB_SHA", "unknown"),
            "ref": os.environ.get("GITHUB_REF", "unknown"),
            "started_at_utc": os.environ.get("RUN_STARTED_AT_UTC"),
            "finished_at_utc": datetime.now(timezone.utc).isoformat(),
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "job_status": os.environ.get("JOB_STATUS", "unknown"),
            "parser_version": __version__,
        }
        evidence = ["current_season_coverage.json"]
        if openfootball_enabled:
            evidence.append("openfootball_collection_progress.json")
            if os.environ.get("OPENFOOTBALL_OUTCOME", "unknown").lower() == "success":
                evidence.append("openfootball_fixture_change_report.json")
            if os.environ.get("OPENFOOTBALL_PROMOTION_OUTCOME", "unknown").lower() == "success":
                evidence.extend([
                    "openfootball_promotion_report.json",
                    "fixtures.csv",
                    "teams.csv",
                    "results.csv",
                    "match_statistics.csv",
                ])
        report = build_run_report(
            metadata=metadata,
            source_controls=controls,
            step_outcomes=steps,
            evidence_paths=evidence,
            root=args.data_dir,
        )
        json_path, markdown_path = write_run_report(report, args.output_dir)
        print(json.dumps({
            "status": report["status"],
            "json_report": str(json_path),
            "markdown_report": str(markdown_path),
            "summary": report["summary"],
        }, indent=2, sort_keys=True))
        print(markdown_path.read_text(encoding="utf-8"))
        if report["status"] in {"FAILED", "CANCELLED", "INCOMPLETE"}:
            raise SystemExit(1)
    elif args.command == "schedule-diff":
        from .schedule_freshness import compare_schedule_files

        try:
            report = compare_schedule_files(
                args.previous_snapshot,
                args.current_snapshot,
                requested_date_utc=args.requested_date_utc,
                previous_captured_at_utc=args.previous_captured_at_utc,
                current_captured_at_utc=args.current_captured_at_utc,
            )
        except (OSError, ValueError, json.JSONDecodeError) as error:
            print(json.dumps({
                "decision": "SCHEDULE_DIFF_FAILED",
                "error": str(error),
                "provider_requests_attempted": 0,
            }, indent=2))
            raise SystemExit(2) from error

        if args.output:
            output_path = Path(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                json.dumps(report, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
        print(json.dumps(report, indent=2, sort_keys=True))
    elif args.command == "completion-queue":
        from .completion_queue import build_completion_queue, write_completion_queue
        from .csv_store import CsvStore

        store = CsvStore(args.data_dir)
        observation_paths = []
        for entry in args.observation_dir:
            if "=" in entry:
                source_id, path = entry.split("=", 1)
                observation_paths.append((source_id, path))
            else:
                observation_paths.append(entry)
        queue = build_completion_queue(
            store,
            current_season=args.season,
            observation_paths=observation_paths,
            team_alias_path=args.team_alias_path,
        )
        path = write_completion_queue(queue, args.output)
        print(json.dumps({
            "status": "QUEUE_WRITTEN",
            "queue": str(path),
            "queue_sha256": queue["queue_sha256"],
            "summary": queue["summary"],
        }, indent=2, sort_keys=True))
    elif args.command == "bootstrap-official-fixtures":
        from .csv_store import CsvStore
        from .official_fixture_bootstrap import (
            build_official_fixture_bootstrap,
            write_bootstrap_report,
        )

        report = build_official_fixture_bootstrap(
            CsvStore(args.data_dir),
            profile_path=args.profiles,
            source_ids=args.source_id,
            competition_ids=args.competition_id,
            apply=args.apply,
        )
        json_path, markdown_path = write_bootstrap_report(report, args.output_dir)
        print(json.dumps({
            "status": "APPLIED" if args.apply else "DRY_RUN",
            "report": str(json_path),
            "markdown": str(markdown_path),
            "summary": report["summary"],
        }, indent=2, sort_keys=True))
    elif args.command == "discover-evidence":
        from .evidence_discovery import discover_queue_paths

        result = discover_queue_paths(
            args.queue,
            sources_path=args.sources,
            output_dir=args.output,
            evidence_dir=args.evidence_dir,
            max_items=args.max_items,
            max_passages_per_page=args.max_passages_per_page,
        )
        print(json.dumps({
            "status": "EVIDENCE_DISCOVERED",
            "queue": result["discovery"].get("output_path"),
            "queue_sha256": result["queue_sha256"],
            "summary": result["discovery"]["summary"],
        }, indent=2, sort_keys=True))
    elif args.command == "completion-validate":
        from .completion_candidates import (
            append_candidates, build_candidate_record, write_candidate_artifact,
        )
        from .completion_evidence import (
            ValidationResult,
            resolve_adjudication_sources,
            validate_candidate,
        )
        from .csv_store import CsvStore

        if not args.queue:
            print(json.dumps({
                "status": "INVALID_INPUT",
                "error": "--queue is required so every candidate is bound to a queued item",
            }))
            raise SystemExit(2)
        payload = json.loads(Path(args.candidates).read_text(encoding="utf-8"))
        items = payload.get("candidates") if isinstance(payload, dict) else payload
        if not isinstance(items, list):
            print(json.dumps({
                "status": "INVALID_INPUT",
                "error": "candidates file must be a list or contain a candidates list",
            }))
            raise SystemExit(2)
        queue = json.loads(Path(args.queue).read_text(encoding="utf-8"))
        queue_index: dict[tuple[str, str, str], dict] = {}
        conflicts: set[tuple[str, str, str]] = set()
        for queue_item in queue.get("items", []) or []:
            if not isinstance(queue_item, dict):
                continue
            identity = (
                str(queue_item.get("dataset") or ""),
                str(queue_item.get("entity_key") or ""),
                str(queue_item.get("field_name") or ""),
            )
            queue_index.setdefault(identity, queue_item)
            if queue_item.get("state") == "CONFLICTING":
                conflicts.add(identity)

        records = []
        for raw in items:
            if not isinstance(raw, dict):
                result = ValidationResult("REJECT", ("candidate is not an object",))
                records.append(build_candidate_record({}, {}, result))
                continue
            identity = (
                str(raw.get("dataset") or ""),
                str(raw.get("entity_key") or ""),
                str(raw.get("field_name") or ""),
            )
            queue_item = queue_index.get(identity)
            if queue_item is None:
                result = ValidationResult(
                    "REJECT", ("candidate identity is not in the completion queue",),
                )
                records.append(build_candidate_record(raw, raw, result))
                continue
            raw = resolve_adjudication_sources(raw, queue_item)
            result = validate_candidate(
                raw, contradicts_observation=identity in conflicts,
            )
            records.append(build_candidate_record(queue_item, raw, result))

        path = write_candidate_artifact(records, args.output)
        overlay_rows = append_candidates(CsvStore(args.output), records)
        outcomes: dict[str, int] = {}
        for record in records:
            outcome = record["validator_outcome"]
            outcomes[outcome] = outcomes.get(outcome, 0) + 1
        print(json.dumps({
            "status": "CANDIDATES_VALIDATED",
            "artifact": str(path),
            "candidate_count": len(records),
            "overlay_rows": overlay_rows,
            "outcomes": dict(sorted(outcomes.items())),
        }, indent=2, sort_keys=True))
    elif args.command == "csv-export":
        from .csv_exchange.package import export_batch

        queue = json.loads(Path(args.queue).read_text(encoding="utf-8"))
        result = export_batch(
            queue,
            args.output,
            batch_id=args.batch_id,
            competition_id=args.competition,
            season_id=args.season,
            max_items=args.max_items,
        )
        print(json.dumps({
            "status": result["status"],
            "batch_id": result["batch_id"],
            "package": result["package"],
            "rows": result["rows"],
            "evidence_rows": result["evidence_rows"],
        }, indent=2, sort_keys=True))
    elif args.command == "csv-import":
        from .csv_exchange.submission import import_submission
        from .csv_store import CsvStore

        result = import_submission(args.package, CsvStore(args.output), output_dir=args.output)
        print(json.dumps(result, indent=2, sort_keys=True))
    elif args.command == "espn-rosters":
        from .csv_store import CsvStore
        from .espn_rosters import merge_players, parse_espn_roster

        payload = json.loads(Path(args.payload).read_text(encoding="utf-8"))
        rows = parse_espn_roster(
            payload,
            canonical_team_id=args.team_id,
            season_id=args.season,
            source_url=args.source_url,
            retrieved_at_utc=args.retrieved_at_utc,
            strict=args.strict,
        )
        store = CsvStore(args.output)
        merged = merge_players(store.read("players"), rows)
        written = store.write("players", merged)
        print(json.dumps({
            "status": "PLAYERS_WRITTEN",
            "dataset": "players",
            "parsed": len(rows),
            "written": written,
            "team_id": args.team_id,
            "season_id": args.season,
        }, indent=2, sort_keys=True))
    elif args.command == "espn-availability":
        from .csv_store import CsvStore
        from .espn_rosters import canonical_player_map
        from .espn_team_sheets import (
            extract_starting_xis,
            merge_availability,
            write_availability_csv,
        )

        summary = json.loads(Path(args.summary).read_text(encoding="utf-8"))
        registry = json.loads(Path(args.team_registry).read_text(encoding="utf-8"))
        players = CsvStore(args.data_dir).read("players")
        rows = extract_starting_xis(
            summary,
            registry,
            fixture_id=args.fixture_id,
            retrieved_at_utc=args.retrieved_at_utc,
            source_url=args.source_url,
            player_registry=canonical_player_map(players),
        )
        store = CsvStore(args.output)
        merged = merge_availability(store.read("availability"), rows)
        path = write_availability_csv(merged, Path(args.output) / "availability.csv")
        print(json.dumps({
            "status": "AVAILABILITY_WRITTEN",
            "dataset": "availability",
            "parsed": len(rows),
            "written": len(merged),
            "path": str(path),
            "fixture_id": args.fixture_id,
        }, indent=2, sort_keys=True))
    elif args.command == "chatgpt-data":
        from .chatgpt_data_contract import ContractError
        from .chatgpt_data_interface import ChatGptDataError, ChatGptDataInterface

        interface = ChatGptDataInterface(args.data_dir)
        try:
            if args.chatgpt_data_command == "serve":
                from .chatgpt_data_api import serve

                interface.authenticate(os.getenv("OPENFOOTY_CHATGPT_DATA_TOKEN"))
                serve(interface, host=args.host, port=args.port)
                return 0
            interface.authenticate(os.getenv("OPENFOOTY_CHATGPT_DATA_TOKEN"))
            if args.chatgpt_data_command == "read":
                result = interface.read(
                    args.dataset,
                    filters=json.loads(args.filters),
                    as_of_utc=args.as_of_utc,
                    limit=args.limit,
                    offset=args.offset,
                )
            elif args.chatgpt_data_command == "missing":
                result = interface.missing(
                    competition_id=args.competition_id,
                    season_id=args.season_id,
                )
            elif args.chatgpt_data_command == "verify":
                result = interface.verify(args.batch_id)
            else:
                envelope = json.loads(Path(args.file).read_text(encoding="utf-8"))
                result = (
                    interface.reconcile(envelope)
                    if args.chatgpt_data_command == "reconcile"
                    else interface.submit(envelope)
                )
            print(json.dumps(result, indent=2, sort_keys=True))
        except PermissionError:
            print(json.dumps({"error": {"code": "UNAUTHORIZED", "message": "Set OPENFOOTY_CHATGPT_DATA_TOKEN."}}))
            return 2
        except (ChatGptDataError, ContractError) as error:
            print(json.dumps({"error": {"code": error.code, "message": str(error)}}))
            return 2
    elif args.command == "ande-source-plan":
        from .research_source_registry import (
            ResearchRequest,
            load_coverage,
            load_gaps,
            load_source_registry,
            plan_research,
        )

        plan = plan_research(
            ResearchRequest(
                field_name=args.field,
                competition_id=args.competition,
                season_id=args.season,
                perimeter=args.perimeter,
                entity_key=args.entity,
                evidence_standard=args.evidence_standard,
                prediction_cutoff=args.cutoff,
            ),
            registry=load_source_registry(),
            coverage=load_coverage(),
            gaps=load_gaps(),
        )
        payload = plan.to_dict()
        text = json.dumps(payload, indent=2, sort_keys=True)
        if args.output:
            target = Path(args.output)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text + "\n", encoding="utf-8")
        print(text)
    elif args.command == "completion-report":
        from .completion_report import (
            build_completion_report, write_completion_report,
            write_completion_report_markdown,
        )

        if not args.queue or not args.candidates:
            print(json.dumps({
                "status": "INVALID_INPUT",
                "error": "--queue and --candidates are required",
            }))
            raise SystemExit(2)
        queue = json.loads(Path(args.queue).read_text(encoding="utf-8"))
        candidate_payload = json.loads(Path(args.candidates).read_text(encoding="utf-8"))
        candidates = (
            candidate_payload.get("candidates", [])
            if isinstance(candidate_payload, dict) else candidate_payload
        )
        report = build_completion_report(
            queue,
            candidates,
            investigated_items=args.investigated_items,
        )
        path = write_completion_report(report, args.output)
        markdown_path = write_completion_report_markdown(report, args.output)
        print(json.dumps({
            "status": "REPORT_WRITTEN",
            "report": str(path),
            "markdown": str(markdown_path),
            "summary": report["summary"],
        }, indent=2, sort_keys=True))
    elif args.command == "provider-state":
        from .provider_state import ProviderStateStore

        store = ProviderStateStore(args.state_path)
        if args.provider:
            print(json.dumps({
                "provider": args.provider,
                "current": store.current(args.provider),
                "available": store.is_available(args.provider)[0],
            }, indent=2, sort_keys=True))
        else:
            print(json.dumps(store.summary(), indent=2, sort_keys=True))
    elif args.command == "provider-candidates":
        from .provider_candidates import candidate_summary, load_provider_candidates

        payload = load_provider_candidates(args.path)
        print(json.dumps({
            "summary": candidate_summary(payload),
            "candidates": payload.get("candidates", []),
        }, indent=2, sort_keys=True))
    elif args.command == "evidence-verify":
        from .evidence_retrieval import verify_candidates, write_evidence_verification

        payload = json.loads(Path(args.candidates).read_text(encoding="utf-8"))
        candidates = payload.get("candidates", []) if isinstance(payload, dict) else payload
        if not isinstance(candidates, list):
            print(json.dumps({
                "status": "INVALID_INPUT",
                "error": "candidates file must be a list or contain a candidates list",
            }))
            raise SystemExit(2)
        verifications = verify_candidates(
            candidates, args.output, timeout=args.timeout, max_bytes=args.max_bytes,
        )
        path = write_evidence_verification(candidates, verifications, args.output)
        counts: dict[str, int] = {}
        for verification in verifications:
            status = str(verification.get("status") or "UNKNOWN")
            counts[status] = counts.get(status, 0) + 1
        print(json.dumps({
            "status": "EVIDENCE_VERIFIED",
            "artifact": str(path),
            "count": len(verifications),
            "outcomes": dict(sorted(counts.items())),
        }, indent=2, sort_keys=True))
    elif args.command == "promotion-decide":
        from .completion_promotion import record_promotion_decision
        from .completion_promotion_controller import evaluate_completion_promotion

        candidate = json.loads(Path(args.candidate).read_text(encoding="utf-8"))
        verification = None
        if args.evidence_verification:
            verification = json.loads(Path(args.evidence_verification).read_text(encoding="utf-8"))
            if isinstance(verification, dict) and "verifications" in verification:
                rows = verification.get("verifications") or []
                match = next(
                    (
                        row for row in rows
                        if str(row.get("candidate_id") or "") == str(candidate.get("candidate_id") or "")
                        and str(row.get("entity_key") or "") == str(candidate.get("entity_key") or "")
                        and str(row.get("field_name") or "") == str(candidate.get("field_name") or "")
                    ),
                    None,
                )
                verification = (match or {}).get("verification")
        decision = evaluate_completion_promotion(
            candidate,
            cutoff_utc=args.cutoff_utc,
            evidence_verification=verification,
            corroboration_count=args.corroboration_count,
        )
        path = record_promotion_decision(decision, args.output)
        print(json.dumps({
            "status": "DECISION_WRITTEN",
            "artifact": str(path),
            "decision": decision,
        }, indent=2, sort_keys=True))
    elif args.command == "promotion-apply":
        from .completion_promotion_controller import apply_completion_promotion
        from .csv_store import CsvStore

        decision_payload = json.loads(Path(args.decision).read_text(encoding="utf-8"))
        decision = decision_payload.get("decision", decision_payload) if isinstance(decision_payload, dict) else {}
        candidate = json.loads(Path(args.candidate).read_text(encoding="utf-8"))
        result = apply_completion_promotion(
            decision,
            candidate,
            CsvStore(args.data_dir),
            promotion_dir=args.promotion_dir,
            expected_previous=args.expected_previous,
        )
        print(json.dumps(result, indent=2, sort_keys=True))
    elif args.command == "promotion-run":
        from .completion_promotion_controller import run_completion_promotions
        from .csv_store import CsvStore

        payload = json.loads(Path(args.candidates).read_text(encoding="utf-8"))
        candidates = payload.get("candidates", payload) if isinstance(payload, dict) else payload
        verification = (
            json.loads(Path(args.evidence_verification).read_text(encoding="utf-8"))
            if args.evidence_verification else None
        )
        queue = (
            json.loads(Path(args.queue).read_text(encoding="utf-8"))
            if args.queue else None
        )
        report = run_completion_promotions(
            list(candidates or []),
            verification,
            CsvStore(args.data_dir),
            cutoff_utc=args.cutoff_utc,
            queue=queue,
            promotion_dir=args.promotion_dir,
            decision_dir=args.output,
            output_dir=args.output,
            apply=args.apply,
            max_promotions=args.max_promotions,
        )
        print(json.dumps(report, indent=2, sort_keys=True))
    elif args.command == "promotion-rollback":
        from .completion_promotion_controller import rollback_completion_promotion
        from .csv_store import CsvStore

        result = rollback_completion_promotion(args.audit, CsvStore(args.data_dir))
        print(json.dumps(result, indent=2, sort_keys=True))
    elif args.command == "fetch-football-data-history":
        from .football_data_history import fetch_football_data_history

        print(json.dumps(
            fetch_football_data_history(
                args.output, days=args.days, days_ahead=args.days_ahead
            ),
            sort_keys=True,
        ))
    elif args.command == "recovery-diagnostics":
        from .csv_store import CsvStore
        from .fixture_status_reconciliation import reconcile_lifecycle_statuses
        from .kickoff_clock_recovery import recover_kickoff_clocks
        from .past_fixture_reconciliation import reconcile_past_fixtures
        from .prediction_readiness_diagnostics import (
            diagnose_prediction_readiness,
            history_feature_counts,
        )

        output = Path(args.output)
        try:
            store = CsvStore(args.data_dir)
            fixtures = store.read("fixtures")
            results = store.read("results")
            publication_states, lifecycle_observations, mapping = _recovery_observations(
                store, fixtures
            )
            clock = recover_kickoff_clocks(
                fixtures, publication_states=publication_states
            )
            past = reconcile_past_fixtures(fixtures, results)
            lifecycle = reconcile_lifecycle_statuses(
                fixtures, lifecycle_observations, results
            )
            readiness = diagnose_prediction_readiness(
                fixtures,
                history_features=history_feature_counts(fixtures, results),
                require_history=True,
                provenance_rows=store.read("fixture_field_provenance"),
                require_venue=args.require_venue,
            )
            payloads = {
                "kickoff_clock_recovery.json": clock,
                "past_fixture_reconciliation.json": past,
                "fixture_status_reconciliation.json": lifecycle,
                "prediction_readiness_diagnostics.json": readiness,
            }
            output.mkdir(parents=True, exist_ok=True)
            for name, payload in payloads.items():
                (output / name).write_text(
                    json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
                )
            print(json.dumps({
                "kickoff": clock["summary"],
                "past": past["summary"],
                "lifecycle": lifecycle["summary"],
                "readiness": readiness["summary"],
                "observation_mapping": mapping,
            }, sort_keys=True))
        except Exception as error:
            output.mkdir(parents=True, exist_ok=True)
            failure = {
                "schema_version": "recovery-diagnostics-failure-v1",
                "status": "FAILED",
                "error_type": type(error).__name__,
                "error": str(error),
                "data_dir": str(args.data_dir),
            }
            (output / "recovery_diagnostics_failure.json").write_text(
                json.dumps(failure, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            print(json.dumps(failure, sort_keys=True))
            sys.exit(1)
    elif args.command == "identity-review":
        from .completion_queue import load_team_aliases
        from .csv_store import CsvStore
        from .identity_review import build_identity_review

        output = Path(args.output)
        try:
            store = CsvStore(args.data_dir)
            report = build_identity_review(
                store.read("fixtures"),
                store.read("teams"),
                _unmatched_observations(store, store.read("fixtures")),
                aliases=load_team_aliases(),
                team_crosswalk=_load_crosswalk(args.team_crosswalk, "team"),
                event_crosswalk=_load_crosswalk(args.event_crosswalk, "event"),
            )
            output.mkdir(parents=True, exist_ok=True)
            (output / "identity_review.json").write_text(
                json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            packets = {
                "schema_version": "identity-review-packets-v1",
                "generated_at_utc": report["generated_at_utc"],
                "summary": report["summary"],
                "packets": report["packets"],
                "published_time_packets": report["published_time_packets"],
            }
            (output / "identity_review_packets.json").write_text(
                json.dumps(packets, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            print(json.dumps(report["summary"], sort_keys=True))
        except Exception as error:
            output.mkdir(parents=True, exist_ok=True)
            failure = {
                "schema_version": "identity-review-failure-v1",
                "status": "FAILED",
                "error_type": type(error).__name__,
                "error": str(error),
                "data_dir": str(args.data_dir),
            }
            (output / "identity_review_failure.json").write_text(
                json.dumps(failure, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            print(json.dumps(failure, sort_keys=True))
            sys.exit(1)
    elif args.command == "kickoff-publication-audit":
        from .completion_queue import load_team_aliases
        from .csv_store import CsvStore
        from .identity_review import build_identity_review
        from .kickoff_publication_audit import build_kickoff_publication_audit

        output = Path(args.output)
        try:
            store = CsvStore(args.data_dir)
            fixtures = store.read("fixtures")
            publication_states, _, mapping = _recovery_observations(store, fixtures)
            identity = build_identity_review(
                fixtures,
                store.read("teams"),
                _unmatched_observations(store, fixtures),
                aliases=load_team_aliases(),
                team_crosswalk=_load_crosswalk(args.team_crosswalk, "team"),
                event_crosswalk=_load_crosswalk(args.event_crosswalk, "event"),
            )
            (
                covered,
                windows,
                statuses,
                authorizations,
                official_source_ids,
            ) = _official_source_context(args.config, args.data_dir)
            official_observations = [
                row
                for row in _wide_observations(store)
                if row.get("source_id") in official_source_ids
            ]
            audit = build_kickoff_publication_audit(
                fixtures,
                publication_states=publication_states,
                identity_events=identity["events"],
                observations=official_observations,
                teams=store.read("teams"),
                official_source_ids=official_source_ids,
                source_statuses=statuses,
                covered_competitions=covered,
                publication_windows=windows,
            )
            audit["observation_mapping"] = mapping
            audit["source_authorization"] = authorizations
            output.mkdir(parents=True, exist_ok=True)
            (output / "kickoff_publication_audit.json").write_text(
                json.dumps(audit, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            packets_path = output / "identity_review_packets.json"
            if packets_path.exists():
                from .identity_review import build_identity_review_queue

                packets = json.loads(packets_path.read_text(encoding="utf-8")).get("packets", [])
                queue = build_identity_review_queue(
                    packets,
                    audit,
                    fixtures=store.read("fixtures"),
                    teams=store.read("teams"),
                )
                (output / "identity_review_queue.json").write_text(
                    json.dumps(queue, indent=2, sort_keys=True) + "\n", encoding="utf-8"
                )
            print(json.dumps(audit["summary"], sort_keys=True))
        except Exception as error:
            output.mkdir(parents=True, exist_ok=True)
            failure = {
                "schema_version": "kickoff-publication-audit-failure-v1",
                "status": "FAILED",
                "error_type": type(error).__name__,
                "error": str(error),
                "data_dir": str(args.data_dir),
            }
            (output / "kickoff_publication_audit_failure.json").write_text(
                json.dumps(failure, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            print(json.dumps(failure, sort_keys=True))
            sys.exit(1)
    elif args.command == "kickoff-promotion-trace":
        from .csv_store import CsvStore
        from .kickoff_promotion_trace import build_kickoff_promotion_trace

        output = Path(args.output)
        try:
            audit_path = Path(args.audit)
            if not audit_path.exists():
                raise FileNotFoundError(f"Kickoff publication audit not found: {audit_path}")
            store = CsvStore(args.data_dir)
            report = build_kickoff_promotion_trace(
                store.read("fixtures"),
                json.loads(audit_path.read_text(encoding="utf-8")),
                observations=_wide_observations(store),
            )
            output.mkdir(parents=True, exist_ok=True)
            (output / "kickoff_promotion_trace.json").write_text(
                json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            print(json.dumps(report["summary"], sort_keys=True))
        except Exception as error:
            output.mkdir(parents=True, exist_ok=True)
            failure = {
                "schema_version": "kickoff-promotion-trace-failure-v1",
                "status": "FAILED",
                "error_type": type(error).__name__,
                "error": str(error),
            }
            (output / "kickoff_promotion_trace_failure.json").write_text(
                json.dumps(failure, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            print(json.dumps(failure, sort_keys=True))
            sys.exit(1)
    elif args.command == "kickoff-publication-watch":
        from .kickoff_publication_watcher import build_kickoff_publication_watch

        output = Path(args.output)
        try:
            audit_path = Path(args.audit)
            if not audit_path.exists():
                raise FileNotFoundError(f"Kickoff publication audit not found: {audit_path}")
            report = build_kickoff_publication_watch(
                json.loads(audit_path.read_text(encoding="utf-8"))
            )
            output.mkdir(parents=True, exist_ok=True)
            (output / "kickoff_publication_watch.json").write_text(
                json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            print(json.dumps(report["summary"], sort_keys=True))
        except Exception as error:
            output.mkdir(parents=True, exist_ok=True)
            failure = {
                "schema_version": "kickoff-publication-watch-failure-v1",
                "status": "FAILED",
                "error_type": type(error).__name__,
                "error": str(error),
            }
            (output / "kickoff_publication_watch_failure.json").write_text(
                json.dumps(failure, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            print(json.dumps(failure, sort_keys=True))
            sys.exit(1)
    elif args.command == "date-conflict-investigation":
        from .csv_store import CsvStore
        from .date_conflict_investigation import build_date_conflict_investigation

        output = Path(args.output)
        try:
            audit_path = Path(args.audit)
            if not audit_path.exists():
                raise FileNotFoundError(f"Kickoff publication audit not found: {audit_path}")
            store = CsvStore(args.data_dir)
            report = build_date_conflict_investigation(
                store.read("fixtures"),
                json.loads(audit_path.read_text(encoding="utf-8")),
                observations=_wide_observations(store),
            )
            output.mkdir(parents=True, exist_ok=True)
            (output / "date_conflict_investigation.json").write_text(
                json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            print(json.dumps(report["summary"], sort_keys=True))
        except Exception as error:
            output.mkdir(parents=True, exist_ok=True)
            failure = {
                "schema_version": "date-conflict-investigation-failure-v1",
                "status": "FAILED",
                "error_type": type(error).__name__,
                "error": str(error),
            }
            (output / "date_conflict_investigation_failure.json").write_text(
                json.dumps(failure, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            print(json.dumps(failure, sort_keys=True))
            sys.exit(1)
    elif args.command == "collect-official-schedules":
        from .csv_store import CsvStore
        from .official_schedule_collection import collect_official_schedules

        try:
            report = collect_official_schedules(
                args.config,
                CsvStore(args.data_dir),
                raw_dir=args.raw_dir,
                output_dir=args.output,
                source_ids=args.source,
                dry_run=args.dry_run,
                federation_profiles=args.federation_profiles or None,
            )
            print(json.dumps(report, sort_keys=True))
            if args.require_all_sources and (
                report["summary"]["sources_unavailable"]
                or report["summary"]["fixtures_seen"] == 0
            ):
                sys.exit(1)
        except Exception as error:
            output = Path(args.output)
            output.mkdir(parents=True, exist_ok=True)
            failure = {
                "schema_version": "official-schedule-collection-failure-v1",
                "status": "FAILED",
                "error_type": type(error).__name__,
                "error": str(error),
                "config": str(args.config),
            }
            (output / "official_schedule_collection_failure.json").write_text(
                json.dumps(failure, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            print(json.dumps(failure, sort_keys=True))
            sys.exit(1)
    elif args.command == "discover-federation-sources":
        from .federation_discovery import (
            discover_profiles,
            load_profiles,
            write_discovery_report,
        )

        profiles = load_profiles(args.profiles)
        if args.source:
            selected = {str(value) for value in args.source}
            profiles = [
                profile
                for profile in profiles
                if str(profile.get("source_id")) in selected
            ]
        report = discover_profiles(
            profiles,
            timeout=args.timeout,
            max_requests=args.max_requests,
            max_bytes=args.max_bytes,
        )
        path = write_discovery_report(report, args.output)
        print(json.dumps({**report["summary"], "report": str(path)}, sort_keys=True))
    elif args.command == "federation-schedule-qualify":
        from .adapters.official.federation import (
            load_profiles,
            qualify_federation_profiles,
        )

        output = Path(args.output)
        try:
            report = qualify_federation_profiles(
                load_profiles(args.profiles),
                raw_dir=args.raw_dir,
                output_dir=output,
                profile_ids=args.profile,
            )
            print(json.dumps(report["summary"], sort_keys=True))
        except Exception as error:
            output.mkdir(parents=True, exist_ok=True)
            failure = {
                "schema_version": "federation-source-qualification-failure-v1",
                "status": "FAILED",
                "error_type": type(error).__name__,
                "error": str(error),
                "profiles": str(args.profiles),
            }
            (output / "federation_source_qualification_failure.json").write_text(
                json.dumps(failure, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            print(json.dumps(failure, sort_keys=True))
            sys.exit(1)
    elif args.command == "official-source-discovery":
        from .official_source_discovery import discover

        output = Path(args.output)
        try:
            report = discover(
                data_dir=args.data_dir,
                targets_path=args.targets,
                official_sources_path=args.official_sources,
                candidates_path=args.candidates,
                output_dir=output,
                probe=args.probe,
                probe_timeout=args.probe_timeout,
            )
            print(json.dumps(report["summary"], sort_keys=True))
        except Exception as error:
            output.mkdir(parents=True, exist_ok=True)
            failure = {
                "schema_version": "official-source-discovery-failure-v1",
                "status": "FAILED",
                "error_type": type(error).__name__,
                "error": str(error),
                "data_dir": str(args.data_dir),
            }
            (output / "official_source_discovery_failure.json").write_text(
                json.dumps(failure, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            print(json.dumps(failure, sort_keys=True))
            sys.exit(1)
    elif args.command == "backfill-field-provenance":
        from .csv_store import CsvStore
        from .field_provenance import backfill_field_provenance

        print(json.dumps(
            backfill_field_provenance(
                CsvStore(args.data_dir),
                promotion_dir=args.promotions,
                output_dir=args.output,
                write_legacy=args.write_legacy,
            ),
            sort_keys=True,
        ))
    elif args.command == "field-lineage-audit":
        from .csv_store import CsvStore
        from .field_lineage_audit import audit_field_lineage, write_lineage_report

        report = audit_field_lineage(CsvStore(args.data_dir))
        path = write_lineage_report(report, args.output)
        print(json.dumps({
            "status": "FINDINGS" if report["summary"]["findings"] else "COMPLETE",
            "report": str(path),
            "summary": report["summary"],
        }, sort_keys=True))
        if args.fail_on_findings and report["summary"]["findings"]:
            raise SystemExit(2)
    elif args.command == "extract-football-data-observations":
        from .football_data_observations import write_football_data_observations

        path, count = write_football_data_observations(args.artifact, args.output)
        print(json.dumps({"status": "EXTRACTED", "records": count, "artifact": str(path)}))
    elif args.command == "ingest-observations":
        from .csv_store import CsvStore
        from .observation_ingestion import (
            ingest_observation_paths,
            render_ingestion_markdown,
            write_ingestion_report,
        )

        report = ingest_observation_paths(
            CsvStore(args.data_dir),
            args.input,
            source_hint=args.source_id,
            retrieved_at_utc=args.retrieved_at_utc,
            dry_run=args.dry_run,
        )
        path = write_ingestion_report(report, args.output)
        path.with_suffix(".md").write_text(
            render_ingestion_markdown(report), encoding="utf-8"
        )
        print(json.dumps({
            "status": "DRY_RUN" if args.dry_run else "INGESTED",
            "report": str(path),
            "summary": report["summary"],
        }, indent=2, sort_keys=True))
    elif args.command == "approve-espn-statistics-scope":
        from .espn_statistics_scope import build_approval, load_scope, write_approval

        scope = load_scope(
            args.scope,
            metric_registry_path=args.metric_registry,
            target_competitions_path=args.target_competitions,
        )
        approval = build_approval(
            scope,
            approver_id=args.approver,
            approved_at_utc=args.approved_at_utc or None,
        )
        path = write_approval(approval, args.approval)
        print(json.dumps({
            "status": "APPROVAL_WRITTEN",
            "approval": str(path),
            "approval_id": approval["approval_id"],
            "scope_sha256": approval["scope_sha256"],
            "pair_count": len(approval["pairs"]),
        }, indent=2, sort_keys=True))
    elif args.command == "ingest-espn-statistics":
        from .csv_store import CsvStore
        from .espn_statistics_ingestion import ingest_espn_statistics, write_report

        report = ingest_espn_statistics(
            CsvStore(args.data_dir),
            args.artifact,
            dry_run=args.dry_run,
            scope_path=args.scope,
            approval_path=args.approval,
            identity_registry_path=args.identity_registry,
            metric_registry_path=args.metric_registry,
        )
        path = write_report(report, args.output)
        print(json.dumps({
            "status": report["status"],
            "report": str(path),
            "rows_written": report["rows_written"],
            "identity_unresolved": report["identity_unresolved_count"],
            "scope_unresolved": report["scope_unresolved_count"],
            "unmatched": report["unmatched_count"],
            "ambiguous": report["ambiguous_count"],
            "conflicts": report["conflict_count"],
        }, indent=2, sort_keys=True))
    elif args.command == "ingest-pitchapi-statistics":
        from .csv_store import CsvStore
        from .pitchapi_statistics_ingestion import ingest_pitchapi_statistics, write_report

        report = ingest_pitchapi_statistics(
            CsvStore(args.data_dir), args.artifact, dry_run=args.dry_run
        )
        path = write_report(report, args.output)
        print(json.dumps({
            "status": "DRY_RUN" if args.dry_run else "INGESTED",
            "report": str(path),
            "rows_written": report["rows_written"],
            "unmatched": report["unmatched_count"],
            "ambiguous": report["ambiguous_count"],
            "conflicts": report["conflict_count"],
        }, indent=2, sort_keys=True))
    elif args.command == "ingest-cornerflick-statistics":
        from .cornerflick_statistics_ingestion import ingest_cornerflick_statistics, write_report
        from .csv_store import CsvStore

        report = ingest_cornerflick_statistics(
            CsvStore(args.data_dir), args.artifact, dry_run=args.dry_run
        )
        path = write_report(report, args.output)
        print(json.dumps({
            "status": "DRY_RUN" if args.dry_run else "INGESTED",
            "report": str(path),
            "rows_written": report["rows_written"],
            "unmatched": report["unmatched_count"],
            "ambiguous": report["ambiguous_count"],
            "conflicts": report["conflict_count"],
        }, indent=2, sort_keys=True))
    elif args.command == "collect-football-data-org":
        from .adapters.football_data_org import collect

        report = collect(
            archive_dir=args.archive_dir,
            export_path=args.export_path,
            max_requests=args.max_requests,
            config_path=args.config,
        )
        print(json.dumps(report, indent=2, sort_keys=True))
        if report.get("status") not in {"COMPLETED", "PARTIAL", "SKIPPED_SECRET_MISSING"}:
            raise SystemExit(1)
    elif args.command == "collect-statsbomb-open-data":
        from .adapters.statsbomb_open_data import collect

        report = collect(
            archive_dir=args.archive_dir,
            export_path=args.export_path,
            max_requests=args.max_requests,
            max_matches=args.max_matches,
            max_event_matches=args.max_event_matches,
            config_path=args.config,
        )
        print(json.dumps(report, indent=2, sort_keys=True))
        if report.get("status") not in {"COMPLETED", "PARTIAL"}:
            raise SystemExit(1)
    elif args.command == "collect-thesportsdb":
        from .adapters.thesportsdb import collect

        report = collect(
            archive_dir=args.archive_dir,
            export_path=args.export_path,
            max_requests=args.max_requests,
            config_path=args.config,
        )
        print(json.dumps(report, indent=2, sort_keys=True))
        if report.get("status") not in {"COMPLETED", "PARTIAL"}:
            raise SystemExit(1)
    elif args.command == "ingest-provider-fixtures":
        from .csv_store import CsvStore
        from .provider_fixture_ingestion import ingest_provider_export, write_report

        report = ingest_provider_export(
            CsvStore(args.data_dir), args.artifact, dry_run=args.dry_run
        )
        path = write_report(report, args.output)
        print(json.dumps({
            "status": "DRY_RUN" if args.dry_run else "INGESTED",
            "report": str(path),
            "rows_written": report["rows_written"],
            "unmatched": report["unmatched_count"],
            "ambiguous": report["ambiguous_count"],
            "conflicts": report["conflict_count"],
        }, sort_keys=True))
    elif args.command == "reconcile-serie-b-history":
        from .csv_store import CsvStore
        from .serie_b_history_reconciliation import (
            crosscheck_kickoff_candidates_with_espn,
            reconcile_serie_b_history,
            write_report,
        )

        report = reconcile_serie_b_history(
            CsvStore(args.data_dir),
            args.football_charts_csv,
            competition_id=args.competition_id,
            season_id=args.season_id,
            country=args.country,
            league=args.league,
            observations_dir=args.observations_dir,
        )
        if args.espn_crosscheck:
            report = crosscheck_kickoff_candidates_with_espn(
                report, cache_dir=args.espn_cache_dir
            )
        path = write_report(report, args.output)
        print(json.dumps({
            "status": "REPORT_WRITTEN",
            "report": str(path),
            "summary": report["summary"],
        }, indent=2, sort_keys=True))
    elif args.command == "repair-serie-b-identity":
        import json as _json
        from pathlib import Path as _Path
        from .serie_b_identity_repair import (
            apply_identity_repair,
            build_serie_b_identity_repair,
            write_repair_artifact,
        )

        registry_path = _Path(args.registry)
        registry = _json.loads(registry_path.read_text(encoding="utf-8"))
        result = build_serie_b_identity_repair(
            registry,
            observations_dir=args.observations_dir,
            data_dir=args.data_dir,
            now_utc=args.now_utc,
        )
        path = write_repair_artifact(result["report"], args.output)
        applied = apply_identity_repair(
            registry_path, result["registry"], output_dir=args.output
        ) if args.apply else None
        print(_json.dumps({
            "status": "APPLIED" if applied else "DRY_RUN",
            "report": str(path),
            "summary": result["report"]["summary"],
            "registry_sha256": result["report"]["registry_sha256"],
            "applied": applied,
        }, indent=2, sort_keys=True))
    elif args.command == "promote-serie-b-history":
        import json as _json
        from pathlib import Path as _Path
        from .csv_store import CsvStore
        from .serie_b_history_promotion import (
            apply_serie_b_promotion_batch,
            build_serie_b_promotion_batch,
            write_promotion_batch,
        )

        reconciliation = _json.loads(_Path(args.reconciliation).read_text(encoding="utf-8"))
        review = _json.loads(_Path(args.kickoff_review).read_text(encoding="utf-8"))
        store = CsvStore(args.data_dir)
        batch = build_serie_b_promotion_batch(
            reconciliation,
            review,
            store,
            now_utc=args.now_utc,
            cutoff_utc=args.cutoff_utc,
            espn_cache_dir=args.espn_cache_dir,
        )
        path = write_promotion_batch(batch, args.output)
        applied = apply_serie_b_promotion_batch(
            batch,
            store,
            promotion_dir=args.promotion_dir,
            decision_dir=args.decision_dir,
            output_dir=args.output,
            now_utc=args.now_utc,
            max_promotions=args.max_promotions,
        ) if args.apply else None
        print(_json.dumps({
            "status": applied["status"] if applied else "DRY_RUN",
            "batch": str(path),
            "summary": batch["summary"],
            "applied": applied,
        }, indent=2, sort_keys=True))
    elif args.command == "sos-eligibility-report":
        from .csv_store import CsvStore
        from .sos_eligibility import build_sos_eligibility_report, write_report

        report = build_sos_eligibility_report(
            CsvStore(args.data_dir),
            team_registry_path=args.team_registry,
            competition_id=args.competition,
            season_id=args.season,
            previous_season_id=args.previous_season,
            as_of_utc=args.as_of_utc,
        )
        path = write_report(report, args.output)
        print(json.dumps({
            "status": "REPORT_WRITTEN",
            "report": str(path),
            "summary": report["summary"],
        }, indent=2, sort_keys=True))
    elif args.command == "completeness-report":
        from .completeness import (
            build_field_completeness,
            render_completeness_markdown,
            write_completeness_report,
        )
        from .csv_store import CsvStore

        report = build_field_completeness(
            CsvStore(args.data_dir),
            current_season=args.season,
            freshness_days=args.freshness_days,
        )
        path = write_completeness_report(report, args.output)
        path.with_suffix(".md").write_text(
            render_completeness_markdown(report), encoding="utf-8"
        )
        print(json.dumps({
            "status": "REPORT_WRITTEN",
            "report": str(path),
            "summary": report["summary"],
        }, indent=2, sort_keys=True))
    elif args.command == "backtest-universe":
        from .backtest_universe import build_backtest_universe, write_report
        from .csv_store import CsvStore

        report = build_backtest_universe(
            CsvStore(args.data_dir),
            identity_registry_path=args.identity_registry,
            target_competitions_path=args.target_competitions,
            min_history_matches=args.min_history,
        )
        path = write_report(report, args.output)
        print(json.dumps({
            "status": report["status"],
            "report": str(path),
            "pilot": report["pilot"],
        }, indent=2, sort_keys=True))
    elif args.command == "build-backtest-corpus":
        from .backtest_corpus import (
            build_backtest_corpus,
            render_markdown,
            write_corpus,
        )

        seasons = tuple(
            item.strip() for item in args.seasons.split(",") if item.strip()
        )
        report = build_backtest_corpus(
            data_dir=args.data_dir,
            identity_registry_path=args.identity_registry,
            competition_id=args.competition,
            season_ids=seasons,
            horizon_days=args.horizon_days,
            generated_at_utc=args.generated_at_utc,
        )
        path = write_corpus(report, args.output)
        path.with_suffix(".md").write_text(
            render_markdown(report), encoding="utf-8"
        )
        print(json.dumps({
            "status": report["status"],
            "report": str(path),
            "summary": report["summary"],
            "corpus_sha256": report["corpus_sha256"],
        }, indent=2, sort_keys=True))
    elif args.command == "class-frequency-baseline":
        from .class_frequency_baseline import (
            build_class_frequency_baseline,
            render_baseline_markdown,
            write_baseline_report,
        )

        corpus = json.loads(Path(args.corpus).read_text(encoding="utf-8"))
        report = build_class_frequency_baseline(
            corpus,
            data_dir=args.data_dir,
            generated_at_utc=args.generated_at_utc,
            minimum_baseline_matches=args.minimum_baseline_matches,
        )
        path = write_baseline_report(report, args.output)
        path.with_suffix(".md").write_text(
            render_baseline_markdown(report), encoding="utf-8"
        )
        print(json.dumps({
            "status": report["status"],
            "report": str(path),
            "model_predictions": report["model_predictions"],
            "model_skill_claim": report["model_skill_claim"],
            "baselines": [
                {
                    "season_id": item["season_id"],
                    "status": item["status"],
                    "baseline_training_match_count": item["baseline_training_match_count"],
                }
                for item in report["baselines"]
            ],
        }, indent=2, sort_keys=True))
    elif args.command == "repair-results":
        from .csv_store import CsvStore
        from .result_repair import repair_results
        evidence = json.loads(Path(args.evidence).read_text(encoding="utf-8"))
        report = repair_results(
            CsvStore(args.data_dir),
            evidence,
            now_utc=args.now,
            output_dir=args.output,
        )
        print(json.dumps({
            "status": report["status"],
            "updated": len(report["updated"]),
            "inserted": len(report["inserted"]),
            "skipped": len(report["skipped"]),
            "conflicts": len(report["conflicts"]),
            "report": report["report_path"],
        }, indent=2, sort_keys=True))
    elif args.command == "build-forward-corpus":
        from .forward_corpus import (
            build_forward_corpus,
            render_forward_markdown,
            write_forward_corpus,
        )
        report = build_forward_corpus(
            data_dir=args.data_dir,
            team_registry_path=args.team_registry,
            fixture_registry_path=args.fixture_registry,
            schedule_evidence_path=args.schedule_evidence,
            now_utc=args.now,
            horizon_days=args.horizon_days,
            freshness_limit_hours=args.freshness_limit_hours,
        )
        path = write_forward_corpus(report, args.output)
        path.with_suffix(".md").write_text(
            render_forward_markdown(report), encoding="utf-8"
        )
        print(json.dumps({
            "status": report["status"],
            "run_date_utc": report["run_date_utc"],
            "fixtures_in_horizon": report["fixtures_in_horizon"],
            "ready_packages": report["ready_packages"],
            "blocked_packages": report["blocked_packages"],
            "report": str(path),
        }, indent=2, sort_keys=True))
    elif args.command == "build-forward-evidence":
        from .forward_evidence import build_forward_evidence
        competitions = (
            [item.strip() for item in args.competitions.split(",") if item.strip()]
            if args.competitions else None
        )
        summary = build_forward_evidence(
            data_dir=args.data_dir,
            team_registry_path=args.team_registry,
            history_staging_dir=args.history_staging_dir,
            now_utc=args.now,
            output_dir=args.output,
            horizon_days=args.horizon_days,
            competitions=competitions,
        )
        print(json.dumps(summary, indent=2, sort_keys=True))
    elif args.command == "readiness-report":
        from .readiness_report import (
            build_readiness_report,
            render_readiness_markdown,
            write_readiness_report,
        )
        corpus = json.loads(Path(args.corpus).read_text(encoding="utf-8"))
        forward = json.loads(Path(args.forward).read_text(encoding="utf-8"))
        report = build_readiness_report(
            corpus,
            forward,
            generated_at_utc=args.generated_at_utc,
        )
        path = write_readiness_report(report, args.output)
        path.with_suffix(".md").write_text(
            render_readiness_markdown(report), encoding="utf-8"
        )
        print(json.dumps({
            "report": str(path),
            "backtest_seasons": len(report["backtest"]["by_season"]),
            "forward_status": report["forward"]["status"],
            "forward_ready": report["forward"]["ready_packages"],
            "forward_blocked": report["forward"]["blocked_packages"],
        }, indent=2, sort_keys=True))
    elif args.command == "horizon-sensitivity":
        from .horizon_sensitivity import (
            build_horizon_sensitivity,
            render_horizon_markdown,
            write_horizon_report,
        )
        t7 = json.loads(Path(args.t7).read_text(encoding="utf-8"))
        t1 = json.loads(Path(args.t1).read_text(encoding="utf-8"))
        report = build_horizon_sensitivity(
            t7, t1, generated_at_utc=args.generated_at_utc
        )
        path = write_horizon_report(report, args.output)
        path.with_suffix(".md").write_text(
            render_horizon_markdown(report), encoding="utf-8"
        )
        print(json.dumps({
            "report": str(path),
            "status": report["status"],
            "shared_fixtures": report["row_comparison"]["shared_fixtures"],
            "changed_feature_rows": report["row_comparison"]["changed_feature_rows"],
        }, indent=2, sort_keys=True))
    elif args.command == "prediction-readiness":
        from .csv_store import CsvStore
        from .prediction_readiness import (
            build_prediction_readiness_report,
            render_readiness_markdown,
            write_readiness_report,
        )

        report = build_prediction_readiness_report(
            CsvStore(args.data_dir),
            current_season=args.season,
            freshness_hours=args.freshness_hours,
            min_historical_matches=args.min_historical_matches,
        )
        path = write_readiness_report(report, args.output)
        path.with_suffix(".md").write_text(
            render_readiness_markdown(report), encoding="utf-8"
        )
        print(json.dumps({
            "status": "REPORT_WRITTEN",
            "report": str(path),
            "summary": report["summary"],
        }, indent=2, sort_keys=True))
    elif args.command == "status":
        from . import __version__
        print(
            f"OpenFooty Data Engine {__version__}: CSV foundation ready; "
            "OpenFootball website/repository source and OpenLigaDB public API collection adapter available."
        )
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
