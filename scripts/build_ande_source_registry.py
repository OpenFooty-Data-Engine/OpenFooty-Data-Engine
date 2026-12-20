"""Build the versioned ANDE research source registry CSVs.

Existing sources come from config/evidence_sources.json. New entries are
research candidates only: they stay CANDIDATE and are never evidence-eligible
until they are separately qualified and added to the evidence allowlist.

Run from the repository root:

    PYTHONPATH=src python3 scripts/build_ande_source_registry.py
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from openfooty.completion_evidence import is_aggregator_host, is_allowlisted_host

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "ande"

COMPETITIONS = {
    "premierleague": "eng-premier-league",
    "premierleague-official": "eng-premier-league",
    "bundesliga": "de-bundesliga",
    "laliga": "esp-laliga",
    "legaseriea": "it-serie-a",
    "ligue1": "fr-ligue-1",
    "uefa": "uefa",
    "dfb": "de-dfb",
    "eredivisie": "nl-eredivisie",
    "ligaportugal": "pt-primeira-liga",
    "efl": "eng-efl",
    "openligadb": "de-bundesliga",
    "openfootball": "MULTIPLE",
    "wikidata": "ALL",
    "internetarchive": "ALL",
    "arsenal": "eng-premier-league",
    "chelsea": "eng-premier-league",
    "liverpool": "eng-premier-league",
    "mancity": "eng-premier-league",
    "manutd": "eng-premier-league",
    "tottenham": "eng-premier-league",
    "nottinghamforest": "eng-premier-league",
    "realmadrid": "esp-laliga",
    "barcelona": "esp-laliga",
    "bayern": "de-bundesliga",
    "juventus": "it-serie-a",
    "psg": "fr-ligue-1",
    "thefa": "eng-fa",
}

PERIMETERS = {
    "fixtures": "fixtures",
    "results": "results",
    "standings": "standings",
    "kickoff": "kickoff",
    "venue": "venues",
    "round": "round",
    "status": "status",
    "players": "players",
    "availability": "availability",
    "identity": "identity",
    "statistics": "statistics",
}

SOURCE_TYPES = {
    "competition": "COMPETITION",
    "club": "CLUB",
    "federation": "FEDERATION",
    "historical": "DATASET",
    "public_dataset": "DATASET",
    "match_centre": "STATISTICAL",
}


def existing_rows() -> list[dict[str, str]]:
    config = json.loads((ROOT / "config" / "evidence_sources.json").read_text(encoding="utf-8"))
    rows = []
    for source in config["sources"]:
        source_id = source["source_id"]
        if source_id == "premierleague-official":
            url = "https://footballapi.pulselive.com/football/fixtures"
        elif source_id == "openfootball":
            url = "https://raw.githubusercontent.com/openfootball/"
        else:
            url = source["base_url"].rstrip("/") + "/"
        qualified = is_allowlisted_host(url) and not is_aggregator_host(url)
        role = (
            "PRIMARY"
            if source["category"] in {"competition", "club", "federation"}
            or source_id == "premierleague-official"
            else "CORROBORATING"
        )
        limitations = "Registered evidence source; field-level coverage per competition/season not asserted."
        if source_id == "openfootball":
            limitations = "CC0 structured dataset; venue and timezone coverage varies; verify each season."
        elif source_id == "wikidata":
            limitations = "Identity and venue cross-check only; does not establish fixture assignment."
        elif source_id == "internetarchive":
            limitations = "Archived copy; lineage follows the archived source."
        elif source_id == "openligadb":
            limitations = "Community dataset; coverage varies by competition and season."
        elif source_id == "premierleague-official":
            limitations = "Only /football/ API paths are allowlisted."
        if source["category"] == "historical":
            season = "HISTORICAL"
        elif source_id == "openfootball":
            season = "2026-27;HISTORICAL"
        else:
            season = "VARIES"
        if source_id in {"openligadb", "premierleague-official", "wikidata", "internetarchive"}:
            access = "API"
        elif source["category"] == "public_dataset":
            access = "DOWNLOADABLE_DATASET"
        else:
            access = "WEBSITE"
        rows.append({
            "source_id": source_id,
            "source_name": source["name"],
            "source_url": url,
            "source_type": SOURCE_TYPES.get(source["category"], "DATASET"),
            "supported_perimeters": ";".join(
                sorted({PERIMETERS.get(field, field) for field in source["trusted_fields"]})
            ),
            "supported_metrics": ";".join(source["trusted_fields"]),
            "competition_coverage": COMPETITIONS.get(source_id, "MULTIPLE"),
            "season_coverage": season,
            "historical_coverage": (
                "VARIES"
                if source["category"] in {"historical", "public_dataset"}
                else "NOT_ASSESSED"
            ),
            "access_method": access,
            "cost_status": "FREE",
            "last_checked_at": "2026-12-20",
            "qualification_status": "QUALIFIED" if qualified else "TESTED",
            "known_limitations": limitations,
            "independence_group": (
                "premierleague" if source_id == "premierleague-official"
                else source["independence_group"]
            ),
            "evidence_role": role,
            "source_origin": "EXISTING",
        })
    return rows


def candidate(
    source_id: str,
    name: str,
    url: str,
    source_type: str,
    perimeters: list[str],
    metrics: list[str],
    *,
    competition: str = "NOT_ASSESSED",
    season: str = "NOT_ASSESSED",
    historical: str = "NOT_ASSESSED",
    access: str = "WEBSITE",
    cost: str = "UNKNOWN",
    limitations: str = "",
    group: str = "",
    role: str = "RESEARCH_ONLY",
) -> dict[str, str]:
    return {
        "source_id": source_id,
        "source_name": name,
        "source_url": url,
        "source_type": source_type,
        "supported_perimeters": ";".join(perimeters),
        "supported_metrics": ";".join(metrics),
        "competition_coverage": competition,
        "season_coverage": season,
        "historical_coverage": historical,
        "access_method": access,
        "cost_status": cost,
        "last_checked_at": "",
        "qualification_status": "CANDIDATE",
        "known_limitations": limitations,
        "independence_group": group or source_id,
        "evidence_role": role,
        "source_origin": "NEW",
    }


def control_only_rows() -> list[dict[str, str]]:
    """Approved providers that live in source controls, not the evidence config."""
    return [
        {
            "source_id": "espn", "source_name": "ESPN Soccer",
            "source_url": "https://site.api.espn.com/apis/site/v2/sports/soccer/",
            "source_type": "MEDIA",
            "supported_perimeters": "fixtures;results;statistics;lineups;venues;kickoff;status",
            "supported_metrics": "fixtures;results;team_statistics;match_statistics;venues;kickoff;status",
            "competition_coverage": "MULTIPLE", "season_coverage": "2026-27;VARIES",
            "historical_coverage": "NOT_ASSESSED", "access_method": "API",
            "cost_status": "UNKNOWN", "last_checked_at": "2026-12-19",
            "qualification_status": "TESTED",
            "known_limitations": "Existing approved provider; identity and statistics-scope approvals remain; not on the public evidence allowlist.",
            "independence_group": "espn", "evidence_role": "CORROBORATING",
            "source_origin": "EXISTING",
        },
        {
            "source_id": "pitchapi", "source_name": "PitchAPI",
            "source_url": "https://api.pitchapi.dev/v1",
            "source_type": "STATISTICAL",
            "supported_perimeters": "fixtures;results;statistics;lineups;venues;kickoff;status",
            "supported_metrics": "fixtures;results;team_statistics;match_statistics;lineups;events;venue;kickoff;status",
            "competition_coverage": "MULTIPLE", "season_coverage": "2026-27;VARIES",
            "historical_coverage": "NOT_ASSESSED", "access_method": "API",
            "cost_status": "UNKNOWN", "last_checked_at": "2026-12-19",
            "qualification_status": "TESTED",
            "known_limitations": "Approved downstream-use provider; credential required; not on the public evidence allowlist; training and prediction excluded pending readiness.",
            "independence_group": "pitchapi", "evidence_role": "CORROBORATING",
            "source_origin": "EXISTING",
        },
        {
            "source_id": "cornerflick", "source_name": "Cornerflick",
            "source_url": "https://cornerflick.com/data",
            "source_type": "STATISTICAL",
            "supported_perimeters": "statistics",
            "supported_metrics": "match_statistics;team_match_statistics",
            "competition_coverage": "VARIES", "season_coverage": "VARIES",
            "historical_coverage": "NOT_ASSESSED", "access_method": "DOWNLOADABLE_DATASET",
            "cost_status": "FREE", "last_checked_at": "2026-12-19",
            "qualification_status": "TESTED",
            "known_limitations": "Approved statistics provider; competition coverage, metric completeness and upstream lineage must be measured.",
            "independence_group": "cornerflick", "evidence_role": "CORROBORATING",
            "source_origin": "EXISTING",
        },
    ]


def candidate_rows() -> list[dict[str, str]]:
    return [
        candidate(
            "worldfootball", "WorldFootball.net", "https://www.worldfootball.net/", "MEDIA",
            ["fixtures", "results", "venues", "historical"],
            ["fixtures", "results", "venue", "historical_results"],
            competition="MULTIPLE", season="VARIES", historical="VARIES",
            limitations="Secondary historical reference; verify identities and update history.",
        ),
        candidate(
            "rsssf", "RSSSF", "https://www.rsssf.org/", "DATASET",
            ["historical", "results", "competitions"],
            ["historical_results", "competition_records"],
            competition="MULTIPLE", season="HISTORICAL", historical="VARIES",
            access="DOWNLOADABLE_DATASET", cost="FREE",
            limitations="Historical archive; coverage and field definitions vary.",
            role="CORROBORATING",
        ),
        candidate(
            "fbref", "FBref", "https://fbref.com/", "STATISTICAL",
            ["statistics", "players", "shooting", "passing", "defensive", "possession", "goalkeeping"],
            ["standard", "shooting", "passing", "defense", "possession", "goalkeeping"],
            competition="MULTIPLE", season="VARIES", historical="VARIES", cost="FREEMIUM",
            limitations="Coverage and provider lineage vary; verify field definitions.",
            group="sports-reference", role="CORROBORATING",
        ),
        candidate(
            "sofascore", "Sofascore", "https://www.sofascore.com/", "STATISTICAL",
            ["statistics", "lineups", "players", "shots", "possession"],
            ["match_statistics", "player_ratings", "lineups", "shots", "possession"],
            competition="MULTIPLE", season="VARIES", historical="VARIES", cost="FREEMIUM",
            limitations="Aggregator; upstream event-data lineage not established.",
            group="sofascore",
        ),
        candidate(
            "fotmob", "FotMob", "https://www.fotmob.com/", "STATISTICAL",
            ["statistics", "lineups", "players", "form"],
            ["match_statistics", "lineups", "player_performance", "form"],
            competition="MULTIPLE", season="VARIES", historical="VARIES", cost="FREEMIUM",
            limitations="Aggregator; upstream event-data lineage not established.",
            group="fotmob",
        ),
        candidate(
            "whoscored", "WhoScored", "https://www.whoscored.com/", "STATISTICAL",
            ["statistics", "players", "team_performance"], ["player_ratings", "team_statistics"],
            competition="MULTIPLE", season="VARIES", historical="VARIES", cost="FREEMIUM",
            limitations="Aggregator; Opta-derived lineage suspected but not established.",
            group="whoscored",
        ),
        candidate(
            "transfermarkt", "Transfermarkt", "https://www.transfermarkt.com/", "DATASET",
            ["players", "squads", "transfers", "availability", "market_values"],
            ["squad", "player_history", "transfers", "injuries", "market_value"],
            competition="MULTIPLE", season="VARIES", historical="VARIES", cost="FREEMIUM",
            limitations="Community-maintained; verify player and injury records.",
        ),
        candidate(
            "football-data-co-uk", "Football-Data.co.uk", "https://www.football-data.co.uk/", "DATASET",
            ["results", "statistics", "odds"], ["results", "odds", "selected_match_statistics"],
            competition="MULTIPLE", season="HISTORICAL", historical="VARIES",
            access="DOWNLOADABLE_DATASET", cost="FREE",
            limitations="Historical results and odds; statistics coverage varies by division.",
            group="football-data", role="CORROBORATING",
        ),
        candidate(
            "soccerdata", "SoccerData documentation", "https://soccerdata.readthedocs.io/", "SPECIALIST",
            ["research_tooling", "statistics", "fixtures"], ["source_integration", "scraping_patterns"],
            competition="MULTIPLE", season="VARIES", historical="VARIES",
            access="MANUAL_RESEARCH", cost="FREE",
            limitations="Documentation and tooling, not a primary data source.",
            group="soccerdata",
        ),
        candidate(
            "statsbomb-open-data", "StatsBomb Open Data", "https://github.com/statsbomb/open-data", "DATASET",
            ["events", "shots", "passes", "lineups", "tactics"],
            ["events", "shots", "passes", "carries", "pressures", "duels", "lineups", "360"],
            competition="SELECTED", season="SELECTED", historical="SELECTED",
            access="DOWNLOADABLE_DATASET", cost="FREE",
            limitations="Selected competitions and seasons only; check the competition index.",
            group="statsbomb", role="CORROBORATING",
        ),
        candidate(
            "understat", "Understat", "https://understat.com/", "STATISTICAL",
            ["xg", "shots", "statistics", "players"],
            ["expected_goals", "shot_data", "team_xg", "player_xg"],
            competition="BIG_FIVE", season="VARIES", historical="VARIES", cost="FREE",
            limitations="Big-five leagues only; xG model definitions are provider-specific.",
            group="understat", role="CORROBORATING",
        ),
        candidate(
            "clubelo", "ClubElo", "https://clubelo.com/", "DATASET",
            ["team_strength", "historical", "elo"], ["elo", "elo_change", "historical_strength"],
            competition="MULTIPLE", season="VARIES", historical="VARIES",
            access="DOWNLOADABLE_DATASET", cost="FREE",
            limitations="Model-derived ratings; not an official competition record.",
            group="clubelo", role="CORROBORATING",
        ),
        candidate(
            "coaches-voice", "The Coaches' Voice", "https://www.coachesvoice.com/", "SPECIALIST",
            ["tactics", "formations", "playing_styles"],
            ["formation", "pressing", "buildup", "defensive_organisation"],
            competition="MULTIPLE", season="VARIES", historical="VARIES",
            access="MANUAL_RESEARCH", cost="FREE",
            limitations="Analyst interpretation; distinguish documented manager statements from analysis.",
            group="coaches-voice",
        ),
        candidate(
            "spielverlagerung", "Spielverlagerung", "https://spielverlagerung.com/", "SPECIALIST",
            ["tactics", "pressing", "buildup", "transitions"],
            ["tactical_structure", "pressing", "buildup", "transitions"],
            competition="MULTIPLE", season="VARIES", historical="VARIES",
            access="MANUAL_RESEARCH", cost="FREE",
            limitations="Analyst interpretation; observation period and methodology required.",
            group="spielverlagerung",
        ),
        candidate(
            "statsbomb-articles", "StatsBomb Articles", "https://statsbomb.com/articles/", "SPECIALIST",
            ["tactics", "metrics", "pressing", "possession"],
            ["tactical_metrics", "pressing", "possession", "event_analysis"],
            competition="MULTIPLE", season="VARIES", historical="VARIES",
            access="MANUAL_RESEARCH", cost="FREE",
            limitations="Analyst interpretation; may share lineage with StatsBomb data.",
            group="statsbomb",
        ),
        candidate(
            "total-football-analysis", "Total Football Analysis", "https://totalfootballanalysis.com/", "SPECIALIST",
            ["tactics", "team_breakdowns"], ["formation", "playing_style", "team_analysis"],
            competition="MULTIPLE", season="VARIES", historical="VARIES",
            access="MANUAL_RESEARCH", cost="FREE",
            limitations="Analyst interpretation; verify against match evidence.",
            group="total-football-analysis",
        ),
        candidate(
            "openstreetmap", "OpenStreetMap", "https://www.openstreetmap.org/", "GEOGRAPHIC",
            ["venues", "coordinates", "addresses", "geography"],
            ["coordinates", "address", "stadium_location"],
            competition="ALL", season="ALL", historical="CURRENT", access="API", cost="FREE",
            limitations="Geographic verification only; does not establish fixture assignment.",
            group="openstreetmap",
        ),
        candidate(
            "geonames", "GeoNames", "https://www.geonames.org/", "GEOGRAPHIC",
            ["geography", "place_ids", "coordinates"], ["place_id", "coordinates", "country"],
            competition="ALL", season="ALL", historical="CURRENT", access="API", cost="FREE",
            limitations="Geographic cross-check only.", group="geonames",
        ),
        candidate(
            "iana-tz", "IANA Time Zone Database", "https://www.iana.org/time-zones", "DATASET",
            ["timezones", "daylight_saving"], ["timezone_id", "utc_offset", "dst_rules"],
            competition="ALL", season="ALL", historical="HISTORICAL",
            access="DOWNLOADABLE_DATASET", cost="FREE",
            limitations="Timezone rules only; does not establish the kickoff time.",
            group="iana", role="CORROBORATING",
        ),
        candidate(
            "timeanddate", "timeanddate.com", "https://www.timeanddate.com/", "GEOGRAPHIC",
            ["timezones", "local_time", "daylight_saving"], ["local_time", "utc_offset", "dst"],
            competition="ALL", season="ALL", historical="VARIES", cost="FREEMIUM",
            limitations="Cross-check only; preserve the source's timezone context.",
            group="timeanddate",
        ),
        candidate(
            "open-meteo", "Open-Meteo", "https://open-meteo.com/", "DATASET",
            ["weather", "historical_weather", "forecast"], ["temperature", "precipitation", "wind"],
            competition="ALL", season="ALL", historical="HISTORICAL", access="API", cost="FREE",
            limitations="Tie to stadium coordinates and prediction cutoff; a forecast retrieved now is not the historical forecast.",
            group="open-meteo", role="CORROBORATING",
        ),
        candidate(
            "uk-met-office", "UK Met Office", "https://www.metoffice.gov.uk/", "OFFICIAL",
            ["weather", "historical_weather"], ["weather_observations", "forecast"],
            competition="ALL", season="ALL", historical="VARIES", cost="FREE",
            limitations="Coverage varies by location; verify station proximity.",
            group="met-office",
        ),
        candidate(
            "kaggle", "Kaggle datasets", "https://www.kaggle.com/datasets", "DATASET",
            ["datasets", "historical", "statistics"], ["dataset_specific"],
            competition="VARIES", season="VARIES", historical="VARIES",
            access="DOWNLOADABLE_DATASET", cost="FREEMIUM",
            limitations="Dataset-specific provenance, licence and dates must be checked.",
            group="kaggle",
        ),
        candidate(
            "zenodo", "Zenodo", "https://zenodo.org/", "DATASET",
            ["research_datasets", "historical"], ["dataset_specific", "research_methodology"],
            competition="VARIES", season="VARIES", historical="VARIES",
            access="DOWNLOADABLE_DATASET", cost="FREE",
            limitations="Inspect the original research methodology and licence.",
            group="zenodo",
        ),
        candidate(
            "github-public-repos", "GitHub public repositories", "https://github.com/", "DATASET",
            ["datasets", "identity", "venues"], ["dataset_specific", "team_mappings", "stadium_records"],
            competition="VARIES", season="VARIES", historical="VARIES",
            access="DOWNLOADABLE_DATASET", cost="FREE",
            limitations="Repository quality and update frequency vary; verify provenance.",
            group="github",
        ),
        candidate(
            "european-football-statistics", "European Football Statistics",
            "https://www.european-football-statistics.co.uk/", "DATASET",
            ["historical", "competitions", "clubs"],
            ["historical_results", "competition_records", "club_records"],
            competition="MULTIPLE", season="HISTORICAL", historical="VARIES", cost="FREE",
            limitations="Historical coverage and field definitions vary.",
            group="european-football-statistics",
        ),
        candidate(
            "soccerway", "Soccerway", "https://int.soccerway.com/", "MEDIA",
            ["fixtures", "results", "squads", "competitions"],
            ["fixtures", "results", "squads", "standings"],
            competition="MULTIPLE", season="VARIES", historical="VARIES", cost="FREEMIUM",
            limitations="Aggregator; verify identities and shared upstream lineage.",
            group="soccerway",
        ),
        candidate(
            "fifa", "FIFA", "https://www.fifa.com/", "OFFICIAL",
            ["international", "players", "teams", "competitions"],
            ["international_results", "player_records", "team_records"],
            competition="FIFA", season="VARIES", historical="VARIES", cost="FREE",
            limitations="Primarily FIFA competitions; not a general club source.",
            group="fifa", role="PRIMARY",
        ),
    ]


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = existing_rows() + control_only_rows() + candidate_rows()
    if len({row["source_id"] for row in rows}) != len(rows):
        raise SystemExit("duplicate source_id in registry")
    write_csv(OUT / "ANDE_SOURCE_REGISTRY.csv", rows)

    qualifications = []
    control_only = {"espn", "pitchapi", "cornerflick"}
    for row in rows:
        qualified = row["qualification_status"] == "QUALIFIED"
        if qualified:
            reason = "Host is on the current evidence allowlist and source is registered in config/evidence_sources.json."
            reviewer = "config/evidence_sources.json"
        elif row["source_id"] in control_only:
            reason = "Registered in config/source_controls.json; approved provider use but not on the public evidence allowlist."
            reviewer = "config/source_controls.json"
        elif row["source_origin"] == "EXISTING":
            reason = "Registered in config/evidence_sources.json; host is not on the current evidence allowlist."
            reviewer = "config/evidence_sources.json"
        else:
            reason = "Catalogue candidate; availability, coverage and evidence role not qualified."
            reviewer = "registry-catalogue"
        qualifications.append({
            "source_id": row["source_id"],
            "qualification_status": row["qualification_status"],
            "qualified_perimeters": row["supported_perimeters"] if qualified else "",
            "qualified_metrics": row["supported_metrics"] if qualified else "",
            "decision_reason": reason,
            "limitations": row["known_limitations"],
            "qualified_at": "",
            "reviewer": reviewer,
        })
    write_csv(OUT / "ANDE_SOURCE_QUALIFICATION.csv", qualifications)

    aggregators = {"sofascore", "fotmob", "whoscored", "soccerway"}
    independent = {"openstreetmap", "geonames", "iana-tz", "open-meteo", "timeanddate"}
    independence = []
    for row in rows:
        source_id = row["source_id"]
        if source_id == "premierleague-official":
            status, upstream, relationship = "CONFIRMED_SHARED_UPSTREAM", "premierleague", "same_organisation"
            notes = "Same organisation as the Premier League website."
        elif source_id in {"statsbomb-open-data", "statsbomb-articles"}:
            status, upstream, relationship = "CONFIRMED_SHARED_UPSTREAM", "statsbomb", "same_organisation"
            notes = "StatsBomb data and articles share one organisation."
        elif source_id in aggregators:
            status, upstream, relationship = (
                "PROBABLE_SHARED_UPSTREAM", "UNKNOWN_COMMERCIAL_EVENT_PROVIDER",
                "republished_or_shared_upstream",
            )
            notes = "Commercial event-data lineage is not established; do not count as independent corroboration."
        elif source_id in independent:
            status, upstream, relationship = "INDEPENDENT", "", "none_established"
            notes = "Geographic/time infrastructure independent of football event data."
        elif row["source_origin"] == "EXISTING" and row["source_type"] in {
            "COMPETITION", "CLUB", "FEDERATION",
        }:
            status, upstream, relationship = "ASSUMED_INDEPENDENT", "", "none_established"
            notes = "Official organisation source; independent of other registered groups unless stated."
        else:
            status, upstream, relationship = "UNKNOWN", "", "none_established"
            notes = "Lineage not established; do not assume independence."
        independence.append({
            "source_id": source_id,
            "independence_group": row["independence_group"],
            "independence_status": status,
            "upstream_source": upstream,
            "relationship": relationship,
            "notes": notes,
            "last_checked_at": "2026-12-20" if row["source_origin"] == "EXISTING" else "",
        })
    write_csv(OUT / "ANDE_SOURCE_INDEPENDENCE.csv", independence)

    coverage = []
    for row in rows:
        coverage.append({
            "source_id": row["source_id"],
            "competition_id": "ALL",
            "season_id": "ALL",
            "perimeter": row["supported_perimeters"].split(";")[0],
            "metric": row["supported_metrics"].split(";")[0],
            "coverage_status": "NOT_ASSESSED",
            "coverage_notes": "Bootstrap entry; coverage not assessed.",
            "last_checked_at": "2026-12-20" if row["source_origin"] == "EXISTING" else "",
        })
    coverage.extend([
        {"source_id": "openfootball", "competition_id": "esp-laliga", "season_id": "2026-27",
         "perimeter": "fixtures", "metric": "fixture_id;home_team_id;away_team_id;kickoff_date",
         "coverage_status": "PARTIAL",
         "coverage_notes": "MD1 fixture identity used in ANDE-ES-LALIGA-2026-27-MD1; venue and timezone unresolved.",
         "last_checked_at": "2026-12-19"},
        {"source_id": "openfootball", "competition_id": "esp-laliga", "season_id": "2026-27",
         "perimeter": "results", "metric": "home_score;away_score",
         "coverage_status": "PARTIAL",
         "coverage_notes": "MD1 full-time scores used in the same batch.",
         "last_checked_at": "2026-12-19"},
        {"source_id": "laliga", "competition_id": "esp-laliga", "season_id": "2026-27",
         "perimeter": "venues", "metric": "venue_id;venue_name;venue_classification",
         "coverage_status": "NOT_ASSESSED",
         "coverage_notes": "Simulated season; official venue assignments not published in the reviewed sources.",
         "last_checked_at": "2026-12-20"},
        {"source_id": "laliga", "competition_id": "esp-laliga", "season_id": "2026-27",
         "perimeter": "kickoff", "metric": "kickoff_timezone",
         "coverage_status": "NOT_ASSESSED",
         "coverage_notes": "No offset-bearing published source found for the simulated season.",
         "last_checked_at": "2026-12-20"},
        {"source_id": "premierleague", "competition_id": "eng-premier-league", "season_id": "2026-27",
         "perimeter": "fixtures", "metric": "fixture_id;kickoff_utc;venue",
         "coverage_status": "NOT_ASSESSED",
         "coverage_notes": "Coverage not assessed in this registry PR.",
         "last_checked_at": "2026-12-20"},
        {"source_id": "fbref", "competition_id": "eng-premier-league", "season_id": "2026-27",
         "perimeter": "statistics", "metric": "possession;shots",
         "coverage_status": "NOT_ASSESSED",
         "coverage_notes": "Candidate statistical source; coverage not tested.",
         "last_checked_at": "2026-12-20"},
        {"source_id": "statsbomb-open-data", "competition_id": "ALL", "season_id": "ALL",
         "perimeter": "events", "metric": "events;shots;passes",
         "coverage_status": "NOT_ASSESSED",
         "coverage_notes": "Selected competitions and seasons only.",
         "last_checked_at": "2026-12-20"},
        {"source_id": "open-meteo", "competition_id": "ALL", "season_id": "ALL",
         "perimeter": "weather", "metric": "temperature;precipitation;wind",
         "coverage_status": "NOT_ASSESSED",
         "coverage_notes": "Tie to stadium coordinates and prediction cutoff.",
         "last_checked_at": "2026-12-20"},
    ])
    coverage_by_key = {}
    for row in coverage:
        key = (row["source_id"], row["competition_id"], row["season_id"], row["perimeter"])
        coverage_by_key[key] = row
    coverage = list(coverage_by_key.values())
    write_csv(OUT / "ANDE_SOURCE_COVERAGE.csv", coverage)
    gaps = [
        {"gap_id": "GAP-001", "competition_id": "esp-laliga", "season_id": "2026-27",
         "perimeter": "venues", "field_name": "venue_classification",
         "reason": "Simulated season; official venue assignments are not published in the reviewed sources.",
         "impact": "Venue readiness and venue-dependent features cannot be verified.",
         "status": "OPEN",
         "next_action": "Leave unresolved; do not infer from a club home-ground registry.",
         "last_updated": "2026-12-20"},
        {"gap_id": "GAP-002", "competition_id": "esp-laliga", "season_id": "2026-27",
         "perimeter": "kickoff", "field_name": "kickoff_timezone",
         "reason": "No offset-bearing published source found for the simulated season.",
         "impact": "Kickoff UTC cannot be established.",
         "status": "OPEN",
         "next_action": "Keep timezone unresolved; venue classification does not establish it.",
         "last_updated": "2026-12-20"},
        {"gap_id": "GAP-003", "competition_id": "eng-premier-league", "season_id": "2026-27",
         "perimeter": "tactics", "field_name": "tactical_profiles",
         "reason": "No qualified tactical source covers every team and match.",
         "impact": "Advanced tactical readiness remains incomplete.",
         "status": "OPEN",
         "next_action": "Use specialist sources as research leads; label analytical observations.",
         "last_updated": "2026-12-20"},
        {"gap_id": "GAP-004", "competition_id": "ALL", "season_id": "ALL",
         "perimeter": "availability", "field_name": "availability_status",
         "reason": "Club and press-conference coverage varies and publication timestamps are required.",
         "impact": "Seven-day-cutoff availability features may be incomplete.",
         "status": "OPEN",
         "next_action": "Record publication timestamps; never use post-cutoff lineups.",
         "last_updated": "2026-12-20"},
        {"gap_id": "GAP-005", "competition_id": "ALL", "season_id": "ALL",
         "perimeter": "statistics", "field_name": "possession",
         "reason": "Several statistical sites may share upstream event-data providers.",
         "impact": "Two sources may not be independent corroboration.",
         "status": "OPEN",
         "next_action": "Record source_independence_group; require a second lineage before treating a value as verified.",
         "last_updated": "2026-12-20"},
        {"gap_id": "GAP-006", "competition_id": "ALL", "season_id": "ALL",
         "perimeter": "weather", "field_name": "weather_context",
         "reason": "A forecast retrieved today is not the forecast available at a historical cutoff.",
         "impact": "Weather features can leak future information.",
         "status": "OPEN",
         "next_action": "Tie weather to stadium coordinates and the prediction cutoff.",
         "last_updated": "2026-12-20"},
    ]
    write_csv(OUT / "ANDE_SOURCE_GAPS.csv", gaps)

    print(
        f"registry={len(rows)} coverage={len(coverage)} "
        f"qualification={len(qualifications)} independence={len(independence)} gaps={len(gaps)}"
    )


if __name__ == "__main__":
    main()
