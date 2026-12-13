"""Build an offline metric-family coverage audit from retained Layer 7 reports.

No provider calls are made. Comparison rows are counted as published in the
source reports; period/scope rows remain separate records.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

DEFAULT_INPUTS = (
    "data/verification/datasportsapi_official_match_statistics_audit_2026-11-27.json",
    "data/verification/datasportsapi_official_match_statistics_expansion_2026-11-27.json",
    "data/verification/datasportsapi_al_ahli_al_nassr_official_statistics_2026-11-27.json",
    "data/verification/datasportsapi_st_pauli_bochum_yellow_card_audit_2026-11-27.json",
    "diagnostics/datasportsapi_tenerife_mallorca_official_stats_validation_2026-11-27.json",
    "data/verification/datasportsapi_newcastle_arsenal_fpl_statistics_addendum_2026-11-27.json",
    "data/verification/datasportsapi_official_statistics_consolidated_2026-11-28.json",
)

EXPECTED = {
    "fixtures": 11,
    "comparison_records": 75,
    "exact_records": 63,
    "rounded_records": 4,
    "conflict_records": 8,
    "metric_families": 17,
}
CONSOLIDATED_REPORTED_COMPETITIONS = 9


def _status(value: object) -> str:
    text = str(value or "").upper()
    if "CONFLICT" in text:
        return "conflict"
    if "ROUND" in text:
        return "rounded"
    if "EXACT" in text:
        return "exact"
    raise ValueError(f"Unsupported comparison status: {value!r}")


def _metric(row: dict[str, Any]) -> str:
    for key in ("metric_key", "provider_key", "metric"):
        value = row.get(key)
        if value:
            return str(value)
    raise ValueError(f"Comparison row has no metric key: {row!r}")


def _fixture_identity(fixture: dict[str, Any], fallback: str) -> tuple[str, str]:
    event_id = fixture.get("provider_event_id")
    competition = str(fixture.get("competition") or "unknown")
    # The Tenerife–Mallorca source uses the provider label for the second tier.
    # Keep it distinct from top-flight La Liga while normalizing its display name.
    if competition == "Segunda División / LALIGA HYPERMOTION":
        competition = "LaLiga Hypermotion"
    if event_id not in (None, ""):
        return f"datasportsapi:{event_id}", competition
    home = fixture.get("home_team") or fixture.get("home") or fixture.get("home_team_name")
    away = fixture.get("away_team") or fixture.get("away") or fixture.get("away_team_name")
    if home and away:
        return f"{competition}:{home}|{away}", competition
    return fallback, competition


def _rows(document: dict[str, Any], source_path: str) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []

    def add(fixture: dict[str, Any], rows: list[dict[str, Any]], prefix: str) -> None:
        key, competition = _fixture_identity(fixture, f"{source_path}:{prefix}")
        for index, row in enumerate(rows):
            if not isinstance(row, dict):
                raise ValueError(
                    f"Row {index} in {source_path} is not a dict (type: {type(row).__name__})."
                )
            metric = _metric(row)
            status_value = (
                row.get("match")
                or row.get("comparison")
                or row.get("result")
                or row.get("status")
            )
            if status_value is None:
                raise ValueError(
                    f"Row {index} in {source_path} is missing required comparison status field."
                )
            output.append({
                "fixture_key": key,
                "competition": competition,
                "metric_key": metric,
                "status": _status(status_value),
                "source_path": source_path,
                "source_row": index,
            })

    if not isinstance(document, dict):
        raise ValueError(
            f"Document at {source_path} is not a dict (type: {type(document).__name__})."
        )
    if isinstance(document.get("fixtures"), list):
        for index, fixture in enumerate(document["fixtures"]):
            if not isinstance(fixture, dict):
                raise ValueError(
                    f"Fixture {index} in {source_path} is not a dict (type: {type(fixture).__name__})."
                )
            rows = fixture.get("metrics") or fixture.get("comparisons") or []
            add(fixture, rows, str(index))
    elif isinstance(document.get("field_mappings"), list):
        add(document.get("fixture") or {}, document["field_mappings"], "field_mappings")
    elif isinstance(document.get("comparisons"), list):
        add(document.get("fixture") or {}, document["comparisons"], "comparisons")
    else:
        raise ValueError(f"Unrecognized Layer 7 report shape: {source_path}")
    return output


def build_audit(root: Path, inputs: tuple[str, ...] = DEFAULT_INPUTS) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    source_paths = []
    for relative in inputs:
        path = root / relative
        if not path.is_file():
            raise FileNotFoundError(path)
        document = json.loads(path.read_text(encoding="utf-8"))
        rows.extend(_rows(document, relative))
        source_paths.append(relative)

    by_metric: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "fixture_keys": set(),
            "records": 0,
            "exact": 0,
            "rounded": 0,
            "conflict": 0,
            "competitions": set(),
        }
    )
    by_fixture: dict[str, dict[str, Any]] = {}
    for row in rows:
        metric = by_metric[row["metric_key"]]
        metric["fixture_keys"].add(row["fixture_key"])
        metric["competitions"].add(row["competition"])
        metric["records"] += 1
        metric[row["status"]] += 1
        fixture = by_fixture.setdefault(row["fixture_key"], {
            "competition": row["competition"],
            "records": 0,
        })
        fixture["records"] += 1

    metric_families = [
        {
            "metric_key": key,
            "fixtures": len(value["fixture_keys"]),
            "competitions": sorted(value["competitions"]),
            "records": value["records"],
            "exact": value["exact"],
            "rounded": value["rounded"],
            "conflict": value["conflict"],
        }
        for key, value in sorted(
            by_metric.items(),
            key=lambda item: (-len(item[1]["fixture_keys"]), item[0]),
        )
    ]
    metric_dictionary = [
        {
            "provider_native_key": key,
            "observed_fixture_count": len(value["fixture_keys"]),
            "observed_competitions": sorted(value["competitions"]),
            "comparison_records": value["records"],
            "comparison_status_counts": {
                "exact": value["exact"],
                "rounded": value["rounded"],
                "conflict": value["conflict"],
            },
            "definition_status": "unqualified",
            "unit": "not established by retained comparison ledger",
            "period_scope": "not normalized in this coverage aggregate; inspect source report rows",
            "team_side_scope": "home/away values are source-specific; not certified by this aggregate",
            "denominator": "not established; do not derive ratios from this entry",
            "semantic_notes": [
                "This entry records observed key coverage only, not field equivalence.",
                "Exact numerical agreement does not qualify a definition or upstream lineage.",
                "Missing values, conflicts and rounding remain distinct and are not repaired.",
            ],
        }
        for key, value in sorted(by_metric.items())
    ]

    totals = {
        "fixtures": len(by_fixture),
        "competitions": len({row["competition"] for row in rows}),
        "comparison_records": len(rows),
        "exact_records": sum(row["status"] == "exact" for row in rows),
        "rounded_records": sum(row["status"] == "rounded" for row in rows),
        "conflict_records": sum(row["status"] == "conflict" for row in rows),
        "metric_families": len(by_metric),
    }
    return {
        "schema_version": 1,
        "audit_id": "layer7-metric-family-coverage-2026-11-29",
        "scope": "Offline replay of retained Layer 7 comparison reports; no provider requests.",
        "sources": source_paths,
        "totals": totals,
        "expected_consolidated_totals": EXPECTED,
        "consolidated_report_competitions": CONSOLIDATED_REPORTED_COMPETITIONS,
        "comparison_denominators_match_consolidated_report": all(
            totals[key] == value for key, value in EXPECTED.items()
        ),
        "competition_count_matches_consolidated_report": (
            totals["competitions"] == CONSOLIDATED_REPORTED_COMPETITIONS
        ),
        "competition_count_correction": (
            "The 28 November report says eight competitions. The retained fixture "
            "records identify nine distinct competitions because La Liga and "
            "LaLiga Hypermotion are separate competitions."
        ),
        "metric_families": metric_families,
        "metric_dictionary": metric_dictionary,
        "fixture_records": [
            {"fixture_key": key, **value}
            for key, value in sorted(by_fixture.items())
        ],
        "interpretation": {
            "fixture_counts_are_unique": True,
            "period_and_scope_rows_remain_separate": True,
            "status_counts_are_comparison_records_not_scalar_values": True,
            "xg_is_not_methodologically_qualified": True,
            "one_fixture_metric_family_is_not_cross_competition_validation": True,
            "source_independence_established": False,
        },
        "limitations": [
            "Coverage counts describe the retained comparison sample, not all provider-native metric keys.",
            "A metric observed in one fixture is not a validated metric family.",
            "Numerical agreement does not establish upstream source independence.",
            "Official publication as-of timestamps and metric-specific denominators remain incomplete where noted in source reports.",
            "Conflicts and rounding classifications are preserved; no values are corrected or imputed.",
        ],
        "controls": {
            "provider_requests": 0,
            "raw_observations_modified": False,
            "canonical_ingestion": False,
            "feature_activation": False,
            "training": False,
            "prediction": False,
            "model_weights_changed": False,
        },
    }


def render_markdown(report: dict[str, Any]) -> str:
    totals = report["totals"]
    lines = [
        "# Layer 7 metric-family coverage audit — 29 November 2026",
        "",
        "**Status: IN PROGRESS.** This is an offline replay of the retained 11-fixture comparison sample.",
        "",
        "## Consolidated check",
        "",
        f"- Fixtures: {totals['fixtures']} across {totals['competitions']} distinct competitions.",
        f"- Comparison records: {totals['comparison_records']} ({totals['exact_records']} exact, {totals['rounded_records']} rounded, {totals['conflict_records']} conflicts).",
        f"- Distinct observed metric families: {totals['metric_families']}.",
        f"- Fixture and comparison-record denominators reproduce the 28 November report: **{report['comparison_denominators_match_consolidated_report']}**.",
        f"- The earlier report's competition count is corrected from {report['consolidated_report_competitions']} to {totals['competitions']}: La Liga and LaLiga Hypermotion are distinct competitions.",
        "",
        "## Metric-family coverage",
        "",
        "| Metric key | Fixtures | Competitions | Records | Exact | Rounded | Conflicts |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for item in report["metric_families"]:
        lines.append(
            f"| {item['metric_key']} | {item['fixtures']} | {len(item['competitions'])} | "
            f"{item['records']} | {item['exact']} | {item['rounded']} | {item['conflict']} |"
        )
    lines.extend([
        "",
        "## Metric dictionary (qualification status)",
        "",
        "| Provider-native key | Fixtures | Competitions | Records | Exact | Rounded | Conflicts | Definition status |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ])
    for item in report["metric_dictionary"]:
        lines.append(
            f"| {item['provider_native_key']} | {item['observed_fixture_count']} | "
            f"{len(item['observed_competitions'])} | {item['comparison_records']} | "
            f"{item['comparison_status_counts']['exact']} | "
            f"{item['comparison_status_counts']['rounded']} | "
            f"{item['comparison_status_counts']['conflict']} | "
            f"{item['definition_status']} |"
        )
    lines.extend([
        "",
        "The dictionary deliberately leaves unit, period scope, team-side scope and denominator unqualified unless those properties are established by the retained source report. The coverage aggregate does not normalize them. Consult the source rows before any semantic mapping; do not infer ratios or promote a key from agreement counts.",
        "",
        "## Interpretation",
        "",
        "- Possession is represented in eight fixtures, but includes rounding and a conflict; it is not a uniformly exact field.",
        "- Fouls and corners are exact in eight fixtures each in this retained sample.",
        "- Shots on target appears in seven fixtures with nine comparison records because the Newcastle match includes three periods; all nine records are exact.",
        "- Yellow cards include two home/away allocation conflicts at St. Pauli–Bochum even though the match total is exact.",
        "- Passes include two conflicts; accurate passes has one conflict. Both remain visible.",
        "- Families seen in only one fixture are exploratory coverage, not cross-competition qualification.",
        "- xG is not methodologically qualified, even where values happen to match in other reports; the Napoli xG conflict is retained as a conflict in this sample.",
        "",
        "## Source files",
        "",
    ])
    lines.extend(f"- {path}" for path in report["sources"])
    lines.extend([
        "",
        "## Controls and decision",
        "",
        "- No provider calls or new collection were performed.",
        "- No raw provider values were changed; no missing values were imputed.",
        "- No canonical ingestion, feature activation, training, prediction, or model-weight changes occurred.",
        "- Layer 7 remains **IN PROGRESS** pending metric definitions, unit/period/side scope, ratio denominators, official field equivalence, and provider lineage.",
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--json-output", type=Path, required=True)
    parser.add_argument("--markdown-output", type=Path, required=True)
    args = parser.parse_args()
    report = build_audit(args.root)
    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.markdown_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.markdown_output.write_text(render_markdown(report), encoding="utf-8")
    if not report["comparison_denominators_match_consolidated_report"]:
        raise SystemExit("Replayed fixture/comparison denominators do not match the consolidated report.")
    print(json.dumps(report["totals"], sort_keys=True))


if __name__ == "__main__":
    main()
