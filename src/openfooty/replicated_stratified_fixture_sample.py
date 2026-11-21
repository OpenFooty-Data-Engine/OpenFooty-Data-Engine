"""Build a separate replicated direct-stratified Layer 9 sample offline."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from openfooty.replicated_stratified_sample import draw_replicated_stratified_sample
from openfooty.stratified_fixture_sample import build_stratified_sample, load_eligible_frame


def _canonical_hash(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def build_replicated_audit(report: dict, frame: list[dict], *, seed: int, source_run_id: str):
    # Work on a copy because the established stratum builder annotates rows
    # with derived metadata. The caller's frozen input frame must stay intact.
    frame = [dict(row) for row in frame]
    # Reuse the established, documented stratum definitions, but do not use
    # the old two-stage selected sample. This call only annotates frame rows
    # with the same prominence decile and snapshot metadata.
    _, legacy_summary, frame_hash = build_stratified_sample(report, frame, seed=seed)

    grouped: dict[str, list[dict]] = defaultdict(list)
    stratum_objects: dict[str, dict] = {}
    for row in frame:
        stratum = {
            "country_stratum": row["country_stratum"],
            "country_alpha2": row["country_alpha2"],
            "provider_prominence_decile": row["provider_prominence_decile"],
            "status": row["status"],
        }
        stratum_id = json.dumps(stratum, sort_keys=True, separators=(",", ":"))
        grouped[stratum_id].append(row)
        stratum_objects[stratum_id] = stratum

    # Frozen, explicit allocation rule: census singletons; select two fixtures
    # by SRSWOR from every larger stratum. The resulting allocation is written
    # as a separate artifact and hashed before it is used.
    allocation = {
        key: (1 if len(rows) == 1 else 2)
        for key, rows in sorted(grouped.items())
    }
    allocation_record = {
        "allocation_rule": "census_singletons_and_sample_two_per_non_singleton_stratum",
        "allocation": allocation,
    }
    allocation_sha256 = _canonical_hash(allocation_record)

    design_frame = [
        {
            **row,
            "stratum": key,
            "stratum_id": key,
        }
        for key, rows in grouped.items()
        for row in rows
    ]
    design = draw_replicated_stratified_sample(
        design_frame, seed=seed, sample_sizes=allocation
    )

    selected = []
    for row in design["sample"]:
        key = row["stratum_id"]
        selected_row = dict(row)
        selected_row["stratum"] = stratum_objects[key]
        selected_row["stratum_id"] = key
        selected_row["stratum_event_count"] = len(grouped[key])
        selected_row["stratum_competition_count"] = len({
            item["competition_sampling_id"] for item in grouped[key]
        })
        selected_row["verification_state"] = "PENDING_INDEPENDENT_VERIFICATION"
        selected_row["independent_evidence"] = []
        selected.append(selected_row)

    manifest = {
        "schema_version": 1,
        "report_type": "private_replicated_direct_stratified_fixture_verification_manifest",
        "source_id": "sportsapipro",
        "source_run_id": source_run_id,
        "requested_date_utc": legacy_summary["requested_date_utc"],
        "snapshot_captured_at_utc": report.get("generated_at_utc"),
        "frame_event_count": len(frame),
        "frame_sha256": frame_hash,
        "seed": seed,
        "allocation": allocation_record,
        "allocation_sha256": allocation_sha256,
        "selection_design": (
            "Direct simple random sampling without replacement within each "
            "country × provider-prominence-decile × status stratum; census "
            "singletons and sample two fixtures from every non-singleton stratum."
        ),
        "sampling_method": "direct_stratified_srswor",
        "verification_state": "PENDING_INDEPENDENT_VERIFICATION",
        "canonical_ingestion": False,
        "model_use_authorized": False,
        "sample": selected,
    }
    manifest["manifest_sha256"] = _canonical_hash(manifest)

    frame_snapshot = []
    for row in sorted(frame, key=lambda item: item["event_id"]):
        item = dict(row)
        item["stratum"] = stratum_objects[
            json.dumps({
                "country_stratum": row["country_stratum"],
                "country_alpha2": row["country_alpha2"],
                "provider_prominence_decile": row["provider_prominence_decile"],
                "status": row["status"],
            }, sort_keys=True, separators=(",", ":"))
        ]
        frame_snapshot.append(item)

    summary = {
        "schema_version": 1,
        "report_type": "replicated_direct_stratified_fixture_sample_summary",
        "source_id": "sportsapipro",
        "source_run_id": source_run_id,
        "requested_date_utc": legacy_summary["requested_date_utc"],
        "snapshot_captured_at_utc": report.get("generated_at_utc"),
        "frame_event_count": len(frame),
        "frame_sha256": frame_hash,
        "strata_count": len(grouped),
        "sample_event_count": len(selected),
        "allocation_sha256": allocation_sha256,
        "allocation_rule": allocation_record["allocation_rule"],
        "singleton_strata_count": sum(len(rows) == 1 for rows in grouped.values()),
        "replicated_strata_count": sum(len(rows) > 1 for rows in grouped.values()),
        "all_non_singleton_strata_sampled_at_least_twice": all(
            allocation[key] >= 2 for key, rows in grouped.items() if len(rows) > 1
        ),
        "selection_method": "direct_stratified_srswor",
        "seed": seed,
        "manifest_sha256": manifest["manifest_sha256"],
        "canonical_ingestion": False,
        "model_use_authorized": False,
        "note": (
            "This is a pilot replicated sample. Two observations per non-singleton "
            "stratum permit a within-stratum sample variance calculation but do not "
            "guarantee precise estimates or valid normal-approximation confidence "
            "interval coverage. Incomplete field verification remains not estimable."
        ),
    }
    return manifest, summary, frame_snapshot, allocation_record


def write_outputs(evidence_dir: str, output_dir: str, source_run_id: str, seed: int):
    report, frame = load_eligible_frame(Path(evidence_dir))
    manifest, summary, frame_snapshot, allocation = build_replicated_audit(
        report, frame, seed=seed, source_run_id=source_run_id
    )
    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)
    for name, payload in (
        ("fixture_sample_manifest.json", manifest),
        ("fixture_sample_summary.json", summary),
        ("frozen_frame_snapshot.json", frame_snapshot),
        ("frozen_sample_allocation.json", allocation),
    ):
        (root / name).write_text(
            json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\\n",
            encoding="utf-8",
        )
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--source-run-id", required=True)
    parser.add_argument("--seed", type=int, default=20261121)
    args = parser.parse_args()
    print(json.dumps(write_outputs(
        args.evidence_dir, args.output_dir, args.source_run_id, args.seed
    ), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
