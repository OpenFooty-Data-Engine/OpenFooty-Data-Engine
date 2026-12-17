"""Collect official competition schedules into the observation ledger.

Official pages are evidence, not canonical writes. This step preserves raw
payloads, records per-fixture publication state, and appends only validated
observations. Promotion still goes through the completion policy.
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from .adapters.official.base import (
    OFFICIAL_DATE_ONLY,
    OFFICIAL_KICKOFF_PUBLISHED,
    OFFICIAL_SOURCE_AVAILABLE,
    OfficialScheduleAdapter,
    OfficialScheduleResult,
)
from .adapters.official.efl import EFLScheduleAdapter
from .adapters.official.federation import FederationScheduleAdapter
from .adapters.official.laliga import LaLigaScheduleAdapter
from .adapters.official.liga_portugal import LigaPortugalScheduleAdapter
from .adapters.official.ligue1 import Ligue1ScheduleAdapter
from .adapters.official.serie_a import SerieAScheduleAdapter
from .csv_store import CsvStore
from .observation_contract import observation_rows, validate_observation

REPORT_VERSION = "official-schedule-collection-v1"

ADAPTERS: dict[str, type[OfficialScheduleAdapter]] = {
    "efl": EFLScheduleAdapter,
    "laliga": LaLigaScheduleAdapter,
    "ligue1": Ligue1ScheduleAdapter,
    "serie_a": SerieAScheduleAdapter,
    "liga_portugal": LigaPortugalScheduleAdapter,
    "federation": FederationScheduleAdapter,
}


def load_sources(config_path: str | Path) -> list[dict[str, Any]]:
    payload = json.loads(Path(config_path).read_text(encoding="utf-8"))
    if payload.get("schema_version") != "official-competition-sources-v1":
        raise ValueError("Unsupported official competition source registry")
    sources = payload.get("sources")
    if not isinstance(sources, list):
        raise ValueError("Official competition source registry has no sources")
    return [source for source in sources if isinstance(source, dict)]


def _write_raw_payloads(result: OfficialScheduleResult, raw_dir: Path) -> list[dict[str, str]]:
    directory = raw_dir / result.source_id
    directory.mkdir(parents=True, exist_ok=True)
    written = []
    for payload in result.payloads:
        suffix = ".json" if "json" in payload.content_type else ".html"
        if "xml" in payload.content_type:
            suffix = ".xml"
        if "calendar" in payload.content_type or payload.url.endswith(".ics"):
            suffix = ".ics"
        path = directory / f"{payload.sha256}{suffix}"
        if not path.exists():
            path.write_bytes(payload.body)
        written.append({
            "url": payload.url,
            "sha256": payload.sha256,
            "path": str(path),
            "bytes": str(len(payload.body)),
        })
    return written


def collect_official_schedules(
    config_path: str | Path,
    store: CsvStore,
    *,
    raw_dir: str | Path,
    output_dir: str | Path | None = None,
    now_utc: datetime | None = None,
    source_ids: Iterable[str] | None = None,
    dry_run: bool = False,
    federation_profiles: str | Path | None = None,
) -> dict[str, Any]:
    now = now_utc or datetime.now(timezone.utc)
    selected = set(source_ids or [])
    reports: list[dict[str, Any]] = []
    ledger_rows: dict[str, dict[str, str]] = {}
    failures: list[dict[str, str]] = []
    sources = load_sources(config_path)
    if federation_profiles:
        from .adapters.official.federation import load_profiles

        existing_ids = {str(source.get("source_id") or "") for source in sources}
        for profile in load_profiles(federation_profiles):
            if not profile.collection_enabled or profile.source_id in existing_ids:
                continue
            sources.append({
                "source_id": profile.source_id,
                "publisher": profile.publisher,
                "competition_id": profile.competition_id,
                "season_id": profile.season_id,
                "adapter": "federation",
                "profile": profile.as_dict(),
            })

    for config in sources:
        source_id = str(config.get("source_id") or "")
        if selected and source_id not in selected:
            continue
        adapter_type = ADAPTERS.get(str(config.get("adapter") or ""))
        if adapter_type is None:
            reports.append({
                "source_id": source_id,
                "source_status": "ADAPTER_NOT_REGISTERED",
                "fixtures": 0,
                "publication_states": {},
                "errors": ["No adapter is registered for this source"],
                "raw_payloads": [],
            })
            continue
        try:
            result = adapter_type(config, now_utc=now).collect()
        except Exception as error:  # noqa: BLE001 - one source must not stop the loop
            reports.append({
                "source_id": source_id,
                "publisher": str(config.get("publisher") or ""),
                "competition_id": str(config.get("competition_id") or ""),
                "season_id": str(config.get("season_id") or ""),
                "source_status": "ADAPTER_FAILED",
                "fixtures": 0,
                "accepted_observations": 0,
                "publication_states": {},
                "errors": [f"{type(error).__name__}: {error}"],
                "notes": [],
                "raw_payloads": [],
            })
            continue
        raw_payloads = [] if dry_run else _write_raw_payloads(result, Path(raw_dir))
        states = Counter(fixture.publication_state for fixture in result.fixtures)
        accepted = 0
        for fixture in result.fixtures:
            if fixture.publication_state not in {OFFICIAL_KICKOFF_PUBLISHED, OFFICIAL_DATE_ONLY}:
                continue
            try:
                observation = fixture.observation()
            except Exception as error:  # noqa: BLE001 - reported per source
                failures.append({
                    "source_id": source_id,
                    "source_record_id": fixture.source_record_id,
                    "reason": str(error),
                })
                continue
            reasons = validate_observation(observation)
            if reasons:
                failures.append({
                    "source_id": source_id,
                    "source_record_id": fixture.source_record_id,
                    "reason": ";".join(reasons),
                })
                continue
            for row in observation_rows(observation):
                ledger_rows.setdefault(row["observation_id"], row)
            accepted += 1
        reports.append({
            "source_id": source_id,
            "publisher": str(config.get("publisher") or ""),
            "competition_id": str(config.get("competition_id") or ""),
            "season_id": str(config.get("season_id") or ""),
            "source_status": result.source_status,
            "fixtures": len(result.fixtures),
            "accepted_observations": accepted,
            "publication_states": dict(sorted(states.items())),
            "errors": result.errors,
            "notes": result.notes,
            "raw_payloads": raw_payloads,
        })

    written = 0 if dry_run else store.append("source_observations", ledger_rows.values())
    summary = {
        "sources": len(reports),
        "sources_available": sum(
            1 for report in reports if report["source_status"] == OFFICIAL_SOURCE_AVAILABLE
        ),
        "sources_unavailable": sum(
            1 for report in reports if report["source_status"] != OFFICIAL_SOURCE_AVAILABLE
        ),
        "fixtures_seen": sum(report["fixtures"] for report in reports),
        "accepted_observations": sum(report["accepted_observations"] for report in reports),
        "observation_rows_written": written,
        "failed_records": len(failures),
        "canonical_writes": False,
        "promotion_performed": False,
    }
    report = {
        "schema_version": REPORT_VERSION,
        "generated_at_utc": now.astimezone(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z"),
        "summary": summary,
        "sources": reports,
        "failures": failures[:200],
    }
    if output_dir is not None and not dry_run:
        directory = Path(output_dir)
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "official_schedule_collection.json").write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        (directory / "official_schedule_collection.md").write_text(
            render_report(report), encoding="utf-8"
        )
    return report


def render_report(report: Mapping[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Official schedule collection",
        "",
        f"- Sources available: {summary['sources_available']}",
        f"- Sources unavailable: {summary['sources_unavailable']}",
        f"- Fixtures seen: {summary['fixtures_seen']}",
        f"- Accepted observations: {summary['accepted_observations']}",
        f"- Observation rows written: {summary['observation_rows_written']}",
        f"- Canonical writes: {summary['canonical_writes']}",
        "",
        "| Source | Status | Fixtures | Kickoff published | Date only |",
        "|---|---|---:|---:|---:|",
    ]
    for source in report["sources"]:
        states = source.get("publication_states") or {}
        lines.append(
            f"| {source['source_id']} | {source['source_status']} | {source['fixtures']} "
            f"| {states.get(OFFICIAL_KICKOFF_PUBLISHED, 0)} | {states.get(OFFICIAL_DATE_ONLY, 0)} |"
        )
    lines.extend(["", "No canonical fixture or result was written by this step.", ""])
    return "\n".join(lines)
