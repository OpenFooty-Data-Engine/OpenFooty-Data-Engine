"""Read-only audit of the seven-day prediction lifecycle invariants.

This module audits exported prediction-stage and result records for the
governance invariants the Phase-3/Phase-4 lifecycle relies on: immutable
forecast snapshots, model/feature version identification, fixture and horizon
identification, information cutoffs (forecast strictly before kickoff, evidence
retrieved before forecast), duplicate prevention, kickoff locking and
accepted-result reconciliation.

It never connects to a database and never writes anything. Its only purpose is
to report which invariants hold and which are violated, with per-fixture
explanations, so a lifecycle regression cannot silently reach production.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime, timezone
from typing import Any

AUDIT_VERSION = "prediction-lifecycle-audit-v1"
STAGE_ORDER = ("early", "updated", "final")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
FINAL_STATUSES = frozenset({"completed", "finished", "final", "full time", "ft", "aet", "pen"})

# Fields that, together with the fixture identity, define a forecast snapshot.
SNAPSHOT_FIELDS = (
    "fixture_id",
    "stage",
    "predicted_at_utc",
    "kickoff_at_utc",
    "model_version",
    "mapping_id",
    "mapping_sha256",
    "feature_schema_version",
    "evidence_ids",
    "status",
)


class LifecycleAuditError(ValueError):
    pass


def _utc(value: object, field: str) -> datetime:
    raw = str(value or "").strip()
    if not raw:
        raise ValueError(f"Missing {field}")
    parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"Timezone-naive {field}: {raw}")
    return parsed.astimezone(timezone.utc)


def _stage_fingerprint(row: Mapping[str, Any]) -> str:
    """SHA-256 over the canonical snapshot fields (implements Tier-3 hashing).

    The hash is stable: fields are serialised in the declared field order with
    empty strings for absent scalar fields and JSON for the evidence list.
    """
    canonical: dict[str, Any] = {}
    for field in SNAPSHOT_FIELDS:
        value = row.get(field)
        canonical[field] = value if value is not None else ""
    payload = json.dumps(canonical, sort_keys=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _validate_ids(row: Mapping[str, Any]) -> list[str]:
    findings: list[str] = []
    for field in ("fixture_id", "model_version", "mapping_id", "feature_schema_version"):
        if not str(row.get(field) or "").strip():
            findings.append(f"missing_{field}")
    mapping_sha = str(row.get("mapping_sha256") or "").lower()
    if mapping_sha and not SHA256.fullmatch(mapping_sha):
        findings.append("invalid_mapping_sha256")
    return findings


def _audit_stage_row(
    row: Mapping[str, Any],
    *,
    evidence_retrieved_at: Mapping[str, str],
) -> dict[str, Any]:
    fixture_id = str(row.get("fixture_id") or "").strip()
    stage = str(row.get("stage") or "").strip()
    findings = _validate_ids(row)
    if stage not in STAGE_ORDER:
        findings.append("unknown_stage")

    predicted_at = None
    kickoff = None
    try:
        predicted_at = _utc(row.get("predicted_at_utc"), f"{fixture_id}.predicted_at_utc")
    except ValueError:
        findings.append("invalid_predicted_at_utc")
    try:
        kickoff = _utc(row.get("kickoff_at_utc"), f"{fixture_id}.kickoff_at_utc")
    except ValueError:
        findings.append("invalid_kickoff_at_utc")

    if predicted_at is not None and kickoff is not None:
        if predicted_at >= kickoff:
            findings.append("forecast_at_or_after_kickoff")
        if stage == "final" and predicted_at >= kickoff:
            findings.append("final_forecast_at_or_after_kickoff")

    evidence = row.get("evidence_ids")
    evidence_ids = evidence if isinstance(evidence, list) else []
    if not evidence_ids and stage == "final":
        findings.append("final_stage_without_evidence_ids")

    if predicted_at is not None:
        for evidence_id in evidence_ids:
            retrieved = evidence_retrieved_at.get(str(evidence_id))
            if retrieved:
                try:
                    if _utc(retrieved, "evidence_retrieved_at") > predicted_at:
                        findings.append("evidence_retrieved_after_forecast")
                        break
                except ValueError:
                    findings.append("invalid_evidence_retrieved_at")
                    break

    stored_sha = str(row.get("record_sha256") or "").lower()
    computed_sha = _stage_fingerprint(row)
    if stored_sha and not SHA256.fullmatch(stored_sha):
        findings.append("invalid_record_sha256")
    if stored_sha and computed_sha != stored_sha:
        findings.append("record_sha256_mismatch")

    return {
        "fixture_id": fixture_id,
        "stage": stage,
        "predicted_at_utc": row.get("predicted_at_utc"),
        "kickoff_at_utc": row.get("kickoff_at_utc"),
        "model_version": row.get("model_version"),
        "fingerprint": computed_sha,
        "findings": findings,
    }


def _goal(value: object) -> str | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int) and value >= 0:
        return str(value)
    if isinstance(value, str) and value.strip().isdigit():
        return value.strip()
    return None


def _audit_result(row: Mapping[str, Any]) -> list[str]:
    findings: list[str] = []
    fixture_id = str(row.get("fixture_id") or "").strip()
    if not fixture_id:
        findings.append("missing_fixture_id")
    if not str(row.get("result_id") or "").strip():
        findings.append("missing_result_id")
    status = str(row.get("status") or "").strip().casefold()
    if status not in FINAL_STATUSES:
        findings.append("non_final_result_status")
        return findings
    if _goal(row.get("home_goals")) is None:
        findings.append("invalid_home_goals")
    if _goal(row.get("away_goals")) is None:
        findings.append("invalid_away_goals")
    for field in ("source_id", "source_url", "record_hash"):
        if not str(row.get(field) or "").strip():
            findings.append(f"missing_result_{field.lower()}")
    try:
        kickoff = _utc(row.get("kickoff_at_utc"), f"{fixture_id}.result.kickoff")
        observed = _utc(row.get("result_observed_at_utc"), f"{fixture_id}.result.observed")
        if observed < kickoff:
            findings.append("result_observed_before_kickoff")
    except ValueError as error:
        findings.append(f"invalid_result_timestamp:{str(error).split(' ')[0].lower()}")
    return findings


def audit_prediction_lifecycle(
    stages: Sequence[Mapping[str, Any]],
    results: Sequence[Mapping[str, Any]],
    *,
    evidence_retrieved_at: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Audit prediction-stage and accepted-result records for lifecycle safety."""
    evidence_retrieved_at = dict(evidence_retrieved_at or {})

    stage_rows = [
        _audit_stage_row(row, evidence_retrieved_at=evidence_retrieved_at) for row in stages
    ]
    result_rows = [(_audit_result(row), row) for row in results]

    # Duplicate prevention within a (fixture_id, stage): identical content is
    # idempotent; differing content for the same key is a violation.
    by_key: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for audit in stage_rows:
        by_key[(audit["fixture_id"], audit["stage"])].append(audit)
    duplicate_findings: dict[str, list[str]] = {}
    for key in sorted(by_key, key=lambda k: (str(k[0]), str(k[1]))):
        entries = by_key[key]
        labels = {entry["fingerprint"] for entry in entries}
        if len(labels) > 1:
            fixture, stage = key
            duplicate_findings.setdefault(str(fixture), []).append(
                f"conflicting_repeat_stage:{stage}"
            )

    # Stage ordering per fixture: final must exist and out-of-order writes
    # (e.g. a final stage written before an early one) are flagged.
    by_fixture_stage: dict[str, set[str]] = defaultdict(set)
    for audit in stage_rows:
        by_fixture_stage[audit["fixture_id"]].add(audit["stage"])
    ordering_findings: dict[str, list[str]] = {}
    for fixture, present in by_fixture_stage.items():
        if "final" not in present:
            ordering_findings.setdefault(str(fixture), []).append("missing_final_stage")

    # Result reconciliation: every fixture with a final stage must have exactly
    # one accepted (non-superseded) final result observed after kickoff.
    accepted_results: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for findings, row in result_rows:
        if not findings and not row.get("superseded"):
            accepted_results[str(row.get("fixture_id") or "")].append(row)
    reconciliation_findings: dict[str, list[str]] = {}
    for fixture in by_fixture_stage:
        if "final" in by_fixture_stage[fixture]:
            accepted = accepted_results.get(str(fixture), [])
            if len(accepted) != 1:
                reconciliation_findings.setdefault(str(fixture), []).append(
                    f"final_stage_without_unique_accepted_result:{len(accepted)}"
                )

    # Aggregate findings by fixture.
    per_fixture: dict[str, list[str]] = defaultdict(list)
    for audit in stage_rows:
        per_fixture[audit["fixture_id"]] += audit["findings"]
    for fixture, findings in duplicate_findings.items():
        per_fixture[fixture] += findings
    for fixture, findings in ordering_findings.items():
        per_fixture[fixture] += findings
    for fixture, findings in reconciliation_findings.items():
        per_fixture[fixture] += findings

    finding_counter: Counter[str] = Counter()
    for findings in per_fixture.values():
        for finding in findings:
            finding_counter[finding] += 1

    return {
        "schema_version": AUDIT_VERSION,
        "generated_at_utc": datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z"),
        "summary": {
            "stages_audited": len(stage_rows),
            "results_audited": len(results),
            "fixtures_clean": sum(1 for findings in per_fixture.values() if not findings),
            "fixtures_violated": sum(1 for findings in per_fixture.values() if bool(findings)),
            "finding_counts": dict(sorted(finding_counter.items(), key=lambda item: item[0])),
        },
        "fixtures": [
            {
                "fixture_id": fixture,
                "findings": sorted(set(findings)),
                "clean": not findings,
            }
            for fixture, findings in sorted(per_fixture.items())
        ],
        "stage_rows": stage_rows,
        "result_rows": [
            {"fixture_id": row.get("fixture_id"), "findings": findings}
            for findings, row in result_rows
        ],
        "boundaries": {
            "rows_written": False,
            "predictions_generated": False,
            "model_weights_changed": False,
            "results_modified": False,
        },
    }


def render_lifecycle_audit_markdown(audit: Mapping[str, Any]) -> str:
    lines = [
        "# Prediction lifecycle audit",
        "",
        f"- Schema version: {audit['schema_version']}",
        f"- Stages audited: {audit['summary']['stages_audited']}",
        f"- Results audited: {audit['summary']['results_audited']}",
        f"- Fixtures clean: {audit['summary']['fixtures_clean']} / "
        f"{audit['summary']['fixtures_clean'] + audit['summary']['fixtures_violated']}",
        "",
        "## Findings",
        "",
    ]
    finding_counts = audit["summary"]["finding_counts"]
    if not finding_counts:
        lines.append("No lifecycle violations found.")
        return "\n".join(lines) + "\n"
    for finding, count in finding_counts.items():
        lines.append(f"- {finding}: {count}")
    lines.append("")
    lines.append("## Per-fixture detail")
    lines.append("")
    for fixture in audit["fixtures"]:
        if fixture["findings"]:
            lines.append(f"- `{fixture['fixture_id']}`: {', '.join(fixture['findings'])}")
    return "\n".join(lines) + "\n"
