"""Command-line entry point."""

import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="openfooty", description="Independent football data engine"
    )
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("status", help="Show the current engine foundation status")
    subparsers.add_parser("datasets", help="List the supported CSV dataset schemas")
    subparsers.add_parser("catalogue", help="List candidate OpenFootball competitions")

    collect_parser = subparsers.add_parser(
        "collect-openfootball",
        help="Collect the configured OpenFootball season files into CSV datasets",
    )
    collect_parser.add_argument("--cache-dir", default="data/cache/sources")
    collect_parser.add_argument("--data-dir", default="data/processed")

    args = parser.parse_args()

    if args.command == "datasets":
        from .schemas import SCHEMAS

        for name, columns in SCHEMAS.items():
            print(f"{name}: {', '.join(columns)}")
    elif args.command == "catalogue":
        from .catalogue import load_competitions

        config = Path(__file__).resolve().parents[2] / "config" / "openfootball_competitions.toml"
        catalogue = load_competitions(config)
        for item in catalogue["competitions"]:
            print(
                f"{item['competition_id']}: {item['name']} "
                f"({item['season_id']}; {item['path']})"
            )
    elif args.command == "collect-openfootball":
        import json

        from .adapters.openfootball import OpenFootballAdapter
        from .audit import audit_collection
        from .adapters.openfootball_git import OpenFootballGitSource
        from .catalogue import load_competitions
        from .csv_store import CsvStore

        config_path = (
            Path(__file__).resolve().parents[2] / "config" / "openfootball_competitions.toml"
        )
        catalogue = load_competitions(config_path)
        source = OpenFootballGitSource(args.cache_dir)
        store = CsvStore(args.data_dir)
        adapter = OpenFootballAdapter()

        for item in catalogue["competitions"]:
            payload = source.fetch_json_file(item["path"], ref=catalogue["ref"])
            rows = adapter.parse_season(
                payload,
                competition_id=item["competition_id"],
                season_id=item["season_id"],
                country=item["country"],
                source_url=source.source_url(item["path"], ref=catalogue["ref"]),
                retrieved_at_utc=source.retrieved_at_utc(),
            )
            keys = {
                "competitions": ("competition_id",),
                "seasons": ("season_id",),
                "teams": ("team_id",),
                "fixtures": ("fixture_id",),
                "results": ("fixture_id",),
            }
            for dataset, records in rows.items():
                store.upsert(dataset, records, keys[dataset])
            print(f"Collected {item['name']} ({item['season_id']})")

        row_counts = {
            dataset: len(store.read(dataset))
            for dataset in ("competitions", "seasons", "teams", "fixtures", "results")
        }
        print("CSV row counts: " + ", ".join(
            f"{dataset}={count}" for dataset, count in sorted(row_counts.items())
        ))

        report = audit_collection(store, catalogue)
        report_path = Path(args.data_dir) / "collection_audit.json"
        report_path.write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\\n",
            encoding="utf-8",
        )
        print(json.dumps(report["summary"], sort_keys=True))
        if not report["summary"]["passed"]:
            for error in report["errors"]:
                print(f"AUDIT ERROR: {error}")
            raise SystemExit(1)
    elif args.command == "status":
        from . import __version__

        print(
            f"OpenFooty Data Engine {__version__}: CSV foundation ready; "
            "OpenFootball candidate adapter available."
        )
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
