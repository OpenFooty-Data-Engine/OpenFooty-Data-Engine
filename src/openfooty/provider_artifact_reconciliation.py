"""Offline, provenance-preserving reconciliation of free-tier provider artifacts."""
from __future__ import annotations
import argparse
import hashlib
from difflib import SequenceMatcher
import json
import re
import tomllib
import unicodedata
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any

def name_key(value: object) -> str:
    if not isinstance(value, str):
        return ""
    folded = unicodedata.normalize("NFKD", value.casefold())
    unaccented = "".join(ch for ch in folded if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", unaccented).strip()

def parse_utc(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)

def _target_rows(path: Path) -> list[dict[str, str]]:
    with path.open("rb") as handle:
        config = tomllib.load(handle)
    return [{
        "competition_id": str(row["competition_id"]),
        "name": str(row["name"]),
        "region": str(row["region"]),
        "layer4_fixture_status": str(row.get("layer4_fixture_status", "")),
    } for row in config.get("competitions", [])]

def lifecycle_label(value: object) -> str:
    """Extract a readable provider-native lifecycle label without discarding the raw value."""
    if isinstance(value, dict):
        candidates = (
            value.get("description"), value.get("status"),
            value.get("state"), value.get("short"),
        )
        label = next(
            (item for item in candidates if isinstance(item, str) and item.strip()),
            None,
        )
        return str(label) if label is not None else json.dumps(value, sort_keys=True, ensure_ascii=False)
    return str(value).strip() if value is not None and str(value).strip() else "unknown"


def classify_lifecycle(value: object) -> str:
    """Map provider-native lifecycle evidence to a fail-closed active/held class."""
    key = name_key(lifecycle_label(value)).replace(" ", "")
    if key in {"notstarted", "scheduled", "timed", "upcoming", "pending", "fixture", "ns"}:
        return "ACTIVE_SCHEDULED"
    if key in {"postponed", "postpone"}:
        return "POSTPONED"
    if key in {"cancelled", "canceled", "cancel"}:
        return "CANCELLED"
    if key in {"abandoned", "abandon"}:
        return "ABANDONED"
    if key in {"suspended", "suspend"}:
        return "SUSPENDED"
    if key in {"inprogress", "live"}:
        return "LIVE"
    if key in {"finished", "final", "completed", "ft", "aet", "pen"}:
        return "COMPLETED"
    return "UNKNOWN"


def _raw_rows(provider: str, payload: object) -> list[dict[str, Any]]:
    if not isinstance(payload, dict):
        return []
    rows = payload.get("matches") if provider == "football_data" else payload.get("data")
    return [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []

def _response_index(archive: zipfile.ZipFile, provider_data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    provider = str(provider_data.get("provider"))
    index: dict[str, dict[str, Any]] = {}
    for response in provider_data.get("responses", []):
        if not isinstance(response, dict):
            continue
        raw_file = response.get("raw_file")
        if not isinstance(raw_file, str) or raw_file not in archive.namelist():
            continue
        try:
            payload = json.loads(archive.read(raw_file))
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
        for row in _raw_rows(provider, payload):
            native_id = row.get("id")
            if native_id is None:
                continue
            row_bytes = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
            index[str(native_id)] = {
                "source_url": response.get("url"),
                "retrieved_at_utc": response.get("retrieved_at_utc"),
                "response_http_status": response.get("http_status"),
                "response_sha256": response.get("sha256"),
                "raw_file": raw_file,
                "raw_record_sha256": hashlib.sha256(row_bytes).hexdigest(),
            }
    return index

def _provenance(provider: str, row: dict[str, Any], index: dict[str, dict[str, Any]]) -> dict[str, Any]:
    response = index.get(str(row.get("provider_event_id") or ""), {})
    return {
        "provider": provider,
        "provider_event_id": row.get("provider_event_id"),
        "provider_competition_id": row.get("provider_competition_id"),
        "provider_season_id": row.get("provider_season_id"),
        "competition_name": row.get("competition_name"),
        "competition_country": row.get("competition_country"),
        "target_competition": row.get("target_competition"),
        "home_team_id": row.get("home_team_id"),
        "home_team": row.get("home_team"),
        "away_team_id": row.get("away_team_id"),
        "away_team": row.get("away_team"),
        "kickoff_raw": row.get("kickoff_raw"),
        "kickoff_utc": row.get("kickoff_utc"),
        "lifecycle_raw": row.get("lifecycle_raw"),
        "home_score": row.get("home_score"),
        "away_score": row.get("away_score"),
        "identity_valid": row.get("identity_valid"),
        "time_valid": row.get("time_valid"),
        **response,
        "record_provenance_complete": bool(
            response.get("source_url") and response.get("retrieved_at_utc")
            and response.get("response_sha256") and response.get("raw_record_sha256")
        ),
    }

def _manual_review_candidates(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Suggest possible name aliases without linking or merging any provider rows."""
    candidates = []
    seen_pairs = set()
    for index, left in enumerate(rows):
        left_home = name_key(left.get("home_team"))
        left_away = name_key(left.get("away_team"))
        left_kickoff = parse_utc(left.get("kickoff_utc"))
        if not left_home or not left_away or left_kickoff is None:
            continue
        for right in rows[index + 1:]:
            if left.get("provider") == right.get("provider"):
                continue
            if left.get("target_competition") != right.get("target_competition"):
                continue
            right_kickoff = parse_utc(right.get("kickoff_utc"))
            if right_kickoff is None:
                continue
            delta_minutes = abs((left_kickoff - right_kickoff).total_seconds()) / 60
            if delta_minutes > 24 * 60:
                continue
            right_home = name_key(right.get("home_team"))
            right_away = name_key(right.get("away_team"))
            if not right_home or not right_away:
                continue
            if left_home == right_home and left_away == right_away:
                continue
            home_similarity = SequenceMatcher(None, left_home, right_home).ratio()
            away_similarity = SequenceMatcher(None, left_away, right_away).ratio()
            if left_home == right_away and left_away == right_home:
                reason = "REVIEW_HOME_AWAY_ORDER"
            elif left_home == right_home and away_similarity >= 0.65:
                reason = "REVIEW_ONE_TEAM_NAME_VARIANT"
            elif left_away == right_away and home_similarity >= 0.65:
                reason = "REVIEW_ONE_TEAM_NAME_VARIANT"
            elif home_similarity >= 0.78 and away_similarity >= 0.78:
                reason = "REVIEW_BOTH_TEAM_NAMES_SIMILAR"
            else:
                continue
            pair_key = tuple(sorted((
                f"{left.get('provider')}:{left.get('provider_event_id')}",
                f"{right.get('provider')}:{right.get('provider_event_id')}",
            )))
            if pair_key in seen_pairs:
                continue
            seen_pairs.add(pair_key)
            candidates.append({
                "status": "MANUAL_REVIEW_ONLY_NOT_LINKED",
                "reason": reason,
                "target_competition": left.get("target_competition"),
                "target_season": left.get("target_season"),
                "home_name_similarity": round(home_similarity, 4),
                "away_name_similarity": round(away_similarity, 4),
                "kickoff_delta_minutes": round(delta_minutes, 2),
                "records": [left, right],
            })
    return sorted(
        candidates,
        key=lambda item: (
            item["target_competition"] or "",
            item["records"][0].get("kickoff_utc") or "",
            item["records"][0].get("provider") or "",
            item["records"][1].get("provider") or "",
        ),
    )


def reconcile_artifact(archive_path: str | Path, targets_path: str | Path) -> dict[str, Any]:
    """Reconcile active scheduled fixtures; preserve non-active lifecycle evidence separately."""
    archive_path, targets_path = Path(archive_path), Path(targets_path)
    with zipfile.ZipFile(archive_path) as archive:
        report = json.loads(archive.read("qualification_report.json"))
        generated = parse_utc(report.get("generated_at_utc"))
        if generated is None:
            raise ValueError("qualification_report.generated_at_utc must be timezone-aware")
        window_end = datetime.combine(generated.date() + timedelta(days=8), time.min, tzinfo=timezone.utc)
        targets = _target_rows(targets_path)
        selected: list[dict[str, Any]] = []
        provider_counts: Counter[str] = Counter()
        invalid_target_rows: Counter[str] = Counter()
        for provider, provider_data in (report.get("providers") or {}).items():
            if not isinstance(provider_data, dict):
                continue
            index = _response_index(archive, provider_data)
            for row in provider_data.get("records", []):
                if not isinstance(row, dict) or not row.get("target_competition"):
                    continue
                kickoff = parse_utc(row.get("kickoff_utc"))
                if kickoff is None or not (generated < kickoff < window_end):
                    continue
                provider_counts[provider] += 1
                provenance = _provenance(provider, row, index)
                provenance["target_season"] = report.get("summary", {}).get("target_season")
                provenance["lifecycle_classification"] = classify_lifecycle(row.get("lifecycle_raw"))
                if not row.get("identity_valid") or not row.get("time_valid"):
                    invalid_target_rows[provider] += 1
                    continue
                selected.append(provenance)

    active_selected = [
        row for row in selected
        if row["lifecycle_classification"] == "ACTIVE_SCHEDULED"
    ]
    lifecycle_held_records = [
        row for row in selected
        if row["lifecycle_classification"] != "ACTIVE_SCHEDULED"
    ]
    lifecycle_class_counts = Counter(
        row["lifecycle_classification"] for row in selected
    )
    lifecycle_raw_counts = Counter(
        name_key(lifecycle_label(row.get("lifecycle_raw"))) or "unknown"
        for row in selected
    )

    def identity_key(row: dict[str, Any]) -> tuple[str, str, str, str]:
        return (
            str(row["target_competition"]),
            str(row["target_season"]),
            name_key(row.get("home_team")),
            name_key(row.get("away_team")),
        )

    all_groups: dict[tuple[str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    active_groups: dict[tuple[str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in selected:
        all_groups[identity_key(row)].append(row)
    for row in active_selected:
        active_groups[identity_key(row)].append(row)

    cases = []
    for identity, rows in sorted(active_groups.items()):
        by_provider: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in rows:
            by_provider[str(row["provider"])].append(row)
        sources = sorted(by_provider)
        kickoffs = {parse_utc(row.get("kickoff_utc")) for row in rows}
        if any(len(provider_rows) > 1 for provider_rows in by_provider.values()):
            status = "AMBIGUOUS_DUPLICATE_IDENTITY"
            reason = "one_or_more_providers_returned_multiple_active_rows_for_same_ordered_pairing"
        elif len(sources) == 1:
            status = "SOURCE_ONLY"
            reason = "ordered_pairing_observed_in_one_provider_only"
        elif len(kickoffs) > 1:
            status = "KICKOFF_CONFLICT"
            reason = "same_normalized_ordered_pairing_has_different_utc_instants"
        else:
            status = "EXACT_CROSS_PROVIDER_MATCH"
            reason = "competition_season_ordered_team_names_and_exact_utc_instant_match"
        cases.append({
            "status": status, "reason": reason,
            "identity_key": {
                "target_competition": identity[0], "target_season": identity[1],
                "home_team_normalized": identity[2], "away_team_normalized": identity[3],
            },
            "providers": sources, "records": rows,
        })

    status_counts = Counter(case["status"] for case in cases)
    manual_review_candidates = _manual_review_candidates(active_selected)
    all_source_activity: dict[str, Counter[str]] = {row["name"]: Counter() for row in targets}
    active_source_activity: dict[str, Counter[str]] = {row["name"]: Counter() for row in targets}
    non_active_activity: Counter[str] = Counter()
    for row in selected:
        competition = str(row["target_competition"])
        all_source_activity[competition][str(row["provider"])] += 1
        if row["lifecycle_classification"] == "ACTIVE_SCHEDULED":
            active_source_activity[competition][str(row["provider"])] += 1
        else:
            non_active_activity[competition] += 1
    exact_by_competition: Counter[str] = Counter(
        case["identity_key"]["target_competition"]
        for case in cases if case["status"] == "EXACT_CROSS_PROVIDER_MATCH"
    )
    competition_matrix = []
    for target in targets:
        name = target["name"]
        all_activity = all_source_activity[name]
        active_activity = active_source_activity[name]
        competition_matrix.append({
            **target,
            "activity_status": (
                "OBSERVED_IN_WINDOW" if active_activity
                else "NON_ACTIVE_ONLY_IN_WINDOW" if all_activity
                else target["layer4_fixture_status"] or "NO_TARGET_OBSERVATIONS_IN_WINDOW"
            ),
            "provider_observation_counts": dict(sorted(all_activity.items())),
            "provider_count": len(all_activity),
            "target_observation_count": sum(all_activity.values()),
            "active_provider_observation_counts": dict(sorted(active_activity.items())),
            "active_provider_count": len(active_activity),
            "active_scheduled_observation_count": sum(active_activity.values()),
            "non_active_lifecycle_observation_count": non_active_activity[name],
            "exact_cross_provider_match_groups": exact_by_competition[name],
            "fixture_volume_is_acceptance_threshold": False,
        })

    return {
        "report_version": "2",
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "source_artifact": archive_path.name,
        "source_qualification_generated_at_utc": generated.isoformat().replace("+00:00", "Z"),
        "window_start_exclusive_utc": generated.isoformat().replace("+00:00", "Z"),
        "window_end_exclusive_utc": window_end.isoformat().replace("+00:00", "Z"),
        "target_season": report.get("summary", {}).get("target_season"),
        "configured_target_competitions": len(targets),
        "provider_future_target_observation_counts": dict(sorted(provider_counts.items())),
        "selected_identity_time_valid_observations": len(selected),
        "active_scheduled_observations": len(active_selected),
        "non_active_lifecycle_observations": len(lifecycle_held_records),
        "lifecycle_class_counts": dict(sorted(lifecycle_class_counts.items())),
        "lifecycle_raw_counts": dict(sorted(lifecycle_raw_counts.items())),
        "excluded_invalid_target_observations": dict(sorted(invalid_target_rows.items())),
        "all_future_identity_group_count": len(all_groups),
        "exact_identity_group_count": len(active_groups),
        "status_counts": dict(sorted(status_counts.items())),
        "exact_cross_provider_match_groups": status_counts["EXACT_CROSS_PROVIDER_MATCH"],
        "kickoff_conflict_groups": status_counts["KICKOFF_CONFLICT"],
        "ambiguous_duplicate_groups": status_counts["AMBIGUOUS_DUPLICATE_IDENTITY"],
        "source_only_groups": status_counts["SOURCE_ONLY"],
        "manual_review_candidate_pairs": len(manual_review_candidates),
        "manual_review_candidates": manual_review_candidates,
        "lifecycle_held_records": lifecycle_held_records,
        "competition_activity": competition_matrix,
        "cases": cases,
        "matching_policy": (
            "Exact normalized target competition, season, ordered home/away names and exact UTC instant "
            "among ACTIVE_SCHEDULED lifecycle states only. Provider-native raw status is preserved. "
            "Postponed, cancelled, abandoned, suspended, live, completed and unknown states are held "
            "outside the active upcoming-fixture catalogue. No fuzzy matching, alias inference, kickoff "
            "tolerance, reschedule inference or source ranking."
        ),
        "canonical_promotion_authorized": False,
        "prediction_use_authorized": False,
        "limitations": [
            "Name variants and aliases remain unmatched until an explicit, reviewed, season-scoped crosswalk is supplied.",
            "A cross-provider exact match is corroboration, not proof that either source is independently authoritative.",
            "No-observation status describes this bounded window only; it does not establish that a competition is inactive or unsupported.",
            "Source response hashes and per-record hashes are retained as provenance; all rows remain quarantine-only.",
            "Unknown lifecycle values fail closed and are held for review rather than treated as scheduled.",
        ],
    }

def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Free-tier provider fixture reconciliation", "",
        f"- Source artifact: {report['source_artifact']}",
        f"- Qualification snapshot: {report['source_qualification_generated_at_utc']}",
        f"- Future window: {report['window_start_exclusive_utc']} to {report['window_end_exclusive_utc']} (end exclusive)",
        f"- Configured target competitions: {report['configured_target_competitions']}",
        f"- Future identity/time-valid observations: {report['selected_identity_time_valid_observations']}",
        f"- Active scheduled observations: {report['active_scheduled_observations']}",
        f"- Non-active lifecycle observations held: {report['non_active_lifecycle_observations']}",
        f"- All future identity groups (including held lifecycle rows): {report['all_future_identity_group_count']}",
        f"- Active fixture identity groups: {report['exact_identity_group_count']}",
        f"- Exact cross-provider match groups: {report['exact_cross_provider_match_groups']}",
        f"- Kickoff conflict groups: {report['kickoff_conflict_groups']}",
        f"- Ambiguous duplicate groups: {report['ambiguous_duplicate_groups']}",
        f"- Source-only groups: {report['source_only_groups']}",
        f"- Manual-review team-name candidates (not linked): {report['manual_review_candidate_pairs']}", "",
        "## Provider observations", "",
        "| Provider | Future target observations |", "|---|---:|",
    ]
    for provider, count in report["provider_future_target_observation_counts"].items():
        lines.append(f"| {provider} | {count} |")
    lines += [
        "", "## Lifecycle status audit", "",
        "| Lifecycle class | Observations |", "|---|---:|",
    ]
    for status, count in report["lifecycle_class_counts"].items():
        lines.append(f"| {status} | {count} |")
    lines += [
        "", "Provider-native raw lifecycle values are retained in the JSON evidence. Only "
        "recognized active scheduled states enter exact fixture matching. Postponed, cancelled, "
        "abandoned, suspended, live, completed and unknown states remain held outside the active "
        "upcoming-fixture catalogue.", "",
        "## Competition activity", "",
        "| Competition | Activity in window | Providers | All observations | Active scheduled | Held lifecycle | Exact shared groups |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for row in report["competition_activity"]:
        lines.append(
            f"| {row['name']} | {row['activity_status']} | {row['provider_count']} | "
            f"{row['target_observation_count']} | {row['active_scheduled_observation_count']} | "
            f"{row['non_active_lifecycle_observation_count']} | "
            f"{row['exact_cross_provider_match_groups']} |"
        )
    lines += [
        "", "## Held lifecycle records", "",
        "| Competition | Provider | Fixture | Kickoff UTC | Raw status | Classification |",
        "|---|---|---|---|---|---|",
    ]
    for row in report["lifecycle_held_records"]:
        raw = lifecycle_label(row.get("lifecycle_raw"))
        lines.append(
            f"| {row['target_competition']} | {row['provider']} | "
            f"{row.get('home_team')} – {row.get('away_team')} | "
            f"{row.get('kickoff_utc')} | {raw} | {row['lifecycle_classification']} |"
        )
    lines += [
        "", "## Manual-review alias candidates", "",
        "These are suggestions only. They are not identity links and do not change exact-match counts.",
        "",
        "| Competition | Provider A | Fixture A | Provider B | Fixture B | Kickoff delta (min) | Review reason |",
        "|---|---|---|---|---|---:|---|",
    ]
    for candidate in report["manual_review_candidates"]:
        left, right = candidate["records"]
        lines.append(
            f"| {candidate['target_competition']} | {left['provider']} | "
            f"{left['home_team']} – {left['away_team']} | {right['provider']} | "
            f"{right['home_team']} – {right['away_team']} | "
            f"{candidate['kickoff_delta_minutes']} | {candidate['reason']} |"
        )
    lines += [
        "", "## Interpretation", "", report["matching_policy"], "",
        "- Fixture counts are descriptive only; no minimum daily, weekly or per-competition count is required.",
        "- Unmatched aliases remain unresolved; no fuzzy identity mapping is performed.",
        "- Cross-provider matches are corroboration candidates, not official verification or source-independence proof.",
        "- No-observation rows are not automatically classified as inactive or unsupported.",
        "- Canonical promotion and prediction use are not authorized by this report.",
    ]
    return "\n".join(lines) + "\n"

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact_zip")
    parser.add_argument("--targets", default="config/target_competitions.toml")
    parser.add_argument("--output-dir", default="diagnostics/provider-fixture-reconciliation")
    args = parser.parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    report = reconcile_artifact(args.artifact_zip, args.targets)
    (output_dir / "provider_fixture_reconciliation.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (output_dir / "provider_fixture_reconciliation.md").write_text(
        render_markdown(report), encoding="utf-8"
    )
    print(json.dumps({
        "observations": report["selected_identity_time_valid_observations"],
        "exact_groups": report["exact_identity_group_count"],
        "exact_cross_provider_matches": report["exact_cross_provider_match_groups"],
        "status_counts": report["status_counts"],
        "output_dir": str(output_dir),
    }, indent=2))

if __name__ == "__main__":
    main()
