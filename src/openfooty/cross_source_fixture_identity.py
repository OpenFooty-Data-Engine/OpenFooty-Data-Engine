"""Fail-closed validator for additive cross-source fixture identity links.

This contract relates two source-native fixture records to one canonical fixture.
It does not equate provider IDs, infer aliases/timezones, create canonical IDs,
or approve candidate links. P11's same-source binding remains unchanged.
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone
from uuid import UUID
from typing import Any

REGISTRY_VERSION = "openfooty-cross-source-fixture-identity-v1"


class CrossSourceFixtureIdentityError(ValueError):
    """Raised when a cross-source fixture identity registry is inconsistent."""


def _text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CrossSourceFixtureIdentityError(f"{field} must be a non-empty string")
    return value.strip()


def _uuid(value: Any, field: str, *, nullable: bool = False) -> str | None:
    if nullable and value is None:
        return None
    text = _text(value, field)
    try:
        canonical = str(UUID(text))
    except (ValueError, AttributeError) as error:
        raise CrossSourceFixtureIdentityError(f"{field} must be a canonical UUID") from error
    if canonical != text:
        raise CrossSourceFixtureIdentityError(f"{field} must use lowercase canonical UUID form")
    return text


def _utc(value: Any, field: str, *, nullable: bool = False) -> datetime | None:
    if nullable and value is None:
        return None
    text = _text(value, field)
    if not text.endswith("Z"):
        raise CrossSourceFixtureIdentityError(f"{field} must be an explicit UTC timestamp ending in Z")
    try:
        parsed = datetime.fromisoformat(text[:-1] + "+00:00")
    except ValueError as error:
        raise CrossSourceFixtureIdentityError(f"{field} must be ISO-8601 UTC") from error
    if parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise CrossSourceFixtureIdentityError(f"{field} must be UTC")
    return parsed.astimezone(timezone.utc)


def _source(value: Any, label: str) -> tuple[str, str, str]:
    if not isinstance(value, Mapping):
        raise CrossSourceFixtureIdentityError(f"{label} must be an object")
    source_id = _text(value.get("source_id"), f"{label}.source_id")
    fixture_id = _text(value.get("source_fixture_id"), f"{label}.source_fixture_id")
    _text(value.get("source_competition_id"), f"{label}.source_competition_id")
    _text(value.get("source_season_id"), f"{label}.source_season_id")
    digest = _text(value.get("source_record_sha256"), f"{label}.source_record_sha256")
    if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        raise CrossSourceFixtureIdentityError(f"{label}.source_record_sha256 must be lowercase SHA-256")
    _utc(value.get("source_retrieved_at_utc"), f"{label}.source_retrieved_at_utc")
    _utc(value.get("source_kickoff_at_utc"), f"{label}.source_kickoff_at_utc", nullable=True)
    timezone_basis = value.get("source_kickoff_timezone_basis")
    if timezone_basis == "SOURCE_REPORTED":
        _text(value.get("source_kickoff_timezone"), f"{label}.source_kickoff_timezone")
    elif timezone_basis == "CROSS_SOURCE_COMPETITION_ASSUMPTION":
        if value.get("source_kickoff_timezone") is not None:
            raise CrossSourceFixtureIdentityError(
                f"{label} assumed timezone must not be represented as source-reported"
            )
    else:
        raise CrossSourceFixtureIdentityError(f"{label}.source_kickoff_timezone_basis is unsupported")
    return source_id, fixture_id, timezone_basis


def validate_cross_source_fixture_identity(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    """Validate cross-source links and review-state invariants without writing."""
    if not isinstance(snapshot, Mapping):
        raise CrossSourceFixtureIdentityError("snapshot must be an object")
    if snapshot.get("registry_version") != REGISTRY_VERSION:
        raise CrossSourceFixtureIdentityError(f"registry_version must be {REGISTRY_VERSION!r}")
    _utc(snapshot.get("generated_at_utc"), "generated_at_utc")
    links = snapshot.get("links")
    if not isinstance(links, list):
        raise CrossSourceFixtureIdentityError("links must be an array")

    seen_sources: set[tuple[str, str]] = set()
    seen_canonical_fixtures: set[str] = set()
    counts = {"candidate": 0, "approved": 0, "blocked": 0}
    for index, link in enumerate(links):
        label = f"links[{index}]"
        if not isinstance(link, Mapping):
            raise CrossSourceFixtureIdentityError(f"{label} must be an object")
        a = link.get("source_a")
        b = link.get("source_b")
        key_a = _source(a, f"{label}.source_a")
        key_b = _source(b, f"{label}.source_b")
        if key_a[0] == key_b[0]:
            raise CrossSourceFixtureIdentityError(f"{label} must preserve two distinct source namespaces")
        for key in (key_a, key_b):
            if key in seen_sources:
                raise CrossSourceFixtureIdentityError(f"duplicate source fixture identity: {key}")
            seen_sources.add(key)

        _text(link.get("canonical_competition_id"), f"{label}.canonical_competition_id")
        _text(link.get("canonical_season_id"), f"{label}.canonical_season_id")
        home = _uuid(link.get("canonical_home_team_id"), f"{label}.canonical_home_team_id")
        away = _uuid(link.get("canonical_away_team_id"), f"{label}.canonical_away_team_id")
        if home == away:
            raise CrossSourceFixtureIdentityError(f"{label} home and away canonical teams must differ")

        decision = link.get("kickoff_decision")
        status = link.get("identity_status")
        assumption_review = link.get("kickoff_assumption_review_status")
        has_timezone_assumption = (
            key_a[2] == "CROSS_SOURCE_COMPETITION_ASSUMPTION"
            or key_b[2] == "CROSS_SOURCE_COMPETITION_ASSUMPTION"
        )
        if has_timezone_assumption:
            if assumption_review not in {"UNREVIEWED", "REVIEWED"}:
                raise CrossSourceFixtureIdentityError(
                    f"{label} must explicitly record the cross-source timezone assumption review state"
                )
        elif assumption_review != "NOT_REQUIRED":
            raise CrossSourceFixtureIdentityError(
                f"{label} without timezone assumptions must use NOT_REQUIRED review status"
            )
        if decision not in {"EXACT_UTC_MATCH", "KICKOFF_CONFLICT", "KICKOFF_UNVERIFIABLE"}:
            raise CrossSourceFixtureIdentityError(f"{label}.kickoff_decision is unsupported")
        if status not in counts:
            raise CrossSourceFixtureIdentityError(f"{label}.identity_status is unsupported")

        kickoff_a = _utc(a.get("source_kickoff_at_utc"), f"{label}.source_a.source_kickoff_at_utc", nullable=True)
        kickoff_b = _utc(b.get("source_kickoff_at_utc"), f"{label}.source_b.source_kickoff_at_utc", nullable=True)
        if decision == "EXACT_UTC_MATCH" and (kickoff_a is None or kickoff_b is None or kickoff_a != kickoff_b):
            raise CrossSourceFixtureIdentityError(f"{label} claims exact kickoff without equal explicit UTC instants")
        if decision == "KICKOFF_CONFLICT" and (kickoff_a is None or kickoff_b is None or kickoff_a == kickoff_b):
            raise CrossSourceFixtureIdentityError(f"{label} claims a kickoff conflict without two different UTC instants")
        if decision == "KICKOFF_UNVERIFIABLE" and kickoff_a is not None and kickoff_b is not None:
            raise CrossSourceFixtureIdentityError(f"{label} kickoff is verifiable but marked unverifiable")

        canonical_fixture_id = _uuid(
            link.get("canonical_fixture_id"), f"{label}.canonical_fixture_id", nullable=True
        )
        evidence = link.get("evidence_refs")
        if not isinstance(evidence, list) or any(not isinstance(item, str) or not item.strip() for item in evidence):
            raise CrossSourceFixtureIdentityError(f"{label}.evidence_refs must be an array of non-empty strings")
        reviewers = link.get("reviewer_ids")
        reviewed_at = link.get("reviewed_at_utc")

        if status == "approved":
            if has_timezone_assumption and assumption_review != "REVIEWED":
                raise CrossSourceFixtureIdentityError(
                    f"{label} approved link requires explicit review of the kickoff timezone assumption"
                )
            if decision != "EXACT_UTC_MATCH" or canonical_fixture_id is None:
                raise CrossSourceFixtureIdentityError(f"{label} approved link requires exact kickoff and canonical fixture UUID")
            if (
                not evidence
                or not isinstance(reviewers, list)
                or len(reviewers) < 2
                or any(not isinstance(item, str) or not item.strip() for item in reviewers)
                or len({item.strip() for item in reviewers}) != len(reviewers)
            ):
                raise CrossSourceFixtureIdentityError(
                    f"{label} approved link requires two distinct reviewers and evidence"
                )
            _utc(reviewed_at, f"{label}.reviewed_at_utc")
            if canonical_fixture_id in seen_canonical_fixtures:
                raise CrossSourceFixtureIdentityError(f"duplicate approved canonical fixture: {canonical_fixture_id}")
            seen_canonical_fixtures.add(canonical_fixture_id)
        elif status == "candidate":
            if decision != "EXACT_UTC_MATCH" or canonical_fixture_id is not None:
                raise CrossSourceFixtureIdentityError(f"{label} candidate must be exact-kickoff and have no canonical fixture ID")
            if reviewers is not None or reviewed_at is not None:
                raise CrossSourceFixtureIdentityError(f"{label} candidate cannot carry review metadata")
        else:
            if canonical_fixture_id is not None or reviewers is not None or reviewed_at is not None:
                raise CrossSourceFixtureIdentityError(f"{label} blocked link cannot carry canonical fixture or review metadata")
            if decision == "EXACT_UTC_MATCH":
                raise CrossSourceFixtureIdentityError(f"{label} exact match cannot be blocked without a recorded review reason")

        counts[status] += 1

    return {
        "valid": True,
        "registry_version": REGISTRY_VERSION,
        "link_count": len(links),
        "status_counts": counts,
        "approved_canonical_fixture_count": len(seen_canonical_fixtures),
        "writes_performed": 0,
    }
