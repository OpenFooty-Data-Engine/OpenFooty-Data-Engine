"""Competition-roster validation for quarantined provider observations.

References are season-scoped and independently maintained. A roster match is
only an identity-membership check; it does not validate fixtures, kickoffs,
scores, or grant prediction readiness.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import Counter
from typing import Any

LALIGA_2026_REFERENCE_ID = "laliga-ea-sports-2026-27-official-clubs"
LALIGA_2026_REFERENCE_URL = "https://www.laliga.com/en-US/laliga-easports/clubs"

# Names transcribed from the official 2026/27 LALIGA EA SPORTS club register.
# Keep this list season-scoped; do not silently carry it into another season.
LALIGA_2026_TEAMS = (
    "Athletic Club",
    "Atlético de Madrid",
    "CA Osasuna",
    "Celta",
    "Deportivo Alavés",
    "Elche CF",
    "FC Barcelona",
    "Getafe CF",
    "Levante UD",
    "Málaga CF",
    "R. Racing Club",
    "Rayo Vallecano",
    "RC Deportivo",
    "RCD Espanyol de Barcelona",
    "Real Betis",
    "Real Madrid",
    "Real Sociedad",
    "Sevilla FC",
    "Valencia CF",
    "Villarreal CF",
)

# Explicit common-name variants only. Do not use fuzzy matching for identity.
LALIGA_2026_ALIASES = {
    "Alaves": "Deportivo Alavés",
    "D. Alaves": "Deportivo Alavés",
    "Deportivo Alaves": "Deportivo Alavés",
    "Atletico Madrid": "Atlético de Madrid",
    "Athletic Bilbao": "Athletic Club",
    "Barcelona": "FC Barcelona",
    "Celta Vigo": "Celta",
    "Celta de Vigo": "Celta",
    "RC Celta de Vigo": "Celta",
    "Deportivo La Coruna": "RC Deportivo",
    "Deportivo de La Coruna": "RC Deportivo",
    "Deportivo La Coruña": "RC Deportivo",
    "Deportivo A Coruña": "RC Deportivo",
    "Espanyol": "RCD Espanyol de Barcelona",
    "Espanyol Barcelona": "RCD Espanyol de Barcelona",
    "RCD Espanyol": "RCD Espanyol de Barcelona",
    "Malaga": "Málaga CF",
    "FC Malaga": "Málaga CF",
    "Racing Santander": "R. Racing Club",
    "Racing de Santander": "R. Racing Club",
    "Real Racing Club de Santander": "R. Racing Club",
    "Real Racing Club": "R. Racing Club",
    "Real Betis Balompie": "Real Betis",
    "Real Betis Balompié": "Real Betis",
    "Sevilla": "Sevilla FC",
    "FC Sevilla": "Sevilla FC",
    "Valencia": "Valencia CF",
    "FC Valencia": "Valencia CF",
    "Villarreal": "Villarreal CF",
    "FC Villareal": "Villarreal CF",
    "Levante": "Levante UD",
    "Getafe": "Getafe CF",
    "FC Getafe": "Getafe CF",
    "Osasuna": "CA Osasuna",
    "Elche": "Elche CF",
}


PREMIER_LEAGUE_2026_REFERENCE_ID = "premier-league-2026-27-official-clubs"
PREMIER_LEAGUE_2026_REFERENCE_URL = "https://www.premierleague.com/en/news/4365156"
PREMIER_LEAGUE_2026_TEAMS = (
    "AFC Bournemouth", "Arsenal", "Aston Villa", "Brentford",
    "Brighton & Hove Albion", "Chelsea", "Coventry City", "Crystal Palace",
    "Everton", "Fulham", "Hull City", "Ipswich Town", "Leeds United",
    "Liverpool", "Manchester City", "Manchester United", "Newcastle United",
    "Nottingham Forest", "Sunderland", "Tottenham Hotspur",
)
PREMIER_LEAGUE_2026_ALIASES = {
    "Bournemouth": "AFC Bournemouth",
    "Brighton": "Brighton & Hove Albion",
    "Man City": "Manchester City",
    "Man United": "Manchester United",
    "Manchester Utd": "Manchester United",
    "Nott'm Forest": "Nottingham Forest",
    "Notts Forest": "Nottingham Forest",
    "Spurs": "Tottenham Hotspur",
    # Exact provider-native 2026/27 names observed in the retained OpenLigaDB
    # catalogue; these map to the official season register, not fuzzy matches.
    "Brentford F.C.": "Brentford",
    "Chelsea FC": "Chelsea",
    "Crystal Palace FC": "Crystal Palace",
    "Everton FC": "Everton",
    "FC Arsenal": "Arsenal",
    "FC Liverpool": "Liverpool",
    "Fulham FC": "Fulham",
    "Manchester United FC": "Manchester United",
    "Newcastle United FC": "Newcastle United",
    "Tottenham Hotspur FC": "Tottenham Hotspur",
}

BUNDESLIGA_2026_REFERENCE_ID = "bundesliga-2026-27-official-clubs"
BUNDESLIGA_2026_REFERENCE_URL = "https://www.bundesliga.com/en/bundesliga/clubs"
BUNDESLIGA_2026_TEAMS = (
    "FC Bayern München", "Borussia Dortmund", "RB Leipzig", "VfB Stuttgart",
    "TSG Hoffenheim", "Bayer 04 Leverkusen", "Sport-Club Freiburg",
    "Eintracht Frankfurt", "FC Augsburg", "1. FSV Mainz 05",
    "1. FC Union Berlin", "Borussia Mönchengladbach", "Hamburger SV",
    "1. FC Köln", "SV Werder Bremen", "FC Schalke 04", "SV Elversberg",
    "SC Paderborn 07",
)
BUNDESLIGA_2026_ALIASES = {
    "Bayern": "FC Bayern München",
    "Bayern Munich": "FC Bayern München",
    "FC Bayern": "FC Bayern München",
    "Dortmund": "Borussia Dortmund",
    "Leipzig": "RB Leipzig",
    "Stuttgart": "VfB Stuttgart",
    "Hoffenheim": "TSG Hoffenheim",
    "Bayer Leverkusen": "Bayer 04 Leverkusen",
    "Leverkusen": "Bayer 04 Leverkusen",
    "Freiburg": "Sport-Club Freiburg",
    "SC Freiburg": "Sport-Club Freiburg",
    "Mainz": "1. FSV Mainz 05",
    "Mainz 05": "1. FSV Mainz 05",
    "Union Berlin": "1. FC Union Berlin",
    "Gladbach": "Borussia Mönchengladbach",
    "M'gladbach": "Borussia Mönchengladbach",
    "Hamburg": "Hamburger SV",
    "Cologne": "1. FC Köln",
    "Köln": "1. FC Köln",
    "Werder Bremen": "SV Werder Bremen",
    "Schalke": "FC Schalke 04",
    "Schalke 04": "FC Schalke 04",
    "Elversberg": "SV Elversberg",
    "SV 07 Elversberg": "SV Elversberg",
    "Paderborn": "SC Paderborn 07",
    "Augsburg": "FC Augsburg",
    "Frankfurt": "Eintracht Frankfurt",
}

# The adapter audits only these season-specific competitions. Official roster
# references were transcribed manually; the collector never crawls league sites.
COMPETITION_ROSTERS = {
    "la1": {
        "expected_teams": LALIGA_2026_TEAMS,
        "aliases": LALIGA_2026_ALIASES,
        "reference_id": LALIGA_2026_REFERENCE_ID,
        "reference_url": LALIGA_2026_REFERENCE_URL,
    },
    "pl": {
        "expected_teams": PREMIER_LEAGUE_2026_TEAMS,
        "aliases": PREMIER_LEAGUE_2026_ALIASES,
        "reference_id": PREMIER_LEAGUE_2026_REFERENCE_ID,
        "reference_url": PREMIER_LEAGUE_2026_REFERENCE_URL,
    },
    "bl1": {
        "expected_teams": BUNDESLIGA_2026_TEAMS,
        "aliases": BUNDESLIGA_2026_ALIASES,
        "reference_id": BUNDESLIGA_2026_REFERENCE_ID,
        "reference_url": BUNDESLIGA_2026_REFERENCE_URL,
    },
}


def normalize_team_name(value: object) -> str:
    """Normalize accents, case and punctuation without guessing identities."""
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = text.casefold()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def _canonical_name(value: object, aliases: dict[str, str]) -> str:
    normalized = normalize_team_name(value)
    alias_map = {
        normalize_team_name(alias): normalize_team_name(canonical)
        for alias, canonical in aliases.items()
    }
    return alias_map.get(normalized, normalized)


def audit_competition_roster(
    observations: list[dict[str, str]],
    *,
    expected_teams: tuple[str, ...] = LALIGA_2026_TEAMS,
    aliases: dict[str, str] | None = None,
    reference_id: str = LALIGA_2026_REFERENCE_ID,
    reference_url: str = LALIGA_2026_REFERENCE_URL,
) -> tuple[dict[str, Any], list[dict[str, str]]]:
    """Compare one provider competition-season roster to its independent register.

    All source observations are retained. Each fixture is classified by its
    own participants: in-roster fixtures remain ROSTER_MATCH even when the
    competition-wide roster is incomplete. The aggregate mismatch is reported
    separately as data-quality metadata, not as a permission gate.
    """
    aliases = aliases if aliases is not None else LALIGA_2026_ALIASES
    expected_by_name = {
        _canonical_name(team, aliases): team for team in expected_teams
    }
    observed_by_name: dict[str, str] = {}
    appearances: Counter[str] = Counter()

    for row in observations:
        for field in ("team1_name", "team2_name"):
            raw_name = row.get(field, "")
            if raw_name:
                canonical = _canonical_name(raw_name, aliases)
                observed_by_name.setdefault(canonical, raw_name)
                appearances[canonical] += 1

    expected_names = set(expected_by_name)
    observed_names = set(observed_by_name)
    missing = sorted(expected_by_name[name] for name in expected_names - observed_names)
    unexpected = sorted(observed_by_name[name] for name in observed_names - expected_names)
    roster_matches = not missing and not unexpected

    audit_rows: list[dict[str, str]] = []
    affected_ids: list[str] = []
    unexpected_appearance_counts: Counter[str] = Counter()

    for row in observations:
        participants = []
        for field in ("team1_name", "team2_name"):
            raw_name = row.get(field, "")
            canonical = _canonical_name(raw_name, aliases)
            if raw_name and canonical not in expected_names:
                participants.append(raw_name)
                unexpected_appearance_counts[raw_name] += 1

        missing_participants = [
            field
            for field in ("team1_name", "team2_name")
            if not str(row.get(field) or "").strip()
        ]
        if participants:
            status = "OUT_OF_ROSTER_TEAM"
            affected_ids.append(str(row.get("match_id", "")))
            issues = [f"out_of_roster_team:{name}" for name in participants]
        elif missing_participants:
            status = "IDENTITY_INCOMPLETE"
            issues = [f"missing_participant:{field}" for field in missing_participants]
        else:
            status = "ROSTER_MATCH"
            issues = []

        audit_record = {
            "source_id": row.get("source_id", "openligadb"),
            "league_shortcut": row.get("league_shortcut", ""),
            "league_season": row.get("league_season", ""),
            "match_id": row.get("match_id", ""),
            "team1_id": row.get("team1_id", ""),
            "team1_name": row.get("team1_name", ""),
            "team2_id": row.get("team2_id", ""),
            "team2_name": row.get("team2_name", ""),
            "roster_status": status,
            "roster_issues_json": json.dumps(issues, ensure_ascii=False, sort_keys=True),
            "reference_id": reference_id,
            "reference_url": reference_url,
            "source_url": row.get("source_url", ""),
            "retrieved_at_utc": row.get("retrieved_at_utc", ""),
            "parser_version": "roster-audit-1",
            "source_record_id": row.get("source_record_id") or row.get("match_id", ""),
        }
        stable = json.dumps(audit_record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        audit_record["record_hash"] = hashlib.sha256(stable.encode("utf-8")).hexdigest()
        audit_rows.append(audit_record)

    first = observations[0] if observations else {}
    summary = {
        "source_id": first.get("source_id", "openligadb"),
        "league_shortcut": first.get("league_shortcut", "la1"),
        "league_season": first.get("league_season", "2026"),
        "reference_id": reference_id,
        "reference_url": reference_url,
        "status": "PASS" if roster_matches and observations else "ROSTER_MISMATCH" if observations else "NOT_AUDITED",
        "fixture_count": len(observations),
        "expected_team_count": len(expected_names),
        "observed_team_count": len(observed_names),
        "missing_expected_teams": missing,
        "unexpected_teams": unexpected,
        "unexpected_team_appearance_counts": dict(sorted(unexpected_appearance_counts.items())),
        "roster_match_fixture_count": sum(
            row["roster_status"] == "ROSTER_MATCH" for row in audit_rows
        ),
        "out_of_roster_fixture_count": len(affected_ids),
        "identity_incomplete_fixture_count": sum(
            row["roster_status"] == "IDENTITY_INCOMPLETE" for row in audit_rows
        ),
        "fixture_count_with_identity_issues": sum(
            row["roster_status"] != "ROSTER_MATCH" for row in audit_rows
        ),
        "out_of_roster_fixture_ids": affected_ids,
        "roster_matches": roster_matches,
    }
    return summary, audit_rows
