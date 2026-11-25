"""Bounded StrikerAPI free-tier fixture/result qualification collector.

The collector writes raw response pages and normalized observations to a
qualification directory only. It never writes canonical datasets or prediction
inputs. API calls are charged against a conservative persisted monthly ledger.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from ..source_control import require_source_operation, source_permission_snapshot

SOURCE_ID = "strikerapi"
API_ROOT = "https://mcp.strikerapi.com/v1"
PARSER_VERSION = "1"
CALL_CREDITS = 2
DEFAULT_MONTHLY_CREDIT_CAP = 500
DEFAULT_RUN_CREDIT_CAP = 200
MAX_PAGES_PER_QUERY = 5
TIMEOUT_SECONDS = 25
USER_AGENT = "OpenFooty-Data-Engine/0.1 (+https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine)"
# These are the 12 StrikerAPI league enums that overlap the current 20-target
# competition registry. They are provider enums, not canonical competition IDs.
TARGET_LEAGUES = {
    "eng-premier-league": ("Premier League", "soccer"),
    "eng-championship": ("Championship", "championship"),
    "esp-la-liga": ("La Liga", "laliga"),
    "it-serie-a": ("Serie A", "seriea"),
    "de-bundesliga": ("Bundesliga", "bundesliga"),
    "fr-ligue-1": ("Ligue 1", "ligue1"),
    "uefa-champions-league": ("UEFA Champions League", "ucl"),
    "uefa-europa-league": ("UEFA Europa League", "uel"),
    "uefa-conference-league": ("UEFA Conference League", "uecl"),
    "nl-eredivisie": ("Eredivisie", "eredivisie"),
    "pt-primeira-liga": ("Primeira Liga", "primeira"),
    "sco-premiership": ("Scottish Premiership", "scotland"),
}


class CreditBudgetExceeded(RuntimeError):
    """Raised before a request would exceed a configured credit budget."""


class CreditLedger:
    """Conservative monthly credit ledger, persisted before each paid API call."""

    def __init__(
        self,
        path: str | Path,
        *,
        monthly_cap: int = DEFAULT_MONTHLY_CREDIT_CAP,
        run_cap: int = DEFAULT_RUN_CREDIT_CAP,
        now: datetime | None = None,
    ) -> None:
        self.path = Path(path)
        self.monthly_cap = monthly_cap
        self.run_cap = run_cap
        self.now = now or datetime.now(timezone.utc)
        if self.now.tzinfo is None or self.now.utcoffset() is None:
            raise ValueError("Credit ledger clock must be timezone-aware")
        self.month = self.now.astimezone(timezone.utc).strftime("%Y-%m")
        self.payload = self._load()
        self.run_reserved = 0

    def _load(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"schema_version": 1, "months": {}}
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        if payload.get("schema_version") != 1 or not isinstance(payload.get("months"), dict):
            raise ValueError("Invalid StrikerAPI credit ledger")
        return payload

    def reserve(self, credits: int) -> None:
        month_row = self.payload["months"].setdefault(
            self.month, {"reserved_credits": 0, "request_count": 0}
        )
        month_used = int(month_row.get("reserved_credits", 0))
        if month_used + credits > self.monthly_cap:
            raise CreditBudgetExceeded(
                f"Monthly StrikerAPI cap would be exceeded: {month_used}+{credits}>{self.monthly_cap}"
            )
        if self.run_reserved + credits > self.run_cap:
            raise CreditBudgetExceeded(
                f"Per-run StrikerAPI cap would be exceeded: {self.run_reserved}+{credits}>{self.run_cap}"
            )
        # Reserve before the network call. Failed/ambiguous calls are not refunded
        # locally, which deliberately overestimates spend rather than overspending.
        month_row["reserved_credits"] = month_used + credits
        month_row["request_count"] = int(month_row.get("request_count", 0)) + 1
        self.run_reserved += credits
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(self.path.suffix + ".tmp")
        temp.write_text(json.dumps(self.payload, indent=2) + "\n", encoding="utf-8")
        temp.replace(self.path)

    def summary(self) -> dict[str, int | str]:
        month_row = self.payload["months"].get(
            self.month, {"reserved_credits": 0, "request_count": 0}
        )
        return {
            "month_utc": self.month,
            "monthly_cap": self.monthly_cap,
            "monthly_reserved_credits": int(month_row["reserved_credits"]),
            "monthly_remaining_credits": self.monthly_cap - int(month_row["reserved_credits"]),
            "monthly_request_count": int(month_row["request_count"]),
            "run_reserved_credits": self.run_reserved,
            "run_cap": self.run_cap,
        }


class StrikerAPIClient:
    def __init__(
        self,
        api_key: str,
        ledger: CreditLedger,
        *,
        opener=urlopen,
        timeout: int = TIMEOUT_SECONDS,
    ) -> None:
        if not api_key or not api_key.strip():
            raise ValueError("STRIKERAPI_API_KEY is required")
        self.api_key = api_key.strip()
        self.ledger = ledger
        self.opener = opener
        self.timeout = timeout

    def post(self, endpoint: str, params: dict[str, Any]) -> tuple[dict[str, Any], bytes, str]:
        if endpoint not in {"list_games"}:
            raise ValueError(f"Unsupported StrikerAPI qualification endpoint: {endpoint}")
        self.ledger.reserve(CALL_CREDITS)
        url = f"{API_ROOT}/{endpoint}"
        body = json.dumps(params, separators=(",", ":")).encode("utf-8")
        request = Request(
            url,
            data=body,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "User-Agent": USER_AGENT,
                "x-api-key": self.api_key,
            },
            method="POST",
        )
        try:
            with self.opener(request, timeout=self.timeout) as response:
                status = getattr(response, "status", None)
                if status is None:
                    status = response.getcode()
                raw = response.read()
        except HTTPError as exc:
            raise RuntimeError(f"StrikerAPI returned HTTP {exc.code} for {endpoint}") from exc
        if status != 200:
            raise RuntimeError(f"StrikerAPI returned HTTP {status} for {endpoint}")
        payload = json.loads(raw.decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("StrikerAPI response must be a JSON object")
        if payload.get("error"):
            raise RuntimeError(f"StrikerAPI error: {payload.get('message') or payload['error']}")
        data = payload.get("data", payload)
        if not isinstance(data, dict):
            raise ValueError("StrikerAPI data envelope must be a JSON object")
        return data, raw, url


def _utc_or_none(value: Any) -> tuple[str | None, str | None]:
    if value in (None, ""):
        return None, "KICKOFF_MISSING"
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None, "KICKOFF_PARSE_ERROR"
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None, "KICKOFF_TIMEZONE_MISSING"
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"), None


def normalize_game(
    game: dict[str, Any],
    *,
    target_competition_id: str,
    competition_name: str,
    provider_league: str,
    retrieved_at_utc: str,
    source_url: str,
    request_params: dict[str, Any],
    payload_sha256: str,
) -> dict[str, Any]:
    game_id = game.get("game_id")
    home = game.get("home") or {}
    away = game.get("away") or {}
    if not game_id:
        raise ValueError("StrikerAPI game is missing provider-native game_id")
    if not home.get("team_id") or not home.get("name"):
        raise ValueError(f"StrikerAPI game {game_id} has incomplete home identity")
    if not away.get("team_id") or not away.get("name"):
        raise ValueError(f"StrikerAPI game {game_id} has incomplete away identity")
    kickoff_utc, kickoff_quality_flag = _utc_or_none(game.get("starts_at"))
    raw_status = str(game.get("status") or "unknown").strip().lower()
    status = raw_status if raw_status in {"scheduled", "final", "live", "postponed", "cancelled", "suspended"} else "unknown"
    flags = []
    if kickoff_quality_flag:
        flags.append(kickoff_quality_flag)
    if status == "unknown":
        flags.append("STATUS_UNRECOGNIZED")
    return {
        "source_id": SOURCE_ID,
        "source_game_id": str(game_id),
        "target_competition_id": target_competition_id,
        "competition_name": competition_name,
        "provider_league": provider_league,
        "provider_season": game.get("season"),
        "stage": game.get("stage"),
        "date_utc": game.get("date"),
        "starts_at_raw": game.get("starts_at"),
        "kickoff_utc": kickoff_utc,
        "status": status,
        "status_raw": raw_status,
        "status_detail": game.get("status_detail"),
        "home_team_id": str(home["team_id"]),
        "home_team": home["name"],
        "home_abbrev": home.get("abbrev"),
        "home_score": home.get("score"),
        "away_team_id": str(away["team_id"]),
        "away_team": away["name"],
        "away_abbrev": away.get("abbrev"),
        "away_score": away.get("score"),
        "result": game.get("result"),
        "neutral_site": game.get("neutral_site"),
        "venue": game.get("venue"),
        "city": game.get("city"),
        "attendance": game.get("attendance"),
        "quality_flags": flags,
        "source_url": source_url,
        "request_params": request_params,
        "retrieved_at_utc": retrieved_at_utc,
        "payload_sha256": payload_sha256,
        "parser_version": PARSER_VERSION,
    }


def _query_games(
    client: StrikerAPIClient,
    *,
    league: str,
    season: int,
    status: str,
    from_date: date,
    to_date: date,
    raw_dir: Path,
    retrieved_at_utc: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    game_rows: list[tuple[dict[str, Any], dict[str, Any]]] = []
    page_evidence: list[dict[str, Any]] = []
    offset = 0
    for page_number in range(MAX_PAGES_PER_QUERY):
        params = {
            "league": league,
            "season": season,
            "status": status,
            "from": from_date.isoformat(),
            "to": to_date.isoformat(),
            "limit": 100,
            "offset": offset,
        }
        data, raw, url = client.post("list_games", params)
        digest = hashlib.sha256(raw).hexdigest()
        raw_dir.mkdir(parents=True, exist_ok=True)
        raw_path = raw_dir / f"{league}-{status}-{from_date}-{to_date}-offset-{offset}-{digest[:12]}.json"
        raw_path.write_bytes(raw)
        games = data.get("games")
        if not isinstance(games, list):
            raise ValueError(f"StrikerAPI list_games returned no games array for {league}/{status}")
        page = {
            "league": league,
            "status": status,
            "request_params": params,
            "request_url": url,
            "retrieved_at_utc": retrieved_at_utc,
            "payload_sha256": digest,
            "raw_payload_path": str(raw_path),
            "returned_count": len(games),
            "reported_count": data.get("count"),
            "next_offset": data.get("next_offset"),
        }
        page_evidence.append(page)
        game_rows.extend((game, page) for game in games)
        next_offset = data.get("next_offset")
        if next_offset in (None, ""):
            break
        if not isinstance(next_offset, int) or next_offset <= offset:
            raise ValueError("StrikerAPI pagination returned an invalid next_offset")
        offset = next_offset
    else:
        raise ValueError(
            f"StrikerAPI pagination exceeded {MAX_PAGES_PER_QUERY} pages for {league}/{status}"
        )
    return game_rows, page_evidence


def collect_qualification(
    output_dir: str | Path,
    *,
    api_key: str,
    lookback_days: int = 30,
    lookahead_days: int = 30,
    client: StrikerAPIClient | None = None,
    ledger: CreditLedger | None = None,
    now: datetime | None = None,
    control_path: str | Path | None = None,
) -> dict[str, Any]:
    require_source_operation(SOURCE_ID, "quarantine_collection", path=control_path)
    if not 1 <= lookback_days <= 90 or not 1 <= lookahead_days <= 90:
        raise ValueError("lookback_days and lookahead_days must each be between 1 and 90")
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    now_utc = now.astimezone(timezone.utc)
    retrieved_at_utc = now_utc.isoformat().replace("+00:00", "Z")
    ledger = ledger or CreditLedger(
        Path(output_dir) / "credit_budget.json", now=now_utc
    )
    client = client or StrikerAPIClient(api_key, ledger)
    if client.ledger is not ledger:
        raise ValueError("Client and collector must share the same credit ledger")
    start_results = now_utc.date() - timedelta(days=lookback_days)
    end_results = now_utc.date() - timedelta(days=1)
    start_fixtures = now_utc.date()
    end_fixtures = now_utc.date() + timedelta(days=lookahead_days)
    raw_dir = Path(output_dir) / "raw"
    fixtures: list[dict[str, Any]] = []
    pages: list[dict[str, Any]] = []
    for target_id, (competition_name, provider_league) in TARGET_LEAGUES.items():
        for status, date_from, date_to in (
            ("final", start_results, end_results),
            ("scheduled", start_fixtures, end_fixtures),
        ):
            game_rows, page_rows = _query_games(
                client,
                league=provider_league,
                season=2026,
                status=status,
                from_date=date_from,
                to_date=date_to,
                raw_dir=raw_dir,
                retrieved_at_utc=retrieved_at_utc,
            )
            pages.extend(page_rows)
            for game, page in game_rows:
                fixtures.append(normalize_game(
                    game,
                    target_competition_id=target_id,
                    competition_name=competition_name,
                    provider_league=provider_league,
                    retrieved_at_utc=retrieved_at_utc,
                    source_url=page["request_url"],
                    request_params=page["request_params"],
                    payload_sha256=page["payload_sha256"],
                ))
    ids = [row["source_game_id"] for row in fixtures]
    duplicate_ids = sorted({value for value in ids if ids.count(value) > 1})
    natural_keys = [
        (
            str(row["target_competition_id"]),
            str(row["provider_season"] or ""),
            str(row["home_team_id"]),
            str(row["away_team_id"]),
            str(row["kickoff_utc"] or row["starts_at_raw"] or row["date_utc"] or ""),
        )
        for row in fixtures
    ]
    duplicate_keys = sorted({key for key in natural_keys if natural_keys.count(key) > 1})
    if duplicate_ids or duplicate_keys:
        raise ValueError(
            f"StrikerAPI duplicate games detected: ids={duplicate_ids}, natural_keys={duplicate_keys}"
        )
    upcoming = [row for row in fixtures if row["status"] == "scheduled"]
    completed = [row for row in fixtures if row["status"] == "final"]
    competition_counts = {
        target_id: {
            "competition_name": name,
            "provider_league": league,
            "upcoming_fixtures": sum(
                row["target_competition_id"] == target_id and row["status"] == "scheduled"
                for row in fixtures
            ),
            "completed_results": sum(
                row["target_competition_id"] == target_id and row["status"] == "final"
                for row in fixtures
            ),
        }
        for target_id, (name, league) in TARGET_LEAGUES.items()
    }
    report = {
        "schema_version": 1,
        "report_type": "strikerapi_free_tier_qualification",
        "generated_at_utc": retrieved_at_utc,
        "source_id": SOURCE_ID,
        "provider": "StrikerAPI",
        "plan": "Free",
        "provider_lineage": "Aggregator; per-record upstream lineage is not disclosed.",
        "target_league_count": len(TARGET_LEAGUES),
        "windows": {
            "completed_results": {"from": start_results.isoformat(), "to": end_results.isoformat()},
            "upcoming_fixtures": {"from": start_fixtures.isoformat(), "to": end_fixtures.isoformat()},
        },
        "request_count": len(pages),
        "credits_reserved": ledger.run_reserved,
        "credit_budget": ledger.summary(),
        "page_evidence": pages,
        "fixture_count": len(fixtures),
        "upcoming_fixture_count": len(upcoming),
        "completed_result_count": len(completed),
        "competition_counts": competition_counts,
        "quality_summary": {
            "missing_or_invalid_kickoff_count": sum(row["kickoff_utc"] is None for row in fixtures),
            "unknown_status_count": sum(row["status"] == "unknown" for row in fixtures),
            "missing_score_count_for_final": sum(
                row["status"] == "final" and (row["home_score"] is None or row["away_score"] is None)
                for row in fixtures
            ),
            "duplicate_source_ids": duplicate_ids,
            "duplicate_natural_keys": [list(key) for key in duplicate_keys],
        },
        "acceptance_targets": {
            "minimum_upcoming_fixtures": 30,
            "minimum_target_competitions": 5,
            "minimum_completed_results": 30,
            "ordered_pairing_agreement": 0.99,
            "exact_kickoff_agreement_where_published": 0.98,
            "completed_score_agreement": 0.99,
        },
        "fixtures": fixtures,
        "source_permissions": source_permission_snapshot(SOURCE_ID, path=control_path),
        "storage_boundary": "qualification_quarantine",
        "canonical_ingestion": False,
        "training_use": False,
        "prediction_use": False,
        "independent_corroboration": False,
    }
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "strikerapi_qualification.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    summary_lines = [
        "# StrikerAPI Free-tier qualification",
        "",
        f"- Generated: {retrieved_at_utc}",
        f"- Requests: {len(pages)}",
        f"- Credits reserved: {ledger.run_reserved}",
        f"- Upcoming fixtures: {len(upcoming)}",
        f"- Completed results: {len(completed)}",
        f"- Target competitions queried: {len(TARGET_LEAGUES)}",
        f"- Missing/invalid kickoffs: {report['quality_summary']['missing_or_invalid_kickoff_count']}",
        f"- Final rows missing a score: {report['quality_summary']['missing_score_count_for_final']}",
        "- Upstream record lineage: undisclosed",
        "- Canonical ingestion, training and prediction: **disabled**",
        "",
        "The JSON report and raw response pages preserve the fixture-level evidence.",
    ]
    (output / "strikerapi_qualification.md").write_text(
        "\n".join(summary_lines) + "\n", encoding="utf-8"
    )
    return {
        "source_id": SOURCE_ID,
        "decision": "QUALIFICATION_CAPTURED_NOT_PROMOTED",
        "request_count": len(pages),
        "credits_reserved": ledger.run_reserved,
        "upcoming_fixture_count": len(upcoming),
        "completed_result_count": len(completed),
        "competition_count": len(TARGET_LEAGUES),
        "output": str(output / "strikerapi_qualification.json"),
        "canonical_ingestion": False,
        "training_use": False,
        "prediction_use": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--lookback-days", type=int, default=30)
    parser.add_argument("--lookahead-days", type=int, default=30)
    parser.add_argument("--credit-ledger", type=Path, required=True)
    parser.add_argument("--monthly-credit-cap", type=int, default=DEFAULT_MONTHLY_CREDIT_CAP)
    parser.add_argument("--max-credits-per-run", type=int, default=DEFAULT_RUN_CREDIT_CAP)
    args = parser.parse_args()
    api_key = os.environ.get("STRIKERAPI_API_KEY", "")
    if not api_key:
        raise SystemExit("Missing STRIKERAPI_API_KEY GitHub Actions secret; no provider request sent.")
    now = datetime.now(timezone.utc)
    ledger = CreditLedger(
        args.credit_ledger,
        monthly_cap=args.monthly_credit_cap,
        run_cap=args.max_credits_per_run,
        now=now,
    )
    result = collect_qualification(
        args.output_dir,
        api_key=api_key,
        lookback_days=args.lookback_days,
        lookahead_days=args.lookahead_days,
        ledger=ledger,
        now=now,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
