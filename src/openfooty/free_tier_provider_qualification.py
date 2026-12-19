"""Quarantine-only live qualification for free football API tiers."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import time
import tomllib
import unicodedata
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from . import source_control
from .provider_state import ProviderStateStore, classify_http_response

USER_AGENT = "OpenFooty-Data-Engine/0.1 (+https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine)"
PAST_DAYS, FUTURE_DAYS = 7, 7
DATASPORTS_CAP, HIGHLIGHTLY_CAP, FOOTBALL_DATA_CAP = 45, 45, 3
REQUEST_ALLOCATION = {
    "datasportsapi": {"upcoming": 30, "recent": 15},
    "highlightly": {"upcoming": 30, "recent": 15},
    "football_data": {"catalogue": 1, "upcoming": 1, "recent": 1},
}
DATASPORTS_GAP = FOOTBALL_DATA_GAP = 6.1
TIMEOUT = 25
ALIASES = {
    "laliga": "La Liga",
    "laliga 2": "Segunda División",
    "segunda division": "Segunda División",
    "2 bundesliga": "2. Bundesliga",
    "uefa europa conference league": "UEFA Conference League",
    "uefa conference league": "UEFA Conference League",
    "scottish premiership": "Premiership",
    "super lig": "Süper Lig",
}
DATASPORTS_COMPETITION_IDS = {
    "195828": "Premier League", "168200": "Championship",
    "4408": "La Liga", "172802": "Segunda División",
    "195937": "Bundesliga", "132906": "2. Bundesliga",
    "195910": "Serie A", "195923": "Serie B",
    "195793": "Ligue 1", "43443": "UEFA Europa League",
    "38322": "UEFA Conference League", "130128": "Premiership",
    "195250": "Saudi Pro League",
}


def name_key(value):
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def load_target_definitions():
    path = Path(__file__).resolve().parents[2] / "config" / "target_competitions.toml"
    with path.open("rb") as handle:
        rows = tomllib.load(handle).get("competitions", [])
    return [
        {
            "name": str(row["name"]),
            "region": str(row["region"]),
            "competition_id": str(row.get("competition_id", "")),
            "aliases": [str(item) for item in row.get("aliases", [])],
            "region_aliases": [str(item) for item in row.get("region_aliases", [])],
        }
        for row in rows
    ]


def load_targets():
    return [row["name"] for row in load_target_definitions()]


def target_for_competition(
    name, targets, *, country=None, provider=None, provider_competition_id=None
):
    """Map only with sufficient geographic identity or an explicit native ID."""
    if provider == "datasportsapi":
        mapped = DATASPORTS_COMPETITION_IDS.get(str(provider_competition_id or ""))
        available = {
            item["name"] if isinstance(item, dict) else str(item)
            for item in targets
        }
        return mapped if mapped in available else None
    definitions = [
        item if isinstance(item, dict) else {"name": str(item), "region": None}
        for item in targets
    ]
    country_key = name_key(country)
    if not country_key:
        return None
    key = name_key(name)
    if key == "primera division":
        if country_key != name_key("Spain"):
            return None
        key = name_key("La Liga")
    alias = ALIASES.get(key)
    if alias:
        key = name_key(alias)
    for item in definitions:
        names = {name_key(item["name"])}
        names.update(name_key(alias) for alias in item.get("aliases", []))
        regions = {name_key(item.get("region"))}
        regions.update(name_key(alias) for alias in item.get("region_aliases", []))
        if key in names and country_key in regions:
            return item["name"]
    return None


def parse_utc(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def normalize_fixture(provider, row):
    if provider == "datasportsapi":
        league, home, away = row.get("league") or {}, row.get("home") or {}, row.get("away") or {}
        kickoff, event_id, status = row.get("startTime"), row.get("id"), row.get("status")
        home_score, away_score = row.get("homeScore"), row.get("awayScore")
        season_info = row.get("season") or league.get("season")
        season_id = season_info.get("id") if isinstance(season_info, dict) else season_info
        competition_country = ((league.get("country") or {}).get("name")
                               if isinstance(league.get("country"), dict) else league.get("country"))
    elif provider == "highlightly":
        league, home, away = row.get("league") or {}, row.get("homeTeam") or {}, row.get("awayTeam") or {}
        kickoff, event_id, status = row.get("date"), row.get("id"), row.get("state")
        score = status.get("score") if isinstance(status, dict) else {}
        score_text = score.get("current") if isinstance(score, dict) else None
        home_score = away_score = None
        if isinstance(score_text, str) and " - " in score_text:
            home_score, away_score = score_text.split(" - ", 1)
        season_info = row.get("season") or league.get("season")
        season_id = season_info.get("id") if isinstance(season_info, dict) else season_info
        competition_country = (row.get("country") or {}).get("name")
    elif provider == "football_data":
        league, home, away = row.get("competition") or {}, row.get("homeTeam") or {}, row.get("awayTeam") or {}
        kickoff, event_id, status = row.get("utcDate"), row.get("id"), row.get("status")
        full_time = (row.get("score") or {}).get("fullTime") or {}
        home_score, away_score = full_time.get("home"), full_time.get("away")
        season_info = row.get("season") or {}
        season_id = season_info.get("id") if isinstance(season_info, dict) else season_info
        competition_country = (row.get("area") or {}).get("name")
    else:
        raise ValueError(f"Unknown provider: {provider}")
    kickoff_utc = parse_utc(kickoff)
    home_id, away_id = home.get("id"), away.get("id")
    return {
        "provider": provider,
        "provider_event_id": str(event_id) if event_id is not None else None,
        "competition_name": league.get("name"),
        "competition_country": competition_country,
        "provider_competition_id": str(league.get("id")) if league.get("id") is not None else None,
        "provider_season_id": str(season_id) if season_id is not None else None,
        "home_team_id": str(home_id) if home_id is not None else None,
        "home_team": home.get("name"),
        "away_team_id": str(away_id) if away_id is not None else None,
        "away_team": away.get("name"),
        "kickoff_raw": kickoff,
        "kickoff_utc": kickoff_utc,
        "lifecycle_raw": status,
        "home_score": home_score,
        "away_score": away_score,
        "identity_valid": bool(event_id is not None and home_id is not None and home.get("name")
                                and away_id is not None and away.get("name")),
        "time_valid": kickoff_utc is not None,
    }


def classify_observation_window(record, today):
    """Classify by UTC kickoff date only; never infer lifecycle from score presence."""
    kickoff = record.get("kickoff_utc")
    if not kickoff:
        return "invalid_time"
    day = datetime.fromisoformat(kickoff.replace("Z", "+00:00")).date()
    if today - timedelta(days=PAST_DAYS) <= day < today:
        return "recent"
    if today <= day <= today + timedelta(days=FUTURE_DAYS):
        return "upcoming"
    return "outside_window"


def has_complete_score_pair(record):
    """Return whether both score fields are present; this does not imply a final result."""
    return record.get("home_score") is not None and record.get("away_score") is not None


def lifecycle_evidence_key(record):
    """Serialize provider-native lifecycle evidence without interpreting it."""
    return json.dumps(record.get("lifecycle_raw"), sort_keys=True, ensure_ascii=False)


def safe_headers(headers):
    allowed = {"content-type", "date", "retry-after", "x-ratelimit-requests-limit",
               "x-ratelimit-requests-remaining", "x-requestsavailable",
               "x-requestcounter-reset", "x-requests-available"}
    return {str(k).lower(): str(v) for k, v in (headers.items() if headers else [])
            if str(k).lower() in allowed}


class Client:
    def __init__(self, provider, out, cap, opener=urlopen, gap=0, source_id=None, state_store=None):
        self.provider, self.out, self.cap, self.opener, self.gap = provider, out, cap, opener, gap
        self.source_id = source_id or ("football-data-org" if provider == "football_data" else provider)
        self.calls, self.last, self.responses, self.stop_reason = 0, None, [], None
        self.state_store = state_store
        self.last_error = None
        self.error_classification = None

    def get(self, name, url, headers):
        try:
            source_control.require_source_operation(self.source_id, "qualification")
        except source_control.SourceControlError as exc:
            self.stop_reason = exc.status
            return None
        if self.calls >= self.cap:
            self.stop_reason = "LOCAL_REQUEST_CAP_REACHED"
            return None
        if self.last is not None and self.gap:
            delay = self.gap - (time.monotonic() - self.last)
            if delay > 0:
                time.sleep(delay)
        self.last = time.monotonic()
        self.calls += 1
        req = Request(url, headers={"Accept": "application/json", "User-Agent": USER_AGENT, **headers})
        status, body, response_headers, error = None, b"", {}, None
        try:
            with self.opener(req, timeout=TIMEOUT) as response:
                status, body = response.status, response.read()
                response_headers = safe_headers(response.headers)
        except HTTPError as exc:
            status, body, response_headers = exc.code, exc.read(), safe_headers(exc.headers)
            error = f"HTTP_{exc.code}"
        except (URLError, TimeoutError, OSError) as exc:
            error = type(exc).__name__
        raw_file = digest = None
        if body:
            raw_file = f"{name}.raw"
            (self.out / raw_file).write_bytes(body)
            digest = hashlib.sha256(body).hexdigest()
        entry = {
            "name": name, "url": url, "http_status": status,
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "body_bytes": len(body), "sha256": digest, "raw_file": raw_file,
            "response_headers": response_headers, "transport_error": error,
        }
        classification = classify_http_response(status, body, response_headers)
        if classification["state"] != "READY" or status != 200:
            entry["provider_error"] = {
                key: classification[key] for key in (
                    "state", "reason", "permanent", "http_status", "error_code",
                    "error_message", "retry_after_seconds", "cooldown_until_utc",
                )
            }
            self.last_error = entry["provider_error"]
            self.error_classification = classification["state"]
        payload = None
        if status == 200 and body:
            try:
                payload = json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                entry["validation_error"] = type(exc).__name__
        self.responses.append(entry)
        if self.state_store is not None:
            self.state_store.record_request(
                self.source_id,
                operation="qualification",
                endpoint=url,
                http_status=status,
                body=body,
                headers=response_headers,
                request_number=self.calls,
                budget_before=self.cap,
                budget_after=max(0, self.cap - self.calls),
                result_count=(
                    len(payload.get("data")) if isinstance(payload, dict) and isinstance(payload.get("data"), list) else None
                ),
                evidence_path=raw_file,
            )
        if status == 401:
            self.stop_reason = "STOPPED_HTTP_401_NO_RETRY"
        elif status == 402:
            self.stop_reason = "HTTP_402_PAYMENT_REQUIRED"
        elif status == 403:
            self.stop_reason = "STOPPED_HTTP_403_NO_RETRY"
        elif status == 429:
            self.stop_reason = "STOPPED_HTTP_429_NO_RETRY"
        elif status is not None and 500 <= status <= 599:
            self.stop_reason = f"HTTP_{status}_PROVIDER_UNAVAILABLE"
        elif status != 200 or payload is None:
            self.stop_reason = error or f"HTTP_{status}_OR_INVALID_JSON"
        return payload


def provider_date_windows(today=None):
    """Return upcoming dates first, followed by the bounded recent-results window."""
    today = today or datetime.now(timezone.utc).date()
    upcoming = [today + timedelta(days=n) for n in range(FUTURE_DAYS + 1)]
    recent = [today - timedelta(days=n) for n in range(PAST_DAYS, 0, -1)]
    return [("upcoming", upcoming), ("recent", recent)]


def date_window():
    """Flatten the provider windows while retaining upcoming-first ordering."""
    return [day for _, days in provider_date_windows() for day in days]


def football_data_date_windows():
    """Keep each football-data.org request window below its 10-day maximum."""
    today = datetime.now(timezone.utc).date()
    return [
        ("upcoming", today, today + timedelta(days=FUTURE_DAYS)),
        ("recent", today - timedelta(days=PAST_DAYS), today - timedelta(days=1)),
    ]


def finish(client, records, targets, **extra):
    for row in records:
        row["target_competition"] = target_for_competition(
            row.get("competition_name"), targets,
            country=row.get("competition_country"),
            provider=client.provider,
            provider_competition_id=row.get("provider_competition_id"),
        )
    ids = [r["provider_event_id"] for r in records if r.get("provider_event_id")]
    days = Counter(r["kickoff_utc"][:10] for r in records if r.get("kickoff_utc"))
    target_seen = sorted({r["target_competition"] for r in records if r.get("target_competition")})
    return {
        "provider": client.provider, "status": "CAPTURED" if client.responses and not client.stop_reason else "PARTIAL" if client.responses else "FAILED",
        "requests_attempted": client.calls, "request_cap": client.cap,
        "responses": client.responses, "stop_reason": client.stop_reason,
        "record_count": len(records), "unique_event_ids": len(set(ids)),
        "duplicate_event_ids": len(ids) - len(set(ids)),
        "identity_valid_records": sum(r["identity_valid"] for r in records),
        "time_valid_records": sum(r["time_valid"] for r in records),
        "target_competitions_observed": target_seen,
        "target_competitions_observed_count": len(target_seen),
        "fixtures_by_utc_date": dict(sorted(days.items())), "records": records, **extra,
    }


def qualify_datasportsapi(
    out,
    targets,
    opener=urlopen,
    *,
    request_cap=DATASPORTS_CAP,
    windows=None,
    state_path=None,
):
    key = os.environ.get("DATASPORTSAPI_API_KEY", "").strip()
    if not key:
        return {"provider": "datasportsapi", "status": "SKIPPED_SECRET_MISSING", "requests_attempted": 0}
    state_store = ProviderStateStore(state_path) if state_path else None
    c, records = Client(
        "datasportsapi", out, request_cap, opener, DATASPORTS_GAP,
        state_store=state_store,
    ), []
    requests_by_window = {"upcoming": 0, "recent": 0}
    date_coverage = {}
    incomplete, unqueried = [], []
    for label, days in (windows or provider_date_windows()):
        window_start_calls = c.calls
        window_cap = min(
            REQUEST_ALLOCATION["datasportsapi"][label],
            max(0, request_cap - c.calls),
        )
        states = {
            day: {"cursor": None, "seen": set(), "page": 0, "attempts": 0,
                  "record_count": 0, "done": False, "complete": False}
            for day in days
        }
        # Round-robin one page per date before requesting second pages. This
        # prevents a busy early date from consuming the whole window budget.
        while c.calls - window_start_calls < window_cap and any(
            not state["done"] for state in states.values()
        ):
            progressed = False
            for day in days:
                state = states[day]
                if state["done"]:
                    continue
                if c.calls - window_start_calls >= window_cap:
                    break
                params = {"date": day.isoformat(), "sport": "football"}
                if state["cursor"]:
                    params["cursor"] = state["cursor"]
                url = "https://api.datasportsapi.com/v2/fixtures/summary?" + urlencode(params)
                payload = c.get(
                    f"datasports_{day.isoformat()}_p{state['page']}", url,
                    {"Authorization": f"Bearer {key}"},
                )
                state["attempts"] += 1
                progressed = True
                if payload is None:
                    state["done"] = True
                    if c.stop_reason:
                        break
                    continue
                rows, meta = payload.get("data"), payload.get("meta") or {}
                if not isinstance(rows, list):
                    c.stop_reason = "INVALID_DATA_ARRAY"
                    state["done"] = True
                    break
                normalized = [
                    normalize_fixture("datasportsapi", row)
                    for row in rows if isinstance(row, dict)
                ]
                records.extend(normalized)
                state["record_count"] += len(normalized)
                next_cursor = meta.get("nextCursor")
                if next_cursor:
                    if next_cursor in state["seen"]:
                        c.stop_reason = "CURSOR_LOOP"
                        state["done"] = True
                        break
                    state["seen"].add(next_cursor)
                    state["cursor"] = next_cursor
                    state["page"] += 1
                else:
                    state["done"] = True
                    state["complete"] = meta.get("complete") is not False
                if c.stop_reason:
                    break
            if c.stop_reason or not progressed:
                break
        requests_by_window[label] = c.calls - window_start_calls
        for day, state in states.items():
            date_key = day.isoformat()
            if state["attempts"] == 0:
                unqueried.append(date_key)
            if not state["complete"]:
                incomplete.append(date_key)
            date_coverage[date_key] = {
                "window": label,
                "requests": state["attempts"],
                "records": state["record_count"],
                "complete": state["complete"],
            }
        if c.stop_reason:
            break
    return finish(
        c, records, targets,
        pagination_incomplete_dates=sorted(set(incomplete)),
        unqueried_dates=sorted(set(unqueried)),
        date_coverage=dict(sorted(date_coverage.items())),
        requests_by_window=requests_by_window,
        request_allocation=REQUEST_ALLOCATION["datasportsapi"],
        rate_limit_policy="10/minute; 6.1-second spacing; 45-request total cap split 30 upcoming / 15 recent; round-robin date pagination; no retry on 401/403/429",
    )


def qualify_highlightly(out, targets, opener=urlopen, *, state_path=None):
    key = os.environ.get("HIGHLIGHTLY_API_KEY", "").strip()
    if not key:
        return {"provider": "highlightly", "status": "SKIPPED_SECRET_MISSING", "requests_attempted": 0}
    state_store = ProviderStateStore(state_path) if state_path else None
    c = Client("highlightly", out, HIGHLIGHTLY_CAP, opener, state_store=state_store)
    records, tiers, messages = [], set(), set()
    requests_by_window = {"upcoming": 0, "recent": 0}
    date_coverage = {}
    incomplete, unqueried = [], []
    for label, days in provider_date_windows():
        window_start_calls = c.calls
        window_cap = REQUEST_ALLOCATION["highlightly"][label]
        states = {
            day: {"offset": 0, "attempts": 0, "record_count": 0,
                  "done": False, "complete": False}
            for day in days
        }
        # Round-robin one page per date before requesting later pages so that
        # each date receives an initial observation within the reserved budget.
        while c.calls - window_start_calls < window_cap and any(
            not state["done"] for state in states.values()
        ):
            progressed = False
            for day in days:
                state = states[day]
                if state["done"]:
                    continue
                if c.calls - window_start_calls >= window_cap:
                    break
                url = "https://soccer.highlightly.net/matches?" + urlencode(
                    {"date": day.isoformat(), "limit": 100, "offset": state["offset"]}
                )
                payload = c.get(
                    f"highlightly_{day.isoformat()}_o{state['offset']}", url,
                    {"x-rapidapi-key": key},
                )
                state["attempts"] += 1
                progressed = True
                if payload is None:
                    state["done"] = True
                    if c.stop_reason:
                        break
                    continue
                rows = payload.get("data")
                pagination = payload.get("pagination") or {}
                plan = payload.get("plan") or {}
                if not isinstance(rows, list):
                    c.stop_reason = "INVALID_DATA_ARRAY"
                    state["done"] = True
                    break
                if plan.get("tier"):
                    tiers.add(str(plan["tier"]))
                if plan.get("message"):
                    messages.add(str(plan["message"]))
                normalized = [
                    normalize_fixture("highlightly", row)
                    for row in rows if isinstance(row, dict)
                ]
                records.extend(normalized)
                state["record_count"] += len(normalized)
                total = int(pagination.get("totalCount") or len(rows))
                next_offset = state["offset"] + len(rows)
                if not rows or next_offset >= total:
                    state["done"] = True
                    state["complete"] = True
                elif next_offset <= state["offset"]:
                    c.stop_reason = "INVALID_PAGINATION"
                    state["done"] = True
                    break
                else:
                    state["offset"] = next_offset
                if c.stop_reason:
                    break
            if c.stop_reason or not progressed:
                break
        requests_by_window[label] = c.calls - window_start_calls
        for day, state in states.items():
            date_key = day.isoformat()
            if state["attempts"] == 0:
                unqueried.append(date_key)
            if not state["complete"]:
                incomplete.append(date_key)
            date_coverage[date_key] = {
                "window": label,
                "requests": state["attempts"],
                "records": state["record_count"],
                "complete": state["complete"],
            }
        if c.stop_reason:
            break
    return finish(
        c, records, targets,
        plan_tiers_observed=sorted(tiers),
        plan_messages=sorted(messages),
        pagination_incomplete_dates=sorted(set(incomplete)),
        unqueried_dates=sorted(set(unqueried)),
        date_coverage=dict(sorted(date_coverage.items())),
        requests_by_window=requests_by_window,
        request_allocation=REQUEST_ALLOCATION["highlightly"],
        rate_limit_policy="45-request total cap split 30 upcoming / 15 recent within documented 100/day Basic quota; round-robin date pagination; no retries",
    )


def qualify_football_data(out, targets, opener=urlopen, *, state_path=None):
    token = os.environ.get("FOOTBALL_DATA_API_TOKEN", "").strip()
    if not token:
        return {"provider": "football_data", "status": "SKIPPED_SECRET_MISSING", "requests_attempted": 0}
    state_store = ProviderStateStore(state_path) if state_path else None
    c = Client(
        "football_data", out, FOOTBALL_DATA_CAP, opener, FOOTBALL_DATA_GAP,
        state_store=state_store,
    )
    headers = {"X-Auth-Token": token}
    catalogue_payload = c.get("football_data_competitions",
                              "https://api.football-data.org/v4/competitions", headers)
    catalogue = catalogue_payload.get("competitions", []) if isinstance(catalogue_payload, dict) else []
    mapped = [comp for comp in catalogue if isinstance(comp, dict)
              and target_for_competition(comp.get("name"), targets,
                                         country=(comp.get("area") or {}).get("name"))
              and (not (comp.get("currentSeason") or {}).get("startDate")
                   or str(comp["currentSeason"]["startDate"]).startswith("2026"))]
    records, truncated, query_windows = [], {}, {}
    if mapped and not c.stop_reason:
        codes = sorted({str(comp["code"]) for comp in mapped if comp.get("code")})
        for label, start_day, end_day in football_data_date_windows():
            if not codes or c.stop_reason:
                break
            query_windows[label] = {"date_from": start_day.isoformat(), "date_to": end_day.isoformat()}
            url = "https://api.football-data.org/v4/matches?" + urlencode(
                {"competitions": ",".join(codes), "dateFrom": start_day.isoformat(),
                 "dateTo": end_day.isoformat(), "limit": 500})
            match_payload = c.get(f"football_data_matches_{label}", url, headers)
            if isinstance(match_payload, dict) and isinstance(match_payload.get("matches"), list):
                window_records = [normalize_fixture("football_data", r)
                                  for r in match_payload["matches"] if isinstance(r, dict)]
                records.extend(window_records)
                count = (match_payload.get("resultSet") or {}).get("count")
                truncated[label] = isinstance(count, int) and count > len(window_records)
    response_names = {entry["name"] for entry in c.responses}
    requests_by_window = {
        "catalogue": int("football_data_competitions" in response_names),
        "upcoming": int("football_data_matches_upcoming" in response_names),
        "recent": int("football_data_matches_recent" in response_names),
    }
    return finish(
        c, records, targets,
        requests_by_window=requests_by_window,
        request_allocation=REQUEST_ALLOCATION["football_data"],
        catalogue_competition_count=len(catalogue),
                  mapped_target_competitions=sorted({
                      target_for_competition(x.get("name"), targets,
                                             country=(x.get("area") or {}).get("name"))
                      for x in mapped
                  }),
                  catalogue_entries=[{"id": x.get("id"), "code": x.get("code"), "name": x.get("name"),
                                      "plan": x.get("plan"), "current_season": x.get("currentSeason")}
                                     for x in catalogue if isinstance(x, dict)],
                  query_windows=query_windows,
                  pagination_truncated=truncated,
                  rate_limit_policy=f"10/minute; 6.1-second spacing; maximum {c.cap} calls; each match window <= 8 days; no retry on 401/403/429")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="data/qualification/free-tier-providers")
    parser.add_argument("--state-path", default=None)
    args = parser.parse_args()
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    targets = load_target_definitions()
    # DataSportsAPI is retired after its HTTP 402 entitlement failure; its
    # qualification code remains for historical audit but must not be called.
    providers = {
        "highlightly": qualify_highlightly(out, targets, state_path=args.state_path),
        "football_data": qualify_football_data(out, targets, state_path=args.state_path),
    }
    records = [r for p in providers.values() for r in p.get("records", [])]
    today = datetime.now(timezone.utc).date()
    daily = Counter(r["kickoff_utc"][:10] for r in records
                    if r.get("kickoff_utc") and r.get("identity_valid") and r.get("time_valid"))
    window_counts = {}
    score_pair_counts = {}
    recent_competitions = {}
    lifecycle_evidence = {}
    for provider_name in providers:
        provider_rows = [r for r in records if r.get("provider") == provider_name]
        by_window = Counter(classify_observation_window(r, today) for r in provider_rows)
        window_counts[provider_name] = dict(sorted(by_window.items()))
        recent_rows = [r for r in provider_rows
                       if classify_observation_window(r, today) == "recent"]
        score_pair_counts[provider_name] = {
            "recent": sum(has_complete_score_pair(r) for r in recent_rows),
            "recent_identity_and_time_valid": sum(
                has_complete_score_pair(r) and r.get("identity_valid") and r.get("time_valid")
                for r in recent_rows
            ),
        }
        recent_competitions[provider_name] = sorted({
            r["target_competition"] for r in recent_rows if r.get("target_competition")
        })
        lifecycle_evidence[provider_name] = dict(sorted(Counter(
            lifecycle_evidence_key(r) for r in recent_rows
        ).items()))
    report = {
        "report_version": "1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "window": {"past_days": PAST_DAYS, "future_days": FUTURE_DAYS, "query_order": "upcoming_first", "provider_request_allocation": REQUEST_ALLOCATION, "football_data_max_window_days": 8},
        "summary": {
            "target_season": "2026-27", "configured_target_competitions": len(targets),
            "provider_requests_attempted": {k: v.get("requests_attempted", 0) for k, v in providers.items()},
            "quarantine_observations": len(records),
            "identity_and_time_valid_observations": sum(bool(r.get("identity_valid") and r.get("time_valid")) for r in records),
            "observations_by_provider_and_window": window_counts,
            "recent_score_pair_observations_by_provider": score_pair_counts,
            "recent_target_competitions_by_provider": recent_competitions,
            "recent_provider_lifecycle_evidence_counts": lifecycle_evidence,
            "score_pair_warning": "A present score pair is not proof of a completed/final result; inspect provider-native lifecycle evidence and independently verify official results.",
            "provisional_union_by_utc_date": dict(sorted(daily.items())),
            "decision": "QUARANTINE_ONLY_NOT_PROMOTED",
            "model_changes": False,
            "union_warning": "Provider-native IDs differ; these counts are not cross-provider deduplicated unique fixtures.",
        },
        "providers": providers,
    }
    (out / "qualification_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# Free-tier provider qualification", "",
        f"Generated: {report['generated_at_utc']}", "",
        f"- Configured target competitions: {len(targets)}",
        f"- Quarantine observations: {len(records)}",
        f"- Identity/time-valid observations: {report['summary']['identity_and_time_valid_observations']}",
        "- Decision: **QUARANTINE_ONLY_NOT_PROMOTED**",
        "- No canonical ingestion, model activation, training or prediction changes.",
        "- Request allocation: DataSportsAPI 30 upcoming / 15 recent; Highlightly 30 upcoming / 15 recent; football-data.org 1 catalogue + 1 upcoming + 1 recent.",
        "- Recent score-pair counts indicate field presence only, not finality or score accuracy.", "",
        "| Provider | Status | Requests | Records | Unique IDs | Identity valid | Time valid | Target comps |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, p in providers.items():
        lines.append(f"| {name} | {p.get('status')} | {p.get('requests_attempted', 0)} | {p.get('record_count', 0)} | "
                     f"{p.get('unique_event_ids', 0)} | {p.get('identity_valid_records', 0)} | "
                     f"{p.get('time_valid_records', 0)} | {p.get('target_competitions_observed_count', 0)} |")
    lines += ["", "Daily union is provisional, not deduplicated across provider IDs. Match exact competition, "
              "home/away identity and UTC kickoff, then reconcile with official schedules before treating "
              "records as corroborated fixtures.", "",
              "Raw response bodies are accompanied by SHA-256 hashes and retrieval timestamps. "
              "Authentication headers and secrets are not persisted."]
    (out / "qualification_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"decision": report["summary"]["decision"],
                      "requests": report["summary"]["provider_requests_attempted"],
                      "observations": len(records),
                      "report": str(out / "qualification_report.json")}, indent=2))


if __name__ == "__main__":
    main()
