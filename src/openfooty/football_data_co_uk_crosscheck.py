"""Bounded football-data.co.uk result and basic-statistics cross-check.

The CSVs are completed-match evidence, not an upcoming-fixture source. This
module downloads a small league set, compares final scores with exact canonical
fixture matches, and reports agreement, mismatches and unmatched rows. It never
writes canonical data.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import time
import unicodedata
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from . import source_control
from .csv_store import CsvStore
from .observation_contract import normalize_observation
from .provider_policy import require_collection_allowed

SOURCE_ID = "football-data-co-uk"
BASE_URL = "https://www.football-data.co.uk/mmz4281/2627"
PARSER_VERSION = "football-data-co-uk-crosscheck-v1"
MAX_LEAGUES = 8
REQUEST_GAP_SECONDS = 1.0
TIMEOUT_SECONDS = 30
USER_AGENT = "OpenFooty-Data-Engine/0.1 football-data.co.uk cross-check"

LEAGUES = {
    "E0": ("eng-pl", "Premier League"),
    "E1": ("eng-championship", "Championship"),
    "SP1": ("es-laliga", "La Liga"),
    "I1": ("it-serie-a", "Serie A"),
    "D1": ("de-bundesliga", "Bundesliga"),
    "F1": ("fr-ligue-1", "Ligue 1"),
    "N1": ("nl-eredivisie", "Eredivisie"),
    "P1": ("pt-primeira-liga", "Primeira Liga"),
}
STAT_COLUMNS = {
    "HS": "shots",
    "AS": "shots",
    "HST": "shots_on_target",
    "AST": "shots_on_target",
    "HC": "corners",
    "AC": "corners",
    "HF": "fouls",
    "AF": "fouls",
    "HY": "yellow_cards",
    "AY": "yellow_cards",
    "HR": "red_cards",
    "AR": "red_cards",
    "HxG": "expected_goals",
    "AxG": "expected_goals",
}


class CrossCheckError(RuntimeError):
    """The bounded cross-check could not complete safely."""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _clean(value: Any) -> str:
    return str(value or "").strip()


def _name_key(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    tokens = re.sub(r"[^a-z0-9]+", " ", text.casefold()).split()
    if not tokens:
        return ""
    prefixes = {"fc", "afc", "cf", "sc", "ac"}
    suffixes = {"fc", "afc", "cf", "sc", "ac", "club"}
    while len(tokens) > 1 and tokens[0] in prefixes:
        tokens.pop(0)
    while len(tokens) > 1 and tokens[-1] in suffixes:
        tokens.pop()
    return " ".join(tokens)


def _date(value: str) -> str:
    text = _clean(value)
    for pattern in ("%d/%m/%y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, pattern).date().isoformat()
        except ValueError:
            continue
    return ""


def _json_write(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _canonical_index(store: CsvStore) -> dict[tuple[str, str, str], dict[str, Any]]:
    teams = {
        _clean(row.get("team_id")): row
        for row in store.read("teams")
        if _clean(row.get("team_id"))
    }
    results = {
        _clean(row.get("fixture_id")): row
        for row in store.read("results")
        if _clean(row.get("fixture_id"))
    }
    index = {}
    for fixture in store.read("fixtures"):
        home = teams.get(_clean(fixture.get("home_team_id")), {})
        away = teams.get(_clean(fixture.get("away_team_id")), {})
        date = _clean(fixture.get("kickoff_date"))[:10]
        home_name = _clean(home.get("name"))
        away_name = _clean(away.get("name"))
        if not (date and home_name and away_name):
            continue
        index[(date, _name_key(home_name), _name_key(away_name))] = {
            "fixture": fixture,
            "result": results.get(_clean(fixture.get("fixture_id")), {}),
        }
    return index


def _download(
    code: str,
    raw_dir: Path,
    *,
    opener: Callable[..., Any],
    sleeper: Callable[[float], None],
) -> tuple[bytes, str, str]:
    url = f"{BASE_URL}/{code}.csv"
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with opener(request, timeout=TIMEOUT_SECONDS) as response:
        raw = response.read()
    digest = hashlib.sha256(raw).hexdigest()
    (raw_dir / f"{code}_{digest[:12]}.csv").write_bytes(raw)
    sleeper(REQUEST_GAP_SECONDS)
    return raw, url, digest


def _decode(raw: bytes) -> str:
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise CrossCheckError("CSV is not decodable as UTF-8 or Latin-1")


def crosscheck(
    data_dir: str | Path,
    output_dir: str | Path,
    *,
    max_leagues: int = MAX_LEAGUES,
    opener: Callable[..., Any] = urllib.request.urlopen,
    sleeper: Callable[[float], None] = time.sleep,
    control_path: str | Path | None = None,
) -> dict[str, Any]:
    if max_leagues < 1 or max_leagues > MAX_LEAGUES:
        raise ValueError(f"max_leagues must be between 1 and {MAX_LEAGUES}")
    source_control.require_source_operation(
        SOURCE_ID, "quarantine_collection", path=control_path
    )
    require_collection_allowed(SOURCE_ID, path=control_path)

    output = Path(output_dir)
    raw_dir = output / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    index = _canonical_index(CsvStore(data_dir))
    leagues = list(LEAGUES.items())[:max_leagues]
    results: list[dict[str, Any]] = []
    observations: list[dict[str, Any]] = []
    retrieved_at_utc = utc_now()
    errors: list[dict[str, str]] = []
    for code, (competition_id, competition_name) in leagues:
        try:
            raw, url, digest = _download(code, raw_dir, opener=opener, sleeper=sleeper)
        except (urllib.error.URLError, urllib.error.HTTPError, OSError) as exc:
            errors.append({"league": code, "error": type(exc).__name__})
            continue
        reader = csv.DictReader(io.StringIO(_decode(raw)))
        rows = 0
        matched = 0
        agreement = 0
        mismatches = []
        unmatched = []
        canonical_missing_result = 0
        statistics_rows = 0
        for row in reader:
            date = _date(row.get("Date", ""))
            home = _clean(row.get("HomeTeam"))
            away = _clean(row.get("AwayTeam"))
            if not (date and home and away):
                continue
            rows += 1
            if any(_clean(row.get(column)) for column in STAT_COLUMNS):
                statistics_rows += 1
            canonical = index.get((date, _name_key(home), _name_key(away)))
            if canonical is None:
                if len(unmatched) < 10:
                    unmatched.append({"date": date, "home": home, "away": away})
                continue
            matched += 1
            result = canonical.get("result") or {}
            if not (_clean(result.get("home_score")) and _clean(result.get("away_score"))):
                canonical_missing_result += 1
            if _clean(row.get("FTHG")) and _clean(row.get("FTAG")):
                observations.append(normalize_observation(
                    {
                        "provider": SOURCE_ID,
                        "provider_event_id": f"{code}:{date}:{_name_key(home)}:{_name_key(away)}",
                        "competition_id": competition_id,
                        "season_id": _clean(canonical["fixture"].get("season_id")),
                        "home_team": home,
                        "away_team": away,
                        "kickoff_date": date,
                        "home_score": _clean(row.get("FTHG")),
                        "away_score": _clean(row.get("FTAG")),
                        "half_time_home_score": _clean(row.get("HTHG")),
                        "half_time_away_score": _clean(row.get("HTAG")),
                        "result_status": "completed",
                        "source_url": url,
                    },
                    retrieved_at_utc=retrieved_at_utc,
                    source_url=url,
                ))
            if not (_clean(result.get("home_score")) and _clean(result.get("away_score"))):
                continue
            if (
                _clean(result.get("home_score")) == _clean(row.get("FTHG"))
                and _clean(result.get("away_score")) == _clean(row.get("FTAG"))
            ):
                agreement += 1
            elif len(mismatches) < 10:
                mismatches.append({
                    "fixture_id": _clean(canonical["fixture"].get("fixture_id")),
                    "date": date,
                    "home": home,
                    "away": away,
                    "canonical": [
                        _clean(result.get("home_score")),
                        _clean(result.get("away_score")),
                    ],
                    "football_data_co_uk": [
                        _clean(row.get("FTHG")),
                        _clean(row.get("FTAG")),
                    ],
                })
        results.append({
            "league": code,
            "competition_id": competition_id,
            "competition_name": competition_name,
            "source_url": url,
            "response_sha256": digest,
            "rows": rows,
            "statistics_rows": statistics_rows,
            "matched_canonical_fixtures": matched,
            "score_agreement": agreement,
            "score_mismatches": len(mismatches),
            "mismatch_examples": mismatches,
            "canonical_missing_result": canonical_missing_result,
            "unmatched_rows": rows - matched,
            "unmatched_examples": unmatched,
        })

    observations_dir = output / "observations"
    observations_dir.mkdir(parents=True, exist_ok=True)
    observations_path = observations_dir / "football_data_co_uk_observations.json"
    _json_write(observations_path, observations)

    total_rows = sum(row["rows"] for row in results)
    total_matched = sum(row["matched_canonical_fixtures"] for row in results)
    total_agreement = sum(row["score_agreement"] for row in results)
    report = {
        "schema_version": 1,
        "report_version": PARSER_VERSION,
        "generated_at_utc": utc_now(),
        "source_id": SOURCE_ID,
        "status": "COMPLETED" if not errors else "COMPLETED_WITH_GAPS",
        "leagues": results,
        "errors": errors,
        "observations_path": str(observations_path),
        "summary": {
            "leagues_requested": len(leagues),
            "leagues_completed": len(results),
            "rows": total_rows,
            "matched_canonical_fixtures": total_matched,
            "score_agreement": total_agreement,
            "score_agreement_rate": round(total_agreement / total_matched, 4) if total_matched else 0.0,
            "score_mismatches": sum(row["score_mismatches"] for row in results),
            "unmatched_rows": sum(row["unmatched_rows"] for row in results),
            "statistics_rows": sum(row["statistics_rows"] for row in results),
            "result_observations": len(observations),
        },
        "canonical_writes": False,
        "prediction_use": False,
        "training_use": False,
    }
    _json_write(output / "football_data_co_uk_crosscheck.json", report)
    lines = [
        "# football-data.co.uk cross-check",
        "",
        f"- Status: {report['status']}",
        f"- Leagues completed: {len(results)}/{len(leagues)}",
        f"- Rows: {total_rows}",
        f"- Matched canonical fixtures: {total_matched}",
        f"- Score agreement: {total_agreement}/{total_matched}",
        f"- Score mismatches: {report['summary']['score_mismatches']}",
        f"- Unmatched rows: {report['summary']['unmatched_rows']}",
        f"- Rows with basic statistics: {report['summary']['statistics_rows']}",
        "",
        "No canonical data was written. The CSVs are completed-result evidence, not an upcoming-fixture source.",
    ]
    for row in results:
        lines.append(
            f"- {row['league']} {row['competition_name']}: rows={row['rows']}, "
            f"matched={row['matched_canonical_fixtures']}, agreement={row['score_agreement']}, "
            f"mismatches={row['score_mismatches']}, unmatched={row['unmatched_rows']}"
        )
    if errors:
        lines.extend(["", "## Errors", ""])
        lines.extend(f"- {error['league']}: {error['error']}" for error in errors)
    (output / "football_data_co_uk_crosscheck.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default="data/processed")
    parser.add_argument("--output-dir", default="data/crosscheck/football-data-co-uk")
    parser.add_argument("--max-leagues", type=int, default=MAX_LEAGUES)
    args = parser.parse_args()
    report = crosscheck(
        args.data_dir,
        args.output_dir,
        max_leagues=args.max_leagues,
    )
    print(json.dumps({"status": report["status"], "summary": report["summary"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
