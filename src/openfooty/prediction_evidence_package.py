"""Single-fixture evidence package for the prediction app.

The package bundles the retained v2 identity/history response with
strength-of-schedule and availability evidence. It reports coverage and
readiness only: it never calculates a component score, a probability or an
invented value, and it never writes to the canonical store.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from .availability_reconstruction import (
    LIVE_PATH,
    OBSERVED_RETRIEVAL,
    AvailabilityReconstructionError,
    load_policy as load_availability_policy,
    resolve_availability,
)
from .prediction_data_adapter import _kickoff_utc, _read_csv, _utc
from .prediction_policy import load_policy
from .prediction_response_v2 import (
    _previous_season_id,
    build_prediction_response_v2,
)
from .strength_of_schedule import build_strength_of_schedule_features
from .tactical_rule_score import build_rule_scored_tactics, v3_tactics_block

PACKAGE_VERSION = "openfooty-prediction-evidence-package-v1"
COMPLETED_STATUSES = frozenset(
    {"finished", "completed", "played", "ft", "aet", "pen"}
)
RESULT_STATUSES = frozenset({"final", "completed", "finished", "ft"})
UNAVAILABLE_STATES = frozenset({"postponed", "cancelled", "canceled", "abandoned", "suspended"})
CONFIRMED_STATES = frozenset({"scheduled", "confirmed", "fixture_confirmed"})
HASH_RE = re.compile(r"^[0-9a-f]{64}$")


class PredictionEvidencePackageError(ValueError):
    """The retained evidence cannot be assembled into a safe package."""


def _sha256(payload: Any) -> str:
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _file_hashes(root: Path, names: tuple[str, ...]) -> dict[str, str]:
    hashes = {}
    for name in names:
        path = root / name
        if path.is_file():
            hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def _source_value(row: Mapping[str, str], field: str) -> str:
    return (row.get(field) or "").strip()


def _completed_result(
    fixture_id: str, results_by_fixture: Mapping[str, list[dict[str, str]]]
) -> tuple[dict[str, str] | None, str | None]:
    rows = results_by_fixture.get(fixture_id, [])
    if not rows:
        return None, "missing_result"
    if len(rows) != 1:
        return None, "duplicate_result"
    result = rows[0]
    if (result.get("result_status") or "").strip().casefold() not in RESULT_STATUSES:
        return None, "result_not_final"
    try:
        int((result.get("home_score") or "").strip())
        int((result.get("away_score") or "").strip())
    except ValueError:
        return None, "score_invalid"
    return result, None


def _source_to_canonical(
    team_registry_path: str | Path, *, competition_id: str, season_ids: list[str]
) -> dict[str, str]:
    path = Path(team_registry_path)
    if not path.is_file():
        return {}
    registry = json.loads(path.read_text(encoding="utf-8"))
    active = set(season_ids)
    mapping: dict[str, str] = {}
    for link in registry.get("source_links", []):
        if (
            link.get("link_status") != "approved"
            or str(link.get("source_competition_id") or "") != competition_id
            or str(link.get("source_season_id") or "") not in active
        ):
            continue
        source_team_id = str(link.get("source_team_id") or "").strip()
        canonical_team_id = str(link.get("canonical_team_id") or "").strip()
        if not source_team_id or not canonical_team_id:
            continue
        if source_team_id in mapping and mapping[source_team_id] != canonical_team_id:
            mapping.pop(source_team_id, None)
            continue
        mapping[source_team_id] = canonical_team_id
    return mapping


def _optional_csv(root: Path, name: str) -> list[dict[str, str]]:
    path = root / f"{name}.csv"
    if not path.is_file():
        return []
    return _read_csv(root, name)


def _rule_scored_tactics_assessment(
    root: Path,
    *,
    team_registry_path: str | Path,
    competition_id: str,
    season_id: str,
    home_team_id: str,
    away_team_id: str,
    target_kickoff_utc: str,
    as_of_utc: str,
) -> dict[str, Any] | None:
    """Return a pre-kickoff, as-of rule-scored assessment or None.

    Only canonical statistics observed before the target kickoff and retrieved
    by the forecast cutoff are used. A team with fewer than three reviewed
    matches is not ranked, and no missing metric is replaced with a neutral
    value.
    """
    try:
        target_kickoff = datetime.fromisoformat(target_kickoff_utc.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError):
        return None
    if target_kickoff.tzinfo is None:
        return None
    cutoff = _utc(as_of_utc, "as_of_utc")
    if cutoff is None:
        return None

    fixtures = _optional_csv(root, "fixtures")
    statistics = _optional_csv(root, "match_statistics")
    if not fixtures or not statistics:
        return None
    source_to_canonical = _source_to_canonical(
        team_registry_path,
        competition_id=competition_id,
        season_ids=[season_id],
    )
    if not source_to_canonical:
        return None

    eligible_fixtures: dict[str, dict[str, str]] = {}
    for row in fixtures:
        if str(row.get("competition_id") or "") != competition_id:
            continue
        if str(row.get("season_id") or "") != season_id:
            continue
        kickoff, _ = _kickoff_utc(row)
        if kickoff is None:
            continue
        try:
            kickoff_at = datetime.fromisoformat(kickoff.replace("Z", "+00:00"))
        except ValueError:
            continue
        if kickoff_at >= target_kickoff:
            continue
        eligible_fixtures[str(row.get("fixture_id") or "")] = row

    stats_by_fixture: dict[str, dict[str, dict[str, float]]] = {}
    for row in statistics:
        fixture_id = str(row.get("fixture_id") or "")
        if fixture_id not in eligible_fixtures:
            continue
        metric = str(row.get("statistic") or "")
        if metric not in {"shots", "shots_on_target"}:
            continue
        retrieved = _utc(row.get("retrieved_at_utc"), "retrieved_at_utc")
        if retrieved is None or retrieved > cutoff:
            continue
        try:
            value = float(str(row.get("value") or ""))
        except ValueError:
            continue
        team_id = str(row.get("team_id") or "")
        stats_by_fixture.setdefault(fixture_id, {}).setdefault(team_id, {})[metric] = value

    totals: dict[str, dict[str, float]] = {}
    matches: dict[str, set[str]] = {}
    for fixture_id, teams in stats_by_fixture.items():
        fixture = eligible_fixtures[fixture_id]
        home_source = str(fixture.get("home_team_id") or "")
        away_source = str(fixture.get("away_team_id") or "")
        if home_source not in teams or away_source not in teams:
            continue
        home_canonical = source_to_canonical.get(home_source)
        away_canonical = source_to_canonical.get(away_source)
        if not home_canonical or not away_canonical:
            continue
        home_stats = teams[home_source]
        away_stats = teams[away_source]
        required = {"shots", "shots_on_target"}
        if not required.issubset(home_stats) or not required.issubset(away_stats):
            continue
        for canonical, own, opponent in (
            (home_canonical, home_stats, away_stats),
            (away_canonical, away_stats, home_stats),
        ):
            bucket = totals.setdefault(
                canonical,
                {
                    "shots_for": 0.0,
                    "shots_against": 0.0,
                    "sot_for": 0.0,
                    "sot_against": 0.0,
                },
            )
            bucket["shots_for"] += own["shots"]
            bucket["shots_against"] += opponent["shots"]
            bucket["sot_for"] += own["shots_on_target"]
            bucket["sot_against"] += opponent["shots_on_target"]
            matches.setdefault(canonical, set()).add(fixture_id)

    team_rates: dict[str, dict[str, float]] = {}
    for canonical, bucket in totals.items():
        count = len(matches.get(canonical, set()))
        total_shots = bucket["shots_for"] + bucket["shots_against"]
        if count < 3 or total_shots <= 0:
            continue
        team_rates[canonical] = {
            "shot_share": bucket["shots_for"] / total_shots,
            "shots_on_target_for_per_match": bucket["sot_for"] / count,
            "shots_on_target_against_per_match": bucket["sot_against"] / count,
        }
    if home_team_id not in team_rates or away_team_id not in team_rates:
        return None
    matches_reviewed = min(
        len(matches[home_team_id]),
        len(matches[away_team_id]),
    )
    if matches_reviewed < 3:
        return None
    assessment = build_rule_scored_tactics(
        home_team_id=home_team_id,
        away_team_id=away_team_id,
        team_rates=team_rates,
        matches_reviewed=matches_reviewed,
        cross_division=False,
    )
    return assessment if assessment.get("available") is True else None


def _history_rows(
    fixtures: list[dict[str, str]],
    results: list[dict[str, str]],
    season_ids: list[str],
    competition_id: str,
    source_to_canonical: Mapping[str, str],
    *,
    as_of_kickoff_utc: str,
    availability_mode: str = OBSERVED_RETRIEVAL,
    availability_path: str = LIVE_PATH,
    availability_policy: Mapping[str, Any] | None = None,
    reconstructed_at_utc: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, int], list[str]]:
    """Build the shared feature-row schema from canonical fixture/result rows."""
    if availability_policy is None:
        availability_policy = load_availability_policy()
    results_by_fixture: dict[str, list[dict[str, str]]] = {}
    for result in results:
        results_by_fixture.setdefault((result.get("fixture_id") or "").strip(), []).append(result)

    active = set(season_ids)
    seen: dict[str, int] = {}
    for fixture in fixtures:
        if (
            (fixture.get("competition_id") or "").strip() == competition_id
            and (fixture.get("season_id") or "").strip() in active
        ):
            fixture_id = (fixture.get("fixture_id") or "").strip()
            if fixture_id:
                seen[fixture_id] = seen.get(fixture_id, 0) + 1

    rows: list[dict[str, Any]] = []
    missing_results: dict[str, int] = {}
    diagnostics: list[str] = []
    for fixture in fixtures:
        if (fixture.get("competition_id") or "").strip() != competition_id:
            continue
        season_id = (fixture.get("season_id") or "").strip()
        if season_id not in active:
            continue
        fixture_id = (fixture.get("fixture_id") or "").strip()
        home_source = (fixture.get("home_team_id") or "").strip()
        away_source = (fixture.get("away_team_id") or "").strip()
        home_team_id = source_to_canonical.get(home_source)
        away_team_id = source_to_canonical.get(away_source)
        if not fixture_id or not home_team_id or not away_team_id or home_team_id == away_team_id:
            diagnostics.append("history_team_identity_unresolved")
            continue
        if seen.get(fixture_id, 0) > 1:
            diagnostics.append("history_fixture_identity_duplicate")
            continue
        if (fixture.get("status") or "").strip().casefold() not in COMPLETED_STATUSES:
            continue
        kickoff, kickoff_error = _kickoff_utc(fixture)
        if kickoff_error or not kickoff:
            diagnostics.append(f"history_kickoff_{kickoff_error or 'unresolved'}")
            continue
        result, result_error = _completed_result(fixture_id, results_by_fixture)
        if result is None:
            for team_id in (home_team_id, away_team_id):
                missing_results[team_id] = missing_results.get(team_id, 0) + 1
            diagnostics.append(f"history_{result_error}")
            continue
        source_id = _source_value(fixture, "source_id")
        source_record_id = _source_value(fixture, "source_record_id") or fixture_id
        record_hash = _source_value(fixture, "record_hash").lower()
        source_url = _source_value(result, "source_url") or _source_value(fixture, "source_url")
        # A history row is available when its result was retrieved, not when
        # the fixture was first listed. Fall back to the fixture timestamp for
        # older snapshots that do not carry a result retrieval time.
        retrieved = _utc(
            result.get("retrieved_at_utc") or fixture.get("retrieved_at_utc"),
            "retrieved_at_utc",
        )
        if (
            not source_id
            or not source_url
            or not retrieved
            or not HASH_RE.fullmatch(record_hash)
        ):
            diagnostics.append("history_fixture_provenance_incomplete")
            continue
        try:
            availability = resolve_availability(
                source_id=source_id,
                dataset="results",
                kickoff_utc=kickoff,
                retrieved_at_utc=retrieved,
                mode=availability_mode,
                path=availability_path,
                policy=availability_policy,
                reconstructed_at_utc=reconstructed_at_utc,
            )
        except AvailabilityReconstructionError as error:
            diagnostics.append(f"history_availability_rejected:{error}")
            continue
        if availability["availability_utc"] >= as_of_kickoff_utc:
            if availability["availability_basis"] == OBSERVED_RETRIEVAL:
                diagnostics.append("history_fixture_retrieved_after_forecast_time")
            else:
                diagnostics.append("history_fixture_availability_after_forecast_time")
            continue
        row = {
            "match_id": fixture_id,
            "fixture_id": fixture_id,
            "source_id": source_id,
            "source_record_id": source_record_id,
            "season_id": season_id,
            "competition_id": competition_id,
            "home_team_id": home_team_id,
            "away_team_id": away_team_id,
            "record_hash": record_hash,
            "source_url": source_url,
            "retrieved_at_utc": retrieved,
            "kickoff_utc": kickoff,
            "status": "completed",
            "home_goals": int((result.get("home_score") or "").strip()),
            "away_goals": int((result.get("away_score") or "").strip()),
            **availability,
        }
        rows.append(row)
    return rows, missing_results, sorted(set(diagnostics))


def _target_row(
    response: Mapping[str, Any], *, kickoff_at_utc: str
) -> dict[str, Any]:
    fixture = response["fixture"]
    identity = fixture["canonical_identity"]
    source = fixture["source_identity"]
    provenance = fixture["provenance"]
    record_hash = str(source.get("source_record_hash") or "").strip().lower()
    if not HASH_RE.fullmatch(record_hash):
        raise PredictionEvidencePackageError(
            "Canonical fixture source identity has no 64-character record hash."
        )
    return {
        "match_id": identity["fixture_id"],
        "fixture_id": identity["fixture_id"],
        "source_id": source["source_id"],
        "source_record_id": source["source_fixture_id"],
        "season_id": fixture["season_id"],
        "competition_id": fixture["competition_id"],
        "home_team_id": identity["home_team_id"],
        "away_team_id": identity["away_team_id"],
        "record_hash": record_hash,
        "source_url": provenance["source_url"],
        "retrieved_at_utc": provenance["retrieved_at_utc"],
        "kickoff_utc": kickoff_at_utc,
        "status": "scheduled",
    }


def build_strength_of_schedule_evidence(
    response: Mapping[str, Any],
    *,
    data_dir: str | Path,
    team_registry_path: str | Path,
    now: datetime | None = None,
    as_of_utc: str | None = None,
) -> tuple[dict[str, Any] | None, list[str], list[str], dict[str, int]]:
    """Build the SOS feature for the response fixture from retained CSVs."""
    generated = now or datetime.now(timezone.utc)
    if generated.tzinfo is None or generated.utcoffset() is None:
        raise ValueError("now must be timezone-aware.")
    root = Path(data_dir)
    missing: list[str] = []
    blockers: list[str] = []
    try:
        fixtures = _read_csv(root, "fixtures")
        results = _read_csv(root, "results")
    except Exception as error:  # noqa: BLE001 - surfaced as an explicit blocker
        return None, ["strength_of_schedule.fixtures_or_results"], [
            f"strength_of_schedule_dataset_unavailable:{type(error).__name__}"
        ], {}
    seasons_path = root / "seasons.csv"
    if not seasons_path.is_file():
        return None, ["strength_of_schedule.seasons_dataset"], [
            "strength_of_schedule_season_catalogue_missing"
        ], {}
    seasons = _read_csv(root, "seasons")
    fixture = response.get("fixture")
    if not isinstance(fixture, Mapping):
        return None, ["strength_of_schedule.fixture_identity"], [
            "strength_of_schedule_fixture_missing"
        ], {}
    competition_id = str(fixture.get("competition_id") or "")
    season_id = str(fixture.get("season_id") or "")
    kickoff = (fixture.get("kickoff") or {}).get("kickoff_at_utc")
    if not competition_id or not season_id or not kickoff:
        return None, ["strength_of_schedule.target_identity"], [
            "strength_of_schedule_target_identity_incomplete"
        ], {}
    as_of = as_of_utc or str(kickoff)
    previous_season_id = _previous_season_id(seasons, competition_id, season_id)
    if not previous_season_id:
        return None, ["strength_of_schedule.previous_season"], [
            "strength_of_schedule_previous_season_unresolved"
        ], {}
    source_to_canonical = _source_to_canonical(
        team_registry_path,
        competition_id=competition_id,
        season_ids=[season_id, previous_season_id],
    )
    history_rows, missing_results, history_diagnostics = _history_rows(
        fixtures, results, [season_id, previous_season_id], competition_id,
        source_to_canonical, as_of_kickoff_utc=as_of,
    )
    if history_diagnostics:
        missing.extend(f"strength_of_schedule.history.{item}" for item in history_diagnostics)
    try:
        target = _target_row(response, kickoff_at_utc=str(kickoff))
    except (KeyError, PredictionEvidencePackageError) as error:
        return None, ["strength_of_schedule.target_row"], [str(error)], missing_results
    try:
        features = build_strength_of_schedule_features(
            history_rows,
            [target],
            current_season_id=season_id,
            previous_season_id=previous_season_id,
            as_of_kickoff_utc=as_of,
        )
    except ValueError as error:
        return None, ["strength_of_schedule.feature_validation"], [str(error)], missing_results
    if not features:
        return None, ["strength_of_schedule.feature"], [
            "strength_of_schedule_feature_not_produced"
        ], missing_results
    return features[0], missing, blockers, missing_results


def _availability_evidence(
    root: Path,
    team_ids: Mapping[str, str],
    kickoff_at_utc: str,
    fixture_id: str | None = None,
) -> dict[str, dict[str, Any]]:
    """Read optional availability.csv; absence is unknown, never available."""
    output = {
        side: {
            "status": "unknown",
            "players": [],
            "starting_xi": [],
            "source_provenance": [],
        }
        for side in ("home", "away")
    }
    path = root / "availability.csv"
    if not path.is_file():
        return output
    kickoff = datetime.fromisoformat(kickoff_at_utc.replace("Z", "+00:00"))
    rows = _read_csv(root, "availability")
    for side, team_id in team_ids.items():
        players = []
        starting = []
        provenance = []
        statuses = set()
        for row in rows:
            row_fixture_id = (row.get("fixture_id") or "").strip()
            if fixture_id is not None and row_fixture_id != fixture_id:
                continue
            if (row.get("team_id") or "").strip() != team_id:
                continue
            retrieved = _utc(row.get("retrieved_at_utc"), "retrieved_at_utc")
            source_id = (row.get("source_id") or "").strip()
            source_url = (row.get("source_url") or "").strip()
            if not retrieved or not source_id or not source_url:
                continue
            if datetime.fromisoformat(retrieved.replace("Z", "+00:00")) >= kickoff:
                continue
            status = (row.get("availability") or "unknown").strip().casefold()
            if status not in {"available", "unavailable", "doubtful", "unknown"}:
                status = "unknown"
            statuses.add(status)
            player = {
                "player_id": (row.get("player_id") or "").strip() or None,
                "player_name": (row.get("player_name") or "").strip() or None,
                "status": status,
            }
            players.append(player)
            if (row.get("starting_xi") or "").strip().casefold() in {"true", "1", "yes"}:
                starting.append(player)
            provenance.append({
                "source_id": source_id,
                "source_record_id": (row.get("source_record_id") or "").strip() or None,
                "source_url": source_url,
                "retrieved_at_utc": retrieved,
                "validation_status": "accepted",
            })
        if statuses:
            if statuses == {"available"}:
                team_status = "confirmed_available"
            elif statuses <= {"unavailable", "doubtful"}:
                team_status = "confirmed_unavailable"
            elif "doubtful" in statuses:
                team_status = "doubtful"
            else:
                team_status = "mixed"
        else:
            team_status = "unknown"
        output[side] = {
            "status": team_status,
            "players": players,
            "starting_xi": starting,
            "source_provenance": provenance,
        }
    return output


def _tactical_coverage(profile: Mapping[str, Any] | None) -> tuple[int, str]:
    tactics = profile.get("tactics") if isinstance(profile, Mapping) else None
    if isinstance(tactics, Mapping) and tactics.get("assessment_basis") == "rule_scored":
        reviewed = tactics.get("matches_reviewed")
        values = [tactics.get(name) for name in (
            "playing_style", "defensive_structure", "attacking_approach",
            "tactical_compatibility",
        )]
        if (
            isinstance(reviewed, int)
            and not isinstance(reviewed, bool)
            and reviewed >= 3
            and all(
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and 0 <= value <= 100
                for value in values
            )
        ):
            return reviewed, "rule_scored"
    matches = profile.get("recent_matches", []) if isinstance(profile, Mapping) else []
    reviewed = sum(bool(match.get("statistics")) for match in matches)
    if reviewed < 3:
        return reviewed, "none"
    # A provisional assessment is the strongest claim this evidence can support
    # until the measured tactical pipeline supplies validated metrics.
    return reviewed, "provisional"


def _team_coverage(
    side: str,
    profile: Mapping[str, Any] | None,
    sos_team: Mapping[str, Any] | None,
    availability: Mapping[str, Any],
    missing_results: int,
    policy: Mapping[str, Any],
) -> dict[str, Any]:
    venue = "home" if side == "home" else "away"
    matches = profile.get("recent_matches", []) if isinstance(profile, Mapping) else []
    recent_count = len(matches)
    venue_count = sum(match.get("venue") == venue for match in matches)
    opponents = sos_team.get("opponents", []) if isinstance(sos_team, Mapping) else []
    full_rated = sum(
        bool((row.get("opponent_strength") or {}).get("coverage_complete"))
        for row in opponents
    )
    # Individually rated opponents are counted even when the full 10-match
    # window is incomplete. The weighted SOS value remains null in that case;
    # no partial weighting is invented.
    rated = full_rated
    if isinstance(sos_team, Mapping):
        rated = int(sos_team.get("rated_opponent_count", full_rated))
    tactical_matches, tactical_status = _tactical_coverage(profile)
    return {
        "venue": venue,
        "recent_matches": recent_count,
        "venue_matches": venue_count,
        "rated_opponents": rated,
        "full_rated_opponents": full_rated,
        "tactical_matches": tactical_matches,
        "tactical_status": tactical_status,
        "availability_status": availability.get("status", "unknown"),
        "starting_xi_count": len(availability.get("starting_xi", [])),
        "missing_results": missing_results,
    }


def _readiness(
    fixture: Mapping[str, Any],
    coverage: Mapping[str, Mapping[str, Any]],
    *,
    policy: Mapping[str, Any],
) -> dict[str, Any]:
    blockers: list[str] = []
    flags: list[str] = []
    thresholds = policy["thresholds"]
    if fixture.get("identity_status") != "evidence_reviewed":
        blockers.append("fixture_identity_not_evidence_reviewed")
    lifecycle = str(fixture.get("lifecycle_status") or "").strip().casefold()
    if lifecycle in UNAVAILABLE_STATES:
        blockers.append(f"fixture_{lifecycle}")
    elif lifecycle not in CONFIRMED_STATES:
        blockers.append("fixture_unconfirmed")
    if not fixture.get("selection_ready"):
        blockers.append("fixture_selection_not_ready")
    if not fixture.get("kickoff_at_utc"):
        blockers.append("fixture_kickoff_clock_missing")
    source = fixture.get("source") or {}
    if not source.get("source_url") or not source.get("retrieved_at_utc"):
        blockers.append("fixture_provenance_missing")
    if fixture.get("kickoff_may_move"):
        flags.append("kickoff_may_move")
    for side in ("home", "away"):
        team = coverage[side]
        for key, name in (
            ("recent_matches", "recent_matches"),
            ("venue_matches", "venue_matches"),
            ("rated_opponents", "rated_opponents"),
        ):
            value = int(team[key])
            minimum = int(thresholds[name]["minimum"])
            full = int(thresholds[name]["full"])
            if value < minimum:
                blockers.append(f"{side}:{key}")
            elif value < full:
                flags.append(f"{side}:few_{key}")
        if team["tactical_status"] == "none":
            blockers.append(f"{side}:tactics")
        elif team["tactical_status"] == "provisional":
            if team["tactical_matches"] < int(thresholds["provisional_tactics_min_matches_reviewed"]):
                blockers.append(f"{side}:tactics_insufficient_review")
            else:
                flags.append(f"{side}:tactics_provisional")
        if team["availability_status"] == "unknown":
            flags.append(f"{side}:availability_unknown")
        if team["missing_results"]:
            blockers.append(f"{side}:missing_results")
    blockers = sorted(set(blockers))
    flags = sorted(set(flags))
    status = "BLOCKED" if blockers else ("LIMITED" if flags else "FULL")
    return {
        "status": status,
        "blockers": blockers,
        "flags": flags,
        "policy_version": policy["policy_version"],
    }


def _validate_package(package: Mapping[str, Any]) -> None:
    from jsonschema import Draft202012Validator, FormatChecker

    schema_path = Path(__file__).resolve().parents[2] / "contracts" / "prediction-evidence-package.v1.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(dict(package))


def build_prediction_evidence_package(
    request: dict[str, Any],
    *,
    data_dir: str | Path,
    team_registry_path: str | Path,
    fixture_registry_path: str | Path,
    schedule_evidence_path: str | Path,
    freshness_limit_hours: float,
    policy: Mapping[str, Any] | None = None,
    now: datetime | None = None,
    as_of_utc: str | None = None,
    allow_historical_season: bool = False,
) -> dict[str, Any]:
    """Build and schema-validate one read-only evidence package."""
    generated = now or datetime.now(timezone.utc)
    if generated.tzinfo is None or generated.utcoffset() is None:
        raise ValueError("now must be timezone-aware.")
    current_policy = policy or load_policy()
    root = Path(data_dir)
    response = build_prediction_response_v2(
        request,
        data_dir=root,
        team_registry_path=team_registry_path,
        fixture_registry_path=fixture_registry_path,
        schedule_evidence_path=schedule_evidence_path,
        freshness_limit_hours=freshness_limit_hours,
        now=generated,
        as_of_utc=as_of_utc,
        allow_historical_season=allow_historical_season,
    )
    fixture = response.get("fixture")
    missing: list[str] = []
    blockers: list[str] = []
    if response.get("response_status") != "DATA_AVAILABLE" or not isinstance(fixture, Mapping):
        package = {
            "contract_version": PACKAGE_VERSION,
            "request_correlation_id": response["request_correlation_id"],
            "generated_at_utc": response["generated_at_utc"],
            "response_status": response["response_status"],
            "fixture": None,
            "response_v2": response,
            "strength_of_schedule": None,
            "availability": None,
            "coverage": None,
            "readiness": {
                "status": "BLOCKED",
                "blockers": sorted(set(response["diagnostics"].get("blockers", [])))
                or ["fixture_evidence_unavailable"],
                "flags": [],
                "policy_version": current_policy["policy_version"],
            },
            "missing_fields": sorted(set(response["diagnostics"].get("missing_fields", []))),
            "blockers": sorted(set(response["diagnostics"].get("blockers", []))),
            "source_snapshot": {
                "data_dir": str(root),
                "files": _file_hashes(
                    root,
                    ("fixtures.csv", "results.csv", "teams.csv", "match_statistics.csv", "seasons.csv", "availability.csv"),
                ),
                "generated_at_utc": response["generated_at_utc"],
            },
        }
        package["package_sha256"] = _sha256(package)
        _validate_package(package)
        return package

    identity = fixture["canonical_identity"]
    kickoff = (fixture.get("kickoff") or {}).get("kickoff_at_utc")
    fixture_summary = {
        "fixture_id": identity.get("fixture_id"),
        "competition_id": fixture.get("competition_id"),
        "season_id": fixture.get("season_id"),
        "home_team_id": identity.get("home_team_id"),
        "away_team_id": identity.get("away_team_id"),
        "home_team": fixture.get("home_team_name"),
        "away_team": fixture.get("away_team_name"),
        "kickoff_at_utc": kickoff,
        "lifecycle_status": (fixture.get("lifecycle") or {}).get("confirmed_status"),
        "confirmation_status": (fixture.get("lifecycle") or {}).get("confirmation_status"),
        "identity_status": identity.get("status"),
        "selection_ready": bool((response.get("fixture_readiness") or {}).get("selection_ready")),
        "kickoff_may_move": (fixture.get("lifecycle") or {}).get("confirmation_status") != "confirmed",
        "source": {
            "source_id": (fixture.get("source_identity") or {}).get("source_id"),
            "source_fixture_id": (fixture.get("source_identity") or {}).get("source_fixture_id"),
            "source_url": (fixture.get("provenance") or {}).get("source_url"),
            "retrieved_at_utc": (fixture.get("provenance") or {}).get("retrieved_at_utc"),
            "record_hash": (fixture.get("source_identity") or {}).get("source_record_hash"),
            "parser_version": (fixture.get("provenance") or {}).get("parser_version"),
        },
        "freshness": dict(fixture.get("freshness") or {}),
    }

    tactical_assessment = _rule_scored_tactics_assessment(
        root,
        team_registry_path=team_registry_path,
        competition_id=str(fixture.get("competition_id") or ""),
        season_id=str(fixture.get("season_id") or ""),
        home_team_id=str(identity.get("home_team_id") or ""),
        away_team_id=str(identity.get("away_team_id") or ""),
        target_kickoff_utc=str(kickoff or ""),
        as_of_utc=str(as_of_utc or response["generated_at_utc"]),
    )
    if tactical_assessment is not None:
        for side in ("home", "away"):
            profile = (response.get("team_profiles") or {}).get(side)
            if isinstance(profile, dict):
                profile["tactics"] = v3_tactics_block(tactical_assessment, side)

    sos, sos_missing, sos_blockers, missing_results = build_strength_of_schedule_evidence(
        response, data_dir=root, team_registry_path=team_registry_path,
        now=generated, as_of_utc=as_of_utc,
    )
    missing.extend(sos_missing)
    blockers.extend(sos_blockers)

    team_ids = {
        "home": str(identity.get("home_team_id") or ""),
        "away": str(identity.get("away_team_id") or ""),
    }
    availability = _availability_evidence(
        root, team_ids, str(kickoff), fixture_id=str(identity.get("fixture_id") or "") or None
    )
    profiles = response.get("team_profiles") or {}
    if sos is None:
        sos_teams = {"home": None, "away": None}
    else:
        sos_teams = {"home": sos.get("home_team"), "away": sos.get("away_team")}

    coverage = {
        side: _team_coverage(
            side,
            profiles.get(side),
            sos_teams[side],
            availability[side],
            missing_results.get(team_ids[side], 0),
            current_policy,
        )
        for side in ("home", "away")
    }
    readiness = _readiness(fixture_summary, coverage, policy=current_policy)
    blockers.extend(readiness["blockers"])

    package = {
        "contract_version": PACKAGE_VERSION,
        "request_correlation_id": response["request_correlation_id"],
        "generated_at_utc": response["generated_at_utc"],
        "response_status": response["response_status"],
        "fixture": fixture_summary,
        "response_v2": response,
        "strength_of_schedule": sos,
        "availability": availability,
        "coverage": coverage,
        "readiness": readiness,
        "missing_fields": sorted(set(missing)),
        "blockers": sorted(set(blockers)),
        "source_snapshot": {
            "data_dir": str(root),
            "files": _file_hashes(
                root,
                ("fixtures.csv", "results.csv", "teams.csv", "match_statistics.csv", "seasons.csv", "availability.csv"),
            ),
            "generated_at_utc": response["generated_at_utc"],
        },
    }
    package["package_sha256"] = _sha256(package)
    _validate_package(package)
    return package


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", required=True)
    parser.add_argument("--data-dir", default="snapshot/processed")
    parser.add_argument("--team-registry", required=True)
    parser.add_argument("--fixture-registry", required=True)
    parser.add_argument("--schedule-evidence", required=True)
    parser.add_argument("--freshness-limit-hours", type=float, default=24.0)
    parser.add_argument("--as-of-utc", default=None)
    parser.add_argument("--allow-historical-season", action="store_true")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    request = json.loads(Path(args.request).read_text(encoding="utf-8"))
    package = build_prediction_evidence_package(
        request,
        data_dir=args.data_dir,
        team_registry_path=args.team_registry,
        fixture_registry_path=args.fixture_registry,
        schedule_evidence_path=args.schedule_evidence,
        freshness_limit_hours=args.freshness_limit_hours,
        as_of_utc=args.as_of_utc,
        allow_historical_season=args.allow_historical_season,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(package, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "contract_version": package["contract_version"],
        "response_status": package["response_status"],
        "readiness": package["readiness"]["status"],
        "package_sha256": package["package_sha256"],
        "output": str(output),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
