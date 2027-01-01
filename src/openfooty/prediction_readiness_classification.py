"""Three-class fixture-readiness classification for the prediction surface.

Maps a diagnostic assessment (e.g. the output of
``openfooty.prediction_readiness_diagnostics.assess_fixture`` or a live view
row carrying the same fields) into the explicit production labels:

* ``READY`` — all required inputs are present;
* ``READY_WITH_APPROVED_LIMITATIONS`` — ready, but with at least one
  operator-approved limitation on record (e.g. abbreviated history in a
  newly promoted competition or an expected-minor missing input);
* ``BLOCKED`` — at least one required input is missing or insufficient.

Every classification ships a precise, human-readable explanation and the
recovery path for blocked fixtures. The module is read-only: it never queries,
never writes and never changes what is considered ready.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

CLASSIFICATION_VERSION = "prediction-readiness-three-class-v1"

BLOCKED_EXPLANATIONS: dict[str, str] = {
    "MISSING_FIXTURE_IDENTITY": "fixture, home or away identity is missing",
    "MISSING_SCHEDULE_DATE": "kickoff date is missing or malformed",
    "KICKOFF_DATE_IN_PAST": "kickoff date is already in the past",
    "MISSING_KICKOFF_CLOCK": "kickoff local clock time is missing",
    "MISSING_TIMEZONE": "kickoff timezone is missing or invalid",
    "UNKNOWN_LIFECYCLE": "fixture lifecycle status is unknown",
    "LIFECYCLE_NOT_ELIGIBLE": "fixture lifecycle status is not eligible",
    "HISTORICAL_FEATURE_COVERAGE_UNMEASURED": "historical feature coverage is not measured",
    "INSUFFICIENT_HISTORY": "recent verified history is below the required minimum",
    "MISSING_VENUE": "venue is missing",
    "MISSING_FIELD_PROVENANCE": "source field provenance is missing or unverified",
    "AWAY_INSUFFICIENT_STATISTICS": "away-side pre-kickoff statistics are insufficient",
    "HOME_INSUFFICIENT_STATISTICS": "home-side pre-kickoff statistics are insufficient",
    "ALL_CORE_INPUTS_READY_FALSE": "one or more core model inputs are not ready",
}

RECOVERY_HINT: dict[str, str] = {
    "MISSING_FIXTURE_IDENTITY": "resolve fixture identity via identity registry",
    "MISSING_SCHEDULE_DATE": "collect official schedule record",
    "KICKOFF_DATE_IN_PAST": "reconcile schedule; fixture may need lifecycle update",
    "MISSING_KICKOFF_CLOCK": "collect kickoff publication",
    "MISSING_TIMEZONE": "verify competition timezone from official schedule",
    "UNKNOWN_LIFECYCLE": "collect football data; lifecycle confirmation",
    "LIFECYCLE_NOT_ELIGIBLE": "collect football data; lifecycle confirmation",
    "HISTORICAL_FEATURE_COVERAGE_UNMEASURED": "build prediction feature bundle",
    "INSUFFICIENT_HISTORY": "collect-football-data; wait for completed matches to accumulate",
    "MISSING_VENUE": "collect venue/history coverage",
    "MISSING_FIELD_PROVENANCE": "regenerate provenance rows; verify source fields",
    "AWAY_INSUFFICIENT_STATISTICS": "collect-football-data; away-side history coverage",
    "HOME_INSUFFICIENT_STATISTICS": "collect-football-data; home-side history coverage",
    "ALL_CORE_INPUTS_READY_FALSE": "complete all core model input producers",
}


def _explanation_keys(row: Mapping[str, Any]) -> list[str]:
    keys: list[str] = []
    primary = str(row.get("primary_blocker") or "").strip()
    if primary:
        keys.append(primary)
    for secondary in row.get("secondary_blockers") or []:
        text = str(secondary).strip()
        if text and text not in keys:
            keys.append(text)
    if row.get("all_core_inputs_ready") is False:
        keys.append("ALL_CORE_INPUTS_READY_FALSE")
    for key in ("AWAY_INSUFFICIENT_STATISTICS", "HOME_INSUFFICIENT_STATISTICS"):
        if str(row.get("fixture_score_reason") or "").find(key) != -1 or key in str(
            row.get("missing_inputs") or ""
        ):
            if key not in keys:
                keys.insert(0, key)
    return keys


def classify_fixture(
    assessment: Mapping[str, Any],
    *,
    approved_limitations: Sequence[str] = (),
) -> dict[str, Any]:
    """Classify one fixture assessment into the three-class production label."""
    fixture_id = str(assessment.get("fixture_id") or "").strip()
    competition_id = str(assessment.get("competition_id") or "").strip()
    ready = bool(assessment.get("prediction_ready"))

    if not ready:
        keys = _explanation_keys(assessment) or ["BLOCKED"]
        return {
            "fixture_id": fixture_id,
            "competition_id": competition_id,
            "classification": "BLOCKED",
            "explanations": [
                {
                    "code": key,
                    "explanation": BLOCKED_EXPLANATIONS.get(key, f"insufficient input: {key}"),
                    "recovery_hint": RECOVERY_HINT.get(key, "operator review"),
                }
                for key in keys
            ],
            "approved_limitations": [],
            "blocked_reason": keys[0],
        }

    approved = [str(item) for item in approved_limitations if str(item).strip()]
    if not approved:
        return {
            "fixture_id": fixture_id,
            "competition_id": competition_id,
            "classification": "READY",
            "explanations": [{"code": "READY", "explanation": "all required inputs present"}],
            "approved_limitations": [],
            "blocked_reason": None,
        }

    return {
        "fixture_id": fixture_id,
        "competition_id": competition_id,
        "classification": "READY_WITH_APPROVED_LIMITATIONS",
        "explanations": [{"code": "READY", "explanation": "all required inputs present"}]
        + [
            {"code": item, "explanation": f"operator-approved limitation: {item}"}
            for item in approved
        ],
        "approved_limitations": approved,
        "blocked_reason": None,
    }


def classify_diagnostics(
    assessments: Sequence[Mapping[str, Any]],
    *,
    approved_limitations_by_fixture: Mapping[str, Sequence[str]] | None = None,
) -> dict[str, Any]:
    """Classify a batch and aggregate the three-class distribution."""
    approved = approved_limitations_by_fixture or {}
    fixtures = [
        classify_fixture(
            assessment,
            approved_limitations=approved.get(str(assessment.get("fixture_id")), ()),
        )
        for assessment in assessments
    ]
    counts: dict[str, int] = {"READY": 0, "READY_WITH_APPROVED_LIMITATIONS": 0, "BLOCKED": 0}
    for fixture in fixtures:
        counts[fixture["classification"]] += 1
    return {
        "schema_version": CLASSIFICATION_VERSION,
        "summary": counts,
        "fixtures": fixtures,
        "boundaries": {"rows_written": False, "classification_impacted_production": False},
    }
