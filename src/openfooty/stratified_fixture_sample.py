"""Offline deterministic stratified fixture verification sample builder."""
from __future__ import annotations
import argparse
import hashlib
import json
import random
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path


def _utc(timestamp):
    value = datetime.fromtimestamp(timestamp, timezone.utc)
    return value.date().isoformat(), value.isoformat().replace("+00:00", "Z")


def _page_no(name, total):
    if name == "next_day_schedule":
        return 1
    if name == "next_day_schedule_last_page":
        return total
    if name.startswith("next_day_schedule_page_"):
        try:
            return int(name.rsplit("_", 1)[1])
        except ValueError:
            return None
    return None


def load_eligible_frame(evidence_dir: Path):
    report = json.loads((evidence_dir / "qualification_report.json").read_text(encoding="utf-8"))
    if report.get("source_id") != "sportsapipro" or report.get("decision") != "QUALIFICATION_SAMPLES_CAPTURED":
        raise ValueError("Evidence is not a successful SportsAPI Pro qualification report")
    audit = report.get("schedule_audit", {}).get("page_sampling", {})
    if audit.get("all_pages_fetched") is not True:
        raise ValueError("Evidence does not prove that all reported schedule pages were fetched")
    total = audit.get("total_pages_reported")
    if not isinstance(total, int) or isinstance(total, bool) or not 1 <= total <= 30:
        raise ValueError(f"Invalid total page count: {total!r}")

    page_items = {}
    for item in report.get("results", []):
        number = _page_no(item.get("name", ""), total)
        if number is not None:
            if number in page_items:
                raise ValueError(f"Duplicate evidence entry for page {number}")
            page_items[number] = item
    if set(page_items) != set(range(1, total + 1)):
        raise ValueError("Full pagination evidence is missing one or more pages")

    target = (page_items[1].get("schedule_summary") or {}).get("requested_date_utc")
    if not isinstance(target, str):
        raise ValueError("Page 1 is missing requested_date_utc")

    all_events, seen = [], set()
    for number in range(1, total + 1):
        item = page_items[number]
        summary, validation = item.get("schedule_summary") or {}, item.get("validation") or {}
        if item.get("http_status") != 200 or validation.get("valid") is not True or validation.get("success") is not True:
            raise ValueError(f"Page {number} did not return valid successful HTTP 200 evidence")
        if summary.get("page") != number or summary.get("total_pages") != total:
            raise ValueError(f"Page {number} has inconsistent pagination metadata")
        raw_name = item.get("raw_file")
        if not raw_name:
            raise ValueError(f"Page {number} has no raw response file")
        payload = json.loads((evidence_dir / raw_name).read_text(encoding="utf-8"))
        events = payload.get("events")
        if not isinstance(events, list):
            raise ValueError(f"Page {number} does not contain an events array")
        for event in events:
            if not isinstance(event, dict) or event.get("id") is None:
                raise ValueError(f"Page {number} contains an invalid event row or missing ID")
            event_id = str(event["id"])
            if event_id in seen:
                raise ValueError(f"Duplicate event ID across full pagination: {event_id}")
            seen.add(event_id)
            for side in ("homeTeam", "awayTeam"):
                if not isinstance(event.get(side), dict) or event[side].get("id") is None:
                    raise ValueError(f"Event {event_id} is missing {side}.id")
            ts = event.get("startTimestamp")
            if isinstance(ts, bool) or not isinstance(ts, (int, float)):
                raise ValueError(f"Event {event_id} is missing a valid kickoff timestamp")
            all_events.append(event)

    if len(all_events) != audit.get("sampled_event_rows") or len(seen) != audit.get("sampled_unique_event_ids"):
        raise ValueError("Full event counts do not match the qualification report")
    if audit.get("duplicate_event_ids_across_sampled_pages") != 0:
        raise ValueError("Qualification report records duplicate event IDs")

    frame = []
    for event in all_events:
        utc_date, kickoff = _utc(event["startTimestamp"])
        if utc_date != target:
            continue
        tournament = event.get("tournament") or {}
        category = tournament.get("category") or {}
        country = category.get("country") or {}
        unique = tournament.get("uniqueTournament") or {}
        alpha2 = country.get("alpha2") or category.get("alpha2")
        country_name = country.get("name") or category.get("name") or "unknown"
        country_stratum = str(alpha2).upper() if alpha2 else f"UNMAPPED:{country_name}"
        uid, user_count = unique.get("id"), unique.get("userCount")
        tournament_id = tournament.get("id")
        event_id = str(event["id"])
        competition_sampling_id = (
            f"unique:{uid}" if uid is not None
            else f"tournament:{tournament_id}" if tournament_id is not None
            else f"event:{event_id}"
        )
        valid_user_count = (
            isinstance(user_count, (int, float))
            and not isinstance(user_count, bool)
            and user_count >= 0
        )
        status_obj = event.get("status")
        status = status_obj.get("type") if isinstance(status_obj, dict) else None
        frame.append({
            "event_id": event_id, "kickoff_utc": kickoff,
            "kickoff_timestamp": event["startTimestamp"], "status": str(status or "unknown"),
            "country_alpha2": str(alpha2).upper() if alpha2 else None,
            "country_stratum": country_stratum,
            "country_name": country_name,
            "tournament_id": tournament_id, "tournament_name": tournament.get("name") or "unknown",
            "unique_tournament_id": str(uid) if uid is not None else None,
            "unique_tournament_name": unique.get("name") or tournament.get("name") or "unknown",
            "competition_sampling_id": competition_sampling_id,
            "competition_metadata_missing": uid is None or not valid_user_count,
            "provider_user_count": int(user_count) if valid_user_count else None,
            "home_team_id": str(event["homeTeam"]["id"]), "home_team_name": event["homeTeam"].get("name") or "unknown",
            "away_team_id": str(event["awayTeam"]["id"]), "away_team_name": event["awayTeam"].get("name") or "unknown",
        })
    if not frame:
        raise ValueError(f"No events fall inside requested UTC date {target}")
    return report, frame


def build_stratified_sample(report, frame, seed=20261120):
    comp_meta, consistency = {}, defaultdict(set)
    for event in frame:
        comp_id = event["competition_sampling_id"]
        user_count = event["provider_user_count"]
        comp_meta[comp_id] = {"user_count": user_count, "name": event["unique_tournament_name"]}
        if user_count is not None:
            consistency[comp_id].add(user_count)
    if any(len(values) > 1 for values in consistency.values()):
        raise ValueError("A competition has inconsistent provider userCount values")

    ranked = sorted(
        (comp_id for comp_id, meta in comp_meta.items() if meta["user_count"] is not None),
        key=lambda comp_id: (comp_meta[comp_id]["user_count"], comp_id),
    )
    deciles = {comp_id: min(9, rank * 10 // len(ranked)) for rank, comp_id in enumerate(ranked)}
    strata = defaultdict(lambda: defaultdict(list))
    captured_at = report.get("generated_at_utc")
    captured_epoch = None
    if isinstance(captured_at, str):
        try:
            captured_epoch = datetime.fromisoformat(
                captured_at.replace("Z", "+00:00")
            ).timestamp()
        except ValueError:
            captured_epoch = None

    for event in frame:
        comp_id = event["competition_sampling_id"]
        event["provider_prominence_decile"] = deciles.get(comp_id, "UNRANKED")
        event["snapshot_captured_at_utc"] = captured_at
        event["status_temporal_anomaly"] = (
            captured_epoch is not None
            and event["status"] in {"finished", "inprogress"}
            and event["kickoff_timestamp"] > captured_epoch
        )
        key = (event["country_stratum"], event["provider_prominence_decile"], event["status"])
        strata[key][comp_id].append(event)

    rng, sample = random.Random(seed), []
    for key in sorted(strata, key=lambda value: (value[0], str(value[1]), value[2])):
        competitions = strata[key]
        comp_ids = sorted(competitions)
        chosen_comp = rng.choice(comp_ids)
        comp_events = sorted(competitions[chosen_comp], key=lambda row: row["event_id"])
        chosen = dict(rng.choice(comp_events))
        comp_count, event_count = len(comp_ids), len(comp_events)
        weight = comp_count * event_count
        chosen.update({
            "stratum": {
                "country_stratum": key[0],
                "country_alpha2": chosen["country_alpha2"],
                "provider_prominence_decile": key[1],
                "status": key[2],
            },
            "stratum_event_count": sum(len(rows) for rows in competitions.values()),
            "stratum_competition_count": comp_count,
            "selected_competition_event_count": event_count,
            "inclusion_probability": 1.0 / weight,
            "design_weight": weight,
            "verification_state": "PENDING_INDEPENDENT_VERIFICATION",
            "independent_evidence": [],
        })
        sample.append(chosen)

    frame_hash_rows = [
        {
            key: row.get(key)
            for key in (
                "event_id", "kickoff_timestamp", "status", "country_stratum",
                "competition_sampling_id", "provider_prominence_decile",
                "status_temporal_anomaly", "home_team_id", "away_team_id",
            )
        }
        for row in sorted(frame, key=lambda item: item["event_id"])
    ]
    frame_hash = hashlib.sha256(
        json.dumps(frame_hash_rows, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    first = next(item for item in report["results"] if item.get("name") == "next_day_schedule")
    target = first["schedule_summary"]["requested_date_utc"]
    summary = {
        "schema_version": 1, "report_type": "stratified_fixture_verification_sample",
        "source_id": "sportsapipro", "requested_date_utc": target,
        "frame_event_count": len(frame), "frame_sha256": frame_hash,
        "sample_event_count": len(sample), "strata_count": len(strata),
        "country_count_in_frame": len({row["country_alpha2"] for row in frame if row["country_alpha2"]}),
        "country_count_in_sample": len({row["country_alpha2"] for row in sample if row["country_alpha2"]}),
        "country_strata_in_frame": len({row["country_stratum"] for row in frame}),
        "country_strata_in_sample": len({row["country_stratum"] for row in sample}),
        "unmapped_country_event_count": sum(row["country_alpha2"] is None for row in frame),
        "unmapped_country_sample_count": sum(row["country_alpha2"] is None for row in sample),
        "unique_competitions_in_frame": len(comp_meta),
        "unique_competitions_in_sample": len({row["competition_sampling_id"] for row in sample}),
        "known_unique_tournaments_in_frame": len({row["unique_tournament_id"] for row in frame if row["unique_tournament_id"]}),
        "unranked_competition_event_count": sum(row["provider_user_count"] is None for row in frame),
        "unranked_competition_sample_count": sum(row["provider_user_count"] is None for row in sample),
        "frame_status_counts": dict(sorted(Counter(row["status"] for row in frame).items())),
        "sample_status_counts": dict(sorted(Counter(row["status"] for row in sample).items())),
        "snapshot_captured_at_utc": captured_at,
        "temporal_status_anomaly_count_in_frame": sum(row["status_temporal_anomaly"] for row in frame),
        "temporal_status_anomaly_count_in_sample": sum(row["status_temporal_anomaly"] for row in sample),
        "temporal_status_anomaly_by_status": dict(sorted(Counter(row["status"] for row in frame if row["status_temporal_anomaly"]).items())),
        "sample_provider_prominence_decile_counts": dict(sorted(Counter(str(row["provider_prominence_decile"]) for row in sample).items())),
        "frame_provider_prominence_decile_counts": dict(sorted(Counter(str(row["provider_prominence_decile"]) for row in frame).items())),
        "seed": seed,
        "sampling_method": "One unique tournament is selected uniformly within each non-empty country × provider-prominence-decile × status stratum; one event is then selected uniformly from that tournament's events in the stratum.",
        "design_weight": "Event inclusion probability = 1 / (number of competitions in the stratum × eligible events from the selected competition in the stratum); design weight is its reciprocal.",
        "tier_caveat": "The decile uses provider uniqueTournament.userCount as a popularity/prominence proxy, not an official sporting tier or competitive-quality rank.",
        "country_mapping_caveat": "Events without an ISO alpha-2 country code are retained in an UNMAPPED category stratum; no country is inferred.",
        "verification_state": "PENDING_INDEPENDENT_VERIFICATION",
        "provider_requests_attempted": 0, "canonical_ingestion": False, "model_use_authorized": False,
    }
    manifest = {
        "schema_version": 1, "report_type": "private_stratified_fixture_verification_manifest",
        "source_id": "sportsapipro", "requested_date_utc": target, "frame_sha256": frame_hash,
        "snapshot_captured_at_utc": captured_at,
        "seed": seed, "selection_design": summary["sampling_method"],
        "design_weight_definition": summary["design_weight"], "tier_caveat": summary["tier_caveat"],
        "verification_state": "PENDING_INDEPENDENT_VERIFICATION", "sample": sample,
    }
    manifest_sha256 = hashlib.sha256(
        json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    summary["manifest_sha256"] = manifest_sha256
    return manifest, summary, frame_hash


def write_outputs(evidence_dir, output_dir, source_run_id, seed):
    report, frame = load_eligible_frame(Path(evidence_dir))
    manifest, summary, _ = build_stratified_sample(report, frame, seed=seed)
    summary["source_run_id"] = source_run_id
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "fixture_sample_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (output_dir / "fixture_sample_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = [
        "# Stratified fixture verification sample", "",
        f"- Source run: {source_run_id}",
        f"- Requested UTC date: {summary['requested_date_utc']}",
        f"- Eligible frame: {summary['frame_event_count']:,} events",
        f"- Sample: {summary['sample_event_count']:,} events across {summary['strata_count']:,} non-empty strata",
        f"- Snapshot captured at: {summary['snapshot_captured_at_utc']}",
        f"- Future-kickoff status anomalies: {summary['temporal_status_anomaly_count_in_frame']} in frame; {summary['temporal_status_anomaly_count_in_sample']} in sample",
        f"- Countries: {summary['country_count_in_sample']} of {summary['country_count_in_frame']}",
        f"- Unmapped country-code events: {summary['unmapped_country_event_count']} in frame; {summary['unmapped_country_sample_count']} in sample",
        f"- Unique competitions: {summary['unique_competitions_in_sample']} of {summary['unique_competitions_in_frame']}",
        f"- Events with incomplete competition metadata: {summary['unranked_competition_event_count']} in frame; {summary['unranked_competition_sample_count']} in sample",
        f"- Frame SHA-256: {summary['frame_sha256']}",
        f"- Private manifest SHA-256: {summary['manifest_sha256']}",
        f"- Seed: {seed}", "",
        "The provider popularity decile is only a prominence proxy, not an official sporting tier.",
        summary["country_mapping_caveat"],
        "Events with missing competition or popularity metadata are retained in an UNRANKED stratum; no competition or tier is inferred.",
        "The event-level manifest contains provider IDs and fixture details. Keep it private.",
        "Independent verification is pending; no selected fixture is yet confirmed.",
    ]
    (output_dir / "fixture_sample_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description="Build a deterministic offline fixture verification sample.")
    parser.add_argument("--evidence-dir", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--source-run-id", required=True)
    parser.add_argument("--seed", type=int, default=20261120)
    args = parser.parse_args()
    print(json.dumps(write_outputs(args.evidence_dir, args.output_dir, args.source_run_id, args.seed), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
