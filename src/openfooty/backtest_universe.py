"""Measure the leakage-safe backtest universe before building a corpus.

This module is read-only. It never promotes identity, writes canonical rows or
generates a corpus. A zero-evaluable result is reported as blocked, not as a
successful backtest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import tomllib
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from .csv_store import CsvStore
from .identity_registry import validate_identity_registry_snapshot

DEFAULT_IDENTITY_REGISTRY_PATH = (
    "data/identity/openfootball_2025_26_owner_approved_2026-12-19/identity_registry.v1.snapshot.json"
)
DEFAULT_TARGET_COMPETITIONS_PATH = "config/target_competitions.toml"
IN_SCOPE_SEASONS = ("2026-27", "2025-26")
PILOT_COMPETITION_ID = "de-bundesliga"
PILOT_SEASON_ID = "de-bundesliga:2026-27"
MIN_HISTORY_MATCHES = 10


def _clean(value: object) -> str:
    return "" if value is None else str(value).strip()


def _sha256(payload: Any) -> str:
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _target_competitions(path: str | Path) -> list[dict[str, Any]]:
    if not Path(path).exists():
        return []
    payload = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    return [dict(item) for item in payload.get("competitions", [])]


def _approved_links(
    identity_registry_path: str | Path,
) -> dict[tuple[str, str], dict[str, Any]]:
    payload = json.loads(Path(identity_registry_path).read_text(encoding="utf-8"))
    validate_identity_registry_snapshot(payload)
    teams = {row["canonical_team_id"]: row for row in payload["canonical_teams"]}
    links: dict[tuple[str, str], dict[str, Any]] = defaultdict(
        lambda: {"count": 0, "canonical_team_ids": set()}
    )
    for link in payload["source_links"]:
        if link.get("link_status") != "approved":
            continue
        team = teams.get(_clean(link.get("canonical_team_id")))
        if not team or team.get("identity_status") != "evidence_reviewed":
            continue
        key = (_clean(link.get("source_competition_id")), _clean(link.get("source_season_id")))
        links[key]["count"] += 1
        links[key]["canonical_team_ids"].add(_clean(link.get("canonical_team_id")))
    return links


def _result_provenance(row: Mapping[str, str]) -> bool:
    return bool(
        _clean(row.get("source_url"))
        and _clean(row.get("retrieved_at_utc"))
        and _clean(row.get("record_hash"))
    )


def _fixture_sort_key(row: Mapping[str, str]) -> tuple[str, str]:
    return (_clean(row.get("kickoff_date")), _clean(row.get("fixture_id")))


def _prior_result_count(
    team_id: str,
    target: Mapping[str, str],
    *histories: Mapping[str, list[tuple[str, str]]],
) -> int:
    kickoff = _clean(target.get("kickoff_date"))
    return sum(
        1
        for history in histories
        for date, _fixture_id in history.get(team_id, [])
        if date and kickoff and date < kickoff
    )


def build_backtest_universe(
    store: CsvStore,
    *,
    identity_registry_path: str | Path = DEFAULT_IDENTITY_REGISTRY_PATH,
    target_competitions_path: str | Path = DEFAULT_TARGET_COMPETITIONS_PATH,
    min_history_matches: int = MIN_HISTORY_MATCHES,
    generated_at_utc: str | None = None,
) -> dict[str, Any]:
    generated = generated_at_utc or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    fixtures = [dict(row) for row in store.read("fixtures")]
    results = {_clean(row.get("fixture_id")): dict(row) for row in store.read("results")}
    statistics = [dict(row) for row in store.read("match_statistics")]
    teams = {_clean(row.get("team_id")) for row in store.read("teams") if _clean(row.get("team_id"))}
    approved = _approved_links(identity_registry_path)

    statistics_by_fixture: dict[str, int] = defaultdict(int)
    for row in statistics:
        statistics_by_fixture[_clean(row.get("fixture_id"))] += 1

    fixtures_by_group: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for fixture in fixtures:
        season_id = _clean(fixture.get("season_id"))
        season_name = season_id.split(":")[-1] if ":" in season_id else season_id
        if season_name not in IN_SCOPE_SEASONS:
            continue
        fixtures_by_group[(_clean(fixture.get("competition_id")), season_id)].append(fixture)

    history_by_group: dict[tuple[str, str], dict[str, list[tuple[str, str]]]] = {}
    for group_key, group_fixtures in fixtures_by_group.items():
        history: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for fixture in group_fixtures:
            if _clean(fixture.get("status")) != "completed":
                continue
            if not _result_provenance(results.get(_clean(fixture.get("fixture_id")), {})):
                continue
            date = _clean(fixture.get("kickoff_date"))
            for team_key in ("home_team_id", "away_team_id"):
                team_id = _clean(fixture.get(team_key))
                if team_id:
                    history[team_id].append((date, _clean(fixture.get("fixture_id"))))
        history_by_group[group_key] = history

    groups: list[dict[str, Any]] = []
    for (competition_id, season_id), group_fixtures in sorted(fixtures_by_group.items()):
        completed = [
            fixture for fixture in group_fixtures
            if _clean(fixture.get("status")) == "completed"
        ]
        completed_results = [
            fixture for fixture in completed
            if _result_provenance(results.get(_clean(fixture.get("fixture_id")), {}))
        ]
        completed_results_by_team = history_by_group[(competition_id, season_id)]
        previous_season_history: Mapping[str, list[tuple[str, str]]] = {}
        if season_id.endswith(":2026-27"):
            previous_season_history = history_by_group.get(
                (competition_id, f"{competition_id}:2025-26"), {}
            )

        identity_ok = [
            fixture for fixture in completed
            if _clean(fixture.get("home_team_id")) in teams
            and _clean(fixture.get("away_team_id")) in teams
        ]
        approved_for_scope = approved.get(
            (competition_id, season_id),
            {"count": 0, "canonical_team_ids": set()},
        )
        previous_season_out_of_scope = 0
        if season_id.endswith(":2025-26"):
            previous_season_out_of_scope = len(completed)

        evaluable: list[str] = []
        exclusions: list[dict[str, str]] = []
        for fixture in completed:
            fixture_id = _clean(fixture.get("fixture_id"))
            if fixture not in identity_ok:
                exclusions.append({"fixture_id": fixture_id, "reason": "identity_unresolved"})
                continue
            if not _result_provenance(results.get(fixture_id, {})):
                exclusions.append({"fixture_id": fixture_id, "reason": "result_missing_or_unprovenanced"})
                continue
            home_id = _clean(fixture.get("home_team_id"))
            away_id = _clean(fixture.get("away_team_id"))
            home_prior = _prior_result_count(
                home_id, fixture, completed_results_by_team, previous_season_history
            )
            away_prior = _prior_result_count(
                away_id, fixture, completed_results_by_team, previous_season_history
            )
            if min(home_prior, away_prior) < min_history_matches:
                exclusions.append({
                    "fixture_id": fixture_id,
                    "reason": "insufficient_history",
                    "home_prior": str(home_prior),
                    "away_prior": str(away_prior),
                })
                continue
            evaluable.append(fixture_id)

        if approved_for_scope["count"] == 0:
            verdict = "blocked_identity"
        elif not completed_results:
            verdict = "blocked_results"
        elif not evaluable:
            verdict = "insufficient_history"
        else:
            verdict = "evaluable"

        groups.append({
            "competition_id": competition_id,
            "season_id": season_id,
            "fixtures_total": len(group_fixtures),
            "completed_fixtures": len(completed),
            "completed_results_with_provenance": len(completed_results),
            "canonical_identity_fixtures": len(identity_ok),
            "approved_exact_scope_team_links": approved_for_scope["count"],
            "approved_canonical_team_ids": len(approved_for_scope["canonical_team_ids"]),
            "statistics_fixtures": sum(
                1 for fixture in completed if statistics_by_fixture.get(_clean(fixture.get("fixture_id")), 0)
            ),
            "statistics_rows": sum(
                statistics_by_fixture.get(_clean(fixture.get("fixture_id")), 0)
                for fixture in completed
            ),
            "implied_evaluable_fixtures": len(evaluable),
            "excluded_fixtures": len(exclusions),
            "in_scope_reconciles": len(evaluable) + len(exclusions) == len(completed),
            "previous_season_out_of_scope": previous_season_out_of_scope,
            "verdict": verdict,
            "exclusion_reasons": dict(sorted({
                reason: sum(1 for item in exclusions if item["reason"] == reason)
                for reason in {item["reason"] for item in exclusions}
            }.items())),
            "exclusions": exclusions,
        })

    if not any(
        group["competition_id"] == PILOT_COMPETITION_ID
        and group["season_id"] == f"{PILOT_COMPETITION_ID}:2025-26"
        for group in groups
    ):
        groups.append({
            "competition_id": PILOT_COMPETITION_ID,
            "season_id": f"{PILOT_COMPETITION_ID}:2025-26",
            "fixtures_total": 0,
            "completed_fixtures": 0,
            "completed_results_with_provenance": 0,
            "canonical_identity_fixtures": 0,
            "approved_exact_scope_team_links": approved.get(
                (PILOT_COMPETITION_ID, f"{PILOT_COMPETITION_ID}:2025-26"),
                {"count": 0, "canonical_team_ids": set()},
            )["count"],
            "approved_canonical_team_ids": len(approved.get(
                (PILOT_COMPETITION_ID, f"{PILOT_COMPETITION_ID}:2025-26"),
                {"count": 0, "canonical_team_ids": set()},
            )["canonical_team_ids"]),
            "statistics_fixtures": 0,
            "statistics_rows": 0,
            "implied_evaluable_fixtures": 0,
            "excluded_fixtures": 0,
            "in_scope_reconciles": True,
            "previous_season_out_of_scope": 0,
            "verdict": "blocked_no_canonical_fixtures",
            "exclusion_reasons": {},
            "exclusions": [],
        })
        groups.sort(key=lambda item: (item["competition_id"], item["season_id"]))
    pilot = next(
        (group for group in groups if group["season_id"] == PILOT_SEASON_ID),
        None,
    )
    if pilot is None:
        status = "BLOCKED_NO_PILOT_SCOPE"
    elif pilot["verdict"] == "evaluable":
        status = "PILOT_EVALUABLE"
    else:
        status = f"BLOCKED_{pilot['verdict'].upper()}"

    report = {
        "schema_version": 1,
        "report_type": "backtest_universe_measurement",
        "generated_at_utc": generated,
        "status": status,
        "pilot_competition_id": PILOT_COMPETITION_ID,
        "pilot_season_id": PILOT_SEASON_ID,
        "min_history_matches": min_history_matches,
        "in_scope_seasons": list(IN_SCOPE_SEASONS),
        "groups": groups,
        "pilot": pilot,
        "planning_only": [
            group for group in groups if group["season_id"] != PILOT_SEASON_ID
        ],
        "target_competitions": [
            {
                "competition_id": _clean(item.get("competition_id")),
                "coverage_ids": list(item.get("coverage_ids") or []),
            }
            for item in _target_competitions(target_competitions_path)
        ],
        "note": (
            "Counts come from the current canonical snapshot and approved identity "
            "links. Zero evaluable fixtures is a blocked verdict, not an empty result."
        ),
    }
    report["report_sha256"] = _sha256({
        "status": report["status"],
        "pilot": pilot,
        "groups": groups,
    })
    return report


def render_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        "# Backtest universe measurement (BT-01)",
        "",
        f"- Status: `{report['status']}`",
        f"- Pilot: `{report['pilot_season_id']}`",
        f"- Minimum history: {report['min_history_matches']} matches per team",
        "",
        "| Competition | Season | Completed | Provenanced results | Approved links | Evaluable | Verdict |",
        "|---|---|---:|---:|---:|---:|---|",
    ]
    for group in report["groups"]:
        lines.append(
            f"| {group['competition_id']} | {group['season_id']} | "
            f"{group['completed_fixtures']} | {group['completed_results_with_provenance']} | "
            f"{group['approved_exact_scope_team_links']} | {group['implied_evaluable_fixtures']} | "
            f"{group['verdict']} |"
        )
    lines.extend([
        "",
        "A zero-evaluable competition is blocked with a named reason. This report "
        "does not build a corpus, approve identity or claim model skill.",
        "",
    ])
    return "\n".join(lines)


def write_report(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    digest = _clean(report.get("report_sha256"))
    path = output / f"backtest_universe_{digest[:16]}.json"
    payload = json.dumps(dict(report), indent=2, sort_keys=True) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") != payload:
        raise FileExistsError(f"Refusing to overwrite a different universe report: {path}")
    path.write_text(payload, encoding="utf-8")
    path.with_suffix(".md").write_text(render_markdown(report), encoding="utf-8")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default="data/processed")
    parser.add_argument("--output", default="diagnostics")
    parser.add_argument("--identity-registry", default=DEFAULT_IDENTITY_REGISTRY_PATH)
    parser.add_argument("--target-competitions", default=DEFAULT_TARGET_COMPETITIONS_PATH)
    parser.add_argument("--min-history", type=int, default=MIN_HISTORY_MATCHES)
    args = parser.parse_args()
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
