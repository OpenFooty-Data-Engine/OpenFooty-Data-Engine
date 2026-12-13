"""Bounded ESPN probe for UEFA Europa and Conference League official matchdays."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from .source_control import require_source_operation, source_permission_snapshot

SOURCE_ID = "espn"
API_ROOT = "https://site.api.espn.com/apis/site/v2/sports/soccer"
REFERENCE_PATH = Path("data/reference/uefa_secondary_matchdays_2026-27.json")
LEAGUES = {
    "uefa.europa": "UEFA Europa League",
    "uefa.europa.conf": "UEFA Conference League",
}
TIMEOUT_SECONDS = 25
USER_AGENT = "OpenFooty-Data-Engine/0.1 (+https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine)"
TEAM_ALIASES = {
    "uefa.europa": {
        "TSG Hoffenheim": "Hoffenheim",
        "SK Sturm Graz": "Sturm Graz",
        "Hapoel Be'er": "Hapoel Beer-Sheva",
        "Jagiellonia Bialystok": "Jagiellonia",
        "Celta Vigo": "Celta",
        "Omonia Nicosia": "Omonia",
        "Stade Rennais": "Rennes",
        "Dinamo Zagreb": "GNK Dinamo",
        "NK Celje": "Celje",
        "AC Milan": "Milan",
        "AFC Bournemouth": "Bournemouth",
        "Bayer Leverkusen": "Leverkusen",
        "Union St.-Gilloise": "Union SG",
        "RB Salzburg": "Salzburg",
        "Sparta Prague": "Sparta Praha",
        "Lillestrom": "Lillestrøm",
    },
    "uefa.europa.conf": {
        "CSU Craiova": "Universitatea Craiova",
        "F.C. København": "Copenhagen",
        "FC Lugano": "Lugano",
        "Inter D'Escaldes": "Inter Escaldes",
        "Iberia 1999": "Iberia Tbilisi",
        "Red Star Belgrade": "Crvena Zvezda",
        "FC Midtjylland": "Midtjylland",
        "Riga FC": "Riga",
        "SC Freiburg": "Freiburg",
        "SK Brann": "Brann",
        "AGF": "Aarhus",
        "FC Twente": "Twente",
        "Brighton & Hove Albion": "Brighton",
        "AS Monaco": "Monaco",
        "FC Thun": "Thun",
        "KAA Gent": "Gent",
        "FC Nordsjælland": "Nordsjælland",
        "Heart of Midlothian": "Hearts",
        "Borac Banja Luka": "Borac",
        "Mjällby AIF": "Mjällby",
        "Ajax Amsterdam": "Ajax",
    },
}


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _team_key(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(char for char in value if not unicodedata.combining(char))
    value = value.casefold()
    value = re.sub(r"[^a-z0-9]+", " ", value)
    value = re.sub(r"\b(?:[a-z]\s+)+[a-z]\b", lambda match: match.group(0).replace(" ", ""), value)
    return " ".join(value.split())


def _canonical_team_key(value: str, league_slug: str) -> tuple[str, bool]:
    alias = TEAM_ALIASES.get(league_slug, {}).get(value)
    return _team_key(alias or value), alias is not None


def _kickoff_utc(date_value: str, local_time: str, timezone_name: str) -> str:
    local = datetime.fromisoformat(f"{date_value}T{local_time}:00").replace(
        tzinfo=ZoneInfo(timezone_name)
    )
    return local.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _normalise_event(event: dict, league_slug: str, request_url: str) -> dict:
    competition = (event.get("competitions") or [{}])[0]
    competitors = competition.get("competitors") or []
    home = next((row for row in competitors if row.get("homeAway") == "home"), None)
    away = next((row for row in competitors if row.get("homeAway") == "away"), None)
    if not event.get("id") or not event.get("date") or not home or not away:
        raise ValueError(f"ESPN event missing ID, date or ordered teams: {event.get('id')}")
    home_team = home.get("team") or {}
    away_team = away.get("team") or {}
    if not home_team.get("id") or not home_team.get("displayName"):
        raise ValueError(f"ESPN home identity incomplete: {event.get('id')}")
    if not away_team.get("id") or not away_team.get("displayName"):
        raise ValueError(f"ESPN away identity incomplete: {event.get('id')}")
    parsed = datetime.fromisoformat(str(event["date"]).replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"ESPN event date lacks timezone: {event.get('id')}")
    status = (competition.get("status") or event.get("status") or {}).get("type") or {}
    return {
        "source_event_id": str(event["id"]),
        "competition_slug": league_slug,
        "competition_name": LEAGUES[league_slug],
        "season": (event.get("season") or {}).get("year"),
        "home_team_id": str(home_team["id"]),
        "home_team": home_team["displayName"],
        "away_team_id": str(away_team["id"]),
        "away_team": away_team["displayName"],
        "kickoff_utc": parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "time_valid": competition.get("timeValid"),
        "status_type": str(status.get("name") or "UNKNOWN").upper(),
        "status_state": str(status.get("state") or "unknown").lower(),
        "status_completed": status.get("completed"),
        "request_url": request_url,
    }


def _fetch(league_slug: str, date_value: str, *, opener=urlopen) -> tuple[dict, bytes, dict]:
    if league_slug not in LEAGUES:
        raise ValueError(f"Unsupported candidate slug: {league_slug}")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date_value):
        raise ValueError(f"Invalid request date: {date_value}")
    require_source_operation(SOURCE_ID, "quarantine_collection")
    date_token = date_value.replace("-", "")
    url = f"{API_ROOT}/{league_slug}/scoreboard?dates={date_token}&limit=100"
    request = Request(url, headers={"Accept": "application/json", "User-Agent": USER_AGENT})
    try:
        with opener(request, timeout=TIMEOUT_SECONDS) as response:
            status_code = getattr(response, "status", None)
            if status_code is None:
                status_code = response.getcode()
            body = response.read()
            headers = {
                "content_type": response.headers.get("Content-Type"),
                "etag": response.headers.get("ETag"),
                "last_modified": response.headers.get("Last-Modified"),
                "date": response.headers.get("Date"),
            }
    except HTTPError:
        raise
    if status_code != 200:
        raise RuntimeError(f"ESPN returned HTTP {status_code} for {url}")
    payload = json.loads(body.decode("utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("events"), list):
        raise ValueError(f"Invalid ESPN scoreboard response: {url}")
    return payload, body, {
        "url": url,
        "http_status": status_code,
        "sha256": _sha256(body),
        "size_bytes": len(body),
        **headers,
    }


def audit_payloads(
    payloads: dict[str, dict],
    reference: dict,
    response_metadata: dict[str, dict] | None = None,
    *,
    retrieved_at_utc: str | None = None,
) -> dict:
    retrieved = retrieved_at_utc or datetime.now(timezone.utc).isoformat()
    events = []
    errors = []
    comparisons = []
    expected_count = 0
    for competition in reference["competitions"]:
        slug = competition["slug"]
        for matchday in competition["matchdays"]:
            request_key = f"{slug}|{matchday['date']}"
            payload = payloads.get(request_key)
            if not isinstance(payload, dict):
                errors.append(f"Missing payload for {request_key}")
                continue
            response = (response_metadata or {}).get(request_key, {})
            request_url = response.get("url") or (
                f"{API_ROOT}/{slug}/scoreboard?dates={matchday['date'].replace('-', '')}&limit=100"
            )
            league_events = [
                _normalise_event(event, slug, request_url)
                for event in payload.get("events") or []
            ]
            for row in league_events:
                row["request_date"] = matchday["date"]
                row["matchday"] = matchday["matchday"]
            events.extend(league_events)

            for expected in matchday["fixtures"]:
                expected_count += 1
                expected_key = (
                    _team_key(expected["home"]),
                    _team_key(expected["away"]),
                )
                found = [
                    row for row in league_events
                    if (
                        _canonical_team_key(row["home_team"], slug)[0],
                        _canonical_team_key(row["away_team"], slug)[0],
                    ) == expected_key
                ]
                unique = len(found) == 1
                expected_utc = _kickoff_utc(
                    expected["date"], expected["kickoff_local"], reference["timezone"]
                )
                if unique:
                    row = found[0]
                    kickoff_agrees = row["kickoff_utc"] == expected_utc
                    time_valid = row["time_valid"] is True
                    scheduled = row["status_type"] == "STATUS_SCHEDULED" and row["status_state"] == "pre"
                    home_alias = _canonical_team_key(row["home_team"], slug)[1]
                    away_alias = _canonical_team_key(row["away_team"], slug)[1]
                    identity_method = (
                        "EXPLICIT_COMPETITION_SCOPED_ALIAS"
                        if home_alias or away_alias
                        else "NORMALIZED_EXACT"
                    )
                else:
                    row = None
                    kickoff_agrees = False
                    time_valid = False
                    scheduled = False
                    home_alias = False
                    away_alias = False
                    identity_method = "UNMATCHED"
                comparisons.append(
                    {
                        "competition_slug": slug,
                        "competition_name": competition["name"],
                        "matchday": matchday["matchday"],
                        "date": expected["date"],
                        "home": expected["home"],
                        "away": expected["away"],
                        "official_kickoff_local": expected["kickoff_local"],
                        "official_kickoff_timezone": reference["timezone"],
                        "official_kickoff_utc": expected_utc,
                        "match_found_unique": unique,
                        "provider_event_id": row["source_event_id"] if row else None,
                        "provider_home": row["home_team"] if row else None,
                        "provider_away": row["away_team"] if row else None,
                        "home_alias_used": home_alias,
                        "away_alias_used": away_alias,
                        "identity_method": identity_method,
                        "provider_kickoff_utc": row["kickoff_utc"] if row else None,
                        "kickoff_agrees": kickoff_agrees,
                        "time_valid_true": time_valid,
                        "status_scheduled": scheduled,
                    }
                )

    event_ids = [row["source_event_id"] for row in events]
    duplicate_ids = sorted({value for value in event_ids if event_ids.count(value) > 1})
    natural_keys = [
        (
            row["competition_slug"],
            row["kickoff_utc"],
            row["home_team_id"],
            row["away_team_id"],
        )
        for row in events
    ]
    duplicate_natural_keys = sorted({key for key in natural_keys if natural_keys.count(key) > 1})
    matched_ids = {
        row["provider_event_id"] for row in comparisons if row["provider_event_id"] is not None
    }
    provider_only = [
        {
            "competition_slug": row["competition_slug"],
            "matchday": row["matchday"],
            "request_date": row["request_date"],
            "source_event_id": row["source_event_id"],
            "home": row["home_team"],
            "away": row["away_team"],
            "kickoff_utc": row["kickoff_utc"],
        }
        for row in events
        if row["source_event_id"] not in matched_ids
    ]
    matched = sum(row["match_found_unique"] for row in comparisons)
    kickoff_matches = sum(row["kickoff_agrees"] for row in comparisons)
    time_valid_count = sum(row["time_valid_true"] for row in comparisons)
    scheduled_count = sum(row["status_scheduled"] for row in comparisons)
    response_metadata = response_metadata or {}
    coverage_by_competition = {}
    coverage_by_matchday = {}
    for competition in reference["competitions"]:
        slug = competition["slug"]
        official_count = sum(len(day["fixtures"]) for day in competition["matchdays"])
        provider_count = sum(row["competition_slug"] == slug for row in events)
        matched_count = sum(
            row["competition_slug"] == slug and row["match_found_unique"] for row in comparisons
        )
        coverage_by_competition[slug] = {
            "official": official_count,
            "provider": provider_count,
            "matched": matched_count,
        }
        for day in competition["matchdays"]:
            key = f"{slug}|{day['date']}"
            coverage_by_matchday[key] = {
                "competition": competition["name"],
                "matchday": day["matchday"],
                "date": day["date"],
                "official": len(day["fixtures"]),
                "provider": sum(
                    row["competition_slug"] == slug and row["request_date"] == day["date"]
                    for row in events
                ),
                "matched": sum(
                    row["competition_slug"] == slug
                    and row["date"] == day["date"]
                    and row["match_found_unique"]
                    for row in comparisons
                ),
            }
    report_pass = (
        not errors
        and len(events) == expected_count
        and matched == expected_count
        and kickoff_matches == expected_count
        and time_valid_count == expected_count
        and scheduled_count == expected_count
        and not duplicate_ids
        and not duplicate_natural_keys
        and not provider_only
    )
    return {
        "schema_version": 1,
        "report_type": "espn_uefa_secondary_official_fixture_probe",
        "retrieved_at_utc": retrieved,
        "source": {
            "source_id": SOURCE_ID,
            "candidate_competitions": LEAGUES,
            "team_aliases": TEAM_ALIASES,
            "alias_policy": "Exact competition-scoped ESPN displayName-to-UEFA official name aliases only; no fuzzy matching or home/away reversal.",
            "api_root": API_ROOT,
            "request_count": len(response_metadata),
            "responses": response_metadata,
            "source_permissions": source_permission_snapshot(SOURCE_ID),
        },
        "official_reference": {
            "path": str(REFERENCE_PATH),
            "timezone": reference["timezone"],
            "competitions": [
                {
                    "slug": item["slug"],
                    "name": item["name"],
                    "official_source_url": item["official_source_url"],
                    "published_date": item["published_date"],
                    "matchdays": [
                        {
                            "matchday": day["matchday"],
                            "date": day["date"],
                            "fixture_count": len(day["fixtures"]),
                        }
                        for day in item["matchdays"]
                    ],
                }
                for item in reference["competitions"]
            ],
        },
        "summary": {
            "official_fixtures_expected": expected_count,
            "provider_events_returned": len(events),
            "ordered_pairings_matched": matched,
            "kickoff_utc_matches": kickoff_matches,
            "time_valid_true": time_valid_count,
            "scheduled_status_matches": scheduled_count,
            "explicit_alias_matches": sum(
                row["identity_method"] == "EXPLICIT_COMPETITION_SCOPED_ALIAS" for row in comparisons
            ),
            "normalized_exact_matches": sum(
                row["identity_method"] == "NORMALIZED_EXACT" for row in comparisons
            ),
            "provider_only_events": len(provider_only),
            "duplicate_event_ids": len(duplicate_ids),
            "duplicate_natural_keys": len(duplicate_natural_keys),
            "coverage_by_competition": coverage_by_competition,
            "coverage_by_matchday": coverage_by_matchday,
        },
        "comparisons": comparisons,
        "provider_only_events": provider_only,
        "duplicate_event_ids": duplicate_ids,
        "duplicate_natural_keys": [list(key) for key in duplicate_natural_keys],
        "errors": errors,
        "qualification": {
            "status": "CANDIDATE_ONLY" if report_pass else "QUARANTINE_ONLY",
            "canonical_ingestion": False,
            "training_enabled": False,
            "prediction_enabled": False,
            "reason": "Four date-scoped official matchday samples; even a full pass qualifies only these 72 fixtures. Broader rounds, seasons and lifecycle states require separate validation.",
        },
    }


def render_markdown(report: dict) -> str:
    summary = report["summary"]
    lines = [
        "# ESPN UEFA secondary competitions — official fixture probes",
        "",
        f"- Retrieved: {report['retrieved_at_utc']}",
        f"- Official fixtures: {summary['official_fixtures_expected']}",
        f"- ESPN events: {summary['provider_events_returned']}",
        f"- Ordered pairings: {summary['ordered_pairings_matched']}/{summary['official_fixtures_expected']}",
        f"- UTC kickoffs: {summary['kickoff_utc_matches']}/{summary['official_fixtures_expected']}",
        f"- timeValid=true: {summary['time_valid_true']}/{summary['official_fixtures_expected']}",
        f"- Scheduled status: {summary['scheduled_status_matches']}/{summary['official_fixtures_expected']}",
        f"- Explicit aliases: {summary['explicit_alias_matches']}; normalized exact: {summary['normalized_exact_matches']}",
        f"- Qualification: **{report['qualification']['status']}**",
        "",
        "| Competition | Matchday | Date | Official | ESPN | Matched |",
        "|---|---:|---|---:|---:|---:|",
    ]
    for key, values in summary["coverage_by_matchday"].items():
        lines.append(
            f"| {values['competition']} | {values['matchday']} | {values['date']} | "
            f"{values['official']} | {values['provider']} | {values['matched']} |"
        )
    lines.extend(
        [
            "",
            "No canonical ingestion, training or prediction is enabled. A pass is limited to the four matchday samples.",
            "",
        ]
    )
    return "\n".join(lines)


def collect(output_dir: str | Path, reference_path: str | Path = REFERENCE_PATH) -> dict:
    reference = json.loads(Path(reference_path).read_text(encoding="utf-8"))
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    payloads = {}
    metadata = {}
    for competition in reference["competitions"]:
        slug = competition["slug"]
        for matchday in competition["matchdays"]:
            date_value = matchday["date"]
            key = f"{slug}|{date_value}"
            payload, raw, response = _fetch(slug, date_value)
            payloads[key] = payload
            metadata[key] = response
            filename = f"{slug.replace('.', '_')}_{date_value.replace('-', '')}.json"
            (output / filename).write_bytes(raw)
    report = audit_payloads(payloads, reference, metadata)
    (output / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (output / "report.md").write_text(render_markdown(report), encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--reference", type=Path, default=REFERENCE_PATH)
    args = parser.parse_args()
    report = collect(args.output_dir, args.reference)
    print(json.dumps(report["summary"], sort_keys=True))
    return 0 if report["qualification"]["status"] == "CANDIDATE_ONLY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
