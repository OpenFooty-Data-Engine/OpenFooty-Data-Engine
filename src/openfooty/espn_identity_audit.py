"""Read-only ESPN team identity audit for the forward statistics scope.

The audit proposes nothing for automatic approval. It reads retained ESPN
observations, the owner-approved canonical team registry, canonical fixtures
and an optional forward-corpus report, then emits a reviewable register with
separate mapped, ambiguous and unmapped rows.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any, Mapping

from .adapters.espn_summaries import canonical_sha256, load_archive_index
from .espn_statistics_ingestion import ESPN_COMPETITION_IDS
from .identity_registry import validate_identity_registry_snapshot

SOURCE_ID = "espn"
REPORT_VERSION = "espn-identity-audit-v1"


class EspnIdentityAuditError(ValueError):
    """The archive, registry or fixture input is not safe to audit."""


def _clean(value: object) -> str:
    return "" if value is None else str(value).strip()


def _norm(value: object) -> str:
    return _clean(value).casefold()


def _sha256(payload: object) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
            "utf-8"
        )
    ).hexdigest()


def _verify_observation(observation: Mapping[str, Any]) -> None:
    if observation.get("source_id") != SOURCE_ID:
        raise EspnIdentityAuditError("observation has the wrong source_id")
    if observation.get("status") != "completed":
        raise EspnIdentityAuditError("observation is not completed")
    teams = observation.get("teams")
    if not isinstance(teams, list) or len(teams) != 2:
        raise EspnIdentityAuditError("observation must contain two team rows")
    if [team.get("home_away") for team in teams] != ["home", "away"]:
        raise EspnIdentityAuditError("observation teams must be ordered home then away")
    if canonical_sha256(teams) != observation.get("team_stats_sha256"):
        raise EspnIdentityAuditError("team statistics SHA-256 mismatch")
    result_hash = canonical_sha256({
        "home_score_raw": observation.get("home_score_raw"),
        "away_score_raw": observation.get("away_score_raw"),
        "home_goals": observation.get("home_goals"),
        "away_goals": observation.get("away_goals"),
    })
    if result_hash != observation.get("match_result_sha256"):
        raise EspnIdentityAuditError("match result SHA-256 mismatch")
    if canonical_sha256({
        "team_stats_sha256": observation.get("team_stats_sha256"),
        "match_result_sha256": observation.get("match_result_sha256"),
    }) != observation.get("record_sha256"):
        raise EspnIdentityAuditError("record SHA-256 mismatch")


def _load_observations(archive_dir: str | Path) -> list[dict[str, Any]]:
    root = Path(archive_dir)
    index = load_archive_index(root)
    latest: dict[str, dict[str, Any]] = {}
    for event_id, entry in sorted(index["observations"].items()):
        relative = entry.get("latest_revision_path") or entry.get("path")
        if not relative:
            raise EspnIdentityAuditError(f"archive entry {event_id} has no observation path")
        path = root / str(relative)
        if not path.is_file():
            raise EspnIdentityAuditError(f"archive observation is missing: {path}")
        observation = json.loads(path.read_text(encoding="utf-8"))
        _verify_observation(observation)
        if _clean(observation.get("source_event_id")) != _clean(entry.get("source_event_id")):
            raise EspnIdentityAuditError(f"archive entry {event_id} does not match its observation")
        previous = latest.get(event_id)
        if previous is None or _clean(observation.get("source_retrieved_at_utc")) > _clean(
            previous.get("source_retrieved_at_utc")
        ):
            latest[event_id] = observation
    return [latest[key] for key in sorted(latest)]


def _load_registry(path: str | Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_identity_registry_snapshot(payload)
    return payload


def _load_fixtures(path: str | Path) -> list[dict[str, str]]:
    import csv

    with Path(path).open(newline="", encoding="utf-8") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def _registry_indexes(registry: Mapping[str, Any]) -> tuple[
    dict[str, Mapping[str, Any]],
    dict[str, list[Mapping[str, Any]]],
    set[tuple[str, str, str]],
    dict[tuple[str, str, str], str],
    dict[str, set[str]],
    dict[tuple[str, str, str, str], str],
]:
    teams = {str(row["canonical_team_id"]): row for row in registry["canonical_teams"]}
    by_name: dict[str, list[Mapping[str, Any]]] = {}
    for row in registry["canonical_teams"]:
        by_name.setdefault(_norm(row.get("canonical_name")), []).append(row)
    memberships = {
        (
            str(row.get("canonical_team_id") or ""),
            _clean(row.get("competition_id")),
            _clean(row.get("season_id")),
        )
        for row in registry["team_competition_memberships"]
        if row.get("membership_status") == "confirmed"
    }
    espn_links: dict[tuple[str, str, str], str] = {}
    aliases_by_team: dict[str, set[str]] = {}
    uuid_by_source_team: dict[tuple[str, str, str, str], str] = {}
    for row in registry["source_links"]:
        if row.get("link_status") != "approved":
            continue
        team = teams.get(str(row.get("canonical_team_id") or ""))
        if not team or team.get("identity_status") != "evidence_reviewed":
            continue
        canonical_id = str(row["canonical_team_id"])
        source_team_id = _clean(row.get("source_team_id"))
        if source_team_id:
            aliases_by_team.setdefault(canonical_id, set()).add(source_team_id)
            uuid_by_source_team[(
                _clean(row.get("source_id")),
                source_team_id,
                _clean(row.get("source_competition_id")),
                _clean(row.get("source_season_id")),
            )] = canonical_id
        if row.get("source_id") == SOURCE_ID:
            espn_links[(
                source_team_id,
                _clean(row.get("source_competition_id")),
                _clean(row.get("source_season_id")),
            )] = canonical_id
    return teams, by_name, memberships, espn_links, aliases_by_team, uuid_by_source_team


def _approved_espn_link(
    links: Mapping[tuple[str, str, str], str],
    source_team_id: str,
    competition_id: str,
    season_id: str,
) -> str:
    for key in (
        (source_team_id, competition_id, season_id),
        (source_team_id, competition_id, ""),
        (source_team_id, "", season_id),
        (source_team_id, "", ""),
    ):
        if key in links:
            return links[key]
    return ""


def _forward_team_counts(
    forward_report: Mapping[str, Any] | None,
    fixtures: list[Mapping[str, str]],
    uuid_by_source_team: Mapping[tuple[str, str, str, str], str],
) -> tuple[set[str], Counter[str]]:
    if not forward_report:
        return set(), Counter()
    by_fixture = {_clean(row.get("fixture_id")): row for row in fixtures}
    teams: set[str] = set()
    counts: Counter[str] = Counter()
    for record in forward_report.get("records") or []:
        fixture = by_fixture.get(_clean(record.get("fixture_id")))
        if fixture is None:
            continue
        for side in ("home", "away"):
            team_id = _clean(fixture.get(f"{side}_team_id"))
            key = (
                _clean(fixture.get("source_id")),
                team_id,
                _clean(fixture.get("competition_id")),
                _clean(fixture.get("season_id")),
            )
            canonical_id = uuid_by_source_team.get(key, "")
            if canonical_id:
                teams.add(canonical_id)
                counts[canonical_id] += 1
    return teams, counts


def _fixture_match(
    observation: Mapping[str, Any],
    fixtures: list[Mapping[str, str]],
    *,
    competition_id: str,
    season_id: str,
    home_team_ids: set[str],
    away_team_ids: set[str],
) -> tuple[str, str]:
    if not home_team_ids or not away_team_ids:
        return "", "IDENTITY_UNRESOLVED"
    date = _clean(observation.get("kickoff_utc"))[:10]
    candidates = [
        row for row in fixtures
        if _clean(row.get("competition_id")) == competition_id
        and _clean(row.get("season_id")) == season_id
        and _clean(row.get("kickoff_date")) == date
        and _clean(row.get("home_team_id")) in home_team_ids
        and _clean(row.get("away_team_id")) in away_team_ids
    ]
    if len(candidates) == 1:
        return _clean(candidates[0].get("fixture_id")), "EXACT_DATE_AND_TEAMS"
    if len(candidates) > 1:
        return "", "AMBIGUOUS_CANONICAL_FIXTURE"
    return "", "NO_CANONICAL_FIXTURE"


def build_espn_identity_register(
    *,
    archive_dir: str | Path,
    registry_path: str | Path,
    fixtures_path: str | Path,
    forward_report_path: str | Path | None = None,
) -> dict[str, Any]:
    observations = _load_observations(archive_dir)
    registry = _load_registry(registry_path)
    teams, by_name, memberships, espn_links, aliases_by_team, uuid_by_source_team = (
        _registry_indexes(registry)
    )
    fixtures = _load_fixtures(fixtures_path)
    forward_report = (
        json.loads(Path(forward_report_path).read_text(encoding="utf-8"))
        if forward_report_path
        else None
    )
    forward_teams, forward_counts = _forward_team_counts(
        forward_report, fixtures, uuid_by_source_team
    )

    rows: list[dict[str, Any]] = []
    seen: dict[tuple[str, str, str], dict[str, Any]] = {}
    for observation in observations:
        slug = _clean(observation.get("competition_slug"))
        competition_id = ESPN_COMPETITION_IDS.get(slug)
        if not competition_id:
            continue
        season_id = f"{competition_id}:{_clean(observation.get('season_label')).replace('/', '-')}"
        proposals: dict[str, tuple[str, str, list[Mapping[str, Any]], bool]] = {}
        for team in observation["teams"]:
            source_team_id = _clean(team.get("team_id"))
            source_name = _clean(team.get("team_name"))
            approved_team_id = _approved_espn_link(
                espn_links, source_team_id, competition_id, season_id
            )
            candidates = by_name.get(_norm(source_name), [])
            if approved_team_id:
                status = "ALREADY_APPROVED"
                proposed_team_id = approved_team_id
            elif len(candidates) == 1:
                status = "PROPOSED_EXACT_NAME"
                proposed_team_id = str(candidates[0]["canonical_team_id"])
            elif len(candidates) > 1:
                status = "AMBIGUOUS"
                proposed_team_id = ""
            else:
                status = "UNMAPPED"
                proposed_team_id = ""
            membership = (
                proposed_team_id,
                competition_id,
                season_id,
            ) in memberships if proposed_team_id else False
            proposals[source_team_id] = (status, proposed_team_id, candidates, membership)

        home_team = next(team for team in observation["teams"] if team.get("home_away") == "home")
        away_team = next(team for team in observation["teams"] if team.get("home_away") == "away")
        home_proposal = proposals[_clean(home_team.get("team_id"))][1]
        away_proposal = proposals[_clean(away_team.get("team_id"))][1]
        home_ids = ({home_proposal} | aliases_by_team.get(home_proposal, set())) if home_proposal else set()
        away_ids = ({away_proposal} | aliases_by_team.get(away_proposal, set())) if away_proposal else set()
        fixture_id, fixture_reason = _fixture_match(
            observation,
            fixtures,
            competition_id=competition_id,
            season_id=season_id,
            home_team_ids=home_ids,
            away_team_ids=away_ids,
        )

        for team in observation["teams"]:
            source_team_id = _clean(team.get("team_id"))
            source_name = _clean(team.get("team_name"))
            key = (source_team_id, competition_id, season_id)
            if key in seen:
                seen[key]["source_event_ids"].append(_clean(observation.get("source_event_id")))
                if seen[key]["source_team_name"] != source_name:
                    seen[key]["source_name_conflict"] = True
                continue
            status, proposed_team_id, candidates, membership = proposals[source_team_id]
            row = {
                "source_id": SOURCE_ID,
                "source_team_id": source_team_id,
                "source_team_name": source_name,
                "competition_id": competition_id,
                "espn_competition_slug": slug,
                "season_id": season_id,
                "status": status,
                "proposed_canonical_team_id": proposed_team_id or None,
                "proposed_canonical_team_name": (
                    _clean(teams[proposed_team_id].get("canonical_name"))
                    if proposed_team_id in teams else None
                ),
                "canonical_membership_confirmed": membership,
                "candidate_count": len(candidates),
                "candidate_team_ids": [str(item["canonical_team_id"]) for item in candidates],
                "fixture_id": fixture_id or None,
                "fixture_match_reason": fixture_reason,
                "forward_window_team": proposed_team_id in forward_teams if proposed_team_id else False,
                "forward_window_fixture_count": (
                    int(forward_counts.get(proposed_team_id, 0)) if proposed_team_id else 0
                ),
                "source_event_ids": [_clean(observation.get("source_event_id"))],
                "source_name_conflict": False,
                "source_url": _clean(observation.get("summary_source_url")),
                "retrieved_at_utc": _clean(observation.get("source_retrieved_at_utc")),
                "record_sha256": _clean(observation.get("record_sha256")),
                "team_stats_sha256": _clean(observation.get("team_stats_sha256")),
                "evidence_refs": [
                    f"espn-archive:{_clean(observation.get('source_event_id'))}:record_sha256:"
                    f"{_clean(observation.get('record_sha256'))}",
                    f"espn-archive:{_clean(observation.get('source_event_id'))}:team_stats_sha256:"
                    f"{_clean(observation.get('team_stats_sha256'))}",
                    f"source-url:{_clean(observation.get('summary_source_url'))}",
                    f"source-retrieved-at-utc:{_clean(observation.get('source_retrieved_at_utc'))}",
                ],
                "decision_required": status in {"PROPOSED_EXACT_NAME", "AMBIGUOUS", "UNMAPPED"},
            }
            if proposed_team_id:
                row["evidence_refs"].append(
                    f"canonical-team:{proposed_team_id}:"
                    f"{_clean(teams[proposed_team_id].get('canonical_name'))}"
                )
            if membership:
                row["evidence_refs"].append(
                    f"canonical-membership:{proposed_team_id}:{competition_id}:{season_id}:confirmed"
                )
            rows.append(row)
            seen[key] = row

    counts = Counter(row["status"] for row in rows)
    duplicates = [
        {
            "source_team_id": row["source_team_id"],
            "source_team_name": row["source_team_name"],
            "competition_id": row["competition_id"],
            "season_id": row["season_id"],
            "source_event_ids": row["source_event_ids"],
            "source_name_conflict": row["source_name_conflict"],
        }
        for row in rows
        if len(row["source_event_ids"]) > 1 or row["source_name_conflict"]
    ]
    report = {
        "schema_version": 1,
        "report_type": "espn_identity_audit",
        "report_version": REPORT_VERSION,
        "source_id": SOURCE_ID,
        "archive_dir": str(archive_dir),
        "registry_path": str(registry_path),
        "fixtures_path": str(fixtures_path),
        "forward_report_path": str(forward_report_path) if forward_report_path else None,
        "archive_observation_count": len(observations),
        "source_team_row_count": len(rows),
        "status_counts": dict(sorted(counts.items())),
        "proposed_mapping_count": counts.get("PROPOSED_EXACT_NAME", 0),
        "already_approved_count": counts.get("ALREADY_APPROVED", 0),
        "ambiguous_count": counts.get("AMBIGUOUS", 0),
        "unmapped_count": counts.get("UNMAPPED", 0),
        "duplicate_count": len(duplicates),
        "forward_window_team_count": sum(
            1 for row in rows if row["forward_window_team"]
        ),
        "promotable_observation_count": sum(
            1 for row in rows
            if row["status"] == "ALREADY_APPROVED" and row["fixture_id"]
        ),
        "mappings": rows,
        "ambiguous": [row for row in rows if row["status"] == "AMBIGUOUS"],
        "unmapped": [row for row in rows if row["status"] == "UNMAPPED"],
        "duplicates": duplicates,
        "notes": [
            "Exact-name proposals are review candidates only. They are not approved links.",
            "No ESPN identity link is created, changed or approved by this audit.",
            "A scope approval without approved ESPN links promotes zero rows.",
        ],
    }
    report["content_sha256"] = _sha256({
        key: report[key] for key in (
            "archive_observation_count",
            "source_team_row_count",
            "status_counts",
            "mappings",
        )
    })
    return report


def render_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        "# ESPN identity audit (FR-00)",
        "",
        f"- Archive observations: {report['archive_observation_count']}",
        f"- Source team rows: {report['source_team_row_count']}",
        f"- Already approved: {report['already_approved_count']}",
        f"- Proposed exact-name candidates: {report['proposed_mapping_count']}",
        f"- Ambiguous: {report['ambiguous_count']}",
        f"- Unmapped: {report['unmapped_count']}",
        f"- Duplicate source rows: {report['duplicate_count']}",
        f"- Forward-window teams represented: {report['forward_window_team_count']}",
        f"- Promotable observations with current approvals: {report['promotable_observation_count']}",
        f"- Content SHA-256: `{report['content_sha256']}`",
        "",
        "## Proposed mappings",
        "",
        "| Source team | Canonical team | Competition | Season | Membership | Fixture | Forward fixtures |",
        "|---|---|---|---|---|---|---:|",
    ]
    for row in report["mappings"]:
        if row["status"] != "PROPOSED_EXACT_NAME":
            continue
        lines.append(
            f"| {row['source_team_name']} (`{row['source_team_id']}`) | "
            f"{row['proposed_canonical_team_name']} (`{row['proposed_canonical_team_id']}`) | "
            f"{row['competition_id']} | {row['season_id']} | "
            f"{row['canonical_membership_confirmed']} | "
            f"{row['fixture_id'] or row['fixture_match_reason']} | "
            f"{row['forward_window_fixture_count']} |"
        )
    for title, key in (("Ambiguous", "ambiguous"), ("Unmapped", "unmapped")):
        lines.extend(["", f"## {title}", ""])
        rows = report.get(key) or []
        if not rows:
            lines.append("None.")
        for row in rows:
            lines.append(
                f"- {row['source_team_name']} (`{row['source_team_id']}`), "
                f"{row['competition_id']} / {row['season_id']}: "
                f"{row['candidate_count']} exact-name candidates"
            )
    lines.extend(["", "## Duplicate source rows", ""])
    duplicates = report.get("duplicates") or []
    if not duplicates:
        lines.append("None.")
    for row in duplicates:
        lines.append(
            f"- {row['source_team_name']} (`{row['source_team_id']}`), "
            f"{row['competition_id']} / {row['season_id']}: "
            f"{len(row['source_event_ids'])} observations"
            + (", name conflict" if row["source_name_conflict"] else "")
        )
    lines.extend([
        "",
        "No identity approval, scope approval, canonical write or provider request was performed.",
        "",
    ])
    return "\n".join(lines)
