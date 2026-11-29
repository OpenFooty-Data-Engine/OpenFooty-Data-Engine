from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path
from tempfile import TemporaryDirectory

from openfooty.reep_v0_identity import (
    REEP_V0_BASE_URL,
    REEP_V0_FILES,
    build_candidate_report,
    read_csv_rows,
    render_markdown,
    sha256_file,
    verify_snapshot_files,
)
from openfooty.source_control import require_source_operation


SOURCE_ID = "reep-v0"
CANDIDATE_PATH = Path("data/identity/openfootball_seed_2026-11-29/official_competition_membership_candidates.v1.json")


def download_snapshot(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for filename in REEP_V0_FILES:
        url = REEP_V0_BASE_URL + filename
        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": "OpenFooty-Data-Engine/1.0 (public identity dataset audit)",
                "Accept": "text/csv,application/json",
            },
        )
        with urllib.request.urlopen(request, timeout=45) as response:
            if response.status != 200:
                raise RuntimeError(f"Unexpected HTTP status {response.status} for {filename}")
            payload = response.read()
        (directory / filename).write_bytes(payload)


def run_audit(output_dir: Path, candidate_path: Path, source_controls_path: Path | None = None) -> dict:
    if source_controls_path is None:
        require_source_operation(SOURCE_ID, "download")
    else:
        require_source_operation(SOURCE_ID, "download", path=source_controls_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="reep-v0-") as temp_dir:
        snapshot_dir = Path(temp_dir)
        download_snapshot(snapshot_dir)
        source_manifest = verify_snapshot_files(snapshot_dir)
        teams = read_csv_rows(snapshot_dir / "teams.csv")
        names = read_csv_rows(snapshot_dir / "names.csv")
        competitions = read_csv_rows(snapshot_dir / "competitions.csv")
        seasons = read_csv_rows(snapshot_dir / "seasons.csv")
        candidate_payload = json.loads(candidate_path.read_text(encoding="utf-8"))
        report = build_candidate_report(teams, names, competitions, seasons, candidate_payload, source_manifest)
        report["candidate_input_file_sha256"] = sha256_file(candidate_path)
        (output_dir / "reep_v0_identity_candidate_crosswalk.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        (output_dir / "reep_v0_identity_candidate_crosswalk.md").write_text(
            render_markdown(report), encoding="utf-8"
        )
        (output_dir / "run_status.json").write_text(
            json.dumps({"status": "SUCCESS", "source_id": SOURCE_ID, "candidate_rows": report["summary"]["candidate_rows"]}, indent=2) + "\n",
            encoding="utf-8",
        )
        return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Reep v0 team/provider crosswalks against OpenFooty identity candidates.")
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/identity/reep-v0"))
    parser.add_argument("--candidate-json", type=Path, default=CANDIDATE_PATH)
    parser.add_argument("--source-controls", type=Path, default=None)
    args = parser.parse_args()
    try:
        report = run_audit(args.output_dir, args.candidate_json, args.source_controls)
    except Exception as exc:  # noqa: BLE001
        args.output_dir.mkdir(parents=True, exist_ok=True)
        (args.output_dir / "run_status.json").write_text(
            json.dumps({"status": "FAILED", "source_id": SOURCE_ID, "error_type": type(exc).__name__, "error": str(exc)}, indent=2) + "\n",
            encoding="utf-8",
        )
        raise
    print(json.dumps(report["summary"], indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
