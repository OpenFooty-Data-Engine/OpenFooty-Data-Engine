"""Aggregate retained pre-match squad/injury audits without exposing player details."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

INPUTS = (
    "data/verification/datasportsapi_aberdeen_prematch_availability_2026-11-28.json",
    "data/verification/datasportsapi_liverpool_prematch_availability_2026-11-28.json",
    "data/verification/datasportsapi_napoli_prematch_availability_2026-11-28.json",
    "data/verification/datasportsapi_wolves_null_injury_coverage_2026-11-28.json",
)


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))




def _first_present(mapping: dict[str, Any], *keys: str) -> Any:
    """Return the first explicitly present non-null count without inventing zero."""
    for key in keys:
        if key in mapping and mapping[key] is not None:
            return mapping[key]
    return None


def _count_summary(rows: list[dict[str, Any]], field: str) -> dict[str, int]:
    values = [row.get(field) for row in rows]
    valid = [
        value for value in values
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0
    ]
    return {
        "expected_fixtures": len(rows),
        "observed_fixtures": len(valid),
        "missing_fixtures": sum(value is None for value in values),
        "invalid_fixtures": sum(
            value is not None
            and (not isinstance(value, int) or isinstance(value, bool) or value < 0)
            for value in values
        ),
    }


def _complete_sum(rows: list[dict[str, Any]], field: str) -> int | None:
    """Aggregate only when every fixture supplies a valid non-negative integer."""
    summary = _count_summary(rows, field)
    if summary["observed_fixtures"] != summary["expected_fixtures"]:
        return None
    return sum(row[field] for row in rows)


def build_audit(root: Path) -> dict[str, Any]:
    reports = [_read(root / relative) for relative in INPUTS]
    fixtures = []
    for report, relative in zip(reports, INPUTS, strict=True):
        fixture = report["fixture"]
        comparison = report.get("comparison") or report.get("coverage") or {}
        team = (
            fixture.get("canonical_team")
            or fixture.get("team")
            or fixture.get("home_team")
            or fixture.get("opponent")
        )
        squad_count = _first_present(
            comparison, "provider_squad_player_count", "squad_player_records"
        )
        injury_count = _first_present(
            comparison, "provider_players_with_injury_object", "players_with_listed_injury"
        )
        null_count = _first_present(
            comparison, "provider_players_without_injury_object", "players_without_listed_injury"
        )
        fixtures.append({
            "source_path": relative,
            "audit_id": report.get("audit_id"),
            "competition": fixture.get("competition"),
            "team": team,
            "provider_event_id": fixture.get("provider_event_id"),
            "kickoff_utc": fixture.get("kickoff_utc"),
            "snapshot_lead_seconds": _first_present(
                fixture, "snapshot_lead_seconds", "seconds_from_retrieval_to_kickoff"
            ),
            "squad_player_records": squad_count,
            "players_with_injury_object": injury_count,
            "players_without_injury_object": null_count,
            "suspension_entries": _first_present(
                comparison, "provider_suspension_entries", "suspension_entries"
            ),
            "raw_manifest_hash_verified": comparison.get("raw_manifest_hash_verified"),
            "archive_hash_matches_retained_audit": comparison.get("archive_hash_matches_retained_audit"),
        })


    # Liverpool's per-player assessment labels are reduced to counts only.
    liverpool = reports[1]
    liverpool_players = liverpool.get("players")
    liverpool_status_counts: dict[str, int] | None = None
    liverpool_assessment_counts: dict[str, int] | None = None
    if isinstance(liverpool_players, list):
        liverpool_status_counts = {}
        liverpool_assessment_counts = {}
        for player in liverpool_players:
            status = str(player.get("provider_status") or "unknown")
            liverpool_status_counts[status] = liverpool_status_counts.get(status, 0) + 1
            assessment = str(player.get("official_assessment") or "").lower()
            if "ruled him out" in assessment:
                category = "official_ruled_out"
            elif "doubt" in assessment:
                category = "official_doubt_or_likely_unavailable"
            elif "under assessment" in assessment:
                category = "official_injury_under_assessment"
            elif "long-term" in assessment or "recovery" in assessment:
                category = "broad_long_term_recovery_corroboration"
            else:
                category = "official_assessment_other"
            liverpool_assessment_counts[category] = liverpool_assessment_counts.get(category, 0) + 1

    aberdeen = reports[0]["comparison"]
    napoli = reports[2]["comparison"]
    wolves = reports[3]["comparison"]
    return {
        "schema_version": 1,
        "audit_id": "layer8-retained-prematch-availability-aggregate-2026-11-29",
        "scope": "Offline aggregate replay of four retained DataSportsAPI pre-match squad audits.",
        "sources": list(INPUTS),
        "totals": {
            "teams": len(fixtures),
            "fixtures": len({row["provider_event_id"] for row in fixtures}),
            "competitions": len({row["competition"] for row in fixtures}),
            "squad_player_records": _complete_sum(fixtures, "squad_player_records"),
            "players_with_injury_object": _complete_sum(fixtures, "players_with_injury_object"),
            "players_without_injury_object": _complete_sum(fixtures, "players_without_injury_object"),
            "suspension_entries": _complete_sum(fixtures, "suspension_entries"),
        },
        "count_completeness": {
            field: _count_summary(fixtures, field)
            for field in (
                "squad_player_records",
                "players_with_injury_object",
                "players_without_injury_object",
                "suspension_entries",
            )
        },
        "fixture_coverage": fixtures,
        "official_comparison": {
            "aberdeen_positive_injury_records_correlated": _first_present(aberdeen, "provider_injury_records_correlated_with_official_update"),
            "aberdeen_positive_injury_records_not_assessed": _first_present(aberdeen, "provider_positive_records_not_assessed_by_this_update"),
            "liverpool_positive_injury_records_reviewed": len(liverpool_players) if isinstance(liverpool_players, list) else None,
            "liverpool_provider_status_counts": dict(sorted(liverpool_status_counts.items())),
            "liverpool_official_assessment_counts": dict(sorted(liverpool_assessment_counts.items())),
            "napoli_official_callup_names_matched": _first_present(napoli, "official_callup_names_matched_to_provider_roster"),
            "napoli_injury_objects_absent_from_callup": _first_present(napoli, "provider_injury_object_players_absent_from_official_callup"),
            "napoli_null_injury_objects_in_callup": _first_present(napoli, "official_callup_players_without_injury_object"),
            "napoli_null_injury_objects_absent_from_callup": _first_present(napoli, "provider_no_injury_object_players_absent_from_official_callup"),
            "wolves_positive_injury_records_correlated": _first_present(wolves, "provider_positive_injury_records_correlated_with_official_update"),
            "wolves_null_injury_records_contradicted_by_official_update": _first_present(wolves, "provider_null_injury_records_contradicted_by_official_pre_match_update"),
            "wolves_other_null_records_not_assessed": _first_present(wolves, "other_null_injury_records_not_assessed"),
        },
        "interpretation": {
            "null_injury_object_means_fit": False,
            "absence_from_matchday_callup_proves_injury": False,
            "matchday_callup_confirms_starting_xi": False,
            "provider_expected_return_is_confirmed_return_date": False,
            "suspension_completeness_verified": False,
            "provider_upstream_independence_established": False,
            "player_impact_score_validated": False,
            "layer8_prediction_ready": False,
        },
        "limitations": [
            "This is four selected team/fixture audits, not a representative league-wide sample.",
            "Official team-news, call-up and absence evidence have different meanings and are not collapsed into a single injury label.",
            "A player absent from a call-up is not thereby proven injured; a player with no injury object is not thereby proven fit.",
            "Zero suspension entries in these squad responses does not establish suspension completeness.",
            "Player names and free-text injury descriptions are intentionally excluded from this aggregate report.",
            "DataSportsAPI upstream source lineage is not established by these comparisons.",
        ],
        "controls": {
            "provider_requests": 0,
            "player_names_exported": False,
            "injury_descriptions_exported": False,
            "canonical_ingestion": False,
            "feature_activation": False,
            "training": False,
            "prediction": False,
            "model_weights_changed": False,
        },
    }


def render_markdown(report: dict[str, Any]) -> str:
    t = report["totals"]
    c = report["official_comparison"]
    lines = [
        "# Layer 8 retained pre-match availability audit — 29 November 2026",
        "",
        "**Status: PARTIAL.** Offline aggregation of four retained team/fixture audits.",
        "",
        "## Aggregate coverage",
        "",
        f"- {t['teams']} teams / {t['fixtures']} fixtures across {t['competitions']} competitions.",
        f"- {t['squad_player_records']} squad records: {t['players_with_injury_object']} with an injury object and {t['players_without_injury_object']} without one.",
        f"- Suspension entries: {t['suspension_entries']}; this does not prove suspension completeness.",
        "",
        "| Team | Competition | Squad records | Injury object | No injury object |",
        "|---|---|---:|---:|---:|",
    ]
    for row in report["fixture_coverage"]:
        lines.append(
            f"| {row['team']} | {row['competition']} | {row['squad_player_records']} | "
            f"{row['players_with_injury_object']} | {row['players_without_injury_object']} |"
        )
    lines.extend([
        "",
        "## Official-evidence distinctions",
        "",
        f"- Aberdeen: {c['aberdeen_positive_injury_records_correlated']} of seven positive records correlated with the official update; four were not assessed by that update.",
        "- Liverpool: all four positive records were reviewed against official team news (two provider 'out' statuses and two 'dayToDay' statuses); the official wording ranges from ruled out to doubt/under assessment, so category equivalence is not assumed.",
        "- Napoli: five provider injury-object players were absent from the official 19-player call-up. This is directional selection evidence, not proof that all five were injured. Nineteen call-up players had no provider injury object; seven no-injury-object players were outside the call-up.",
        f"- Wolves: one positive injury record correlated with the official update; one player with a null injury object was nevertheless named in official pre-match absence reporting. The other {c['wolves_other_null_records_not_assessed']} null records were not assessed.",
        "",
        "## Decision and controls",
        "",
        "- Null injury objects remain unknown, not fit.",
        "- Absence from a matchday call-up is not proof of injury; a call-up is not a confirmed starting XI.",
        "- Zero suspension entries is not a suspension completeness check.",
        "- Player names and injury descriptions are not exported in this aggregate report.",
        "- No provider calls, canonical writes, feature activation, training, prediction or model-weight changes occurred.",
        "- Layer 8 remains **PARTIAL**; the 5% player-availability model component remains inactive.",
        "",
        "## Source files",
        "",
    ])
    lines.extend(f"- {path}" for path in report["sources"])
    lines.append("")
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
    print(json.dumps(report["totals"], sort_keys=True))


if __name__ == "__main__":
    main()
