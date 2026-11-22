"""Read-only repeated raw-payload audit for OpenLigaDB match 85382."""

from __future__ import annotations

from .source_control import require_source_operation

import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

API_ROOT = "https://api.openligadb.de"
MATCH_ID = "85382"
SEASON_PATH = "/getmatchdata/la1/2026"
SINGLE_PATH = f"/getmatchdata/{MATCH_ID}"
USER_AGENT = (
    "OpenFootyDataEngine/0.2 (read-only match detail audit; "
    "https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine)"
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def canonical_hash(payload: object) -> str:
    raw = json.dumps(
        payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def differing_paths(left: object, right: object, prefix: str = "") -> list[str]:
    if isinstance(left, dict) and isinstance(right, dict):
        paths: list[str] = []
        for key in sorted(set(left) | set(right)):
            path = f"{prefix}.{key}" if prefix else str(key)
            if key not in left or key not in right:
                paths.append(path)
            else:
                paths.extend(differing_paths(left[key], right[key], path))
        return paths
    if isinstance(left, list) and isinstance(right, list):
        paths = []
        for index in range(max(len(left), len(right))):
            path = f"{prefix}[{index}]"
            if index >= len(left) or index >= len(right):
                paths.append(path)
            else:
                paths.extend(differing_paths(left[index], right[index], path))
        return paths
    return [] if left == right else [prefix]


def fetch_json(path: str, *, opener=urlopen) -> dict | list:
    require_source_operation("openligadb", "reconciliation")
    request = Request(
        f"{API_ROOT}{path}",
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
    )
    with opener(request, timeout=25) as response:
        body = response.read()
        return {
            "_transport": {
                "http_status": response.status,
                "content_type": response.headers.get("Content-Type"),
                "retrieved_at_utc": utc_now(),
                "body_sha256": hashlib.sha256(body).hexdigest(),
            },
            "_payload": json.loads(body.decode("utf-8")),
        }


def extract_match(response: dict | list) -> dict:
    payload = response["_payload"]
    if isinstance(payload, list):
        matches = [
            item for item in payload
            if isinstance(item, dict) and str(item.get("matchID")) == MATCH_ID
        ]
        if len(matches) != 1:
            raise ValueError(
                f"Expected exactly one season match {MATCH_ID}; found {len(matches)}"
            )
        return matches[0]
    if isinstance(payload, dict) and str(payload.get("matchID")) == MATCH_ID:
        return payload
    raise ValueError(f"Single-match response did not contain match {MATCH_ID}")



def normalize_goal_order(match: dict) -> dict:
    """Return a comparison copy with goal events ordered by provider goal ID."""
    normalized = dict(match)
    goals = normalized.get("goals")
    if isinstance(goals, list) and all(
        isinstance(goal, dict) and goal.get("goalID") is not None for goal in goals
    ):
        normalized["goals"] = sorted(goals, key=lambda goal: str(goal["goalID"]))
    return normalized


def run_audit(*, repetitions: int = 3, delay_seconds: float = 60.0, fetcher=fetch_json,
              sleeper=time.sleep) -> dict:
    if repetitions < 1:
        raise ValueError("repetitions must be at least 1")
    runs = []
    for index in range(repetitions):
        if index > 0 and delay_seconds > 0:
            sleeper(delay_seconds)
        season_response = fetcher(SEASON_PATH)
        season_match = extract_match(season_response)
        if delay_seconds > 0:
            sleeper(delay_seconds)
        single_response = fetcher(SINGLE_PATH)
        single_match = extract_match(single_response)
        runs.append({
            "repetition": index + 1,
            "season_transport": season_response["_transport"],
            "single_transport": single_response["_transport"],
            "season_payload_sha256": canonical_hash(season_match),
            "single_payload_sha256": canonical_hash(single_match),
            "payloads_match": season_match == single_match,
            "semantic_payloads_match": normalize_goal_order(season_match) == normalize_goal_order(single_match),
            "semantic_differing_json_paths": differing_paths(
                normalize_goal_order(season_match), normalize_goal_order(single_match)
            ),
            "differing_json_paths": differing_paths(season_match, single_match),
            "season_match_payload": season_match,
            "single_match_payload": single_match,
        })

    season_hashes = {item["season_payload_sha256"] for item in runs}
    single_hashes = {item["single_payload_sha256"] for item in runs}
    return {
        "probe": "openligadb_match_85382_goal_event_consistency",
        "observed_at_utc": utc_now(),
        "read_only": True,
        "match_id": MATCH_ID,
        "season_endpoint": SEASON_PATH,
        "single_match_endpoint": SINGLE_PATH,
        "repetitions": repetitions,
        "delay_seconds": delay_seconds,
        "season_payload_stable_across_repetitions": len(season_hashes) == 1,
        "single_payload_stable_across_repetitions": len(single_hashes) == 1,
        "all_endpoint_pairs_match": all(item["payloads_match"] for item in runs),
        "all_endpoint_pairs_semantically_match": all(
            item["semantic_payloads_match"] for item in runs
        ),
        "conclusion_limit": (
            "Endpoint consistency only. This report does not establish which "
            "payload is correct or whether the fixture belongs to La Liga."
        ),
        "runs": runs,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--delay-seconds", type=float, default=60.0)
    args = parser.parse_args()
    report = run_audit(
        repetitions=args.repetitions,
        delay_seconds=args.delay_seconds,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "report": str(output),
        "repetitions": report["repetitions"],
        "all_endpoint_pairs_match": report["all_endpoint_pairs_match"],
        "all_endpoint_pairs_semantically_match": report["all_endpoint_pairs_semantically_match"],
        "season_payload_stable": report["season_payload_stable_across_repetitions"],
        "single_payload_stable": report["single_payload_stable_across_repetitions"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
