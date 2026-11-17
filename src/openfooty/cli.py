"""Command-line entry point."""

import argparse
import json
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


def _load_catalogue():
    from .catalogue import load_competitions

    config = Path(__file__).resolve().parents[2] / "config" / "openfootball_competitions.toml"
    return load_competitions(config)


def main() -> None:
    parser = argparse.ArgumentParser(prog="openfooty", description="Independent football data engine")
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("status", help="Show the current engine foundation status")
    subparsers.add_parser("datasets", help="List the supported CSV dataset schemas")
    subparsers.add_parser("catalogue", help="List candidate OpenFootball competitions")

    collect_parser = subparsers.add_parser(
        "collect-openfootball",
        help="Collect configured OpenFootball files and derive standings/performance",
    )
    collect_parser.add_argument("--cache-dir", default="data/cache/sources")
    collect_parser.add_argument("--data-dir", default="data/processed")

    derive_parser = subparsers.add_parser(
        "derive-performance",
        help="Rebuild provisional standings and team-performance CSVs from stored results",
    )
    derive_parser.add_argument("--data-dir", default="data/processed")

    api_parser = subparsers.add_parser(
        "collect-openligadb",
        help="Collect OpenLigaDB provider-native observations into a separate quarantined CSV",
    )
    api_parser.add_argument("--data-dir", default="data/processed")
    api_parser.add_argument("--state-file", default="data/cache/openligadb_state.json")
    api_parser.add_argument("--force", action="store_true", help="Refresh all available candidate leagues")

    reconcile_parser = subparsers.add_parser(
        "audit-openligadb",
        help="Compare quarantined OpenLigaDB observations with OpenFootball fixtures/results",
    )
    reconcile_parser.add_argument("--data-dir", default="data/processed")
    reconcile_parser.add_argument("--output-dir", default="data/processed")

    args = parser.parse_args()

    if args.command == "datasets":
        from .schemas import SCHEMAS
        for name, columns in SCHEMAS.items():
            print(f"{name}: {', '.join(columns)}")
    elif args.command == "catalogue":
        catalogue = _load_catalogue()
        for item in catalogue["competitions"]:
            print(f"{item['competition_id']}: {item['name']} ({item['season_id']}; {item['path']})")
    elif args.command == "collect-openfootball":
        from .adapters.openfootball import OpenFootballAdapter
        from .adapters.openfootball_git import OpenFootballGitSource
        from .csv_store import CsvStore

        catalogue = _load_catalogue()
        source = OpenFootballGitSource(args.cache_dir)
        store = CsvStore(args.data_dir)
        adapter = OpenFootballAdapter()
        for item in catalogue["competitions"]:
            payload = source.fetch_json_file(item["path"], ref=catalogue["ref"])
            rows = adapter.parse_season(
                payload, competition_id=item["competition_id"], season_id=item["season_id"],
                country=item["country"], source_url=source.source_url(item["path"], ref=catalogue["ref"]),
                retrieved_at_utc=source.retrieved_at_utc(),
            )
            keys = {
                "competitions": ("competition_id",), "seasons": ("season_id",),
                "teams": ("team_id",), "fixtures": ("fixture_id",), "results": ("fixture_id",),
            }
            for dataset, records in rows.items():
                store.upsert(dataset, records, keys[dataset])
            print(f"Collected {item['name']} ({item['season_id']})")
        _derive_performance(store, catalogue)
        row_counts = {
            dataset: len(store.read(dataset))
            for dataset in ("competitions", "seasons", "teams", "fixtures", "results", "standings", "team_performance")
        }
        print("CSV row counts: " + ", ".join(f"{dataset}={count}" for dataset, count in sorted(row_counts.items())))
        _write_audit(store, catalogue, args.data_dir)
    elif args.command == "derive-performance":
        from .csv_store import CsvStore
        catalogue = _load_catalogue()
        store = CsvStore(args.data_dir)
        derived = _derive_performance(store, catalogue)
        print("Derived CSV row counts: " + ", ".join(f"{name}={len(rows)}" for name, rows in sorted(derived.items())))
        _write_audit(store, catalogue, args.data_dir)
    elif args.command == "collect-openligadb":
        from .adapters.openligadb import OpenLigaDBAdapter
        from .csv_store import CsvStore

        store = CsvStore(args.data_dir)
        report = OpenLigaDBAdapter().collect(store, state_path=args.state_file, force=args.force)
        report_path = Path(args.data_dir) / "openligadb_collection_report.json"
        report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        roster_report_path = Path(args.data_dir) / "openligadb_roster_audit.json"
        roster_report_path.write_text(
            json.dumps(report.get("roster_audits", []), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        print(json.dumps(report, sort_keys=True))
    elif args.command == "audit-openligadb":
        from .cross_source_audit import write_audit

        summary = write_audit(Path(args.data_dir), Path(args.output_dir))
        print(json.dumps(summary, indent=2, sort_keys=True))
    elif args.command == "status":
        from . import __version__
        print(
            f"OpenFooty Data Engine {__version__}: CSV foundation ready; "
            "OpenFootball website/repository source and quarantined OpenLigaDB public API adapter available."
        )
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
