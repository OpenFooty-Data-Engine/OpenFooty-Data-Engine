"""Extract confirmed starting XIs from ESPN summary rosters.

A team sheet is accepted only when both sides have exactly eleven starters and
exactly one goalkeeper. Every row is bound to one canonical fixture ID so a
previous match's lineup cannot satisfy a later final forecast.
"""
from __future__ import annotations

import csv
import hashlib
import json
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

SOURCE_ID = "espn"
PARSER_VERSION = "espn-team-sheets-v1"
CSV_FIELDS = (
    "fixture_id",
    "team_id",
    "player_id",
    "player_name",
    "availability",
    "starting_xi",
    "goalkeeper",
    "importance",
    "reason",
    "source_id",
    "source_record_id",
    "source_url",
    "retrieved_at_utc",
    "record_hash",
    "parser_version",
)


class TeamSheetError(ValueError):
    """An ESPN roster cannot be accepted as a confirmed team sheet."""


def _canonical_team_ids(team_registry: Mapping[str, Any]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for link in team_registry.get("source_links") or []:
        if str(link.get("source_id") or "").casefold() != SOURCE_ID:
            continue
        if str(link.get("link_status") or "") != "approved":
            continue
        source = str(link.get("source_team_id") or "").strip()
        canonical = str(link.get("canonical_team_id") or "").strip()
        if not source or not canonical:
            continue
        if source in mapping and mapping[source] != canonical:
            raise TeamSheetError(f"Conflicting canonical team mapping for {source}.")
        mapping[source] = canonical
    return mapping


def _row_hash(row: Mapping[str, Any]) -> str:
    body = {key: value for key, value in row.items() if key != "record_hash"}
    encoded = json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def extract_starting_xis(
    summary: Mapping[str, Any],
    team_registry: Mapping[str, Any],
    *,
    fixture_id: str,
    retrieved_at_utc: str,
    source_url: str,
    player_registry: Mapping[str, str] | None = None,
) -> list[dict[str, str]]:
    """Return one confirmed-availability row per starting player.

    When ``player_registry`` is supplied it must map every ESPN athlete ID to a
    canonical player ID. The parser fails closed rather than emitting an
    unlinked player identity.
    """
    rosters = summary.get("rosters") or []
    if len(rosters) != 2:
        raise TeamSheetError("ESPN summary must contain exactly two rosters.")
    canonical = _canonical_team_ids(team_registry)
    rows: list[dict[str, str]] = []
    sides: set[str] = set()
    for roster in rosters:
        side = str(roster.get("homeAway") or "").strip().casefold()
        if side not in {"home", "away"} or side in sides:
            raise TeamSheetError("ESPN rosters must identify one home and one away side.")
        sides.add(side)
        source_team_id = str((roster.get("team") or {}).get("id") or "").strip()
        canonical_team_id = canonical.get(source_team_id)
        if not canonical_team_id:
            raise TeamSheetError(f"ESPN team {source_team_id!r} has no approved canonical link.")
        starters = [row for row in roster.get("roster") or [] if row.get("starter") is True]
        if len(starters) != 11:
            raise TeamSheetError(f"{side} roster has {len(starters)} starters, not 11.")
        goalkeepers = [
            row for row in starters
            if str((row.get("position") or {}).get("abbreviation") or "").upper() == "G"
        ]
        if len(goalkeepers) != 1:
            raise TeamSheetError(f"{side} roster has {len(goalkeepers)} starting goalkeepers, not 1.")
        for athlete in starters:
            player = athlete.get("athlete") or {}
            source_player_id = str(player.get("id") or "").strip()
            if not source_player_id:
                raise TeamSheetError(f"{side} starter has no ESPN athlete ID.")
            player_id = source_player_id
            if player_registry is not None:
                player_id = str(player_registry.get(source_player_id) or "").strip()
                if not player_id:
                    raise TeamSheetError(
                        f"{side} starter {source_player_id!r} has no canonical player link."
                    )
            position = str((athlete.get("position") or {}).get("abbreviation") or "").upper()
            row = {
                "fixture_id": fixture_id,
                "team_id": canonical_team_id,
                "player_id": player_id,
                "player_name": str(player.get("displayName") or "").strip(),
                "availability": "available",
                "starting_xi": "true",
                "goalkeeper": "true" if position == "G" else "false",
                "source_id": SOURCE_ID,
                "source_record_id": f"{fixture_id}:{source_player_id}",
                "source_url": source_url,
                "retrieved_at_utc": retrieved_at_utc,
                "parser_version": PARSER_VERSION,
            }
            row["record_hash"] = _row_hash(row)
            rows.append(row)
    if sides != {"home", "away"}:
        raise TeamSheetError("ESPN summary must contain both home and away rosters.")
    return rows


def _availability_key(row: Mapping[str, Any]) -> tuple[str, str, str]:
    fixture_id = str(row.get("fixture_id") or "").strip()
    player_id = str(row.get("player_id") or "").strip()
    source_id = str(row.get("source_id") or "").strip()
    if not fixture_id or not player_id or not source_id:
        raise TeamSheetError("Availability rows require fixture_id, player_id and source_id.")
    return fixture_id, player_id, source_id


def merge_availability(
    existing: Iterable[Mapping[str, Any]],
    incoming: Iterable[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Merge availability rows by fixture, player and source, preferring incoming."""
    merged: dict[tuple[str, str, str], dict[str, Any]] = {}
    order: list[tuple[str, str, str]] = []
    for row in existing:
        key = _availability_key(row)
        if key not in merged:
            order.append(key)
        merged[key] = dict(row)
    for row in incoming:
        key = _availability_key(row)
        if key not in merged:
            order.append(key)
        merged[key] = dict(row)
    return [merged[key] for key in order]


def write_availability_csv(
    rows: Iterable[Mapping[str, Any]], path: str | Path
) -> Path:
    """Write availability rows in the schema read by the evidence package."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in CSV_FIELDS})
    return target
