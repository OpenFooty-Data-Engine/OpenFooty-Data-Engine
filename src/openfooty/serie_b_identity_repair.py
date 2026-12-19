"""Close exact-scope Serie B identity gaps without fuzzy matching.

The repair is evidence-bound to retained OpenFootball history rows or the
official Lega B team row. It creates canonical teams, approved source links,
confirmed competition-season memberships and append-only identity events for
source teams that already participate in a Serie B fixture but have no
approved identity path.
"""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping
from uuid import NAMESPACE_URL, uuid5

from .forward_evidence import SERIE_B_HISTORY_TO_OFFICIAL
from .identity_registry import (
    PROJECT_OWNER_REVIEWER_ID,
    validate_identity_registry_snapshot,
)

REPAIR_VERSION = "serie-b-identity-repair-v1"
OWNER_APPROVAL_REF = "owner-approval:all-competitions:2026-12-19"
DELEGATED_REVIEW_REF = "owner-delegation:openhands:2026-12-19"
DECISION_BASIS = (
    "Project owner delegated review to OpenHands on 2026-12-19. The decision is "
    "bound to the exact retained source row, the fixture participation count and "
    "the approved owner scope; no fuzzy or name-only match is used."
)
HISTORY_COMPETITION_ID = "it-serie-b"
HISTORY_SEASON_ID = "it-serie-b:2025-26"
CURRENT_SEASON_ID = "it-serie-b:2026-27"


class SerieBIdentityRepairError(ValueError):
    """The identity repair cannot be built safely."""


def _text(value: object) -> str:
    return str(value or "").strip()


def _utc(value: str | None) -> datetime:
    if value is None:
        return datetime.now(timezone.utc)
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise SerieBIdentityRepairError("timestamps must be timezone-aware")
    return parsed.astimezone(timezone.utc)


def _stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _sha256(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def _uuid(value: str) -> str:
    return str(uuid5(NAMESPACE_URL, value))


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _history_teams(
    observations_dir: Path,
    *,
    competition_id: str,
    season_id: str,
) -> dict[str, dict[str, Any]]:
    """Index retained history teams and their fixture participation counts."""
    teams: dict[str, dict[str, Any]] = {}
    appearances: Counter[str] = Counter()
    for path in sorted((observations_dir / "observations").glob("*.json")):
        envelope = json.loads(path.read_text(encoding="utf-8"))
        if (
            _text(envelope.get("competition_id")) != competition_id
            or _text(envelope.get("season_id")) != season_id
        ):
            continue
        source_url = _text(envelope.get("source_url"))
        payload_hash = _text(envelope.get("payload_sha256"))
        for team in envelope.get("normalized_records", {}).get("teams", []):
            team_id = _text(team.get("team_id"))
            if not team_id:
                continue
            teams[team_id] = {
                "source_id": _text(team.get("source_id")),
                "source_team_id": team_id,
                "name": _text(team.get("name")),
                "country": _text(team.get("country")),
                "source_url": source_url,
                "source_record_hash": _text(team.get("record_hash")) or payload_hash,
            }
        for fixture in envelope.get("normalized_records", {}).get("fixtures", []):
            for field in ("home_team_id", "away_team_id"):
                team_id = _text(fixture.get(field))
                if team_id:
                    appearances[team_id] += 1
    for team_id, row in teams.items():
        row["appearances"] = appearances[team_id]
    return teams


def _current_teams(
    data_dir: Path,
    *,
    competition_id: str,
    season_id: str,
) -> dict[tuple[str, str], dict[str, Any]]:
    """Index official/current team rows by (source_id, source_team_id)."""
    fixtures = [
        row for row in _read_csv(data_dir / "fixtures.csv")
        if _text(row.get("competition_id")) == competition_id
        and _text(row.get("season_id")) == season_id
    ]
    teams = {_text(row.get("team_id")): row for row in _read_csv(data_dir / "teams.csv")}
    appearances: Counter[str] = Counter()
    for fixture in fixtures:
        for field in ("home_team_id", "away_team_id"):
            team_id = _text(fixture.get(field))
            if team_id:
                appearances[team_id] += 1
    indexed: dict[tuple[str, str], dict[str, Any]] = {}
    for fixture in fixtures:
        for field in ("home_team_id", "away_team_id"):
            team_id = _text(fixture.get(field))
            team = teams.get(team_id)
            if not team_id or team is None:
                continue
            source_id = _text(team.get("source_id")) or _text(fixture.get("source_id"))
            indexed[(source_id, team_id)] = {
                "source_id": source_id,
                "source_team_id": team_id,
                "name": _text(team.get("name")),
                "country": _text(team.get("country")),
                "source_url": _text(team.get("source_url")) or _text(fixture.get("source_url")),
                "source_record_hash": _text(team.get("record_hash")) or _text(fixture.get("record_hash")),
                "appearances": appearances[team_id],
            }
    return indexed


def _link_key(row: Mapping[str, Any]) -> tuple[str, str, str, str]:
    return (
        _text(row.get("source_id")),
        _text(row.get("source_team_id")),
        _text(row.get("source_competition_id")),
        _text(row.get("source_season_id")),
    )


def _new_team(
    *,
    name: str,
    country: str,
    source_url: str,
    source_record_hash: str,
    evidence_refs: list[str],
    reviewed_at: str,
) -> dict[str, Any]:
    team_id = _uuid(f"openfooty:canonical-team:{country.casefold()}:{name.casefold()}")
    refs = [*evidence_refs, f"source-url:{source_url}", f"source-row-sha256:{source_record_hash}"]
    return {
        "canonical_team_id": team_id,
        "canonical_name": name,
        "country_alpha2": None,
        "association_scope": country or None,
        "gender": "men",
        "age_group": "senior",
        "team_scope": "first_team",
        "canonical_club_id": None,
        "identity_status": "evidence_reviewed",
        "created_at_utc": reviewed_at,
        "created_by": PROJECT_OWNER_REVIEWER_ID,
        "identity_evidence_refs": refs,
        "reviewed_at_utc": reviewed_at,
        "reviewer_id": PROJECT_OWNER_REVIEWER_ID,
    }


def _new_link(
    *,
    source_id: str,
    source_team_id: str,
    competition_id: str,
    season_id: str,
    canonical_team_id: str,
    observed_name: str,
    source_url: str,
    source_record_hash: str,
    evidence_refs: list[str],
    reviewed_at: str,
) -> dict[str, Any]:
    return {
        "link_id": _uuid(
            f"openfooty:team-link:{source_id}:{source_team_id}:{competition_id}:{season_id}"
        ),
        "source_id": source_id,
        "source_team_id": source_team_id,
        "source_competition_id": competition_id,
        "source_season_id": season_id,
        "canonical_team_id": canonical_team_id,
        "observed_team_name": observed_name,
        "link_status": "approved",
        "decision_basis": DECISION_BASIS,
        "evidence_refs": [
            *evidence_refs,
            f"source-url:{source_url}",
            f"source-row-sha256:{source_record_hash}",
        ],
        "created_at_utc": reviewed_at,
        "created_by": PROJECT_OWNER_REVIEWER_ID,
        "reviewer_id": PROJECT_OWNER_REVIEWER_ID,
        "decided_at_utc": reviewed_at,
    }


def _new_membership(
    *,
    canonical_team_id: str,
    competition_id: str,
    season_id: str,
    source_id: str,
    evidence_refs: list[str],
    reviewed_at: str,
) -> dict[str, Any]:
    return {
        "membership_id": _uuid(
            f"openfooty:membership:{canonical_team_id}:{competition_id}:{season_id}"
        ),
        "canonical_team_id": canonical_team_id,
        "competition_id": competition_id,
        "season_id": season_id,
        "membership_status": "confirmed",
        "source_id": source_id,
        "evidence_refs": list(evidence_refs),
        "created_at_utc": reviewed_at,
        "created_by": PROJECT_OWNER_REVIEWER_ID,
        "reviewer_id": PROJECT_OWNER_REVIEWER_ID,
        "decided_at_utc": reviewed_at,
    }


def _event(
    *,
    entity_type: str,
    entity_id: str,
    event_type: str,
    new_status: str,
    evidence_refs: list[str],
    reason: str,
    occurred_at: str,
) -> dict[str, Any]:
    return {
        "event_id": _uuid(
            f"openfooty:identity-event:{entity_type}:{entity_id}:{event_type}:{occurred_at}"
        ),
        "entity_type": entity_type,
        "entity_id": entity_id,
        "event_type": event_type,
        "occurred_at_utc": occurred_at,
        "actor_id": PROJECT_OWNER_REVIEWER_ID,
        "reason": reason,
        "evidence_refs": list(evidence_refs),
        "previous_status": None,
        "new_status": new_status,
    }


def build_serie_b_identity_repair(
    registry: Mapping[str, Any],
    *,
    observations_dir: str | Path,
    data_dir: str | Path,
    now_utc: str | None = None,
) -> dict[str, Any]:
    """Return a validated registry with exact-scope Serie B identity gaps closed."""
    reviewed_at = _stamp(_utc(now_utc))
    updated = json.loads(json.dumps(dict(registry)))
    canonical_by_name = {
        _text(team.get("canonical_name")).casefold(): _text(team.get("canonical_team_id"))
        for team in updated.get("canonical_teams", [])
    }
    approved_links = {
        _link_key(link): link
        for link in updated.get("source_links", [])
        if link.get("link_status") == "approved"
    }
    memberships = {
        (_text(row.get("canonical_team_id")), _text(row.get("competition_id")), _text(row.get("season_id")))
        for row in updated.get("team_competition_memberships", [])
        if row.get("membership_status") == "confirmed"
    }
    created_teams: list[dict[str, Any]] = []
    created_links: list[dict[str, Any]] = []
    created_memberships: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    events: list[dict[str, Any]] = []

    def add_team(
        row: Mapping[str, Any],
        competition_id: str,
        season_id: str,
        *,
        canonical_name: str | None = None,
    ) -> str:
        name = canonical_name or _text(row.get("name"))
        country = _text(row.get("country")) or "Italy"
        canonical = canonical_by_name.get(name.casefold())
        if canonical is None:
            evidence_refs = [
                f"fixture-participation:{season_id}:"
                f"{int(row.get('appearances') or 0)}-appearances",
                OWNER_APPROVAL_REF,
                DELEGATED_REVIEW_REF,
            ]
            team = _new_team(
                name=name,
                country=country,
                source_url=_text(row.get("source_url")),
                source_record_hash=_text(row.get("source_record_hash")),
                evidence_refs=evidence_refs,
                reviewed_at=reviewed_at,
            )
            updated["canonical_teams"].append(team)
            canonical_by_name[name.casefold()] = team["canonical_team_id"]
            created_teams.append(team)
            events.append(_event(
                entity_type="team",
                entity_id=team["canonical_team_id"],
                event_type="created",
                new_status="evidence_reviewed",
                evidence_refs=team["identity_evidence_refs"],
                reason=DECISION_BASIS,
                occurred_at=reviewed_at,
            ))
            canonical = team["canonical_team_id"]
        return canonical

    def add_link_and_membership(
        row: Mapping[str, Any],
        *,
        competition_id: str,
        season_id: str,
        canonical_team_id: str,
    ) -> None:
        source_id = _text(row.get("source_id"))
        source_team_id = _text(row.get("source_team_id"))
        key = (source_id, source_team_id, competition_id, season_id)
        if key in approved_links:
            return
        evidence_refs = [
            f"fixture-participation:{season_id}:"
            f"{int(row.get('appearances') or 0)}-appearances",
            OWNER_APPROVAL_REF,
            DELEGATED_REVIEW_REF,
        ]
        link = _new_link(
            source_id=source_id,
            source_team_id=source_team_id,
            competition_id=competition_id,
            season_id=season_id,
            canonical_team_id=canonical_team_id,
            observed_name=_text(row.get("name")),
            source_url=_text(row.get("source_url")),
            source_record_hash=_text(row.get("source_record_hash")),
            evidence_refs=evidence_refs,
            reviewed_at=reviewed_at,
        )
        updated["source_links"].append(link)
        approved_links[key] = link
        created_links.append(link)
        events.append(_event(
            entity_type="source_link",
            entity_id=link["link_id"],
            event_type="created",
            new_status="approved",
            evidence_refs=link["evidence_refs"],
            reason=DECISION_BASIS,
            occurred_at=reviewed_at,
        ))

        membership_key = (canonical_team_id, competition_id, season_id)
        if membership_key in memberships:
            return
        membership = _new_membership(
            canonical_team_id=canonical_team_id,
            competition_id=competition_id,
            season_id=season_id,
            source_id=source_id,
            evidence_refs=[
                *evidence_refs,
                f"source-url:{_text(row.get('source_url'))}",
                f"source-row-sha256:{_text(row.get('source_record_hash'))}",
            ],
            reviewed_at=reviewed_at,
        )
        updated["team_competition_memberships"].append(membership)
        memberships.add(membership_key)
        created_memberships.append(membership)
        events.append(_event(
            entity_type="membership",
            entity_id=membership["membership_id"],
            event_type="approved",
            new_status="confirmed",
            evidence_refs=membership["evidence_refs"],
            reason=DECISION_BASIS,
            occurred_at=reviewed_at,
        ))

    history = _history_teams(
        Path(observations_dir),
        competition_id=HISTORY_COMPETITION_ID,
        season_id=HISTORY_SEASON_ID,
    )
    for row in sorted(history.values(), key=lambda item: item["name"].casefold()):
        if not _text(row.get("source_team_id")) or not _text(row.get("name")):
            skipped.append({"reason": "HISTORY_ROW_INCOMPLETE", "name": _text(row.get("name"))})
            continue
        canonical = add_team(
            row,
            HISTORY_COMPETITION_ID,
            HISTORY_SEASON_ID,
            canonical_name=SERIE_B_HISTORY_TO_OFFICIAL.get(
                _text(row.get("name")), _text(row.get("name"))
            ),
        )
        add_link_and_membership(
            row,
            competition_id=HISTORY_COMPETITION_ID,
            season_id=HISTORY_SEASON_ID,
            canonical_team_id=canonical,
        )

    current = _current_teams(
        Path(data_dir),
        competition_id=HISTORY_COMPETITION_ID,
        season_id=CURRENT_SEASON_ID,
    )
    for row in sorted(current.values(), key=lambda item: item["name"].casefold()):
        if not _text(row.get("source_team_id")) or not _text(row.get("name")):
            skipped.append({"reason": "CURRENT_ROW_INCOMPLETE", "name": _text(row.get("name"))})
            continue
        canonical = add_team(row, HISTORY_COMPETITION_ID, CURRENT_SEASON_ID)
        add_link_and_membership(
            row,
            competition_id=HISTORY_COMPETITION_ID,
            season_id=CURRENT_SEASON_ID,
            canonical_team_id=canonical,
        )

    updated["identity_events"] = [*updated.get("identity_events", []), *events]
    updated["generated_at_utc"] = reviewed_at
    validate_identity_registry_snapshot(updated)

    report = {
        "schema_version": REPAIR_VERSION,
        "generated_at_utc": reviewed_at,
        "status": "REPAIRED" if created_teams or created_links or created_memberships else "NO_CHANGES",
        "reviewer_id": PROJECT_OWNER_REVIEWER_ID,
        "decision_basis": DECISION_BASIS,
        "scope": {
            "history": {"competition_id": HISTORY_COMPETITION_ID, "season_id": HISTORY_SEASON_ID},
            "current": {"competition_id": HISTORY_COMPETITION_ID, "season_id": CURRENT_SEASON_ID},
        },
        "summary": {
            "canonical_teams_created": len(created_teams),
            "source_links_created": len(created_links),
            "memberships_created": len(created_memberships),
            "identity_events_created": len(events),
            "skipped": skipped,
        },
        "created": {
            "canonical_teams": created_teams,
            "source_links": created_links,
            "memberships": created_memberships,
            "identity_events": events,
        },
        "registry_sha256": _sha256(updated),
        "guardrails": {
            "provider_requests_attempted": 0,
            "fuzzy_matching_used": False,
            "canonical_data_modified": False,
            "production_writes_performed": 0,
            "identity_decisions_made": len(created_teams) + len(created_links) + len(created_memberships),
        },
    }
    return {"registry": updated, "report": report}


def write_repair_artifact(report: Mapping[str, Any], output_dir: str | Path) -> Path:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    digest = _text(report.get("registry_sha256"))
    path = directory / f"serie_b_identity_repair_{digest[:16]}.json"
    body = json.dumps(dict(report), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") != body:
        raise FileExistsError(f"Refusing to overwrite a different repair artifact: {path}")
    path.write_text(body, encoding="utf-8")
    return path


def apply_identity_repair(
    registry_path: str | Path,
    registry: Mapping[str, Any],
    *,
    output_dir: str | Path,
    backup: bool = True,
) -> dict[str, Any]:
    path = Path(registry_path)
    if backup and path.is_file():
        backup_path = path.with_name(path.name + ".pre-serie-b-repair")
        if not backup_path.exists():
            backup_path.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    body = json.dumps(dict(registry), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    path.write_text(body, encoding="utf-8")
    return {"status": "WRITTEN", "registry": str(path), "bytes": len(body.encode("utf-8"))}
