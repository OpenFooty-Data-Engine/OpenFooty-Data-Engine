"""Conservative parser for OpenFootball's Football.TXT Level 1 match schedules."""

from __future__ import annotations

import hashlib
import re
from datetime import date, datetime


SOURCE_ID = "openfootball_football_txt"
PARSER_VERSION = "1"
_WEEKDAY_MONTH_DATE = re.compile(
    r"^(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+"
    r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2})(?:\s+(\d{4}))?$"
)
_SCORE = re.compile(r"\s+(\d{1,2})-(\d{1,2})(?:\s+\((\d{1,2})-(\d{1,2})\))?\s*$")
_SCORE_BETWEEN = re.compile(r"\s+(\d{1,2})-(\d{1,2})(?:\s+\((\d{1,2})-(\d{1,2})\))?\s+")
_TIME = re.compile(r"^(\d{1,2}:\d{2})(?:\s+(UTC[+-]\d{1,2}(?::\d{2})?))?\s+(.+)$")


def _stable_id(prefix: str, *parts: str) -> str:
    raw = "|".join(part.strip().casefold() for part in parts)
    return f"{prefix}:{hashlib.sha256(raw.encode('utf-8')).hexdigest()[:20]}"


def _parse_date_line(line: str, year: int, last_month: int | None) -> tuple[date, int]:
    match = _WEEKDAY_MONTH_DATE.fullmatch(line.strip())
    if not match:
        raise ValueError(f"Not a supported Football.TXT date line: {line!r}")
    month_name, day_text, explicit_year = match.groups()
    month = datetime.strptime(month_name, "%b").month
    resolved_year = int(explicit_year) if explicit_year else year
    if not explicit_year and last_month is not None and month < last_month:
        resolved_year += 1
    return date(resolved_year, month, int(day_text)), resolved_year


class OpenFootballTextAdapter:
    """Parse the match schedule/result subset used by OpenFootball's regional datasets.

    Unsupported lines are ignored rather than guessed. Missing scores remain missing.
    """

    source_id = SOURCE_ID
    parser_version = PARSER_VERSION

    def parse_season(
        self,
        text: str,
        *,
        competition_id: str,
        competition_name: str,
        country: str,
        season_id: str,
        season_start_year: int,
        source_url: str,
        retrieved_at_utc: str,
    ) -> dict[str, list[dict[str, str]]]:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Football.TXT content must be a non-empty string")
        if not 1900 <= season_start_year <= 2200:
            raise ValueError("season_start_year must be a plausible four-digit year")

        teams: dict[str, dict[str, str]] = {}
        fixtures: list[dict[str, str]] = []
        results: list[dict[str, str]] = []
        current_date: date | None = None
        current_year = season_start_year
        last_month: int | None = None
        current_round = ""
        seen_fixture_ids: set[str] = set()

        def provenance(record_hash: str = "") -> dict[str, str]:
            return {
                "source_id": self.source_id,
                "source_url": source_url,
                "retrieved_at_utc": retrieved_at_utc,
                "parser_version": self.parser_version,
                "source_record_id": "",
                "record_hash": record_hash,
            }

        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or line.startswith("="):
                continue
            if line.startswith(("▪", "::")):
                current_round = re.sub(r"^(?:▪|::)\s*", "", line).strip()
                continue
            date_match = _WEEKDAY_MONTH_DATE.fullmatch(line)
            if date_match:
                current_date, current_year = _parse_date_line(line, current_year, last_month)
                last_month = current_date.month
                continue
            if current_date is None:
                continue

            raw_record_hash = hashlib.sha256(raw_line.encode("utf-8")).hexdigest()
            venue = ""
            full_time: tuple[int, int] | None = None
            half_time: tuple[int, int] | None = None
            if " v " in line:
                left, right = line.split(" v ", 1)
                if " @ " in right:
                    right, venue = right.split(" @ ", 1)
                    venue = venue.strip()
                score_match = _SCORE.search(right)
                if score_match:
                    home_goals, away_goals, half_home, half_away = score_match.groups()
                    full_time = (int(home_goals), int(away_goals))
                    if half_home is not None and half_away is not None:
                        half_time = (int(half_home), int(half_away))
                    away_name = right[:score_match.start()].strip()
                else:
                    away_name = right.strip()
            else:
                # Some Football.TXT datasets place the score between home and away teams:
                # "Home FC  2-1 (1-0)  Away FC". Fixtures without a score use "v".
                score_match = _SCORE_BETWEEN.search(line)
                if not score_match:
                    continue
                left = line[:score_match.start()].strip()
                right = line[score_match.end():].strip()
                home_goals, away_goals, half_home, half_away = score_match.groups()
                full_time = (int(home_goals), int(away_goals))
                if half_home is not None and half_away is not None:
                    half_time = (int(half_home), int(half_away))
                if " @ " in right:
                    right, venue = right.split(" @ ", 1)
                    venue = venue.strip()
                away_name = right.strip()

            time_match = _TIME.fullmatch(left.strip())
            kickoff_time = time_match.group(1) if time_match else ""
            kickoff_timezone = (time_match.group(2) or "") if time_match else ""
            home_name = time_match.group(3).strip() if time_match else left.strip()

            # A match line without two named teams is not a usable fixture.
            if not home_name or not away_name:
                continue

            home_id = _stable_id("openfootball:team", country, home_name)
            away_id = _stable_id("openfootball:team", country, away_name)
            for team_id, team_name in ((home_id, home_name), (away_id, away_name)):
                teams[team_id] = {
                    "team_id": team_id,
                    "name": team_name,
                    "country": country,
                    "gender": "",
                    "age_group": "",
                    **provenance(
                        hashlib.sha256(
                            f"{raw_record_hash}|team|{team_name}".encode("utf-8")
                        ).hexdigest()
                    ),
                }

            fixture_parts = [
                competition_id,
                season_id,
                current_date.isoformat(),
                kickoff_time,
            ]
            if kickoff_timezone:
                fixture_parts.append(kickoff_timezone)
            fixture_parts.extend([current_round, home_name, away_name])
            fixture_id = _stable_id("openfootball:fixture", *fixture_parts)
            if fixture_id in seen_fixture_ids:
                continue
            seen_fixture_ids.add(fixture_id)
            fixtures.append({
                "fixture_id": fixture_id,
                "competition_id": competition_id,
                "season_id": season_id,
                "home_team_id": home_id,
                "away_team_id": away_id,
                "kickoff_date": current_date.isoformat(),
                "kickoff_time_local": kickoff_time,
                "kickoff_timezone": kickoff_timezone,
                "status": "completed" if full_time is not None else "unknown",
                "venue": venue,
                "round": current_round,
                **provenance(raw_record_hash),
            })
            if full_time is not None:
                results.append({
                    "fixture_id": fixture_id,
                    "home_score": str(full_time[0]),
                    "away_score": str(full_time[1]),
                    "half_time_home_score": str(half_time[0]) if half_time else "",
                    "half_time_away_score": str(half_time[1]) if half_time else "",
                    "result_status": "final",
                    **provenance(raw_record_hash),
                })

        if not fixtures:
            raise ValueError("No supported match fixtures were parsed from Football.TXT")

        return {
            "competitions": [{
                "competition_id": competition_id,
                "name": competition_name,
                "country": country,
                "competition_type": "domestic_league",
                "gender": "",
                "age_group": "",
                "is_active": "",
                **provenance(),
            }],
            "seasons": [{
                "season_id": season_id,
                "competition_id": competition_id,
                "season_name": season_id.rsplit(":", 1)[-1],
                "start_date": min(date.fromisoformat(row["kickoff_date"]) for row in fixtures).isoformat(),
                "end_date": max(date.fromisoformat(row["kickoff_date"]) for row in fixtures).isoformat(),
                "is_current": "",
                **provenance(),
            }],
            "teams": list(teams.values()),
            "fixtures": fixtures,
            "results": results,
        }
