from __future__ import annotations

import csv
import difflib
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REEP_V0_COMMIT = "0ec59faa5d81615b7a8200ae6121023a3bc14ce3"
REEP_V0_DATA_VERSION = "2026.25"
REEP_V0_GENERATED_AT = "2026-06-21T08:36:25.920481+00:00"
REEP_V0_BASE_URL = f"https://raw.githubusercontent.com/withqwerty/reep/{REEP_V0_COMMIT}/data/"
REEP_V0_FILES = {
    "teams.csv": {"size": 4142417, "blob_sha1": "d4c17d1a71c5854546917ffe732a9963239c100b"},
    "names.csv": {"size": 1577542, "blob_sha1": "1c65104196bba7e83af440b7c396dcccdfc71d51"},
    "competitions.csv": {"size": 14029, "blob_sha1": "afd91f3017cc6c1ee452b381e6eaf753edd7551d"},
    "seasons.csv": {"size": 61002, "blob_sha1": "9f87ddd7c5b2203270256527a2e52d36ed3a0044"},
    "meta.json": {"size": 323, "blob_sha1": "8969e4b51fb7df06618a74fcc1651011754dd1f5"},
}
COMPETITION_TARGETS = {
    "eng-pl": {"names": ["Premier League"], "country": "England"},
    "eng-championship": {"names": ["Championship", "EFL Championship"], "country": "England"},
    "es-laliga": {"names": ["La Liga", "Primera División"], "country": "Spain"},
    "de-bundesliga": {"names": ["Bundesliga"], "country": "Germany"},
    "fr-ligue-1": {"names": ["Ligue 1"], "country": "France"},
    "it-serie-a": {"names": ["Serie A"], "country": "Italy"},
    "nl-eredivisie": {"names": ["Eredivisie"], "country": "Netherlands"},
    "pt-primeira-liga": {"names": ["Primeira Liga", "Liga Portugal"], "country": "Portugal"},
}
# Complete provider-ID namespace set from the pinned Reep v0 teams.csv header.
# Wikidata is emitted separately as wikidata_qid, not duplicated as a provider ID.
PROVIDER_FIELDS = (
    "key_transfermarkt", "key_fbref", "key_soccerway", "key_opta", "key_kicker",
    "key_flashscore", "key_sofascore", "key_soccerbase", "key_uefa",
    "key_footballdatabase_eu", "key_worldfootball", "key_espn", "key_playmakerstats",
    "key_clubelo", "key_sportmonks", "key_api_football", "key_sofifa", "key_fotmob",
    "key_thesportsdb", "key_understat", "key_opta_numeric", "key_capology",
)


def normalize_name(value: str | None) -> str:
    if not value:
        return ""
    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = text.casefold().replace("&", " and ")
    text = re.sub(r"[^a-z0-9]+", " ", text).strip()
    tokens = [token for token in text.split() if token not in {"fc", "afc", "cf", "sc", "cfc"}]
    return " ".join(tokens)


def git_blob_sha1(path: Path) -> str:
    payload = path.read_bytes()
    header = f"blob {len(payload)}\0".encode("ascii")
    return hashlib.sha1(header + payload).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_snapshot_files(directory: Path) -> dict[str, Any]:
    manifest: dict[str, Any] = {}
    for filename, expected in REEP_V0_FILES.items():
        path = directory / filename
        if not path.is_file():
            raise FileNotFoundError(f"Missing Reep v0 file: {filename}")
        size = path.stat().st_size
        if size != expected["size"]:
            raise ValueError(f"{filename} size mismatch: expected {expected['size']}, got {size}")
        actual_blob = git_blob_sha1(path)
        if actual_blob != expected["blob_sha1"]:
            raise ValueError(f"{filename} Git blob SHA-1 mismatch: expected {expected['blob_sha1']}, got {actual_blob}")
        manifest[filename] = {
            "size_bytes": size,
            "git_blob_sha1": actual_blob,
            "sha256": sha256_file(path),
            "url": REEP_V0_BASE_URL + filename,
        }
    meta = json.loads((directory / "meta.json").read_text(encoding="utf-8"))
    if meta.get("data_version") != REEP_V0_DATA_VERSION:
        raise ValueError(f"Unexpected Reep v0 data version: {meta.get('data_version')}")
    if meta.get("generated_at") != REEP_V0_GENERATED_AT:
        raise ValueError(f"Unexpected Reep v0 generation time: {meta.get('generated_at')}")
    return {"files": manifest, "meta": meta}


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _country_match(target: str | None, actual: str | None) -> str:
    if not target or not actual:
        return "NOT_CHECKED"
    if normalize_name(target) == normalize_name(actual):
        return "EXACT"
    if target == "England" and actual in {"United Kingdom", "Wales", "Scotland"}:
        return "UK_REGION_REVIEW"
    return "MISMATCH"


def _provider_ids(team: dict[str, str]) -> dict[str, str]:
    return {field: team[field] for field in PROVIDER_FIELDS if team.get(field)}


def _team_match(team: dict[str, str], methods: list[dict[str, str]]) -> dict[str, Any]:
    return {
        "wikidata_qid": team.get("key_wikidata") or None,
        "team_name": team.get("name") or None,
        "country": team.get("country") or None,
        "founded": team.get("founded") or None,
        "stadium": team.get("stadium") or None,
        "provider_ids": _provider_ids(team),
        "match_methods": methods,
    }


def _competition_crosswalk(competition_rows: list[dict[str, str]]) -> dict[str, Any]:
    index: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in competition_rows:
        index[normalize_name(row.get("name"))].append(row)
    results: dict[str, Any] = {}
    for competition_id, target in COMPETITION_TARGETS.items():
        matches: list[dict[str, Any]] = []
        for name in target["names"]:
            for row in index.get(normalize_name(name), []):
                matches.append({
                    "reep_v0_competition_id": row.get("reep_id") or None,
                    "wikidata_qid": row.get("key_wikidata") or None,
                    "name": row.get("name") or None,
                    "country": row.get("country") or None,
                    "country_match": _country_match(target["country"], row.get("country")),
                    "provider_ids": {key: value for key, value in row.items() if key.startswith("key_") and value},
                })
        results[competition_id] = {
            "target_names": target["names"],
            "target_country": target["country"],
            "candidate_matches": matches,
            "status": "CANDIDATE_MATCH_REVIEW" if matches else "NO_EXACT_REEP_V0_COMPETITION_MATCH",
        }
    return results


def _season_crosswalk(season_rows: list[dict[str, str]], candidate_payload: dict[str, Any], competition_matches: dict[str, Any]) -> dict[str, Any]:
    results: dict[str, Any] = {}
    for season_id in sorted({row.get("season_id") for row in candidate_payload.get("rows", []) if row.get("season_id")}):
        competition_id, _, target_name = season_id.partition(":")
        competition_ids = {
            match.get("reep_v0_competition_id")
            for match in competition_matches.get(competition_id, {}).get("candidate_matches", [])
            if match.get("reep_v0_competition_id")
        }
        target_digits = re.sub(r"\\D", "", target_name)
        matches = []
        # A season label is not globally unique. Never search the full season
        # catalogue when the target competition has no Reep competition ID.
        for row in season_rows:
            actual_digits = re.sub(r"\\D", "", row.get("name") or "")
            same_competition = bool(competition_ids) and row.get("competition_reep_id") in competition_ids
            if same_competition and target_digits and actual_digits and (
                target_digits == actual_digits
                or target_digits in actual_digits
                or actual_digits in target_digits
            ):
                matches.append({
                    "reep_v0_season_id": row.get("reep_id") or None,
                    "wikidata_qid": row.get("key_wikidata") or None,
                    "name": row.get("name") or None,
                    "competition_reep_id": row.get("competition_reep_id") or None,
                })
        results[season_id] = {
            "candidate_matches": matches,
            "competition_scope_status": "RESOLVED" if competition_ids else "UNRESOLVED_NO_COMPETITION_CANDIDATE",
            "status": (
                "CANDIDATE_MATCH_REVIEW" if matches
                else "COMPETITION_SCOPE_UNRESOLVED" if not competition_ids
                else "NO_EXACT_REEP_V0_SEASON_MATCH"
            ),
        }
    return results


def build_candidate_report(
    teams: list[dict[str, str]],
    names: list[dict[str, str]],
    competitions: list[dict[str, str]],
    seasons: list[dict[str, str]],
    candidate_payload: dict[str, Any],
    source_manifest: dict[str, Any],
) -> dict[str, Any]:
    # Reep v0 names.csv is keyed by the exact Reep entity ID. Wikidata QIDs
    # are optional metadata and may be blank; joining aliases by QID silently
    # drops valid aliases and can conflate distinct Reep entities.
    by_reep_id = {row.get("reep_id"): row for row in teams if row.get("reep_id")}
    teams_by_name: dict[str, list[dict[str, str]]] = defaultdict(list)
    aliases_by_name: dict[str, list[tuple[dict[str, str], str]]] = defaultdict(list)
    for team in teams:
        key = normalize_name(team.get("name"))
        if key:
            teams_by_name[key].append(team)
    for alias in names:
        reep_id = alias.get("reep_id")
        team = by_reep_id.get(reep_id)
        alias_name = alias.get("alias")
        key = normalize_name(alias_name)
        if team and str(reep_id).startswith("reep_t") and key:
            aliases_by_name[key].append((team, alias_name or ""))

    all_name_keys = list(teams_by_name)
    rows: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()
    provider_coverage: Counter[str] = Counter()
    for candidate in candidate_payload.get("rows", []):
        targets = [
            ("official_list_name", candidate.get("official_list_name")),
            ("candidate_name", candidate.get("candidate_name")),
        ]
        matches_by_qid: dict[str, dict[str, Any]] = {}
        for field_name, target_name in targets:
            key = normalize_name(target_name)
            if not key:
                continue
            for team in teams_by_name.get(key, []):
                qid = team.get("key_wikidata") or f"name:{team.get('name')}:{team.get('country')}"
                entry = matches_by_qid.setdefault(qid, {"team": team, "methods": []})
                entry["methods"].append({"method": "exact_name", "candidate_field": field_name, "matched_text": target_name})
            for team, alias_name in aliases_by_name.get(key, []):
                qid = team.get("key_wikidata") or f"name:{team.get('name')}:{team.get('country')}"
                entry = matches_by_qid.setdefault(qid, {"team": team, "methods": []})
                entry["methods"].append({"method": "exact_alias", "candidate_field": field_name, "matched_text": target_name, "reep_alias": alias_name})

        competition_id = candidate.get("competition_id")
        target_country = COMPETITION_TARGETS.get(competition_id, {}).get("country")
        candidate_matches: list[dict[str, Any]] = []
        for item in matches_by_qid.values():
            team = item["team"]
            candidate_matches.append({
                **_team_match(team, item["methods"]),
                "country_match": _country_match(target_country, team.get("country")),
            })
        candidate_matches.sort(key=lambda item: (
            item["country_match"] != "EXACT",
            not any(m["method"] == "exact_name" and m["candidate_field"] == "official_list_name" for m in item["match_methods"]),
            -len(item["provider_ids"]),
            item.get("team_name") or "",
        ))

        if not candidate_matches:
            fuzzy: list[dict[str, Any]] = []
            for field_name, target_name in targets:
                key = normalize_name(target_name)
                if not key:
                    continue
                pool = [name for name in all_name_keys if name[:1] == key[:1] and abs(len(name) - len(key)) <= max(3, len(key) // 3)]
                for name in difflib.get_close_matches(key, pool, n=3, cutoff=0.82):
                    for team in teams_by_name[name]:
                        fuzzy.append({
                            **_team_match(team, [{"method": "fuzzy_name_suggestion", "candidate_field": field_name, "matched_text": target_name}]),
                            "similarity": difflib.SequenceMatcher(None, key, name).ratio(),
                            "country_match": _country_match(target_country, team.get("country")),
                        })
            unique_fuzzy: dict[str, dict[str, Any]] = {}
            for item in fuzzy:
                key = item.get("wikidata_qid") or item.get("team_name")
                unique_fuzzy[key] = item
            candidate_matches = sorted(unique_fuzzy.values(), key=lambda item: (-item["similarity"], item["country_match"] != "EXACT"))[:5]
            status = "FUZZY_SUGGESTIONS_ONLY" if candidate_matches else "NO_REEP_V0_MATCH"
        elif len(candidate_matches) > 1:
            status = "MULTIPLE_EXACT_OR_ALIAS_CANDIDATES_REVIEW"
        elif candidate_matches[0]["country_match"] == "EXACT":
            status = "EXACT_OR_ALIAS_NAME_COUNTRY_CANDIDATE"
        elif candidate_matches[0]["country_match"] == "UK_REGION_REVIEW":
            status = "NAME_MATCH_UK_COUNTRY_REGION_REVIEW"
        else:
            status = "NAME_MATCH_COUNTRY_MISMATCH_REVIEW"

        if candidate_matches:
            if any(any(m["method"] == "exact_name" for m in item["match_methods"]) for item in candidate_matches):
                counts["name_match_candidates"] += 1
            elif any(any(m["method"] == "exact_alias" for m in item["match_methods"]) for item in candidate_matches):
                counts["alias_match_candidates"] += 1
            else:
                counts["fuzzy_suggestion_candidates"] += 1
        else:
            counts["no_match_candidates"] += 1
        if len(candidate_matches) > 1:
            counts["multiple_match_candidates"] += 1
        if any(item.get("wikidata_qid") for item in candidate_matches):
            counts["candidates_with_wikidata_qid"] += 1
        for field in PROVIDER_FIELDS:
            if field != "key_wikidata" and any(item["provider_ids"].get(field) for item in candidate_matches):
                provider_coverage[field] += 1

        rows.append({
            "canonical_team_id": candidate.get("canonical_team_id"),
            "legacy_team_id": candidate.get("legacy_team_id"),
            "candidate_name": candidate.get("candidate_name"),
            "official_list_name": candidate.get("official_list_name"),
            "competition_id": competition_id,
            "season_id": candidate.get("season_id"),
            "competition_country": target_country,
            "candidate_match_status": status,
            "candidate_matches": candidate_matches,
            "identity_decision": "not_reviewed",
            "membership_decision": "pending_manual_reviewer_confirmation",
            "provider_link_creation_allowed": False,
            "alias_acceptance_allowed": False,
            "membership_confirmation_allowed": False,
        })

    competition_crosswalk = _competition_crosswalk(competitions)
    summary = {
        "candidate_rows": len(rows),
        "name_match_candidates": counts["name_match_candidates"],
        "alias_match_candidates": counts["alias_match_candidates"],
        "fuzzy_suggestion_candidates": counts["fuzzy_suggestion_candidates"],
        "no_match_candidates": counts["no_match_candidates"],
        "multiple_match_candidates": counts["multiple_match_candidates"],
        "candidates_with_wikidata_qid": counts["candidates_with_wikidata_qid"],
        "provider_id_candidate_coverage": dict(provider_coverage),
        "identity_decisions_made": 0,
        "provider_links_created": 0,
        "aliases_accepted": 0,
        "memberships_confirmed": 0,
    }
    return {
        "report_version": "reep-v0-identity-candidate-crosswalk-v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_id": "reep-v0",
        "source_commit": REEP_V0_COMMIT,
        "source_data_version": REEP_V0_DATA_VERSION,
        "source_generated_at": REEP_V0_GENERATED_AT,
        "source_meta": source_manifest.get("meta", {}),
        "source_files": source_manifest.get("files", {}),
        "candidate_source_artifact_sha256": candidate_payload.get("source_artifact_sha256"),
        "summary": summary,
        "competition_crosswalk_candidates": competition_crosswalk,
        "season_crosswalk_candidates": _season_crosswalk(seasons, candidate_payload, competition_crosswalk),
        "decision": "CANDIDATE_EVIDENCE_ONLY_NO_CANONICAL_LINKS_OR_ALIASES_CREATED",
        "limitations": [
            "Reep v0 is a frozen 2026-06-21 snapshot and is distinct from current Reep v1.",
            "Name and alias matches are candidate evidence only; country and competition context require manual review.",
            "No canonical provider links, accepted aliases or competition memberships are created by this report.",
        ],
        "rows": rows,
    }


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Reep v0 identity candidate crosswalk",
        "",
        f"- Source commit: {report['source_commit']}",
        f"- Data version: {report['source_data_version']} (generated {report['source_generated_at']})",
        f"- Generated at: {report['generated_at_utc']}",
        f"- Decision: {report['decision']}",
        "",
        "## Summary",
        "",
        "| Measure | Count |",
        "|---|---:|",
    ]
    for key, value in summary.items():
        if isinstance(value, (int, float)):
            lines.append(f"| {key} | {value} |")
    lines.extend(["", "## Provider-ID candidate coverage", "", "| Provider field | Candidate rows with ID |", "|---|---:|"])
    for key, value in sorted(summary["provider_id_candidate_coverage"].items()):
        lines.append(f"| {key} | {value} |")
    lines.extend(["", "## Candidate rows", ""])
    for row in report["rows"]:
        lines.append(f"### {row['candidate_name']} — {row['competition_id']}")
        lines.append(f"- Official list name: {row['official_list_name']}")
        lines.append(f"- Candidate match status: {row['candidate_match_status']}")
        lines.append(f"- Canonical team ID: {row['canonical_team_id']}")
        lines.append(f"- Membership: {row['membership_decision']}; identity: {row['identity_decision']}")
        if row["candidate_matches"]:
            for match in row["candidate_matches"]:
                lines.append(f"- Reep candidate: {match.get('team_name')} ({match.get('country')}); QID: {match.get('wikidata_qid')}; country match: {match.get('country_match')}")
                if match.get("provider_ids"):
                    lines.append("  - Provider IDs: " + ", ".join(f"{key}={value}" for key, value in sorted(match["provider_ids"].items())))
        else:
            lines.append("- Reep v0: no exact/alias match or fuzzy suggestion.")
        lines.append("- Automatic link/alias/membership changes: prohibited by this report.")
        lines.append("")
    return "\n".join(lines) + "\n"
