"""Offline validation of the retained bounded LALIGA Hypermotion as-of reconstruction."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Mapping


TEAMS = {
    "albacete": ("Albacete BP", "albacete_result"),
    "ad_ceuta": ("AD Ceuta FC", "ceuta_result"),
}


def _parse_date(value: Any) -> date | None:
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


def _parse_datetime(value: Any) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        return None
    return parsed


def _add_issue(issues: list[str], condition: bool, message: str) -> None:
    if not condition:
        issues.append(message)


def validate_laliga_hypermotion_asof_reconstruction(
    report: Mapping[str, Any],
) -> dict[str, Any]:
    """Validate the two reconstructed team totals and one recorded head-to-head tie.

    This validator does not reconstruct the complete 22-team table, infer an
    official page capture timestamp, establish DataSportsAPI upstream lineage,
    or approve standings for canonical/model use.
    """
    issues: list[str] = []
    provider = report.get("provider_snapshot")
    provider = provider if isinstance(provider, Mapping) else {}
    sources = report.get("official_sources")
    sources = sources if isinstance(sources, Mapping) else {}
    reconstruction = report.get("reconstruction")
    reconstruction = reconstruction if isinstance(reconstruction, Mapping) else {}
    cutoff = _parse_datetime(report.get("asof_cutoff_utc"))
    retrieved = _parse_datetime(provider.get("raw_retrieved_at_utc"))

    _add_issue(issues, cutoff is not None, "asof_cutoff_utc_missing_or_invalid")
    _add_issue(issues, retrieved is not None, "provider_retrieved_at_utc_missing_or_invalid")
    if cutoff is not None and retrieved is not None:
        _add_issue(
            issues,
            cutoff == retrieved,
            "asof_cutoff_does_not_equal_provider_retrieval_instant",
        )

    provider_rows = provider.get("rows")
    provider_rows = provider_rows if isinstance(provider_rows, Mapping) else {}
    team_checks: dict[str, dict[str, Any]] = {}
    seen_fixtures: set[tuple[str, str, str]] = set()

    for key, (team_name, result_field) in TEAMS.items():
        item = reconstruction.get(key)
        item = item if isinstance(item, Mapping) else {}
        matches = item.get("league_matches_before_cutoff")
        matches = matches if isinstance(matches, list) else []
        wins = draws = losses = 0
        team_seen: set[tuple[str, str, str]] = set()
        valid_match_count = 0

        for index, match in enumerate(matches):
            if not isinstance(match, Mapping):
                issues.append(f"{key}:match_{index}_not_an_object")
                continue
            match_date = _parse_date(match.get("date"))
            if match_date is None:
                issues.append(f"{key}:match_{index}_date_missing_or_invalid")
                continue
            if cutoff is not None and match_date >= cutoff.date():
                issues.append(f"{key}:match_{index}_not_strictly_before_cutoff")
            if match.get("competition") != "LALIGA HYPERMOTION":
                issues.append(f"{key}:match_{index}_competition_not_laliga_hypermotion")

            home = str(match.get("home") or "")
            away = str(match.get("away") or "")
            try:
                home_score = int(match.get("home_score"))
                away_score = int(match.get("away_score"))
            except (TypeError, ValueError):
                issues.append(f"{key}:match_{index}_score_missing_or_invalid")
                continue
            if home == team_name:
                goals_for, goals_against = home_score, away_score
            elif away == team_name:
                goals_for, goals_against = away_score, home_score
            else:
                issues.append(f"{key}:match_{index}_does_not_contain_team")
                continue

            expected_result = "W" if goals_for > goals_against else (
                "D" if goals_for == goals_against else "L"
            )
            if match.get(result_field) != expected_result:
                issues.append(f"{key}:match_{index}_result_label_conflicts_with_score")
            if expected_result == "W":
                wins += 1
            elif expected_result == "D":
                draws += 1
            else:
                losses += 1

            fixture_key = (str(match.get("date")), home, away)
            if fixture_key in team_seen or fixture_key in seen_fixtures:
                issues.append(f"{key}:duplicate_fixture_record")
            team_seen.add(fixture_key)
            seen_fixtures.add(fixture_key)
            valid_match_count += 1

        played = wins + draws + losses
        points = 3 * wins + draws
        expected = {
            "played": played,
            "wins": wins,
            "draws": draws,
            "losses": losses,
            "points": points,
        }
        for field, value in expected.items():
            _add_issue(
                issues,
                item.get(field) == value,
                f"{key}:{field}_does_not_reconcile_to_retained_match_results",
            )
        _add_issue(
            issues,
            item.get("matches_count_verified") is True,
            f"{key}:matches_count_not_marked_verified",
        )
        _add_issue(
            issues,
            item.get("exact_match_to_provider") is True,
            f"{key}:reconstruction_not_marked_exact_provider_match",
        )
        provider_row = provider_rows.get(key)
        provider_row = provider_row if isinstance(provider_row, Mapping) else {}
        _add_issue(
            issues,
            all(provider_row.get(field) == value for field, value in expected.items()),
            f"{key}:reconstructed_totals_do_not_match_provider_snapshot",
        )
        team_checks[key] = {
            **expected,
            "valid_match_count": valid_match_count,
            "matches_count_verified": item.get("matches_count_verified") is True,
            "exact_match_to_provider": item.get("exact_match_to_provider") is True,
        }

        excluded_cup = item.get("excluded_copa_del_rey")
        excluded_cup = excluded_cup if isinstance(excluded_cup, list) else []
        _add_issue(
            issues,
            bool(excluded_cup) and all(
                "cup" in str(row.get("reason") or "").casefold()
                for row in excluded_cup if isinstance(row, Mapping)
            ),
            f"{key}:cup_exclusion_evidence_missing",
        )
        after_cutoff = item.get("excluded_after_cutoff")
        after_cutoff = after_cutoff if isinstance(after_cutoff, list) else []
        for index, row in enumerate(after_cutoff):
            row_date = _parse_date(row.get("date")) if isinstance(row, Mapping) else None
            if cutoff is None or row_date is None or row_date < cutoff.date():
                issues.append(f"{key}:excluded_after_cutoff_{index}_not_after_cutoff")

    h2h = reconstruction.get("real_sociedad_b_albacete_tiebreak")
    h2h = h2h if isinstance(h2h, Mapping) else {}
    provider_positions = h2h.get("provider_positions")
    provider_positions = provider_positions if isinstance(provider_positions, Mapping) else {}
    _add_issue(
        issues,
        h2h.get("rff_circular_article") == "17",
        "head_to_head_rule_article_not_17",
    )
    _add_issue(
        issues,
        h2h.get("official_result_date") == "2026-08-22"
        and h2h.get("home") == "Albacete BP"
        and h2h.get("away") == "Real Sociedad B"
        and h2h.get("score") == "1-2",
        "retained_head_to_head_result_identity_or_score_mismatch",
    )
    _add_issue(
        issues,
        h2h.get("provider_points_equal") is True
        and provider_positions.get("real_sociedad_b", 999)
        < provider_positions.get("albacete", -1),
        "provider_tie_order_not_consistent_with_recorded_head_to_head_result",
    )
    _add_issue(
        issues,
        h2h.get("full_table_position_independently_reconstructed") is False,
        "full_table_position_scope_not_explicitly_limited",
    )
    _add_issue(
        issues,
        sources.get("no_exact_table_capture_timestamp") is True,
        "official_table_capture_timestamp_limit_not_preserved",
    )
    _add_issue(
        issues,
        provider.get("provider") == "DataSportsAPI"
        and provider.get("raw_sha256")
        and len(str(provider.get("raw_sha256"))) == 64,
        "provider_raw_snapshot_identity_or_hash_missing",
    )

    controls = report.get("controls")
    controls = controls if isinstance(controls, Mapping) else {}
    required_false = (
        "raw_provider_observations_modified",
        "canonical_standings_modified",
        "correction_overlay_created",
        "source_promoted",
        "model_features_changed",
        "training",
        "prediction",
        "model_weights_changed",
    )
    for key in required_false:
        _add_issue(issues, controls.get(key) is False, f"unsafe_control_enabled:{key}")
    _add_issue(issues, controls.get("provider_requests_made") == 0, "provider_requests_were_made")

    return {
        "status": "PASS_BOUNDED_RECONSTRUCTION" if not issues else "FAIL",
        "scope": "TWO_TEAM_TOTALS_AND_ONE_HEAD_TO_HEAD_TIE_ONLY",
        "asof_cutoff_utc": report.get("asof_cutoff_utc"),
        "team_checks": team_checks,
        "head_to_head_check": {
            "article": h2h.get("rff_circular_article"),
            "provider_points_equal": h2h.get("provider_points_equal"),
            "full_table_position_independently_reconstructed": h2h.get(
                "full_table_position_independently_reconstructed"
            ),
        },
        "official_table_capture_timestamp_available": (
            not bool(sources.get("no_exact_table_capture_timestamp"))
        ),
        "provider_upstream_lineage_established": False,
        "canonical_standings_eligible": False,
        "model_feature_eligible": False,
        "issues": sorted(set(issues)),
        "writes_performed": False,
    }
