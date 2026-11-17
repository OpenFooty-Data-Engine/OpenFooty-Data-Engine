"""Command-line entry point."""

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(prog="openfooty", description="Independent football data engine")
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("status", help="Show the current engine foundation status")
    subparsers.add_parser("datasets", help="List the supported CSV dataset schemas")
    args = parser.parse_args()

    if args.command == "datasets":
        from .schemas import SCHEMAS
        for name, columns in SCHEMAS.items():
            print(f"{name}: {', '.join(columns)}")
    elif args.command == "status":
        from . import __version__
        print(f"OpenFooty Data Engine {__version__}: storage foundation ready; no sources activated.")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
