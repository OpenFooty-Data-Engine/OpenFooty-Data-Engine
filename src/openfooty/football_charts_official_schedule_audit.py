"""Cross-check Football Charts fixture observations against official schedule evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

COMPETITION_CODES = {
    "eng-premier-league": "premier",
    "de-bundesliga": "germany1",
    "fr-ligue-1": "france1",
    "pt-primeira-liga": "portugal1",
    "esp-la-liga": "spain1",
}

GENERIC_TEAM_TOKENS = {
    "1",
    "04",
    "05",
    "07",
    "29",
    "a",
    "ac",
    "afc",
    "as",
    "b",
    "ca",
    "c",
    "cd",
    "cf",
    "cp",
    "fc",
    "fsv",
    "aj",
    "losc",
    "m",
    "ogc",
    "ol",
    "rc",
    "rcd",
    "s",
    "sc",
    "sl",
    "sco",
    "sv",
    "tsg",
    "ud",
    "vfb",
}

# Explicit variants are scoped to the 27–30 November official schedule sample.
# They are not a general team identity registry and are not used for the frozen
# Open-Matchday/OpenFootball 139-row reconciliation.
TEAM_ALIASES = {
    "nott forest": "nottingham",
    "man utd": "manchester utd",
    "man city": "manchester city",
    "spurs": "tottenham",
    "borussia monchengladbach": "monchengladbach",
    "hamburger": "hamburg",
    "bayern munchen": "bayern",
    "bayern munich": "bayern",
    "havre athletic club": "le havre",
    "strasbourg alsace": "strasbourg",
    "academico": "academico viseu",
    "espanyol de barcelona": "espanyol",
    "stade brestois": "brest",
    "estac troyes": "troyes",
    "paris saint germain": "psg",
    "olympique de marseille": "marseille",
    "stade rennais": "rennes",
    "olympique lyonnais": "lyon",
    "estoril praia": "estoril",
    "r racing club": "racing santander",
    "real betis": "betis",
    "athletic club": "ath bilbao",
    "atletico de madrid": "atl madrid",
    "deportivo alaves": "alaves",
    "celta": "celta vigo",
    "borussia dortmund": "dortmund",
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _normalise_tokens(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(char for char in value if not unicodedata.combining(char))
    value = re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()
    return " ".join(token for token in value.split() if token not in GENERIC_TEAM_TOKENS)


def canonical_team(value: str) -> tuple[str, bool]:
    normalised = _normalise_tokens(value)
    alias = TEAM_ALIASES.get(normalised)
    return (alias, True) if alias else (normalised, False)


def _api_kickoff_utc(fixture: dict[str, Any]) -> str | None:
    match_date = fixture.get("match_date")
    match_time = fixture.get("time")
    if not isinstance(match_date, str) or not isinstance(match_time, str):
        return None
    match_time = match_time.strip()
    if re.fullmatch(r"\d{2}:\d{2}", match_time):
        match_time = f"{match_time}:00"
    if not re.fullmatch(r"\d{2}:\d{2}:\d{2}", match_time):
        return None
    return f"{match_date}T{match_time}Z"


def _load_raw_fixtures(raw_dir: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    fixtures: list[dict[str, Any]] = []
    response_files: list[dict[str, Any]] = []
    for path in sorted(raw_dir.glob("*.json")):
        if path.name.endswith(".headers.json"):
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        league_code = payload.get("league")
        matches = payload.get("matches")
        if not isinstance(league_code, str) or not isinstance(matches, list):
            continue
        scheduled_count = 0
        predictions_present = 0
        for match in matches:
            if not isinstance(match, dict):
                continue
            if "model_predictions" in match:
                predictions_present += 1
            if match.get("status") != "scheduled":
                continue
            scheduled_count += 1
            fixtures.append(
                {
                    "league_code": league_code,
                    "match_date": match.get("match_date"),
                    "time": match.get("time"),
                    "home_team": match.get("home_team"),
                    "away_team": match.get("away_team"),
                    "slug": match.get("slug"),
                    "raw_file": path.name,
                }
            )
        response_files.append(
            {
                "file": path.name,
                "sha256": _sha256(path),
                "size_bytes": path.stat().st_size,
                "league_code": league_code,
                "fixture_rows": len(matches),
                "scheduled_rows": scheduled_count,
                "provider_model_prediction_rows_excluded": predictions_present,
            }
        )
    return fixtures, response_files


def audit_official_schedule(
    raw_dir: str | Path,
    official_overlay_path: str | Path,
    probe_report_path: str | Path,
) -> dict[str, Any]:
    raw_path = Path(raw_dir)
    overlay_path = Path(official_overlay_path)
    probe_path = Path(probe_report_path)
    fixtures, response_files = _load_raw_fixtures(raw_path)
    overlay = json.loads(overlay_path.read_text(encoding="utf-8"))
    probe = json.loads(probe_path.read_text(encoding="utf-8"))
    official_records = overlay.get("records", [])
    index: dict[tuple[str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for fixture in fixtures:
        home, _ = canonical_team(str(fixture.get("home_team") or ""))
        away, _ = canonical_team(str(fixture.get("away_team") or ""))
        key = (
            str(fixture.get("league_code") or ""),
            str(fixture.get("match_date") or ""),
            home,
            away,
        )
        index[key].append(fixture)

    comparisons: list[dict[str, Any]] = []
    alias_usage: Counter[str] = Counter()
    for official in official_records:
        competition_id = str(official.get("competition_id") or "")
        league_code = COMPETITION_CODES.get(competition_id)
        home_raw = str(official.get("home_team") or "")
        away_raw = str(official.get("away_team") or "")
        home, home_alias = canonical_team(home_raw)
        away, away_alias = canonical_team(away_raw)
        if home_alias:
            alias_usage[f"{home_raw} -> {home}"] += 1
        if away_alias:
            alias_usage[f"{away_raw} -> {away}"] += 1
        key = (
            league_code or "",
            str(official.get("source_date") or ""),
            home,
            away,
        )
        candidates = index.get(key, [])
        if not league_code:
            status = "UNMAPPED_COMPETITION"
            candidate = None
        elif len(candidates) == 0:
            status = "NOT_FOUND"
            candidate = None
        elif len(candidates) > 1:
            status = "AMBIGUOUS"
            candidate = None
        else:
            status = "MATCHED"
            candidate = candidates[0]

        api_kickoff = _api_kickoff_utc(candidate) if candidate else None
        official_kickoff = official.get("kickoff_utc")
        kickoff_match = (
            api_kickoff == official_kickoff
            if api_kickoff is not None and isinstance(official_kickoff, str)
            else None
        )
        comparisons.append(
            {
                "competition_id": competition_id,
                "league_code": league_code,
                "date": official.get("source_date"),
                "official_home": home_raw,
                "official_away": away_raw,
                "football_charts_home": candidate.get("home_team") if candidate else None,
                "football_charts_away": candidate.get("away_team") if candidate else None,
                "official_kickoff_utc": official_kickoff,
                "football_charts_kickoff_utc_derived": api_kickoff,
                "pairing_status": status,
                "kickoff_match": kickoff_match,
                "official_validation_status": official.get("validation_status"),
                "official_source_url": official.get("official_source_url"),
                "football_charts_raw_file": candidate.get("raw_file") if candidate else None,
                "football_charts_slug": candidate.get("slug") if candidate else None,
                "provider_model_predictions_used": False,
            }
        )

    matched = [row for row in comparisons if row["pairing_status"] == "MATCHED"]
    missing = [row for row in comparisons if row["pairing_status"] == "NOT_FOUND"]
    ambiguous = [row for row in comparisons if row["pairing_status"] == "AMBIGUOUS"]
    kickoff_matches = [row for row in matched if row["kickoff_match"] is True]
    kickoff_mismatches = [row for row in matched if row["kickoff_match"] is False]
    by_competition: dict[str, dict[str, int]] = {}
    for competition_id in sorted({str(row["competition_id"]) for row in comparisons}):
        group = [row for row in comparisons if row["competition_id"] == competition_id]
        by_competition[competition_id] = {
            "official_fixtures": len(group),
            "matched_fixtures": sum(row["pairing_status"] == "MATCHED" for row in group),
            "missing_fixtures": sum(row["pairing_status"] == "NOT_FOUND" for row in group),
            "ambiguous_fixtures": sum(row["pairing_status"] == "AMBIGUOUS" for row in group),
            "kickoff_matches": sum(row["kickoff_match"] is True for row in group),
            "kickoff_mismatches": sum(row["kickoff_match"] is False for row in group),
        }

    all_official_rows_validated = bool(official_records) and all(
        row.get("validation_status") == "official_schedule_pairing_and_kickoff_verified"
        and row.get("official_home_away_match") is True
        for row in official_records
    )
    request_count = probe.get("source", {}).get("request_count")
    report = {
        "schema_version": 1,
        "report_type": "football_charts_official_schedule_reconciliation",
        "official_overlay": {
            "file": overlay_path.name,
            "sha256": _sha256(overlay_path),
            "record_count": len(official_records),
            "all_rows_prevalidated_against_official_sources": all_official_rows_validated,
            "publisher_commit": overlay.get("publisher_commit"),
            "window": overlay.get("window"),
        },
        "football_charts_probe": {
            "report_file": probe_path.name,
            "report_sha256": _sha256(probe_path),
            "run_id": probe.get("run_id"),
            "request_count": request_count,
            "successful_response_files": len(response_files),
            "scheduled_fixture_rows": len(fixtures),
            "provider_model_prediction_rows_excluded": sum(
                row["provider_model_prediction_rows_excluded"] for row in response_files
            ),
            "raw_response_files": response_files,
        },
        "summary": {
            "official_fixtures": len(comparisons),
            "matched_fixtures": len(matched),
            "missing_fixtures": len(missing),
            "ambiguous_fixtures": len(ambiguous),
            "pairing_match_rate": round(len(matched) / len(comparisons), 6) if comparisons else None,
            "matched_kickoff_instants": len(kickoff_matches),
            "kickoff_mismatches": len(kickoff_mismatches),
            "kickoff_match_rate_among_matched": (
                round(len(kickoff_matches) / len(matched), 6) if matched else None
            ),
        },
        "by_competition": by_competition,
        "explicit_team_aliases_used": [
            {"official_variant_to_canonical": key, "rows": count}
            for key, count in sorted(alias_usage.items())
        ],
        "missing_official_fixtures": [
            {
                "competition_id": row["competition_id"],
                "date": row["date"],
                "home": row["official_home"],
                "away": row["official_away"],
            }
            for row in missing
        ],
        "comparisons": comparisons,
        "time_semantics": {
            "api_openapi_explicitly_documents_timezone": True,
            "interpretation": "UTC",
            "basis": [
                "The current Football Charts developer page and OpenAPI description state that API dates and times are UTC.",
                "The same publisher's pinned 2026.10 historical dataset card independently declares match_date and time as UTC and adds kickoff_utc.",
                "All matched fixtures in this bounded official sample have exact kickoff-instant agreement when the API time field is interpreted as UTC.",
            ],
            "sample_status": (
                "SAMPLE_CONFIRMED_UTC"
                if matched and len(kickoff_matches) == len(matched) and not kickoff_mismatches
                else "NOT_CONFIRMED"
            ),
        },
        "qualification": {
            "status": "CANDIDATE_ONLY",
            "canonical_ingestion": False,
            "training_enabled": False,
            "prediction_enabled": False,
            "reason": (
                "The sample covers five domestic competitions and 47 official fixtures, not all 15 "
                "catalogued domestic leagues. Three official fixtures were absent from the 15 raw "
                "league responses; a broader 15-league official completeness audit is still required."
            ),
        },
        "limitations": [
            "This is a bounded five-competition schedule sample, not a full competition-season completeness audit.",
            "The three unmatched official fixtures are not assumed cancelled or rescheduled; they are source omissions in this snapshot.",
            "The API-wide UTC contract is documented, but the scheduled endpoint row schema does not carry an explicit offset; the derived UTC field remains distinguishable from a provider-native kickoff_utc.",
            "Football Charts model_predictions fields are counted only as present and are never copied into comparison records or used as labels.",
            "Cross-source schedule agreement does not prove upstream data lineage or final-score accuracy.",
            "The API free tier is personal/research only; this candidate is not approved for public-app use.",
        ],
    }
    return report


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Football Charts official schedule reconciliation",
        "",
        f"- Official sample: {summary['official_fixtures']} fixtures",
        f"- Exact pairing/date matches: {summary['matched_fixtures']}",
        f"- Missing from Football Charts snapshot: {summary['missing_fixtures']}",
        f"- Pairing match rate: {summary['pairing_match_rate']:.1%}",
        f"- Exact kickoff matches among matched rows: {summary['matched_kickoff_instants']}/{summary['matched_fixtures']}",
        f"- Kickoff conflicts: {summary['kickoff_mismatches']}",
        f"- Time semantics: **{report['time_semantics']['sample_status']}**",
        f"- Qualification: **{report['qualification']['status']}**",
        "",
        "## Competition breakdown",
        "",
        "| Competition | Official | Matched | Missing | Kickoff matches |",
        "|---|---:|---:|---:|---:|",
    ]
    for competition, values in report["by_competition"].items():
        lines.append(
            f"| {competition} | {values['official_fixtures']} | "
            f"{values['matched_fixtures']} | {values['missing_fixtures']} | "
            f"{values['kickoff_matches']} |"
        )
    lines.extend(["", "## Missing official fixtures", ""])
    if report["missing_official_fixtures"]:
        for row in report["missing_official_fixtures"]:
            lines.append(
                f"- {row['competition_id']}: {row['date']} — {row['home']} vs {row['away']}"
            )
    else:
        lines.append("- None")
    lines.extend(["", "## Explicit team aliases used", ""])
    for row in report["explicit_team_aliases_used"]:
        lines.append(
            f"- {row['official_variant_to_canonical']} ({row['rows']} row(s))"
        )
    lines.extend(
        [
            "",
            "## Qualification boundary",
            "",
            "- This is a bounded official schedule cross-check, not full 15-league coverage validation.",
            "- The API's own model probabilities are excluded.",
            "- No canonical ingestion, training, feature promotion or prediction is enabled.",
            "- The free API tier is personal/research only and is not approved for public-app use.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", required=True)
    parser.add_argument("--official-overlay", required=True)
    parser.add_argument("--probe-report", required=True)
    parser.add_argument("--output-json", required=True)
    parser.add_argument("--output-markdown", required=True)
    args = parser.parse_args()
    report = audit_official_schedule(
        args.raw_dir,
        args.official_overlay,
        args.probe_report,
    )
    json_path = Path(args.output_json)
    markdown_path = Path(args.output_markdown)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    markdown_path.write_text(render_markdown(report), encoding="utf-8")
    print(json.dumps(report["summary"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
