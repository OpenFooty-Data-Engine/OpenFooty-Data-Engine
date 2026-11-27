"""Build a conservative API Ninjas team-identity candidate queue offline.

This utility compares provider-native team names with the existing
season-scoped official-event alias register. It never creates canonical IDs,
uses fuzzy matching, or promotes identities.
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import Any

API_LEAGUE_TO_COMPETITION = {
    "epl": "Premier League",
    "bundesliga": "Bundesliga",
    "bundesliga2": "2. Bundesliga",
    "championship": "Championship",
    "eredivisie": "Eredivisie",
    "laliga": "La Liga",
    "laliga2": "Segunda División",
    "ligue1": "Ligue 1",
    "primeiraliga": "Primeira Liga",
    "saudiproleague": "Saudi Pro League",
    "scottishpremiership": "Premiership",
    "seriea": "Serie A",
    "serieb": "Serie B",
    "superlig": "Süper Lig",
}


def normalize_name(value: object) -> str:
    """Normalize text for exact comparison without mutating source values."""
    text = unicodedata.normalize("NFKD", str(value or "")).casefold()
    chars = []
    for char in text:
        if unicodedata.combining(char):
            continue
        chars.append(char if char.isalnum() else " ")
    return " ".join("".join(chars).split())


def _official_sides(label: object) -> tuple[str, str] | None:
    if not isinstance(label, str):
        return None
    parts = re.split(r"\\s+v(?:s\\.?)?\\s+", label.strip(), maxsplit=1, flags=re.I)
    if len(parts) != 2 or not all(part.strip() for part in parts):
        return None
    return parts[0].strip(), parts[1].strip()


def _build_alias_index(alias_register: dict[str, Any]) -> dict[str, dict[str, list[dict[str, Any]]]]:
    index: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for event in alias_register.get("verified_events", []):
        competition = str(event.get("target_competition") or "").strip()
        sides = _official_sides(event.get("official_fixture_label"))
        if not competition or not sides:
            continue
        for observation in event.get("provider_observations", []):
            for side, official_name in zip(("home", "away"), sides, strict=True):
                provider_name = str(observation.get(f"{side}_team") or "").strip()
                if not provider_name:
                    continue
                index[competition][normalize_name(provider_name)].append({
                    "official_team_name": official_name,
                    "official_fixture_label": event.get("official_fixture_label"),
                    "kickoff_utc": event.get("kickoff_utc"),
                    "provider": observation.get("provider"),
                    "provider_team_id": observation.get(f"{side}_team_id"),
                    "official_evidence": event.get("official_evidence", {}),
                })
    return index


def build_team_identity_queue(
    trial_artifact: dict[str, Any],
    alias_register: dict[str, Any],
) -> dict[str, Any]:
    """Return evidence-linked candidates; no identity is automatically resolved."""
    observations = trial_artifact.get("api_ninjas", {}).get("observations")
    if not isinstance(observations, list):
        raise ValueError("API Ninjas observations must be a list")

    teams: dict[str, dict[str, Any]] = {}
    for row in observations:
        league = str(row.get("league") or "").strip()
        for side in ("home", "away"):
            team_id = str(row.get(f"{side}_team_id") or "").strip()
            team_name = str(row.get(f"{side}_team") or "").strip()
            if not team_id:
                continue
            entry = teams.setdefault(team_id, {
                "provider_team_id": team_id,
                "observed_names": set(),
                "competition_codes": set(),
                "observation_count": 0,
                "sample_fixture_ids": set(),
            })
            if team_name:
                entry["observed_names"].add(team_name)
            if league:
                entry["competition_codes"].add(league)
            entry["observation_count"] += 1
            fixture_id = str(row.get("game_id") or "").strip()
            if fixture_id:
                entry["sample_fixture_ids"].add(fixture_id)

    alias_index = _build_alias_index(alias_register)
    queue = []
    counts = {
        "provider_id_name_conflicts": 0,
        "single_official_name_candidates": 0,
        "ambiguous_official_name_candidates": 0,
        "no_exact_official_name_candidate": 0,
        "competition_not_in_alias_register": 0,
    }

    for team_id in sorted(teams):
        item = teams[team_id]
        names = sorted(item["observed_names"])
        competitions = sorted(item["competition_codes"])
        candidates: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for league in competitions:
            competition = API_LEAGUE_TO_COMPETITION.get(league)
            if not competition:
                continue
            for name in names:
                candidates_for_name = alias_index.get(competition, {}).get(
                    normalize_name(name), []
                )
                for evidence in candidates_for_name:
                    candidates[evidence["official_team_name"]].append({
                        **evidence,
                        "target_competition": competition,
                        "api_ninjas_observed_name": name,
                    })

        unique_candidates = sorted(candidates)
        if len(names) > 1:
            status = "provider_id_name_conflict"
            counts["provider_id_name_conflicts"] += 1
        elif len(unique_candidates) == 1:
            status = "single_official_name_candidate_manual_review"
            counts["single_official_name_candidates"] += 1
        elif len(unique_candidates) > 1:
            status = "ambiguous_official_name_candidates"
            counts["ambiguous_official_name_candidates"] += 1
        else:
            known_competitions = [
                league for league in competitions
                if league in API_LEAGUE_TO_COMPETITION
            ]
            if not known_competitions:
                status = "competition_not_in_alias_register"
                counts["competition_not_in_alias_register"] += 1
            else:
                status = "no_exact_official_name_candidate"
                counts["no_exact_official_name_candidate"] += 1

        item_out = {
            "provider_team_id": team_id,
            "provider_names": names,
            "competition_codes": competitions,
            "observation_count": item["observation_count"],
            "sample_fixture_ids": sorted(item["sample_fixture_ids"]),
            "candidate_official_team_names": unique_candidates,
            "candidate_evidence": [
                evidence
                for candidate in unique_candidates
                for evidence in candidates[candidate]
            ],
            "resolution_status": status,
            "canonical_team_id": None,
            "automatic_promotion": False,
        }
        queue.append(item_out)

    return {
        "schema_version": 1,
        "report_id": "api_ninjas_team_identity_candidate_queue",
        "generated_at_utc": trial_artifact.get("generated_at_utc"),
        "target_season": alias_register.get("target_season"),
        "input_observation_count": len(observations),
        "unique_provider_team_id_count": len(queue),
        "summary": counts,
        "automatic_identity_promotions": 0,
        "canonical_team_ids_assigned": 0,
        "items": queue,
        "limitations": [
            "Exact name matches are candidate evidence only, not canonical identity resolution.",
            "Candidate names are scoped to the competition and season in the alias register.",
            "Provider-native team IDs and names are preserved unchanged.",
            "No fuzzy matching, canonical ID assignment, fixture ingestion, or prediction activation occurs.",
            "A team absent from the bounded alias register is unverified, not a mismatch.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trial-artifact", type=Path, required=True)
    parser.add_argument("--alias-register", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    trial = json.loads(args.trial_artifact.read_text(encoding="utf-8"))
    aliases = json.loads(args.alias_register.read_text(encoding="utf-8"))
    report = build_team_identity_queue(trial, aliases)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\\n",
        encoding="utf-8",
    )
    print(json.dumps(report["summary"], sort_keys=True))


if __name__ == "__main__":
    main()
