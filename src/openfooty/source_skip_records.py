"""Machine-readable evidence for source operations skipped before provider requests."""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = ROOT / "config" / "source_controls.json"
FORCED_SKIP_REASONS = {"PULL_REQUEST_FORCED_OFF", "MANUAL_DISPATCH_DEFAULT_OFF"}


def build_skip_record(
    source_id: str,
    operation: str,
    *,
    config: dict[str, Any],
    recorded_at_utc: str | None = None,
    environment: dict[str, str] | None = None,
    forced_reason: str | None = None,
    required_operations: list[str] | None = None,
) -> dict[str, Any]:
    sources = config.get("sources", {})
    if source_id not in sources:
        raise KeyError(f"Unknown source: {source_id}")
    state = sources[source_id]
    global_enabled = bool(config.get("global", {}).get("enabled", True))
    source_enabled = bool(state.get("enabled", False))
    required = required_operations or [operation]
    operation_allowed = all(
        item in state.get("allowed_operations", []) for item in required
    )
    if forced_reason is not None:
        if forced_reason not in FORCED_SKIP_REASONS:
            raise ValueError(f"Unsupported forced skip reason: {forced_reason}")
        reason = forced_reason
    elif not global_enabled:
        reason = "GLOBAL_SWITCH_OFF"
    elif not source_enabled:
        reason = "SOURCE_SWITCH_OFF"
    elif not operation_allowed:
        reason = "OPERATION_NOT_ALLOWED"
    else:
        raise ValueError(
            f"{source_id}/{operation} is enabled; refusing to write a false skip record"
        )
    env = environment if environment is not None else os.environ
    return {
        "schema_version": 1,
        "status": "SKIPPED_SOURCE_SWITCH_OFF_OR_OPERATION_NOT_ALLOWED",
        "reason": reason,
        "source_id": source_id,
        "operation": operation,
        "required_operations": required,
        "global_switch_enabled": global_enabled,
        "source_switch_enabled": source_enabled,
        "operation_allowed": operation_allowed,
        "provider_requests_attempted": 0,
        "recorded_at_utc": recorded_at_utc or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "workflow_run_id": env.get("GITHUB_RUN_ID", ""),
        "workflow_name": env.get("GITHUB_WORKFLOW", ""),
        "event_name": env.get("GITHUB_EVENT_NAME", ""),
        "git_sha": env.get("GITHUB_SHA", ""),
    }


def write_skip_record(
    source_id: str,
    operation: str,
    output_dir: str | Path,
    *,
    config_path: str | Path = DEFAULT_CONFIG,
    environment: dict[str, str] | None = None,
    forced_reason: str | None = None,
    required_operations: list[str] | None = None,
) -> Path:
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    record = build_skip_record(
        source_id, operation, config=config, environment=environment,
        forced_reason=forced_reason, required_operations=required_operations,
    )
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    path = destination / f"{source_id}-{operation}-skip.json"
    path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(record, sort_keys=True))
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-id", required=True)
    parser.add_argument("--operation", required=True)
    parser.add_argument("--output-dir", default="data/source-switch-skips")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    parser.add_argument("--forced-reason", choices=sorted(FORCED_SKIP_REASONS))
    parser.add_argument("--require-operation", action="append", dest="required_operations")
    args = parser.parse_args()
    write_skip_record(
        args.source_id, args.operation, args.output_dir, config_path=args.config,
        forced_reason=args.forced_reason, required_operations=args.required_operations,
    )


if __name__ == "__main__":
    main()
