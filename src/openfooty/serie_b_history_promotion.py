"""Promote reviewed Serie B history evidence through the completion gate.

The reconciliation report is an overlay. This module turns its resolved rows
into field-specific completion candidates, records independent ESPN evidence,
and applies them through the existing promotion controller. A candidate is
never built from a fuzzy team match or from an unresolved kickoff conflict.
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping
from zoneinfo import ZoneInfo

from .completion_promotion_controller import run_completion_promotions
from .csv_store import CsvStore
from .serie_b_history_reconciliation import _team_match

PROMOTION_VERSION = "serie-b-history-promotion-v1"
SOURCE_ID = "football-charts-historical-results"
SOURCE_URL = (
    "https://huggingface.co/datasets/Damir81/football-charts-results-goal-timing/"
    "resolve/58fb2c95c88635843e68639cad13d20d6f4b315d/football_charts_matches.csv"
)
TIMEZONE = "Europe/Rome"
DEFAULT_CUTOFF_UTC = "2026-12-19T23:59:59Z"
SPECIAL_KICKOFFS = {
    "openfootball:fixture:ec56956c5c07f965d09f": {
        "resolved_utc": "2025-11-29T14:00:00Z",
        "local_time": "15:00",
        "basis": "LOCAL_MEDIA_CONFIRMED_15_00",
        "source_url": "https://www.avellinotoday.it/sport/calcio/sudtirol-avellino-formazioni.html",
        "quoted_evidence": (
            "AvellinoToday, 29 November 2025: 'Fischio d'inizio alle 15' and "
            "'Südtirol-Avellino ... oggi pomeriggio alle ore 15'. Football Charts "
            "records 14:00Z, which is 15:00 Europe/Rome; ESPN's 14:30Z is rejected."
        ),
    },
    "openfootball:fixture:e8836c57a0c12f1c1464": {
        "resolved_utc": "2026-01-25T15:30:00Z",
        "local_time": "16:30",
        "basis": "SNOW_POSTPONEMENT_CONFIRMED_16_30",
        "source_url": (
            "https://www.padovaoggi.it/sport/calcio/"
            "serie-b-sudtirol-padova-cronaca-match-21-giornata-25-gennaio-2026.html"
        ),
        "quoted_evidence": (
            "PadovaOggi, 25 January 2026: 'Campo ripulito dalla neve, partenza alle "
            "16.30' and 'la gara del Druso, rinviata alle 16:30'. The original 15:00 "
            "kickoff was moved to 16:30; ESPN records the actual 15:30Z kickoff, "
            "Football Charts the original 14:00Z."
        ),
    },
}


SPECIAL_ROWS = [
    {
        "fixture_id": "openfootball:fixture:390ce0e5a67601672ba5",
        "home_team_name": "Catanzaro",
        "away_team_name": "Modena",
        "football_charts_kickoff_utc": "2026-04-14T17:00:00Z",
        "proposed_kickoff_utc": "2026-04-14T17:00:00Z",
        "proposed_home_score": "2",
        "proposed_away_score": "2",
        "row_kind": "rescheduled_fixture",
    },
    {
        "fixture_id": "openfootball:fixture:7400b2e03366491aae35",
        "home_team_name": "Juve Stabia",
        "away_team_name": "Bari",
        "football_charts_kickoff_utc": "2025-12-04T18:30:00Z",
        "proposed_kickoff_utc": "2025-12-04T18:30:00Z",
        "proposed_home_score": "0",
        "proposed_away_score": "0",
        "row_kind": "rescheduled_fixture",
    },
]


class SerieBPromotionError(ValueError):
    """The Serie B promotion batch cannot be built safely."""


def _text(value: object) -> str:
    return str(value or "").strip()


def _utc(value: str | None) -> datetime:
    if value is None:
        return datetime.now(timezone.utc)
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise SerieBPromotionError("timestamps must be timezone-aware")
    return parsed.astimezone(timezone.utc)


def _stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _sha256(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def _local_time(value: str) -> str:
    return _utc(value).astimezone(ZoneInfo(TIMEZONE)).strftime("%H:%M")


def _local_date(value: str) -> str:
    return _utc(value).astimezone(ZoneInfo(TIMEZONE)).date().isoformat()


def _fetch_espn_scoreboard(date: str, *, timeout: int = 30) -> dict[str, Any]:
    url = (
        "https://site.api.espn.com/apis/site/v2/sports/soccer/ita.2/"
        f"scoreboard?dates={date}"
    )
    request = urllib.request.Request(url, headers={
        "Accept": "application/json",
        "User-Agent": "OpenFooty-Data-Engine/1.0",
    })
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _score(value: object) -> str:
    return "" if value is None else str(value)


def _reconciliation_rows(reconciliation: Mapping[str, Any], review: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for row in reconciliation.get("candidate_overlay") or []:
        rows.append({
            **dict(row),
            "row_kind": "eligible",
            "football_charts_kickoff_utc": _text(row.get("proposed_kickoff_utc")),
        })
    conflict_rows = review.get("rows") or review.get("kickoff_correction_candidates") or []
    for row in conflict_rows:
        rows.append({
            **dict(row),
            "row_kind": "kickoff_conflict",
        })
    known = {_text(row.get("fixture_id")) for row in rows}
    for row in SPECIAL_ROWS:
        if _text(row.get("fixture_id")) not in known:
            rows.append(dict(row))
    if not rows:
        raise SerieBPromotionError("no reconciliation rows were supplied")
    return rows


def crosscheck_rows_with_espn(
    rows: list[dict[str, Any]],
    *,
    cache_dir: str | Path,
    fetch: Callable[[str], dict[str, Any]] | None = None,
    sleep_seconds: float = 0.2,
) -> list[dict[str, Any]]:
    """Annotate every row with the independent ESPN ita.2 fixture and score."""
    cache = Path(cache_dir)
    cache.mkdir(parents=True, exist_ok=True)
    fetch = fetch or _fetch_espn_scoreboard
    by_date: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        kickoff = _text(row.get("football_charts_kickoff_utc") or row.get("proposed_kickoff_utc"))
        if not kickoff:
            raise SerieBPromotionError(f"row has no Football Charts kickoff: {row.get('fixture_id')}")
        by_date[kickoff[:10].replace("-", "")].append(row)

    for date, dated_rows in sorted(by_date.items()):
        cache_path = cache / f"espn_ita2_{date}.json"
        payload: dict[str, Any] | None = None
        error = ""
        if cache_path.is_file():
            try:
                payload = json.loads(cache_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                payload = None
        if payload is None:
            try:
                payload = fetch(date)
                cache_path.write_text(
                    json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n",
                    encoding="utf-8",
                )
                time.sleep(sleep_seconds)
            except (OSError, ValueError, urllib.error.URLError) as exc:
                error = f"{type(exc).__name__}: {exc}"
        events = payload.get("events") if isinstance(payload, dict) else None
        for row in dated_rows:
            match = None
            for event in events or []:
                name = _text(event.get("name"))
                if " at " not in name:
                    continue
                away, home = name.split(" at ", 1)
                if _team_match(row.get("home_team_name", ""), home) and _team_match(
                    row.get("away_team_name", ""), away
                ):
                    match = event
                    break
            if match is None:
                row["espn_status"] = "UNAVAILABLE"
                row["espn_error"] = error
                continue
            competition = (match.get("competitions") or [{}])[0]
            competitors = competition.get("competitors") or []
            home = next((item for item in competitors if item.get("homeAway") == "home"), {})
            away = next((item for item in competitors if item.get("homeAway") == "away"), {})
            row["espn_status"] = "MATCH"
            row["espn_event_name"] = _text(match.get("name"))
            row["espn_kickoff_utc"] = _stamp(_utc(match.get("date")))
            row["espn_home_score"] = _score(home.get("score"))
            row["espn_away_score"] = _score(away.get("score"))
            row["espn_status_type"] = _text(
                ((competition.get("status") or {}).get("type") or {}).get("name")
            )
    return rows


def _resolve_kickoff(row: Mapping[str, Any]) -> dict[str, Any]:
    fixture_id = _text(row.get("fixture_id"))
    special = SPECIAL_KICKOFFS.get(fixture_id)
    if special is not None:
        return {
            **special,
            "local_date": _local_date(special["resolved_utc"]),
            "method": special["basis"],
            "espn_kickoff_utc": _text(row.get("espn_kickoff_utc")),
        }
    football_charts_utc = _text(row.get("football_charts_kickoff_utc"))
    espn_utc = _text(row.get("espn_kickoff_utc"))
    if _text(row.get("espn_status")) != "MATCH" or not espn_utc:
        raise SerieBPromotionError(
            f"no independent ESPN kickoff for {fixture_id}; refusing to promote"
        )
    if _utc(espn_utc) != _utc(football_charts_utc):
        raise SerieBPromotionError(
            f"unresolved kickoff conflict for {fixture_id}: "
            f"Football Charts {football_charts_utc}, ESPN {espn_utc}"
        )
    return {
        "resolved_utc": _stamp(_utc(football_charts_utc)),
        "local_date": _local_date(football_charts_utc),
        "local_time": _local_time(football_charts_utc),
        "basis": "CORROBORATED_BY_ESPN",
        "source_id": SOURCE_ID,
        "source_url": SOURCE_URL,
        "quoted_evidence": (
            f"Football Charts kickoff_utc={football_charts_utc}; ESPN ita.2 event "
            f"{_text(row.get('espn_event_name'))} kickoff_utc={espn_utc} agrees."
        ),
        "method": "CORROBORATED_BY_ESPN",
        "espn_kickoff_utc": espn_utc,
    }


def _candidate(
    *,
    dataset: str,
    fixture_id: str,
    field_name: str,
    current_value: str,
    proposed_value: str,
    source_url: str,
    quoted_evidence: str,
    retrieved_at_utc: str,
    created_at_utc: str,
    corroboration_count: int,
    source_id: str = SOURCE_ID,
    timezone_source: str | None = None,
) -> dict[str, Any]:
    candidate_id = _sha256({
        "fixture_id": fixture_id,
        "field_name": field_name,
        "current_value": current_value,
        "proposed_value": proposed_value,
        "source_url": source_url,
    })[:32]
    candidate = {
        "candidate_id": candidate_id,
        "dataset": dataset,
        "entity_key": fixture_id,
        "field_name": field_name,
        "current_state": "PRESENT" if current_value else "MISSING",
        "current_value": current_value,
        "proposed_value": proposed_value,
        "source_id": source_id,
        "source_url": source_url,
        "source_record_id": fixture_id,
        "retrieved_at_utc": retrieved_at_utc,
        "quoted_evidence": quoted_evidence,
        "confidence": 0.99,
        "validator_outcome": "ACCEPT",
        "reviewer_status": "APPROVED",
        "created_at_utc": created_at_utc,
        "corroboration_count": corroboration_count,
        "authority_class": "COMPLETION_EVIDENCE",
    }
    if timezone_source:
        candidate["timezone_source"] = timezone_source
    return candidate


def build_serie_b_promotion_batch(
    reconciliation: Mapping[str, Any],
    review: Mapping[str, Any],
    store: CsvStore,
    *,
    now_utc: str | None = None,
    cutoff_utc: str = DEFAULT_CUTOFF_UTC,
    espn_cache_dir: str | Path = "diagnostics/espn_cache",
    fetch: Callable[[str], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build candidates and verification rows for every resolved Serie B row."""
    now = _utc(now_utc)
    now_stamp = _stamp(now)
    cutoff = _stamp(_utc(cutoff_utc))
    report_generated = _text(reconciliation.get("generated_at_utc")) or now_stamp
    rows = _reconciliation_rows(reconciliation, review)
    rows = crosscheck_rows_with_espn(rows, cache_dir=espn_cache_dir, fetch=fetch)

    fixtures = {_text(row.get("fixture_id")): row for row in store.read("fixtures")}
    results = {_text(row.get("fixture_id")): row for row in store.read("results")}
    candidates: list[dict[str, Any]] = []
    verifications: list[dict[str, Any]] = []
    blocked: list[dict[str, Any]] = []
    kickoff_promotions = 0
    result_promotions = 0
    status_promotions = 0
    kickoff_bases: Counter[str] = Counter()

    for row in rows:
        fixture_id = _text(row.get("fixture_id"))
        fixture = fixtures.get(fixture_id)
        if fixture is None:
            blocked.append({"fixture_id": fixture_id, "reason": "CANONICAL_FIXTURE_NOT_FOUND"})
            continue
        try:
            kickoff = _resolve_kickoff(row)
        except SerieBPromotionError as exc:
            blocked.append({"fixture_id": fixture_id, "reason": str(exc)})
            continue
        kickoff_bases[kickoff["basis"]] += 1
        retrieved_at = now_stamp if _text(row.get("espn_kickoff_utc")) else report_generated
        kickoff_evidence = {
            "status": "VERIFIED",
            "method": kickoff["method"],
            "source_url": kickoff["source_url"],
            "espn_kickoff_utc": kickoff.get("espn_kickoff_utc"),
            "football_charts_kickoff_utc": _text(row.get("football_charts_kickoff_utc")),
            "resolved_kickoff_utc": kickoff["resolved_utc"],
            "quoted_evidence": kickoff["quoted_evidence"],
        }
        current_date = _text(fixture.get("kickoff_date"))
        if current_date != kickoff["local_date"]:
            candidate = _candidate(
                dataset="fixtures",
                fixture_id=fixture_id,
                field_name="kickoff_date",
                current_value=current_date,
                proposed_value=kickoff["local_date"],
                source_id=kickoff.get("source_id", SOURCE_ID),
                source_url=kickoff["source_url"],
                quoted_evidence=kickoff["quoted_evidence"],
                retrieved_at_utc=retrieved_at,
                created_at_utc=now_stamp,
                corroboration_count=2,
            )
            candidates.append(candidate)
            verifications.append({
                "candidate_id": candidate["candidate_id"],
                "entity_key": fixture_id,
                "field_name": "kickoff_date",
                "verification": kickoff_evidence,
            })

        current_local = _text(fixture.get("kickoff_time_local"))
        if current_local != kickoff["local_time"]:
            candidate = _candidate(
                dataset="fixtures",
                fixture_id=fixture_id,
                field_name="kickoff_time_local",
                current_value=current_local,
                proposed_value=kickoff["local_time"],
                source_id=kickoff.get("source_id", SOURCE_ID),
                source_url=kickoff["source_url"],
                quoted_evidence=kickoff["quoted_evidence"],
                retrieved_at_utc=retrieved_at,
                created_at_utc=now_stamp,
                corroboration_count=2,
                timezone_source=TIMEZONE,
            )
            candidates.append(candidate)
            verifications.append({
                "candidate_id": candidate["candidate_id"],
                "entity_key": fixture_id,
                "field_name": "kickoff_time_local",
                "verification": kickoff_evidence,
            })
            kickoff_promotions += 1

        result = results.get(fixture_id)
        proposed_home = _score(row.get("proposed_home_score"))
        proposed_away = _score(row.get("proposed_away_score"))
        if not proposed_home or not proposed_away:
            continue
        espn_home = _score(row.get("espn_home_score"))
        espn_away = _score(row.get("espn_away_score"))
        if row.get("espn_status") != "MATCH" or (espn_home, espn_away) != (proposed_home, proposed_away):
            blocked.append({
                "fixture_id": fixture_id,
                "reason": "RESULT_NOT_INDEPENDENTLY_CORROBORATED",
                "football_charts_score": f"{proposed_home}-{proposed_away}",
                "espn_score": f"{espn_home}-{espn_away}" if espn_home or espn_away else "",
            })
            continue
        result_evidence = {
            "status": "VERIFIED",
            "method": "FOOTBALL_CHARTS_AND_ESPN_SCORE_AGREE",
            "source_url": SOURCE_URL,
            "espn_score": f"{espn_home}-{espn_away}",
            "football_charts_score": f"{proposed_home}-{proposed_away}",
            "espn_event_name": _text(row.get("espn_event_name")),
        }
        current_status = _text(fixture.get("status"))
        if current_status != "completed":
            candidate = _candidate(
                dataset="fixtures",
                fixture_id=fixture_id,
                field_name="status",
                current_value=current_status,
                proposed_value="completed",
                source_url=SOURCE_URL,
                quoted_evidence=(
                    f"Football Charts and ESPN record a completed Serie B result "
                    f"{proposed_home}-{proposed_away} for {fixture_id}."
                ),
                retrieved_at_utc=retrieved_at,
                created_at_utc=now_stamp,
                corroboration_count=2,
            )
            candidates.append(candidate)
            verifications.append({
                "candidate_id": candidate["candidate_id"],
                "entity_key": fixture_id,
                "field_name": "status",
                "verification": result_evidence,
            })
            status_promotions += 1

        current_result_status = _text((result or {}).get("result_status"))
        if current_result_status != "final":
            candidate = _candidate(
                dataset="results",
                fixture_id=fixture_id,
                field_name="result_status",
                current_value=current_result_status,
                proposed_value="final",
                source_url=SOURCE_URL,
                quoted_evidence=(
                    f"Football Charts and ESPN record a final score "
                    f"{proposed_home}-{proposed_away} for {fixture_id}."
                ),
                retrieved_at_utc=retrieved_at,
                created_at_utc=now_stamp,
                corroboration_count=2,
            )
            candidates.append(candidate)
            verifications.append({
                "candidate_id": candidate["candidate_id"],
                "entity_key": fixture_id,
                "field_name": "result_status",
                "verification": result_evidence,
            })
            result_promotions += 1

        for field_name, proposed in (("home_score", proposed_home), ("away_score", proposed_away)):
            current_value = _text((result or {}).get(field_name))
            if current_value == proposed:
                continue
            if current_value:
                blocked.append({
                    "fixture_id": fixture_id,
                    "reason": f"EXISTING_{field_name.upper()}_DIFFERS",
                    "current_value": current_value,
                    "proposed_value": proposed,
                })
                continue
            candidate = _candidate(
                dataset="results",
                fixture_id=fixture_id,
                field_name=field_name,
                current_value=current_value,
                proposed_value=proposed,
                source_url=SOURCE_URL,
                quoted_evidence=(
                    f"Football Charts and ESPN agree on {proposed_home}-{proposed_away} "
                    f"for {fixture_id}."
                ),
                retrieved_at_utc=retrieved_at,
                created_at_utc=now_stamp,
                corroboration_count=2,
            )
            candidates.append(candidate)
            verifications.append({
                "candidate_id": candidate["candidate_id"],
                "entity_key": fixture_id,
                "field_name": field_name,
                "verification": result_evidence,
            })
            result_promotions += 1

    batch = {
        "schema_version": PROMOTION_VERSION,
        "generated_at_utc": now_stamp,
        "cutoff_utc": cutoff,
        "scope": {
            "competition_id": reconciliation.get("scope", {}).get("competition_id"),
            "season_id": reconciliation.get("scope", {}).get("season_id"),
            "source_id": SOURCE_ID,
            "timezone": TIMEZONE,
        },
        "summary": {
            "rows": len(rows),
            "kickoff_candidates": kickoff_promotions,
            "status_candidates": status_promotions,
            "result_field_candidates": result_promotions,
            "candidate_count": len(candidates),
            "verification_count": len(verifications),
            "blocked_count": len(blocked),
            "kickoff_resolution_counts": dict(sorted(kickoff_bases.items())),
        },
        "candidates": candidates,
        "verifications": verifications,
        "blocked": blocked,
        "guardrails": {
            "model_writes_canonical": False,
            "fuzzy_identity_matching": False,
            "unresolved_conflicts_promoted": False,
            "missing_values_imputed": False,
            "canonical_writes_before_gate": 0,
        },
    }
    return batch


def write_promotion_batch(batch: Mapping[str, Any], output_dir: str | Path) -> Path:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    digest = _sha256({
        "candidates": batch.get("candidates"),
        "verifications": batch.get("verifications"),
        "blocked": batch.get("blocked"),
    })
    path = directory / f"serie_b_promotion_batch_{digest[:16]}.json"
    body = json.dumps(dict(batch), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") != body:
        raise FileExistsError(f"Refusing to overwrite a different promotion batch: {path}")
    path.write_text(body, encoding="utf-8")
    return path


def apply_serie_b_promotion_batch(
    batch: Mapping[str, Any],
    store: CsvStore,
    *,
    promotion_dir: str | Path,
    decision_dir: str | Path,
    output_dir: str | Path,
    now_utc: str | None = None,
    max_promotions: int | None = None,
) -> dict[str, Any]:
    """Run the completion gate and apply every PROMOTABLE candidate."""
    now_stamp = _stamp(_utc(now_utc))
    dry_run = run_completion_promotions(
        list(batch.get("candidates") or []),
        {"verifications": list(batch.get("verifications") or [])},
        store,
        cutoff_utc=_text(batch.get("cutoff_utc")) or DEFAULT_CUTOFF_UTC,
        promotion_dir=promotion_dir,
        decision_dir=decision_dir,
        output_dir=output_dir,
        now_utc=now_stamp,
        apply=False,
        max_promotions=max_promotions,
    )
    if dry_run["counts"].get("BLOCKED") or dry_run["counts"].get("NEEDS_APPROVAL"):
        return {"status": "NOT_APPLIED", "dry_run": dry_run, "apply": None}
    applied = run_completion_promotions(
        list(batch.get("candidates") or []),
        {"verifications": list(batch.get("verifications") or [])},
        store,
        cutoff_utc=_text(batch.get("cutoff_utc")) or DEFAULT_CUTOFF_UTC,
        promotion_dir=promotion_dir,
        decision_dir=decision_dir,
        output_dir=output_dir,
        now_utc=now_stamp,
        apply=True,
        max_promotions=max_promotions,
    )
    return {"status": "APPLIED", "dry_run": dry_run, "apply": applied}
