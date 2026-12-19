"""Build a deterministic T-7 backtest corpus from canonical results.

The corpus uses only completed fixtures with approved identity links and a
valid final result. History availability is reconstructed under the declared
evaluation policy; the live path is never used here. Every included and
excluded fixture is accounted for.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping

from .availability_reconstruction import (
    EVALUATION_PATH,
    RECONSTRUCTED_KICKOFF_PLUS_LAG,
    load_policy as load_availability_policy,
)
from .prediction_data_adapter import _kickoff_utc, _read_csv
from .prediction_evidence_package import (
    _history_rows,
    _source_to_canonical,
)
from .strength_of_schedule import FEATURE_VERSION as SOS_FEATURE_VERSION
from .strength_of_schedule import build_strength_of_schedule_features
from .temporal_features import FEATURE_VERSION as TEMPORAL_FEATURE_VERSION
from .temporal_features import build_pre_match_team_features

CORPUS_VERSION = "openfooty-backtest-corpus-v1"
HORIZON_DAYS = 7
COMPLETED_STATUSES = frozenset({"completed", "finished", "played", "ft", "final"})
RESULT_STATUSES = frozenset({"final", "completed", "finished", "ft"})


def _text(value: object) -> str:
    return str(value or "").strip()


def _sha256(payload: object) -> str:
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _utc(value: object) -> str | None:
    text = _text(value)
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _completed_result(result: Mapping[str, str] | None) -> tuple[int, int, str] | None:
    if not result:
        return None
    status = _text(result.get("result_status")).casefold()
    if status not in RESULT_STATUSES:
        return None
    home = _text(result.get("home_score"))
    away = _text(result.get("away_score"))
    if not home.isdigit() or not away.isdigit():
        return None
    return int(home), int(away), status


def _target_row(
    fixture: Mapping[str, str],
    *,
    home_team_id: str,
    away_team_id: str,
    kickoff_utc: str,
    as_of_utc: str,
) -> dict[str, Any]:
    fixture_id = _text(fixture.get("fixture_id"))
    return {
        "fixture_id": fixture_id,
        "match_id": fixture_id,
        "source_id": _text(fixture.get("source_id")),
        "source_record_id": _text(fixture.get("source_record_id")) or fixture_id,
        "record_hash": _text(fixture.get("record_hash")).lower(),
        "source_url": _text(fixture.get("source_url")),
        # The target fixture is known at the forecast time by construction.
        # The raw collection timestamp is retained separately on the corpus row.
        "retrieved_at_utc": as_of_utc,
        "season_id": _text(fixture.get("season_id")),
        "competition_id": _text(fixture.get("competition_id")),
        "home_team_id": home_team_id,
        "away_team_id": away_team_id,
        "kickoff_utc": kickoff_utc,
    }


def _coverage_flags(
    temporal: Mapping[str, Any], sos: Mapping[str, Any], statistics_rows: int
) -> list[str]:
    flags = []
    for side in ("home_team", "away_team"):
        flags.extend(temporal[side].get("quality_flags") or [])
        if not temporal[side]["history"].get("coverage_complete"):
            flags.append(f"{side}:INCOMPLETE_LAST_10_HISTORY")
        if sos[side].get("weighted_strength_of_schedule") is None:
            flags.append(f"{side}:INCOMPLETE_STRENGTH_OF_SCHEDULE")
    if statistics_rows == 0:
        flags.append("NO_MATCH_STATISTICS")
    return sorted(set(flags))


def _exclude(
    fixture: Mapping[str, str],
    *,
    season_id: str,
    kickoff_utc: str | None,
    reasons: list[str],
) -> dict[str, Any]:
    return {
        "fixture_id": _text(fixture.get("fixture_id")),
        "competition_id": _text(fixture.get("competition_id")),
        "season_id": season_id,
        "kickoff_utc": kickoff_utc,
        "reasons": sorted(set(reasons)),
    }


def build_backtest_corpus(
    *,
    data_dir: str | Path,
    identity_registry_path: str | Path,
    competition_id: str = "de-bundesliga",
    season_ids: tuple[str, ...] = ("de-bundesliga:2025-26", "de-bundesliga:2026-27"),
    horizon_days: int = HORIZON_DAYS,
    generated_at_utc: str | None = None,
) -> dict[str, Any]:
    root = Path(data_dir)
    fixtures = _read_csv(root, "fixtures")
    results = _read_csv(root, "results")
    statistics = (
        _read_csv(root, "match_statistics")
        if (root / "match_statistics.csv").is_file()
        else []
    )
    generated = generated_at_utc or datetime.now(timezone.utc).isoformat(
        timespec="seconds"
    ).replace("+00:00", "Z")
    if _utc(generated) is None:
        raise ValueError("generated_at_utc must be timezone-aware")
    availability_policy = load_availability_policy()

    results_by_fixture: dict[str, list[Mapping[str, str]]] = {}
    for result in results:
        results_by_fixture.setdefault(_text(result.get("fixture_id")), []).append(result)
    statistics_by_fixture: Counter[str] = Counter(
        _text(row.get("fixture_id")) for row in statistics
    )

    scope = set(season_ids)
    scoped_fixtures = [
        fixture
        for fixture in fixtures
        if _text(fixture.get("competition_id")) == competition_id
        and _text(fixture.get("season_id")) in scope
        and _text(fixture.get("status")).casefold() in COMPLETED_STATUSES
    ]
    scoped_fixtures.sort(
        key=lambda row: (_text(row.get("kickoff_date")), _text(row.get("fixture_id")))
    )

    rows: list[dict[str, Any]] = []
    exclusions: list[dict[str, Any]] = []
    for fixture in scoped_fixtures:
        fixture_id = _text(fixture.get("fixture_id"))
        season_id = _text(fixture.get("season_id"))
        kickoff_utc, kickoff_error = _kickoff_utc(dict(fixture))
        reasons: list[str] = []
        if kickoff_error or not kickoff_utc:
            reasons.append(f"kickoff_unresolved:{kickoff_error or 'unknown'}")
            exclusions.append(
                _exclude(fixture, season_id=season_id, kickoff_utc=kickoff_utc, reasons=reasons)
            )
            continue

        result_rows = results_by_fixture.get(fixture_id, [])
        if len(result_rows) != 1:
            reasons.append("result_missing" if not result_rows else "result_duplicate")
        result = result_rows[0] if len(result_rows) == 1 else None
        completed = _completed_result(result)
        if result is not None and completed is None:
            reasons.append("result_not_final_or_score_invalid")
        if reasons:
            exclusions.append(
                _exclude(fixture, season_id=season_id, kickoff_utc=kickoff_utc, reasons=reasons)
            )
            continue

        previous_season_id = (
            "de-bundesliga:2025-26"
            if season_id == "de-bundesliga:2026-27"
            else "de-bundesliga:2024-25"
        )
        history_seasons = (
            [season_id]
            if previous_season_id not in scope
            else [season_id, previous_season_id]
        )
        source_to_canonical = _source_to_canonical(
            identity_registry_path,
            competition_id=competition_id,
            season_ids=history_seasons,
        )
        home_source = _text(fixture.get("home_team_id"))
        away_source = _text(fixture.get("away_team_id"))
        home_team_id = source_to_canonical.get(home_source)
        away_team_id = source_to_canonical.get(away_source)
        if not home_team_id or not away_team_id or home_team_id == away_team_id:
            reasons.append("identity_unresolved")
            exclusions.append(
                _exclude(fixture, season_id=season_id, kickoff_utc=kickoff_utc, reasons=reasons)
            )
            continue

        as_of_dt = datetime.fromisoformat(kickoff_utc.replace("Z", "+00:00")) - timedelta(
            days=horizon_days
        )
        as_of_utc = as_of_dt.astimezone(timezone.utc).isoformat(
            timespec="seconds"
        ).replace("+00:00", "Z")
        history, _missing, _history_diagnostics = _history_rows(
            fixtures,
            results,
            history_seasons,
            competition_id,
            source_to_canonical,
            as_of_kickoff_utc=as_of_utc,
            availability_mode=RECONSTRUCTED_KICKOFF_PLUS_LAG,
            availability_path=EVALUATION_PATH,
            availability_policy=availability_policy,
            reconstructed_at_utc=generated,
        )
        history = [row for row in history if _text(row.get("fixture_id")) != fixture_id]
        if not history:
            reasons.append("history_empty")
            exclusions.append(
                _exclude(fixture, season_id=season_id, kickoff_utc=kickoff_utc, reasons=reasons)
            )
            continue

        target = _target_row(
            fixture,
            home_team_id=home_team_id,
            away_team_id=away_team_id,
            kickoff_utc=kickoff_utc,
            as_of_utc=as_of_utc,
        )
        try:
            temporal = build_pre_match_team_features(
                history,
                [target],
                current_season_id=season_id,
                previous_season_id=previous_season_id,
                same_competition_only=True,
            )[0]
            sos = build_strength_of_schedule_features(
                history,
                [target],
                current_season_id=season_id,
                previous_season_id=previous_season_id,
                same_competition_only=True,
            )[0]
        except ValueError as error:
            reasons.append(f"feature_build_error:{error}")
            exclusions.append(
                _exclude(fixture, season_id=season_id, kickoff_utc=kickoff_utc, reasons=reasons)
            )
            continue

        home_history = temporal["home_team"]["history"]
        away_history = temporal["away_team"]["history"]
        if not home_history["coverage_complete"]:
            reasons.append("insufficient_history:home")
        if not away_history["coverage_complete"]:
            reasons.append("insufficient_history:away")
        if reasons:
            exclusions.append(
                _exclude(fixture, season_id=season_id, kickoff_utc=kickoff_utc, reasons=reasons)
            )
            continue

        home_goals, away_goals, result_status = completed
        outcome = (
            "home_win"
            if home_goals > away_goals
            else ("draw" if home_goals == away_goals else "away_win")
        )
        availability_counts = Counter(row["availability_basis"] for row in history)
        row = {
            "corpus_version": CORPUS_VERSION,
            "fixture_id": fixture_id,
            "competition_id": competition_id,
            "season_id": season_id,
            "home_team_id": home_team_id,
            "away_team_id": away_team_id,
            "kickoff_utc": kickoff_utc,
            "as_of_utc": as_of_utc,
            "horizon_days": horizon_days,
            "feature_version": {
                "temporal": TEMPORAL_FEATURE_VERSION,
                "strength_of_schedule": SOS_FEATURE_VERSION,
            },
            "availability": {
                "history_basis_counts": dict(sorted(availability_counts.items())),
                "history_policy_version": availability_policy["policy_version"],
                "target_availability_basis": "evaluation_as_of",
                "target_availability_utc": as_of_utc,
                "target_original_retrieved_at_utc": _utc(fixture.get("retrieved_at_utc")),
            },
            "target": {
                "source_id": _text(fixture.get("source_id")),
                "source_record_id": _text(fixture.get("source_record_id")) or fixture_id,
                "record_hash": _text(fixture.get("record_hash")).lower(),
                "source_url": _text(fixture.get("source_url")),
                "raw_retrieved_at_utc": _utc(fixture.get("retrieved_at_utc")),
            },
            "outcome": {
                "home_goals": home_goals,
                "away_goals": away_goals,
                "result": outcome,
                "result_status": result_status,
                "result_source_id": _text(result.get("source_id")),
                "result_source_url": _text(result.get("source_url")),
                "result_retrieved_at_utc": _utc(result.get("retrieved_at_utc")),
                "result_record_hash": _text(result.get("record_hash")).lower(),
            },
            "coverage": {
                "home_used_matches": home_history["used_match_count"],
                "away_used_matches": away_history["used_match_count"],
                "home_venue_matches": temporal["home_team"]["venue_history"]["used_match_count"],
                "away_venue_matches": temporal["away_team"]["venue_history"]["used_match_count"],
                "home_sos_complete": sos["home_team"]["weighted_strength_of_schedule"] is not None,
                "away_sos_complete": sos["away_team"]["weighted_strength_of_schedule"] is not None,
                "statistics_rows": statistics_by_fixture.get(fixture_id, 0),
                "flags": _coverage_flags(temporal, sos, statistics_by_fixture.get(fixture_id, 0)),
            },
            "temporal_features": temporal,
            "strength_of_schedule": sos,
            "previous_season_out_of_scope": previous_season_id not in scope,
        }
        row["row_sha256"] = _sha256(row)
        rows.append(row)

    rows.sort(key=lambda row: (row["kickoff_utc"], row["fixture_id"]))
    exclusions.sort(key=lambda row: (row["kickoff_utc"] or "", row["fixture_id"]))
    by_season = {}
    for season_id in season_ids:
        season_rows = [row for row in rows if row["season_id"] == season_id]
        season_exclusions = [row for row in exclusions if row["season_id"] == season_id]
        season_completed = [
            row for row in scoped_fixtures if _text(row.get("season_id")) == season_id
        ]
        by_season[season_id] = {
            "completed_fixtures": len(season_completed),
            "included_fixtures": len(season_rows),
            "excluded_fixtures": len(season_exclusions),
            "reconciles": len(season_completed)
            == len(season_rows) + len(season_exclusions),
            "exclusion_reason_counts": dict(
                sorted(
                    Counter(
                        reason for row in season_exclusions for reason in row["reasons"]
                    ).items()
                )
            ),
        }
    reason_counts = Counter(reason for row in exclusions for reason in row["reasons"])
    corpus_sha256 = _sha256({"rows": rows, "exclusions": exclusions})
    status = "BUILT" if rows else "BLOCKED_NO_EVALUABLE_FIXTURES"
    return {
        "schema_version": 1,
        "report_type": "backtest_corpus_t7",
        "corpus_version": CORPUS_VERSION,
        "status": status,
        "generated_at_utc": generated,
        "competition_id": competition_id,
        "season_ids": list(season_ids),
        "horizon_days": horizon_days,
        "feature_version": {
            "temporal": TEMPORAL_FEATURE_VERSION,
            "strength_of_schedule": SOS_FEATURE_VERSION,
        },
        "availability_policy_version": availability_policy["policy_version"],
        "summary": {
            "completed_fixtures": len(scoped_fixtures),
            "included_fixtures": len(rows),
            "excluded_fixtures": len(exclusions),
            "reconciles": len(scoped_fixtures) == len(rows) + len(exclusions),
            "exclusion_reason_counts": dict(sorted(reason_counts.items())),
            "by_season": by_season,
            "statistics_rows": sum(
                row["coverage"]["statistics_rows"] for row in rows
            ),
        },
        "availability": {
            "history_basis": "reconstructed_kickoff_plus_lag",
            "target_basis": "evaluation_as_of",
            "observed_history_rows": 0,
            "reconstructed_history_rows": sum(
                row["availability"]["history_basis_counts"].get(
                    RECONSTRUCTED_KICKOFF_PLUS_LAG, 0
                )
                for row in rows
            ),
        },
        "corpus_sha256": corpus_sha256,
        "rows": rows,
        "exclusions": exclusions,
    }


def write_corpus(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    digest = str(report.get("corpus_sha256") or "")
    if len(digest) != 64:
        raise ValueError("corpus_sha256 must be a 64-character digest")
    path = output / f"backtest_corpus_{digest[:16]}.json"
    payload = json.dumps(dict(report), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") != payload:
        raise FileExistsError(f"Refusing to overwrite a different corpus report: {path}")
    path.write_text(payload, encoding="utf-8")
    rows_path = path.with_suffix(".jsonl")
    rows_path.write_text(
        "".join(
            json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n"
            for row in report["rows"]
        ),
        encoding="utf-8",
    )
    exclusions_path = path.with_name(path.stem + "_exclusions.json")
    exclusions_path.write_text(
        json.dumps(
            report["exclusions"], indent=2, sort_keys=True, ensure_ascii=False
        )
        + "\n",
        encoding="utf-8",
    )
    return path


def render_markdown(report: Mapping[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# T-7 backtest corpus (BT-04)",
        "",
        f"- Status: `{report['status']}`",
        f"- Competition: `{report['competition_id']}`",
        f"- Seasons: {', '.join(f'`{season}`' for season in report['season_ids'])}",
        f"- Horizon: {report['horizon_days']} days",
        f"- Corpus SHA-256: `{report['corpus_sha256']}`",
        "",
        "| Season | Completed | Included | Excluded | Reconciles |",
        "|---|---:|---:|---:|---|",
    ]
    for season_id, item in summary["by_season"].items():
        lines.append(
            f"| {season_id} | {item['completed_fixtures']} | {item['included_fixtures']} | "
            f"{item['excluded_fixtures']} | {item['reconciles']} |"
        )
    lines.extend(
        [
            "",
            "| Exclusion reason | Count |",
            "|---|---:|",
        ]
    )
    for reason, count in summary["exclusion_reason_counts"].items():
        lines.append(f"| `{reason}` | {count} |")
    lines.extend(
        [
            "",
            "History availability is reconstructed at kickoff plus three hours under "
            "`availability-reconstruction-v1`. The target fixture is treated as known "
            "at the forecast time; the raw collection timestamp is retained separately.",
            "",
            "This is a corpus, not a model fit, probability, or model-skill claim.",
            "",
        ]
    )
    return "\n".join(lines)
