"""Parser for OpenFootball's public-domain football.json season files.

The adapter intentionally preserves local kickoff date/time separately because
these source files do not consistently declare a timezone.
"""

import hashlib
from datetime import date


SOURCE_ID = "openfootball_football_json"
PARSER_VERSION = "2"


def _stable_id(prefix: str, *parts: str) -> str:
    raw = "|".join(part.strip().casefold() for part in parts)
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20]
    return f"{prefix}:{digest}"


def _valid_score(value: object) -> list[int] | None:
    if not isinstance(value, list) or len(value) != 2:
        return None
    if any(not isinstance(item, int) or isinstance(item, bool) or item < 0 for item in value):
        return None
    return value


class OpenFootballAdapter:
    source_id = SOURCE_ID
    parser_version = PARSER_VERSION

    def parse_season(
        self,
        payload: dict[str, object],
        *,
        competition_id: str,
        season_id: str,
        country: str,
        source_url: str,
        retrieved_at_utc: str,
        timezone_name: str = "",
        as_of_date: date | None = None,
    ) -> dict[str, list[dict[str, str]]]:
        """Normalize one season JSON object into competition, season, team, fixture, result rows."""
        matches = payload.get("matches")
        if not isinstance(matches, list):
            raise TypeError("OpenFootball payload must contain a matches array")

        competition_name = str(payload.get("name") or competition_id).strip()
        today = as_of_date or date.today()
        valid_dates: list[date] = []
        teams: dict[str, dict[str, str]] = {}
        fixtures: list[dict[str, str]] = []
        results: list[dict[str, str]] = []

        def provenance() -> dict[str, str]:
            return {
                "source_id": self.source_id,
                "source_url": source_url,
                "retrieved_at_utc": retrieved_at_utc,
                "parser_version": self.parser_version,
                "source_record_id": "",
                "record_hash": "",
            }

        for match in matches:
            if not isinstance(match, dict):
                continue
            home_name = str(match.get("team1") or "").strip()
            away_name = str(match.get("team2") or "").strip()
            match_date = str(match.get("date") or "").strip()
            if not home_name or not away_name or not match_date:
                continue
            try:
                parsed_date = date.fromisoformat(match_date)
            except ValueError:
                continue
            valid_dates.append(parsed_date)

            home_id = _stable_id("openfootball:team", country, home_name)
            away_id = _stable_id("openfootball:team", country, away_name)
            for team_id, team_name in ((home_id, home_name), (away_id, away_name)):
                teams[team_id] = {
                    "team_id": team_id,
                    "name": team_name,
                    "country": country,
                    "gender": "",
                    "age_group": "",
                    **provenance(),
                }

            round_name = str(match.get("round") or "").strip()
            local_time = str(match.get("time") or "").strip()
            fixture_id = _stable_id(
                "openfootball:fixture",
                competition_id,
                season_id,
                round_name,
                match_date,
                local_time,
                home_name,
                away_name,
            )
            raw_score = match.get("score")
            if isinstance(raw_score, dict):
                full_time = _valid_score(raw_score.get("ft"))
                half_time = _valid_score(raw_score.get("ht"))
            else:
                # Older OpenFootball season files use a bare [home, away] list
                # for full time and do not publish a half-time score.
                full_time = _valid_score(raw_score)
                half_time = None

            fixtures.append({
                "fixture_id": fixture_id,
                "competition_id": competition_id,
                "season_id": season_id,
                "home_team_id": home_id,
                "away_team_id": away_id,
                "kickoff_date": match_date,
                "kickoff_time_local": local_time,
                "kickoff_timezone": timezone_name,
                "status": (
                    "completed" if full_time
                    else "scheduled" if parsed_date > today
                    else "unknown"
                ),
                "venue": "",
                "round": round_name,
                **provenance(),
            })
            if full_time:
                results.append({
                    "fixture_id": fixture_id,
                    "home_score": str(full_time[0]),
                    "away_score": str(full_time[1]),
                    "half_time_home_score": str(half_time[0]) if half_time else "",
                    "half_time_away_score": str(half_time[1]) if half_time else "",
                    "result_status": "final",
                    **provenance(),
                })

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
                "start_date": min(valid_dates).isoformat() if valid_dates else "",
                "end_date": max(valid_dates).isoformat() if valid_dates else "",
                "is_current": "",
                **provenance(),
            }],
            "teams": list(teams.values()),
            "fixtures": fixtures,
            "results": results,
        }



def flatten_shared_observations(
    rows: dict[str, list[dict[str, str]]],
) -> list[dict[str, str]]:
    """Flatten source-provided normalized fields into the shared observation ledger.

    Derived datasets are intentionally excluded: this records only fields returned
    by the source adapter, not calculations made later by the engine.
    """
    identity_fields = {
        "competitions": "competition_id",
        "seasons": "season_id",
        "teams": "team_id",
        "fixtures": "fixture_id",
        "results": "fixture_id",
    }
    provenance_fields = {
        "source_id", "source_url", "retrieved_at_utc", "parser_version",
        "source_record_id", "record_hash",
    }
    observations: list[dict[str, str]] = []
    for dataset, records in rows.items():
        identity_field = identity_fields.get(dataset)
        if not identity_field:
            continue
        for record in records:
            entity_key = record.get(identity_field, "")
            if not entity_key:
                continue
            for field_name, raw_value in record.items():
                if field_name in provenance_fields or raw_value is None or raw_value == "":
                    continue
                observations.append({
                    "observation_id": _stable_id(
                        "observation", SOURCE_ID, dataset, entity_key, field_name
                    ),
                    "dataset": dataset,
                    "entity_key": entity_key,
                    "field_name": field_name,
                    "observed_value": str(raw_value),
                    "observed_at_utc": record.get("retrieved_at_utc", ""),
                    "source_id": record.get("source_id", SOURCE_ID),
                    "source_url": record.get("source_url", ""),
                    "retrieved_at_utc": record.get("retrieved_at_utc", ""),
                    "parser_version": record.get("parser_version", PARSER_VERSION),
                    "source_record_id": record.get("source_record_id", ""),
                    "record_hash": "",
                })
    return observations
