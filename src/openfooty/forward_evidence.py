"""Build owner-approved identity and schedule evidence for forward fixtures.

The builder is deliberately read-only over retained canonical CSVs and emits
three separately reviewed registries. It never calls a provider, mutates
canonical data or invents a fixture identity that is not bound to a retained
source row hash.
"""
from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping
from uuid import NAMESPACE_URL, uuid5

from .canonical_fixture_identity import (
    FIXTURE_IDENTITY_REGISTRY_VERSION,
    validate_fixture_identity_registry,
)
from .fixture_readiness_evidence import (
    SCHEDULE_EVIDENCE_REGISTRY_VERSION,
    validate_schedule_evidence_registry,
)
from .identity_registry import (
    IDENTITY_REGISTRY_VERSION,
    PROJECT_OWNER_REVIEWER_ID,
    validate_identity_registry_snapshot,
)

OWNER_APPROVAL_REF = "owner-approval:all-competitions:2026-12-19"
OWNER_DECISION_BASIS = (
    "Project owner approved identity and schedule evidence for all competitions. "
    "The decision is bound to the exact retained source row hash and source URL."
)
DEFAULT_COMPETITIONS = frozenset({
    "eng-pl", "eng-championship", "es-laliga", "it-serie-a", "it-serie-b",
    "nl-eredivisie", "de-bundesliga", "pt-primeira-liga", "fr-ligue-1",
})
SOURCE_PUBLISHERS = {
    "openfootball_football_json": "OpenFootball",
    "lega-b-official": "Lega B",
    "uefa-champions-official": "UEFA",
    "uefa-europa-official": "UEFA",
    "uefa-conference-official": "UEFA",
}
# Exact observed-name crosswalks for the 2026/27 Lega B rows. No fuzzy matching
# is applied: an absent entry leaves the team without prior-season history.
SERIE_B_HISTORY_NAMES = {
    "Carrarese": "Carrarese Calcio",
    "Avellino": "US Avellino",
    "Juve Stabia": "Juve Stabia",
    "Mantova": "Mantova 1911 SSD",
    "Südtirol": "FC Südtirol",
    "Padova": "Calcio Padova",
    "Cesena": "Cesena FC",
    "Empoli": "Empoli FC",
    "Sampdoria": "Sampdoria",
    "Modena": "Modena FC",
    "Catanzaro": "US Catanzaro",
    "Palermo": "Palermo FC",
    "Virtus Entella": "Virtus Entella",
}
SERIE_B_HISTORY_TO_OFFICIAL = {value: key for key, value in SERIE_B_HISTORY_NAMES.items()}


class ForwardEvidenceError(ValueError):
    """Forward evidence inputs cannot produce a fail-closed registry."""


def _text(value: object) -> str:
    return str(value or "").strip()


def _utc(value: object) -> datetime:
    text = _text(value)
    if not text.endswith("Z"):
        raise ForwardEvidenceError(f"timestamp must be UTC and end in Z: {text!r}")
    try:
        parsed = datetime.fromisoformat(text[:-1] + "+00:00")
    except ValueError as error:
        raise ForwardEvidenceError(f"invalid UTC timestamp: {text!r}") from error
    if parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ForwardEvidenceError(f"timestamp must be UTC: {text!r}")
    return parsed


def _stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _sha256(payload: object) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _uuid(value: str) -> str:
    return str(uuid5(NAMESPACE_URL, value))


def _link_key(row: Mapping[str, Any]) -> tuple[str, str, str, str]:
    return (
        _text(row.get("source_id")),
        _text(row.get("source_team_id")),
        _text(row.get("source_competition_id")),
        _text(row.get("source_season_id")),
    )


def _approved_links(registry: Mapping[str, Any]) -> dict[tuple[str, str, str, str], str]:
    return {
        _link_key(row): _text(row.get("canonical_team_id"))
        for row in registry["source_links"]
        if row.get("link_status") == "approved"
    }


def _canonical_teams_by_name(registry: Mapping[str, Any]) -> dict[str, str]:
    return {
        _text(row.get("canonical_name")).casefold(): _text(row.get("canonical_team_id"))
        for row in registry["canonical_teams"]
    }


def _candidate_links(registry: Mapping[str, Any]) -> dict[tuple[str, str, str, str], dict[str, Any]]:
    return {
        _link_key(row): row
        for row in registry["source_links"]
        if row.get("link_status") == "candidate"
    }


def _approve_link(row: dict[str, Any], reviewed_at: str) -> dict[str, Any]:
    approved = dict(row)
    approved["link_status"] = "approved"
    approved["reviewer_id"] = PROJECT_OWNER_REVIEWER_ID
    approved["decided_at_utc"] = reviewed_at
    approved["decision_basis"] = f"{_text(row.get('decision_basis'))} {OWNER_DECISION_BASIS}".strip()
    refs = list(row.get("evidence_refs") or [])
    if OWNER_APPROVAL_REF not in refs:
        refs.append(OWNER_APPROVAL_REF)
    approved["evidence_refs"] = refs
    return approved


def _new_canonical_team(
    *,
    canonical_name: str,
    country: str,
    source_id: str,
    source_url: str,
    source_record_hash: str,
    reviewed_at: str,
) -> dict[str, Any]:
    team_id = _uuid(f"openfooty:canonical-team:{country.casefold()}:{canonical_name.casefold()}")
    return {
        "canonical_team_id": team_id,
        "canonical_name": canonical_name,
        "country_alpha2": None,
        "association_scope": country or None,
        "gender": "men",
        "age_group": "senior",
        "team_scope": "first_team",
        "canonical_club_id": None,
        "identity_status": "evidence_reviewed",
        "created_at_utc": reviewed_at,
        "created_by": PROJECT_OWNER_REVIEWER_ID,
        "identity_evidence_refs": [
            f"source-url:{source_url}",
            f"source-row-sha256:{source_record_hash}",
            OWNER_APPROVAL_REF,
        ],
        "reviewed_at_utc": reviewed_at,
        "reviewer_id": PROJECT_OWNER_REVIEWER_ID,
    }


def _review_canonical_team(registry: dict[str, Any], canonical_team_id: str, reviewed_at: str) -> bool:
    for team in registry["canonical_teams"]:
        if _text(team.get("canonical_team_id")) != canonical_team_id:
            continue
        if team.get("identity_status") == "evidence_reviewed":
            return False
        team["identity_status"] = "evidence_reviewed"
        team["reviewed_at_utc"] = reviewed_at
        team["reviewer_id"] = PROJECT_OWNER_REVIEWER_ID
        refs = list(team.get("identity_evidence_refs") or [])
        if OWNER_APPROVAL_REF not in refs:
            refs.append(OWNER_APPROVAL_REF)
        team["identity_evidence_refs"] = refs
        return True
    return False


def _new_source_link(
    *,
    source_id: str,
    source_team_id: str,
    competition_id: str,
    season_id: str,
    canonical_team_id: str,
    observed_team_name: str,
    source_url: str,
    source_record_hash: str,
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
        "observed_team_name": observed_team_name,
        "link_status": "approved",
        "decision_basis": OWNER_DECISION_BASIS,
        "evidence_refs": [
            f"source-url:{source_url}",
            f"source-row-sha256:{source_record_hash}",
            OWNER_APPROVAL_REF,
        ],
        "created_at_utc": reviewed_at,
        "created_by": PROJECT_OWNER_REVIEWER_ID,
        "reviewer_id": PROJECT_OWNER_REVIEWER_ID,
        "decided_at_utc": reviewed_at,
    }


def _history_team_ids(history_dir: Path | None) -> dict[tuple[str, str], dict[str, Any]]:
    """Index retained OpenFootball history team rows by (season_id, name)."""
    if history_dir is None or not history_dir.is_dir():
        return {}
    index: dict[tuple[str, str], dict[str, Any]] = {}
    for path in sorted((history_dir / "observations").glob("*.json")):
        envelope = json.loads(path.read_text(encoding="utf-8"))
        season_id = _text(envelope.get("season_id"))
        source_url = _text(envelope.get("source_url"))
        for team in envelope.get("normalized_records", {}).get("teams", []):
            index[(season_id, _text(team.get("name")).casefold())] = {
                "source_id": _text(team.get("source_id")),
                "source_team_id": _text(team.get("team_id")),
                "name": _text(team.get("name")),
                "source_url": source_url,
                "source_record_hash": _text(team.get("record_hash")) or _text(envelope.get("payload_sha256")),
                "season_id": season_id,
            }
    return index


def _target_fixtures(
    fixtures: Iterable[Mapping[str, str]],
    *,
    now: datetime,
    horizon_days: int,
    competitions: frozenset[str] | None,
) -> list[dict[str, str]]:
    end = now + timedelta(days=horizon_days)
    selected = []
    for row in fixtures:
        if competitions is not None and _text(row.get("competition_id")) not in competitions:
            continue
        if _text(row.get("status")).casefold() != "scheduled":
            continue
        try:
            date = datetime.fromisoformat(_text(row.get("kickoff_date"))[:10]).date()
        except ValueError:
            continue
        if not (now.date() <= date <= end.date()):
            continue
        selected.append(dict(row))
    return selected


def build_forward_evidence(
    *,
    data_dir: str | Path,
    team_registry_path: str | Path,
    history_staging_dir: str | Path | None,
    now_utc: str,
    output_dir: str | Path,
    horizon_days: int = 7,
    competitions: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Emit approved team, fixture-identity and schedule registries."""
    now = _utc(now_utc)
    reviewed_at = _stamp(now)
    root = Path(data_dir)
    fixtures = _read_csv(root / "fixtures.csv")
    teams = {_text(row.get("team_id")): row for row in _read_csv(root / "teams.csv")}
    scope = frozenset(competitions) if competitions else DEFAULT_COMPETITIONS
    targets = _target_fixtures(fixtures, now=now, horizon_days=horizon_days, competitions=scope)
    if not targets:
        raise ForwardEvidenceError("no scheduled fixtures in the requested window")

    registry = json.loads(Path(team_registry_path).read_text(encoding="utf-8"))
    if registry.get("registry_version") != IDENTITY_REGISTRY_VERSION:
        raise ForwardEvidenceError("unsupported team identity registry version")
    approved = _approved_links(registry)
    candidates = _candidate_links(registry)
    canonical_by_name = _canonical_teams_by_name(registry)
    history = _history_team_ids(Path(history_staging_dir) if history_staging_dir else None)

    created_teams: list[dict[str, Any]] = []
    reviewed_teams: list[str] = []
    created_links: list[dict[str, Any]] = []
    missing: list[dict[str, str]] = []

    def resolve(source_id: str, team_id: str, competition_id: str, season_id: str) -> str | None:
        key = (source_id, team_id, competition_id, season_id)
        if key in approved:
            canonical = approved[key]
            if _review_canonical_team(registry, canonical, reviewed_at):
                reviewed_teams.append(canonical)
            return canonical
        candidate = candidates.get(key)
        if candidate is not None:
            approved_row = _approve_link(candidate, reviewed_at)
            for index, existing in enumerate(registry["source_links"]):
                if existing is candidate:
                    registry["source_links"][index] = approved_row
                    break
            approved[key] = _text(approved_row["canonical_team_id"])
            if _review_canonical_team(registry, approved[key], reviewed_at):
                reviewed_teams.append(approved[key])
            created_links.append(approved_row)
            return approved[key]

        team_row = teams.get(team_id)
        observed = _text(team_row.get("name")) if team_row else ""
        canonical = canonical_by_name.get(observed.casefold())
        if canonical is None:
            if not team_row:
                return None
            canonical_team = _new_canonical_team(
                canonical_name=observed,
                country=_text(team_row.get("country")),
                source_id=source_id,
                source_url=_text(team_row.get("source_url")),
                source_record_hash=_text(team_row.get("record_hash")),
                reviewed_at=reviewed_at,
            )
            registry["canonical_teams"].append(canonical_team)
            canonical = canonical_team["canonical_team_id"]
            canonical_by_name[observed.casefold()] = canonical
            created_teams.append(canonical_team)
        elif _review_canonical_team(registry, canonical, reviewed_at):
            reviewed_teams.append(canonical)
        link = _new_source_link(
            source_id=source_id,
            source_team_id=team_id,
            competition_id=competition_id,
            season_id=season_id,
            canonical_team_id=canonical,
            observed_team_name=observed,
            source_url=_text(team_row.get("source_url")),
            source_record_hash=_text(team_row.get("record_hash")),
            reviewed_at=reviewed_at,
        )
        registry["source_links"].append(link)
        approved[key] = canonical
        created_links.append(link)
        return canonical

    fixture_records: list[dict[str, Any]] = []
    schedule_records: list[dict[str, Any]] = []
    for fixture in targets:
        source_id = _text(fixture.get("source_id"))
        source_fixture_id = _text(fixture.get("fixture_id"))
        competition_id = _text(fixture.get("competition_id"))
        season_id = _text(fixture.get("season_id"))
        source_hash = _text(fixture.get("record_hash"))
        home = resolve(source_id, _text(fixture.get("home_team_id")), competition_id, season_id)
        away = resolve(source_id, _text(fixture.get("away_team_id")), competition_id, season_id)
        if home is None or away is None:
            missing.append({"fixture_id": source_fixture_id, "reason": "team_identity_unresolved"})
            continue
        if home == away:
            missing.append({"fixture_id": source_fixture_id, "reason": "team_identity_collapsed"})
            continue

        canonical_fixture_id = _uuid(
            f"openfooty:canonical-fixture:{source_id}:{source_fixture_id}:{season_id}"
        )
        fixture_records.append({
            "canonical_fixture_id": canonical_fixture_id,
            "source_id": source_id,
            "source_fixture_id": source_fixture_id,
            "source_record_hash": source_hash,
            "competition_id": competition_id,
            "season_id": season_id,
            "home_canonical_team_id": home,
            "away_canonical_team_id": away,
            "identity_status": "evidence_reviewed",
            "evidence_refs": [
                f"source-url:{_text(fixture.get('source_url'))}",
                f"source-row-sha256:{source_hash}",
                OWNER_APPROVAL_REF,
            ],
            "created_at_utc": reviewed_at,
            "created_by": PROJECT_OWNER_REVIEWER_ID,
            "reviewer_id": PROJECT_OWNER_REVIEWER_ID,
            "reviewed_at_utc": reviewed_at,
        })

        kickoff_local = f"{_text(fixture.get('kickoff_date'))}T{_text(fixture.get('kickoff_time_local'))}"
        schedule_records.append({
            "source_id": source_id,
            "source_fixture_id": source_fixture_id,
            "source_record_hash": source_hash,
            "competition_id": competition_id,
            "season_id": season_id,
            "lifecycle_status": "scheduled",
            "confirmation_status": "confirmed",
            "evidence_refs": [
                f"source-url:{_text(fixture.get('source_url'))}",
                f"source-row-sha256:{source_hash}",
                f"kickoff-local:{kickoff_local}",
                OWNER_APPROVAL_REF,
            ],
            "source_publisher": SOURCE_PUBLISHERS.get(source_id, source_id),
            "source_url": _text(fixture.get("source_url")),
            "retrieved_at_utc": _text(fixture.get("retrieved_at_utc")),
            "payload_sha256": source_hash,
            "retained_artifact_ref": f"data/processed/fixtures.csv#{source_fixture_id}",
            "reviewer_id": PROJECT_OWNER_REVIEWER_ID,
            "reviewed_at_utc": reviewed_at,
            "kickoff_date": _text(fixture.get("kickoff_date")),
            "kickoff_time_local": _text(fixture.get("kickoff_time_local")),
            "kickoff_timezone": _text(fixture.get("kickoff_timezone")),
            "kickoff_at_utc": None,
        })

    # Link exact-name OpenFootball history rows to the same canonical teams so
    # prior-season features can be reconstructed across provider boundaries.
    for season_id, _name, row in sorted(
        (key[0], key[1], value) for key, value in history.items()
    ):
        competition_id = season_id.split(":", 1)[0]
        canonical_name = (
            SERIE_B_HISTORY_TO_OFFICIAL.get(row["name"], row["name"])
            if competition_id == "it-serie-b"
            else row["name"]
        )
        canonical = canonical_by_name.get(canonical_name.casefold())
        if canonical is None:
            continue
        if _review_canonical_team(registry, canonical, reviewed_at):
            reviewed_teams.append(canonical)
        key = (row["source_id"], row["source_team_id"], competition_id, season_id)
        if key in approved:
            continue
        link = _new_source_link(
            source_id=row["source_id"],
            source_team_id=row["source_team_id"],
            competition_id=competition_id,
            season_id=season_id,
            canonical_team_id=canonical,
            observed_team_name=row["name"],
            source_url=row["source_url"],
            source_record_hash=row["source_record_hash"],
            reviewed_at=reviewed_at,
        )
        registry["source_links"].append(link)
        approved[key] = canonical
        created_links.append(link)

    registry["generated_at_utc"] = reviewed_at
    fixture_registry = {
        "registry_version": FIXTURE_IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": reviewed_at,
        "canonical_fixtures": fixture_records,
    }
    schedule_registry = {
        "registry_version": SCHEDULE_EVIDENCE_REGISTRY_VERSION,
        "generated_at_utc": reviewed_at,
        "schedule_evidence": schedule_records,
    }

    validate_identity_registry_snapshot(registry)
    validate_fixture_identity_registry(fixture_registry)
    validate_schedule_evidence_registry(schedule_registry)

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    paths = {
        "team_registry": output / "identity_registry.v1.snapshot.json",
        "fixture_registry": output / "fixture_identity_registry.v1.snapshot.json",
        "schedule_evidence": output / "schedule_evidence.v2.snapshot.json",
    }
    for path, payload in (
        (paths["team_registry"], registry),
        (paths["fixture_registry"], fixture_registry),
        (paths["schedule_evidence"], schedule_registry),
    ):
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    summary = {
        "status": "COMPLETE" if not missing else "PARTIAL",
        "generated_at_utc": reviewed_at,
        "target_fixtures": len(targets),
        "fixture_records": len(fixture_records),
        "schedule_records": len(schedule_records),
        "canonical_teams_created": len(created_teams),
        "canonical_teams_reviewed": len(set(reviewed_teams)),
        "source_links_created": len(created_links),
        "missing": missing,
        "paths": {key: str(value) for key, value in paths.items()},
        "team_registry_sha256": _sha256(registry),
        "fixture_registry_sha256": _sha256(fixture_registry),
        "schedule_evidence_sha256": _sha256(schedule_registry),
    }
    (output / "forward_evidence_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return summary
