"""Safe staging helpers for durable, append-only run diagnostics publication."""

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path



def prepare_durable_run_report(
    json_report_path: str | Path,
    markdown_report_path: str | Path,
    publication_root: str | Path,
    *,
    ref: str,
) -> tuple[Path, Path]:
    """Stage a dated, append-only copy for publication from the main branch only.

    The caller publishes the returned files on a dedicated diagnostics branch.
    This function never performs Git operations or overwrites an existing path.
    """
    import shutil

    if ref != "refs/heads/main":
        raise ValueError("durable run reports may only be published from refs/heads/main")

    json_source = Path(json_report_path)
    markdown_source = Path(markdown_report_path)
    if not json_source.is_file() or not markdown_source.is_file():
        raise FileNotFoundError("both JSON and Markdown run reports are required")

    report = json.loads(json_source.read_text(encoding="utf-8"))
    report_id = str(report.get("report_id", ""))
    if not report_id or any(char not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for char in report_id):
        raise ValueError("report_id contains unsafe path characters")

    generated_at = str(report.get("generated_at_utc", ""))
    try:
        timestamp = datetime.fromisoformat(generated_at.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError("generated_at_utc must be a valid timezone-aware ISO timestamp") from error
    if timestamp.tzinfo is None:
        raise ValueError("generated_at_utc must include a timezone")
    day = timestamp.astimezone(timezone.utc).strftime("%Y/%m/%d")

    destination_dir = Path(publication_root) / "diagnostics" / "runs" / day
    json_destination = destination_dir / f"run_{report_id}.json"
    markdown_destination = destination_dir / f"run_{report_id}.md"
    if json_destination.exists() or markdown_destination.exists():
        raise FileExistsError(f"refusing to overwrite durable report {report_id}")

    destination_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(json_source, json_destination)
    shutil.copyfile(markdown_source, markdown_destination)
    return json_destination, markdown_destination
