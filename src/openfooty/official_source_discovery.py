"""Build a technical official-source discovery inventory under ADP-08.

The inventory answers a narrow question: for every target competition, which
official or federation publication is technically available, which adapter is
registered, and which fixtures still lack a kickoff clock. It never treats a
publisher notice as a permission gate and never writes canonical data.
"""

from __future__ import annotations

import json
import tomllib
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from .official_schedule_collection import ADAPTERS

OFFICIAL_SOURCE_REGISTERED = "OFFICIAL_SOURCE_REGISTERED"
OFFICIAL_SOURCE_DISCOVERED_NOT_ADAPTED = "OFFICIAL_SOURCE_DISCOVERED_NOT_ADAPTED"
FEDERATION_SOURCE_AVAILABLE = "FEDERATION_SOURCE_AVAILABLE"
CLUB_CORROBORATION_AVAILABLE = "CLUB_CORROBORATION_AVAILABLE"
NO_PUBLIC_SOURCE_FOUND = "NO_PUBLIC_SOURCE_FOUND"
SOURCE_TECHNICALLY_UNAVAILABLE = "SOURCE_TECHNICALLY_UNAVAILABLE"

TECHNICALLY_ACCESSIBLE = "TECHNICALLY_ACCESSIBLE"
TECHNICALLY_ACCESSIBLE_REDIRECT = "TECHNICALLY_ACCESSIBLE_REDIRECT"
AUTHENTICATION_OR_ACCESS_CONTROL = "AUTHENTICATION_OR_ACCESS_CONTROL"
RATE_LIMITED = "RATE_LIMITED"
NOT_FOUND = "NOT_FOUND"
UNREACHABLE = "UNREACHABLE"
SERVER_ERROR = "SERVER_ERROR"
CANDIDATE_UNPROBED = "CANDIDATE_UNPROBED"

PROBE_USER_AGENT = "OpenFooty-Data-Engine/1.0 (+https://github.com/OpenFooty-Data-Engine)"


def _text(value: object) -> str:
    return str(value or "").strip()


def _load_json(path: str | Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return payload


def load_target_competitions(path: str | Path) -> list[dict[str, Any]]:
    payload = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    competitions = payload.get("competitions")
    if not isinstance(competitions, list):
        raise ValueError("Target competition inventory has no competitions")
    return [item for item in competitions if isinstance(item, dict)]


def load_official_sources(path: str | Path) -> list[dict[str, Any]]:
    payload = _load_json(path)
    sources = payload.get("sources")
    if not isinstance(sources, list):
        raise ValueError("Official source registry has no sources")
    return [item for item in sources if isinstance(item, dict)]


def load_candidates(path: str | Path) -> list[dict[str, Any]]:
    payload = _load_json(path)
    candidates = payload.get("candidates")
    if not isinstance(candidates, list):
        raise ValueError("Official source candidate registry has no candidates")
    return [item for item in candidates if isinstance(item, dict)]


def probe_candidate(candidate: Mapping[str, Any], *, timeout: float = 15.0) -> dict[str, Any]:
    """Probe a public candidate URL without bypassing any access control."""
    url = _text(candidate.get("url"))
    result: dict[str, Any] = {
        "source_id": _text(candidate.get("source_id")),
        "url": url,
        "probed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "http_status": None,
        "content_type": "",
        "bytes": 0,
        "final_url": "",
        "technical_status": UNREACHABLE,
        "error": "",
    }
    if not url.startswith(("http://", "https://")):
        result["error"] = "Candidate URL is not HTTP(S)"
        return result
    request = urllib.request.Request(url, headers={"User-Agent": PROBE_USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 - public candidate URL
            body = response.read(65536)
            result.update({
                "http_status": response.status,
                "content_type": response.headers.get("Content-Type", ""),
                "bytes": len(body),
                "final_url": response.geturl(),
                "technical_status": TECHNICALLY_ACCESSIBLE,
            })
    except urllib.error.HTTPError as error:
        result["http_status"] = error.code
        result["content_type"] = error.headers.get("Content-Type", "") if error.headers else ""
        if 300 <= error.code < 400:
            result["technical_status"] = TECHNICALLY_ACCESSIBLE_REDIRECT
        elif error.code in {401, 403}:
            result["technical_status"] = AUTHENTICATION_OR_ACCESS_CONTROL
        elif error.code == 404:
            result["technical_status"] = NOT_FOUND
        elif error.code == 429:
            result["technical_status"] = RATE_LIMITED
        elif 500 <= error.code < 600:
            result["technical_status"] = SERVER_ERROR
        else:
            result["technical_status"] = f"HTTP_{error.code}"
        result["error"] = str(error)
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        result["error"] = str(error)
    return result


def _probe_all(candidates: Iterable[Mapping[str, Any]], *, timeout: float) -> dict[str, dict[str, Any]]:
    results: dict[str, dict[str, Any]] = {}
    for candidate in candidates:
        source_id = _text(candidate.get("source_id"))
        if source_id:
            results[source_id] = probe_candidate(candidate, timeout=timeout)
    return results


def _competition_candidates(
    competition_id: str, candidates: Iterable[Mapping[str, Any]]
) -> list[dict[str, Any]]:
    found = []
    for candidate in candidates:
        ids = candidate.get("competition_ids") or []
        if isinstance(ids, list) and competition_id in {_text(value) for value in ids}:
            found.append(dict(candidate))
    return found


def _state_for(
    *,
    registered: list[dict[str, Any]],
    candidates: list[dict[str, Any]],
    probes: Mapping[str, Mapping[str, Any]],
) -> tuple[str, str]:
    if registered:
        return OFFICIAL_SOURCE_REGISTERED, "An official schedule adapter is registered."
    if not candidates:
        return NO_PUBLIC_SOURCE_FOUND, "No public official or federation source has been recorded."
    accessible = []
    unavailable = []
    for candidate in candidates:
        probe = probes.get(_text(candidate.get("source_id")))
        status = _text((probe or {}).get("technical_status") or candidate.get("technical_status"))
        if status in {TECHNICALLY_ACCESSIBLE, TECHNICALLY_ACCESSIBLE_REDIRECT}:
            accessible.append(candidate)
        elif status in {AUTHENTICATION_OR_ACCESS_CONTROL, RATE_LIMITED, NOT_FOUND, UNREACHABLE, SERVER_ERROR}:
            unavailable.append(candidate)
    if accessible:
        if any(_text(item.get("collector_type")) == "club" for item in accessible):
            return CLUB_CORROBORATION_AVAILABLE, "Only club publications are currently accessible."
        if any(_text(item.get("candidate_state")) == CLUB_CORROBORATION_AVAILABLE for item in accessible):
            return CLUB_CORROBORATION_AVAILABLE, "Club corroboration is the available public route."
        if any(_text(item.get("candidate_state")) == FEDERATION_SOURCE_AVAILABLE for item in accessible):
            return FEDERATION_SOURCE_AVAILABLE, "A public federation or organiser publication is accessible."
        return OFFICIAL_SOURCE_DISCOVERED_NOT_ADAPTED, "A public official source is accessible; no adapter is registered."
    if unavailable and len(unavailable) == len(candidates):
        return SOURCE_TECHNICALLY_UNAVAILABLE, "All recorded candidate routes are technically unavailable."
    return OFFICIAL_SOURCE_DISCOVERED_NOT_ADAPTED, "Candidate sources are recorded; run a bounded technical probe."


def _adapter_health(
    official_sources: Iterable[Mapping[str, Any]],
    collection_report: Mapping[str, Any] | None,
) -> dict[str, Any]:
    report_sources = {
        _text(item.get("source_id")): item
        for item in (collection_report or {}).get("sources", [])
        if isinstance(item, Mapping)
    }
    rows = []
    for source in official_sources:
        source_id = _text(source.get("source_id"))
        adapter = _text(source.get("adapter"))
        row = {
            "source_id": source_id,
            "competition_id": _text(source.get("competition_id")),
            "adapter": adapter,
            "adapter_registered": adapter in ADAPTERS,
            "source_enabled": bool(source.get("enabled", True)),
            "last_collection_status": _text((report_sources.get(source_id) or {}).get("source_status")),
            "last_fixture_count": (report_sources.get(source_id) or {}).get("fixtures"),
            "last_error_count": len((report_sources.get(source_id) or {}).get("errors") or []),
        }
        rows.append(row)
    return {
        "schema_version": "official-source-adapter-health-v1",
        "summary": {
            "sources": len(rows),
            "adapter_registered": sum(1 for row in rows if row["adapter_registered"]),
            "adapter_missing": sum(1 for row in rows if not row["adapter_registered"]),
        },
        "sources": rows,
    }


def build_official_source_discovery(
    fixtures: Iterable[Mapping[str, Any]],
    targets: Iterable[Mapping[str, Any]],
    official_sources: Iterable[Mapping[str, Any]],
    candidates: Iterable[Mapping[str, Any]],
    *,
    collection_report: Mapping[str, Any] | None = None,
    probes: Mapping[str, Mapping[str, Any]] | None = None,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    fixture_rows = [dict(row) for row in fixtures]
    target_rows = [dict(row) for row in targets]
    official_rows = [dict(row) for row in official_sources]
    candidate_rows = [dict(row) for row in candidates]
    probe_rows = {key: dict(value) for key, value in (probes or {}).items()}

    by_competition: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for fixture in fixture_rows:
        by_competition[_text(fixture.get("competition_id"))].append(fixture)

    registered_by_competition: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for source in official_rows:
        registered_by_competition[_text(source.get("competition_id"))].append(source)

    coverage_ids: dict[str, str] = {}
    primary_target: dict[str, dict[str, Any]] = {}
    for target in target_rows:
        target_id = _text(target.get("competition_id"))
        coverage = [_text(value) for value in target.get("coverage_ids") or [] if _text(value)]
        primary = next(
            (
                value
                for value in coverage
                if value in by_competition or value in registered_by_competition
            ),
            target_id,
        )
        primary_target[primary] = target
        for value in coverage:
            coverage_ids[value] = primary
        coverage_ids[target_id] = primary

    competition_ids = sorted(set(by_competition) | set(primary_target) | set(registered_by_competition))
    competitions = []
    for competition_id in competition_ids:
        target = primary_target.get(competition_id)
        candidate_lookup_id = _text((target or {}).get("competition_id")) or competition_id
        registered = registered_by_competition.get(competition_id, [])
        candidate_list = _competition_candidates(competition_id, candidate_rows)
        if not candidate_list and candidate_lookup_id != competition_id:
            candidate_list = _competition_candidates(candidate_lookup_id, candidate_rows)
        state, reason = _state_for(
            registered=registered, candidates=candidate_list, probes=probe_rows
        )
        rows = by_competition.get(competition_id, [])
        missing_clock = [
            row for row in rows
            if not (_text(row.get("kickoff_time_local")) and _text(row.get("kickoff_timezone")))
        ]
        competitions.append({
            "competition_id": competition_id,
            "target_competition_id": _text((target or {}).get("competition_id")),
            "name": _text((target or {}).get("name")),
            "region": _text((target or {}).get("region")),
            "season_id": _text((target or {}).get("season_id")),
            "fixtures": len(rows),
            "missing_kickoff_clock": len(missing_clock),
            "registered_sources": [
                {
                    "source_id": _text(item.get("source_id")),
                    "adapter": _text(item.get("adapter")),
                    "adapter_registered": _text(item.get("adapter")) in ADAPTERS,
                }
                for item in registered
            ],
            "candidate_sources": [
                {
                    "source_id": _text(item.get("source_id")),
                    "name": _text(item.get("name")),
                    "url": _text(item.get("url")),
                    "collector_type": _text(item.get("collector_type")),
                    "technical_status": _text(
                        (probe_rows.get(_text(item.get("source_id"))) or {}).get("technical_status")
                        or item.get("technical_status")
                    ),
                    "http_status": (probe_rows.get(_text(item.get("source_id"))) or {}).get("http_status"),
                }
                for item in candidate_list
            ],
            "state": state,
            "reason": reason,
            "technical_investigation_required": not registered and not any(
                _text((probe_rows.get(_text(item.get("source_id"))) or {}).get("technical_status"))
                in {TECHNICALLY_ACCESSIBLE, TECHNICALLY_ACCESSIBLE_REDIRECT}
                for item in candidate_list
            ),
            "next_action": (
                "Collect through the registered adapter and reconcile kickoff clocks."
                if registered
                else "Add a reusable collector for the accessible official source."
                if state in {OFFICIAL_SOURCE_DISCOVERED_NOT_ADAPTED, FEDERATION_SOURCE_AVAILABLE}
                else "Run a bounded technical probe or record an explicit technical unavailability."
            ),
        })

    state_counts = Counter(row["state"] for row in competitions)
    summary = {
        "competitions": len(competitions),
        "target_competitions": len(target_rows),
        "canonical_competitions": len(by_competition),
        "registered_official_sources": len(official_rows),
        "candidate_sources": len(candidate_rows),
        "technically_probed_candidates": len(probe_rows),
        "technically_accessible_candidates": sum(
            1 for row in probe_rows.values()
            if row.get("technical_status") in {TECHNICALLY_ACCESSIBLE, TECHNICALLY_ACCESSIBLE_REDIRECT}
        ),
        "fixtures": len(fixture_rows),
        "fixtures_missing_kickoff_clock": sum(
            row["missing_kickoff_clock"] for row in competitions
        ),
        "by_state": dict(sorted(state_counts.items())),
        "technical_investigation_required": sum(
            1 for row in competitions if row["technical_investigation_required"]
        ),
    }
    generated_at = (now_utc or datetime.now(timezone.utc)).isoformat(timespec="seconds").replace("+00:00", "Z")
    return {
        "schema_version": "official-source-discovery-v1",
        "generated_at_utc": generated_at,
        "policy": "ADP-08: public accessibility authorizes all intended project uses. Publisher notices are provenance metadata. Technical access controls and request budgets remain enforceable.",
        "summary": summary,
        "competitions": competitions,
        "candidate_probes": probe_rows,
        "adapter_health": _adapter_health(official_rows, collection_report),
        "collection_report": dict(collection_report or {}),
    }


def write_discovery_reports(report: Mapping[str, Any], output_dir: str | Path) -> dict[str, Path]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    paths = {
        "catalogue": output / "official_source_discovery_catalogue.json",
        "registry": output / "competition_source_registry.json",
        "coverage": output / "competition_source_coverage.json",
        "health": output / "official_source_adapter_health.json",
        "collection": output / "official_source_collection_report.json",
    }
    paths["catalogue"].write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    registry = {
        "schema_version": "competition-source-registry-v1",
        "generated_at_utc": report.get("generated_at_utc"),
        "sources": [
            {
                "competition_id": row["competition_id"],
                "registered_sources": row["registered_sources"],
                "candidate_sources": row["candidate_sources"],
                "state": row["state"],
            }
            for row in report.get("competitions", [])
        ],
    }
    paths["registry"].write_text(json.dumps(registry, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    coverage = {
        "schema_version": "competition-source-coverage-v1",
        "generated_at_utc": report.get("generated_at_utc"),
        "summary": report.get("summary"),
        "competitions": report.get("competitions"),
    }
    paths["coverage"].write_text(json.dumps(coverage, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    paths["health"].write_text(
        json.dumps(report.get("adapter_health", {}), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    paths["collection"].write_text(
        json.dumps(report.get("collection_report", {}), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return paths


def discover(
    *,
    data_dir: str | Path,
    targets_path: str | Path,
    official_sources_path: str | Path,
    candidates_path: str | Path,
    output_dir: str | Path,
    probe: bool = False,
    probe_timeout: float = 15.0,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    from .csv_store import CsvStore

    store = CsvStore(data_dir)
    targets = load_target_competitions(targets_path)
    official_sources = load_official_sources(official_sources_path)
    candidates = load_candidates(candidates_path)
    collection_path = Path(data_dir) / "official_schedule_collection.json"
    collection_report = _load_json(collection_path) if collection_path.exists() else None
    probes = _probe_all(candidates, timeout=probe_timeout) if probe else {}
    report = build_official_source_discovery(
        store.read("fixtures"),
        targets,
        official_sources,
        candidates,
        collection_report=collection_report,
        probes=probes,
        now_utc=now_utc,
    )
    write_discovery_reports(report, output_dir)
    return report
