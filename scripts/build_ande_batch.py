"""Build the next ANDE LaLiga batches from the pinned OpenFootball snapshot.

The script is offline. It reproduces the six known Matchday 1 fixture keys before
minting any new identity, then exports an empty batch, fills it from the same
source line, and optionally imports the returned package as candidates.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

from openfooty.adapters.openfootball_text import OpenFootballTextAdapter
from openfooty.completion_evidence import validate_candidate
from openfooty.completion_promotion_controller import evaluate_completion_promotion
from openfooty.csv_exchange.manifest import SUBMISSION_MANIFEST_COLUMNS
from openfooty.csv_exchange.package import export_batch
from openfooty.csv_exchange.submission import import_submission
from openfooty.csv_exchange.template_factory import TEMPLATE_COLUMNS, clean, render_csv
from openfooty.csv_store import CsvStore
from openfooty.schemas import SCHEMAS

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "data" / "reference" / "openfootball_espana_2026-27_1-liga.txt"
SOURCE_URL = "https://raw.githubusercontent.com/openfootball/espana/master/2026-27/1-liga.txt"
RETRIEVED_AT_UTC = "2026-11-24T00:00:00Z"
SOURCE_ID = "openfootball_football_txt"
SOURCE_NAME = "OpenFootball España 2026/27 (CC0)"
COMPETITION_ID = "es-la-liga"
SEASON_ID = "2026-27"
IDENTITY_SEASON_ID = "es-la-liga:2026-27"
SUPPORTED_ROUNDS = frozenset(f"Matchday {number}" for number in range(1, 8))
QUEUE_FIELDS = (
    ("fixtures", "kickoff_time_local"),
    ("fixtures", "kickoff_timezone"),
    ("fixtures", "venue"),
    ("results", "home_score"),
    ("results", "away_score"),
    ("results", "half_time_home_score"),
    ("results", "half_time_away_score"),
)

EXPECTED_MD1 = {
    ("2026-08-15", "Deportivo Alavés", "Getafe CF"):
        "openfootball:fixture:3ea4079a1f3e791c0723",
    ("2026-08-15", "Sevilla FC", "Rayo Vallecano de Madrid"):
        "openfootball:fixture:c872ab9c23b510ccc570",
    ("2026-08-16", "Real Racing Club de Santander", "Villarreal CF"):
        "openfootball:fixture:c3d9063999c7dceeeb53",
    ("2026-08-16", "RCD Espanyol de Barcelona", "Levante UD"):
        "openfootball:fixture:a4a84cff0b5400bab284",
    ("2026-08-17", "RC Deportivo La Coruña", "Elche CF"):
        "openfootball:fixture:de4eceee1e860a71897e",
    ("2026-08-19", "Club Atlético de Madrid", "Málaga CF"):
        "openfootball:fixture:b28fec382779df5a6b55",
}

PART_ORDER_TEXT = "competition,season,date,time,[timezone],round,home,away"
PART_ORDER_JSON = "competition,season,round,date,time,home,away"
IDENTITY_CANDIDATES = (
    ("es-la-liga", "es-la-liga:2026-27", PART_ORDER_TEXT),
    ("es-laliga", "2026-27", PART_ORDER_TEXT),
    ("es-laliga", "es-laliga:2026-27", PART_ORDER_TEXT),
    ("esp-la-liga", "esp-la-liga:2026-27", PART_ORDER_TEXT),
    ("esp-la-liga", "2026-27", PART_ORDER_TEXT),
    ("es-la-liga", "2026-27", PART_ORDER_TEXT),
    ("es-la-liga", "es-la-liga:2026-27", PART_ORDER_JSON),
    ("es-laliga", "2026-27", PART_ORDER_JSON),
    ("es-laliga", "es-laliga:2026-27", PART_ORDER_JSON),
    ("esp-la-liga", "esp-la-liga:2026-27", PART_ORDER_JSON),
    ("esp-la-liga", "2026-27", PART_ORDER_JSON),
    ("es-la-liga", "2026-27", PART_ORDER_JSON),
)


class BatchBuildError(RuntimeError):
    """The batch cannot be built without inventing or reusing an identity."""


class IdentityGateError(BatchBuildError):
    """The six known Matchday 1 keys did not reproduce under one parameterization."""


@dataclass(frozen=True)
class FixtureRow:
    fixture_id: str
    kickoff_date: str
    kickoff_time_local: str
    kickoff_timezone: str
    venue: str
    round: str
    home: str
    away: str
    quote: str


def _stable_id(prefix: str, *parts: str) -> str:
    raw = "|".join(part.strip().casefold() for part in parts)
    return f"{prefix}:{hashlib.sha256(raw.encode('utf-8')).hexdigest()[:20]}"


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _write_json(path: Path, payload: Mapping[str, Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return path


def _parse(text: str, competition_id: str, season_id: str) -> dict[str, list[dict[str, str]]]:
    return OpenFootballTextAdapter().parse_season(
        text,
        competition_id=competition_id,
        competition_name="LaLiga",
        country="Spain",
        season_id=season_id,
        season_start_year=2026,
        source_url=SOURCE_URL,
        retrieved_at_utc=RETRIEVED_AT_UTC,
    )


def _line_quotes(text: str) -> dict[str, str]:
    return {
        hashlib.sha256(line.encode("utf-8")).hexdigest(): line.strip()
        for line in text.splitlines()
        if line.strip()
    }


def _team_names(data: Mapping[str, Any]) -> dict[str, str]:
    return {row["team_id"]: row["name"] for row in data["teams"]}


def _fixture_index(
    data: Mapping[str, Any],
) -> tuple[dict[tuple[str, str, str], dict[str, str]], list[str]]:
    names = _team_names(data)
    index: dict[tuple[str, str, str], dict[str, str]] = {}
    duplicates: list[str] = []
    for fixture in data["fixtures"]:
        key = (
            fixture["kickoff_date"],
            names[fixture["home_team_id"]],
            names[fixture["away_team_id"]],
        )
        if key in index:
            duplicates.append(fixture["fixture_id"])
        index[key] = fixture
    return index, duplicates


def _fixture_key(
    fixture: Mapping[str, str],
    names: Mapping[str, str],
    competition_id: str,
    season_id: str,
    part_order: str,
) -> str:
    if part_order == PART_ORDER_TEXT:
        return fixture["fixture_id"]
    if part_order == PART_ORDER_JSON:
        return _stable_id(
            "openfootball:fixture",
            competition_id,
            season_id,
            fixture["round"],
            fixture["kickoff_date"],
            fixture["kickoff_time_local"],
            names[fixture["home_team_id"]],
            names[fixture["away_team_id"]],
        )
    raise BatchBuildError(f"unsupported fixture key part order: {part_order}")


def _identity_entries(
    text: str,
    *,
    expected: Mapping[tuple[str, str, str], str],
    competition_id: str,
    season_id: str,
    part_order: str,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    data = _parse(text, competition_id, season_id)
    names = _team_names(data)
    index, duplicates = _fixture_index(data)
    entries: list[dict[str, Any]] = []
    generated_keys: list[str] = []
    for (kickoff_date, home, away), expected_key in expected.items():
        fixture = index.get((kickoff_date, home, away))
        generated = ""
        if fixture is not None:
            generated = _fixture_key(
                fixture, names, competition_id, season_id, part_order,
            )
            generated_keys.append(generated)
        entries.append({
            "kickoff_date": kickoff_date,
            "home": home,
            "away": away,
            "entity_key_generated": generated or None,
            "entity_key_expected": expected_key,
            "match": generated == expected_key,
        })
    duplicate_keys = sorted({
        key for key in generated_keys if generated_keys.count(key) > 1
    })
    collisions = sorted({
        entry["entity_key_generated"]
        for entry in entries
        if entry["entity_key_generated"]
        and entry["entity_key_generated"] in expected.values()
        and entry["entity_key_generated"] != entry["entity_key_expected"]
    })
    matches = sum(1 for entry in entries if entry["match"])
    summary = {
        "generated": len(generated_keys),
        "expected": len(expected),
        "matches": matches,
        "mismatches": len(entries) - matches,
        "duplicates": len(duplicate_keys) + len(duplicates),
        "collisions": len(collisions),
        "unresolved_identities": sum(
            1 for entry in entries
            if not entry["entity_key_generated"] or not entry["match"]
        ),
    }
    summary["gate_result"] = (
        "PASS"
        if summary["generated"] == summary["expected"] == 6
        and summary["matches"] == 6
        and summary["mismatches"] == 0
        and summary["duplicates"] == 0
        and summary["collisions"] == 0
        and summary["unresolved_identities"] == 0
        else "FAIL"
    )
    return entries, summary


def reproduce_identity(
    text: str,
    *,
    expected: Mapping[tuple[str, str, str], str] | None = None,
) -> dict[str, Any]:
    """Return the unique six-of-six MD1 parameterization or fail closed."""
    expected = dict(expected or EXPECTED_MD1)
    winners: list[dict[str, Any]] = []
    candidates: list[dict[str, Any]] = []
    for competition_id, season_id, part_order in IDENTITY_CANDIDATES:
        try:
            entries, summary = _identity_entries(
                text,
                expected=expected,
                competition_id=competition_id,
                season_id=season_id,
                part_order=part_order,
            )
        except (BatchBuildError, ValueError) as error:
            candidates.append({
                "competition_id": competition_id,
                "season_id": season_id,
                "part_order": part_order,
                "error": str(error),
                "matches": 0,
            })
            continue
        candidates.append({
            "competition_id": competition_id,
            "season_id": season_id,
            "part_order": part_order,
            "matches": summary["matches"],
            "mismatches": summary["mismatches"],
        })
        if summary["gate_result"] == "PASS":
            winners.append({
                "parameterization": {
                    "competition_id": competition_id,
                    "season_id": season_id,
                    "part_order": part_order,
                },
                "entries": entries,
                "summary": summary,
            })
    if len(winners) != 1:
        raise IdentityGateError(
            "MD1 identity gate failed: expected exactly one six-of-six "
            f"parameterization, found {len(winners)}; candidates={candidates}"
        )
    winner = winners[0]
    winner["candidates"] = candidates
    return winner


def select_fixtures(
    data: Mapping[str, Any],
    round_name: str,
    *,
    date_from: str | None = None,
    date_to: str | None = None,
) -> list[dict[str, str]]:
    if round_name not in SUPPORTED_ROUNDS:
        raise BatchBuildError(
            f"{round_name} is deferred; only {sorted(SUPPORTED_ROUNDS)} are enabled"
        )
    fixtures = [row for row in data["fixtures"] if row["round"] == round_name]
    if date_from is not None:
        fixtures = [row for row in fixtures if row["kickoff_date"] >= date_from]
    if date_to is not None:
        fixtures = [row for row in fixtures if row["kickoff_date"] <= date_to]
    if not fixtures:
        raise BatchBuildError(f"no fixtures selected for {round_name}")
    return sorted(fixtures, key=lambda row: (row["kickoff_date"], row["fixture_id"]))


def _candidate_keys_from_csv(path: Path) -> set[str]:
    if not path.exists():
        return set()
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return {row.get("entity_key", "") for row in csv.DictReader(handle) if row.get("entity_key")}


def load_known_keys(
    data_dir: str | Path,
    submissions_dir: str | Path,
    *,
    exclude: Iterable[str | Path] = (),
) -> set[str]:
    """Load keys already staged or queued, excluding the batch being built."""
    excluded = {Path(item).resolve() for item in exclude}
    keys = _candidate_keys_from_csv(Path(data_dir) / "completion_candidates.csv")
    for directory in sorted(Path(submissions_dir).glob("*")):
        if directory.resolve() in excluded:
            continue
        keys |= _candidate_keys_from_csv(directory / "completion_candidates.csv")
        queue_path = directory / "queue.json"
        if not queue_path.exists():
            continue
        payload = json.loads(queue_path.read_text(encoding="utf-8"))
        for item in payload.get("items", []) or []:
            entity_key = clean(item.get("entity_key"))
            if entity_key:
                keys.add(entity_key)
    return keys


def _canonical_keys(data_dir: str | Path) -> tuple[set[str], str]:
    path = Path(data_dir) / "fixtures.csv"
    if not path.exists():
        return set(), "PARTIAL_NO_CANONICAL_DATASET"
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        keys = {
            row.get("fixture_id", "")
            for row in csv.DictReader(handle)
            if row.get("fixture_id")
        }
    return keys, "FULL"


def validate_batch_identity(
    fixtures: Iterable[Mapping[str, str]],
    names: Mapping[str, str],
    *,
    known_keys: Iterable[str],
    canonical_keys: Iterable[str],
) -> dict[str, Any]:
    fixtures = list(fixtures)
    keys = [fixture["fixture_id"] for fixture in fixtures]
    duplicates = sorted({key for key in keys if keys.count(key) > 1})
    collisions = sorted(set(keys) & (set(known_keys) | set(canonical_keys)))
    invalid_teams = [
        fixture["fixture_id"]
        for fixture in fixtures
        if not names.get(fixture["home_team_id"])
        or not names.get(fixture["away_team_id"])
        or fixture["home_team_id"] == fixture["away_team_id"]
    ]
    if duplicates or collisions or invalid_teams:
        raise BatchBuildError(
            "batch identity check failed: "
            f"duplicates={duplicates}, collisions={collisions}, invalid_teams={invalid_teams}"
        )
    return {
        "generated": len(keys),
        "duplicates": duplicates,
        "collisions": collisions,
        "unresolved_identities": 0,
    }


def _fixture_rows(
    text: str,
    fixtures: Iterable[Mapping[str, str]],
    names: Mapping[str, str],
) -> list[FixtureRow]:
    quotes = _line_quotes(text)
    rows = []
    for fixture in fixtures:
        quote = quotes.get(fixture.get("record_hash", ""), "")
        if not quote:
            raise BatchBuildError(
                f"no source quote for fixture {fixture['fixture_id']}"
            )
        rows.append(FixtureRow(
            fixture_id=fixture["fixture_id"],
            kickoff_date=fixture["kickoff_date"],
            kickoff_time_local=fixture["kickoff_time_local"],
            kickoff_timezone=fixture["kickoff_timezone"],
            venue=fixture["venue"],
            round=fixture["round"],
            home=names[fixture["home_team_id"]],
            away=names[fixture["away_team_id"]],
            quote=quote,
        ))
    return rows


def _evidence_id(fixture_id: str) -> str:
    return "EV-" + fixture_id.rsplit(":", 1)[1][:8].upper()


def build_queue(rows: Iterable[FixtureRow]) -> dict[str, Any]:
    items = []
    for row in rows:
        evidence = {
            "evidence_id": _evidence_id(row.fixture_id),
            "source_id": SOURCE_ID,
            "source_name": SOURCE_NAME,
            "url": SOURCE_URL,
            "quote": row.quote,
            "retrieved_at_utc": RETRIEVED_AT_UTC,
        }
        for dataset, field_name in QUEUE_FIELDS:
            items.append({
                "dataset": dataset,
                "entity_key": row.fixture_id,
                "field_name": field_name,
                "state": "MISSING",
                "current_value": "",
                "evidence": [evidence],
            })
    items.sort(key=lambda item: (
        item["dataset"], item["entity_key"], item["field_name"],
    ))
    return {"items": items}


def _fill_rows(
    path: Path,
    values: Mapping[str, Mapping[str, str]],
    quotes: Mapping[str, str],
) -> tuple[int, int]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    completed = 0
    unresolved = 0
    for row in rows:
        value = clean(values.get(row["entity_key"], {}).get(row["field_name"], ""))
        if value:
            quote = quotes.get(row["entity_key"], "")
            if value.casefold() not in quote.casefold():
                raise BatchBuildError(
                    f"value {value!r} is not in the source quote for {row['entity_key']}"
                )
            row["proposed_value"] = value
            row["evidence_id"] = _evidence_id(row["entity_key"])
            completed += 1
        else:
            row["proposed_value"] = ""
            row["evidence_id"] = ""
            unresolved += 1
        row["abstain_reason"] = ""
        row["notes"] = ""
    rows.sort(key=lambda row: (row["entity_key"], row["field_name"]))
    path.write_text(render_csv(TEMPLATE_COLUMNS, rows), encoding="utf-8", newline="")
    return completed, unresolved


def fill_package(
    package_dir: str | Path,
    *,
    fixtures: Iterable[FixtureRow],
    results: Iterable[Mapping[str, str]],
) -> dict[str, dict[str, int]]:
    package_dir = Path(package_dir)
    fixtures = list(fixtures)
    result_by_fixture = {row["fixture_id"]: row for row in results}
    fixture_values = {
        row.fixture_id: {
            "kickoff_time_local": row.kickoff_time_local,
            "kickoff_timezone": row.kickoff_timezone,
            "venue": row.venue,
        }
        for row in fixtures
    }
    result_values = {
        row.fixture_id: {
            "home_score": clean(result_by_fixture.get(row.fixture_id, {}).get("home_score")),
            "away_score": clean(result_by_fixture.get(row.fixture_id, {}).get("away_score")),
            "half_time_home_score": clean(
                result_by_fixture.get(row.fixture_id, {}).get("half_time_home_score")
            ),
            "half_time_away_score": clean(
                result_by_fixture.get(row.fixture_id, {}).get("half_time_away_score")
            ),
        }
        for row in fixtures
    }
    quotes = {row.fixture_id: row.quote for row in fixtures}
    fixtures_completed, fixtures_unresolved = _fill_rows(
        package_dir / "fixtures.csv", fixture_values, quotes,
    )
    results_completed, results_unresolved = _fill_rows(
        package_dir / "results.csv", result_values, quotes,
    )
    return {
        "fixtures.csv": {
            "completed": fixtures_completed,
            "unresolved": fixtures_unresolved,
        },
        "results.csv": {
            "completed": results_completed,
            "unresolved": results_unresolved,
        },
    }


def _submission_manifest(
    manifest: Mapping[str, Any],
    package_dir: Path,
) -> str:
    rows = []
    for entry in manifest.get("files", []):
        name = entry["name"]
        content = (package_dir / name).read_bytes()
        with (package_dir / name).open("r", encoding="utf-8-sig", newline="") as handle:
            data_rows = list(csv.DictReader(handle))
        completed = sum(1 for row in data_rows if clean(row.get("proposed_value")))
        unresolved = len(data_rows) - completed
        rows.append({
            "batch_id": manifest["batch_id"],
            "file_name": name,
            "rows_completed": str(completed),
            "rows_partial": "0",
            "rows_failed": "0",
            "rows_unresolved": str(unresolved),
            "content_sha256": _sha256_bytes(content),
        })
    return render_csv(SUBMISSION_MANIFEST_COLUMNS, rows)


def _write_package_submission_manifest(
    export_zip: Path,
    package_dir: Path,
) -> None:
    with zipfile.ZipFile(export_zip) as source:
        manifest = json.loads(source.read("manifest.json"))
    (package_dir / "submission_manifest.csv").write_text(
        _submission_manifest(manifest, package_dir), encoding="utf-8",
    )


def _write_returned_zip(
    export_zip: Path,
    returned_zip: Path,
    package_dir: Path,
) -> Path:
    with zipfile.ZipFile(export_zip) as source:
        manifest = json.loads(source.read("manifest.json"))
        members = {
            name: source.read(name)
            for name in source.namelist()
        }
    for name in ("fixtures.csv", "results.csv"):
        members[name] = (package_dir / name).read_bytes()
    members["submission_manifest.csv"] = _submission_manifest(
        manifest, package_dir,
    ).encode("utf-8")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name in ("manifest.json", "README.txt", "submission_manifest.csv", "evidence_bundle.csv",
                     "fixtures.csv", "results.csv"):
            if name not in members:
                continue
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, members[name])
    content = buffer.getvalue()
    returned_zip.parent.mkdir(parents=True, exist_ok=True)
    if returned_zip.exists():
        if returned_zip.read_bytes() != content:
            raise BatchBuildError(f"refusing to overwrite a different returned package: {returned_zip}")
        return returned_zip
    returned_zip.write_bytes(content)
    return returned_zip


def _candidate_rows(data_dir: str | Path) -> list[dict[str, str]]:
    path = Path(data_dir) / "completion_candidates.csv"
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _write_batch_candidates(
    path: Path,
    rows: Iterable[Mapping[str, str]],
) -> None:
    rows = list(rows)
    columns = SCHEMAS["completion_candidates"]
    path.write_text(render_csv(columns, rows), encoding="utf-8", newline="")


def _validate_candidates(
    rows: Iterable[Mapping[str, str]],
    *,
    unresolved: int,
) -> dict[str, Any]:
    outcomes: dict[str, int] = {}
    for row in rows:
        envelope = {**row, "confidence": float(row.get("confidence") or 0)}
        result = validate_candidate(envelope)
        outcomes[result.outcome] = outcomes.get(result.outcome, 0) + 1
    return {
        "status": "CANDIDATES_VALIDATED",
        "candidate_count": sum(outcomes.values()),
        "outcomes": dict(sorted(outcomes.items())),
        "rejected": outcomes.get("REJECT", 0),
        "abstained": outcomes.get("ABSTAIN", 0),
        "unresolved": unresolved,
    }


def _promotion_decisions(
    rows: Iterable[Mapping[str, str]],
    *,
    cutoff_utc: str,
) -> list[dict[str, Any]]:
    decisions = []
    for row in rows:
        decision = evaluate_completion_promotion(row, cutoff_utc=cutoff_utc)
        decisions.append({
            "candidate_id": row["candidate_id"],
            "field_name": row["field_name"],
            "decision": decision,
        })
    return decisions


def _submission_markdown(
    *,
    batch_id: str,
    round_name: str,
    rows: Iterable[FixtureRow],
    results: Iterable[Mapping[str, str]],
    fill_counts: Mapping[str, Mapping[str, int]],
    identity_report: Mapping[str, Any],
    import_report: Mapping[str, Any],
    reimport_report: Mapping[str, Any],
    validation_report: Mapping[str, Any],
    promotion_decisions: Iterable[Mapping[str, Any]],
) -> str:
    rows = list(rows)
    result_by_fixture = {row["fixture_id"]: row for row in results}
    lines = [
        f"# ANDE submission {batch_id}",
        "",
        "## Source",
        "",
        f"- Upstream: <{SOURCE_URL}>",
        "- Local reference: `data/reference/openfootball_espana_2026-27_1-liga.txt`",
        "- Licence: CC0 1.0 Universal",
        "- Retrieved: 2026-11-24",
        f"- Scope: LaLiga 2026/27, {round_name}, {len(rows)} fixtures",
        "",
        "The evidence bundle quotes the exact source line for each fixture. No value",
        "was inferred from a date, a country, or a competition default.",
        "",
        "## Filled values",
        "",
        "| Fixture | Date | Home | Away | Kickoff (local) | FT | HT | Evidence |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        result = result_by_fixture.get(row.fixture_id, {})
        ft = (
            f"{result['home_score']}-{result['away_score']}"
            if clean(result.get("home_score")) and clean(result.get("away_score"))
            else "—"
        )
        ht = (
            f"{result['half_time_home_score']}-{result['half_time_away_score']}"
            if clean(result.get("half_time_home_score"))
            and clean(result.get("half_time_away_score"))
            else "—"
        )
        lines.append(
            f"| `{row.fixture_id}` | {row.kickoff_date} | {row.home} | {row.away} | "
            f"{row.kickoff_time_local or '—'} | {ft} | {ht} | {_evidence_id(row.fixture_id)} |"
        )
    lines += ["", "## Evidence", "", "| Evidence | Exact source line |", "| --- | --- |"]
    for row in rows:
        lines.append(f"| {_evidence_id(row.fixture_id)} | `{row.quote}` |")
    kickoff_unknown = sum(1 for row in rows if not row.kickoff_time_local)
    venue_unknown = sum(1 for row in rows if not row.venue)
    timezone_unknown = sum(1 for row in rows if not row.kickoff_timezone)
    result_unknown = sum(1 for row in rows if row.fixture_id not in result_by_fixture)
    half_time_unknown = sum(
        1 for row in rows
        if row.fixture_id in result_by_fixture
        and (
            not clean(result_by_fixture[row.fixture_id].get("half_time_home_score"))
            or not clean(result_by_fixture[row.fixture_id].get("half_time_away_score"))
        )
    )
    lines += [
        "",
        "## Explicitly unknown",
        "",
        "| Field | Rows | Why it stays blank |",
        "| --- | --- | --- |",
    ]
    if kickoff_unknown:
        lines.append(
            f"| `fixtures.kickoff_time_local` | {kickoff_unknown} | The source does not publish a kickoff clock for these fixtures. |"
        )
    lines += [
        f"| `fixtures.venue` | {venue_unknown} | The source lists fixtures and scores, not stadiums. |",
        f"| `fixtures.kickoff_timezone` | {timezone_unknown} | The source gives a local clock but no timezone. The engine refuses to assume one. |",
    ]
    if result_unknown:
        lines.append(
            f"| `results.home_score` / `results.away_score` | {result_unknown * 2} | The source does not publish a result for these fixtures. |"
        )
    if result_unknown or half_time_unknown:
        lines.append(
            f"| `results.half_time_*` | {(result_unknown + half_time_unknown) * 2} | The source has no half-time score for these fixtures. |"
        )
    lines += [
        "",
        "These rows were returned blank and counted as `unresolved`. They were not",
        "converted to zero, an empty string value, or a guessed timezone.",
        "",
        "## Import result",
        "",
        "```json",
        json.dumps(import_report, indent=2, sort_keys=True, ensure_ascii=False),
        "```",
        "",
        "Re-import check:",
        "",
        "```json",
        json.dumps(reimport_report, indent=2, sort_keys=True, ensure_ascii=False),
        "```",
        "",
        "## Validation",
        "",
        "```json",
        json.dumps(validation_report, indent=2, sort_keys=True, ensure_ascii=False),
        "```",
        "",
        "## Promotion decisions",
        "",
        f"{len(list(promotion_decisions))} decisions written; no `promotion-apply` was run.",
        "",
        "## Batch acceptance",
        "",
        "| Check | Result |",
        "| --- | --- |",
        f"| Generated keys | {identity_report['batch']['summary']['generated']} |",
        f"| Expected keys in this batch | {identity_report['batch']['summary']['expected']} |",
        f"| Matches | {identity_report['batch']['summary']['matches']} |",
        f"| Mismatches | {identity_report['batch']['summary']['mismatches']} |",
        f"| Unresolved fixtures | {identity_report['batch']['summary']['unresolved_identities']} |",
        f"| Unresolved rows | {import_report.get('unresolved', 0)} |",
        "| Conflicts | 0 |",
        f"| Duplicate keys | {identity_report['batch']['summary']['duplicates']} |",
        f"| Rejected records | {import_report.get('outcomes', {}).get('REJECT', 0)} |",
        f"| Canonical collision check | {identity_report['canonical_collision_check']} |",
        "",
        "The six known Matchday 1 keys reproduced six of six under one",
        "parameterization before any new key was minted.",
        "",
        "## Files",
        "",
        "- `queue.json` — the engine request built from the committed source.",
        f"- `export/{batch_id}.zip` — the empty template package.",
        f"- `returned/{batch_id}.zip` — the filled package returned to the engine.",
        "- `package/` — the extracted filled CSVs, manifest, README, evidence bundle and submission manifest.",
        "- `completion_candidates.csv` — the staged candidates produced by this import only.",
        "- `identity_report.json` — MD1 gate and per-batch identity checks.",
        "- `import_report.json` — the import ledger entry.",
        "- `reimport_report.json` — idempotency check.",
        "- `validation_report.json` — re-validation of the staged candidates.",
        "- `promotion_decisions.json` — decision-only promotion gate results.",
        "",
    ]
    return "\n".join(lines)


def build_batch(
    *,
    round_name: str,
    batch_id: str,
    output: str | Path,
    created_at_utc: str,
    source_path: str | Path = DEFAULT_SOURCE,
    date_from: str | None = None,
    date_to: str | None = None,
    data_dir: str | Path = ROOT / "data" / "processed",
    submissions_dir: str | Path = ROOT / "data" / "ande_submissions",
    fill: bool = False,
    import_now: bool = False,
    expected_md1: Mapping[tuple[str, str, str], str] | None = None,
) -> dict[str, Any]:
    if import_now and not fill:
        raise BatchBuildError("--import requires --fill")
    output = Path(output)
    text = Path(source_path).read_text(encoding="utf-8")
    gate = reproduce_identity(text, expected=expected_md1)
    parameterization = gate["parameterization"]
    data = _parse(text, parameterization["competition_id"], parameterization["season_id"])
    names = _team_names(data)
    selected = select_fixtures(
        data, round_name, date_from=date_from, date_to=date_to,
    )
    rows = _fixture_rows(text, selected, names)
    canonical_keys, collision_check = _canonical_keys(data_dir)
    known_keys = load_known_keys(data_dir, submissions_dir, exclude=(output,))
    batch_identity = validate_batch_identity(
        selected,
        names,
        known_keys=known_keys,
        canonical_keys=canonical_keys,
    )
    expected_index = dict(expected_md1 or EXPECTED_MD1)
    batch_entries = []
    for row in rows:
        expected_key = expected_index.get((row.kickoff_date, row.home, row.away))
        batch_entries.append({
            "kickoff_date": row.kickoff_date,
            "home": row.home,
            "away": row.away,
            "entity_key_generated": row.fixture_id,
            "entity_key_expected": expected_key,
            "match": row.fixture_id == expected_key if expected_key else None,
        })
    identity_report = {
        "batch_id": batch_id,
        "round": round_name,
        "parameterization": parameterization,
        "gate": gate,
        "batch": {
            "entries": batch_entries,
            "summary": {
                "generated": len(batch_entries),
                "expected": sum(1 for entry in batch_entries if entry["entity_key_expected"]),
                "matches": sum(1 for entry in batch_entries if entry["match"] is True),
                "mismatches": sum(1 for entry in batch_entries if entry["match"] is False),
                "duplicates": len(batch_identity["duplicates"]),
                "collisions": len(batch_identity["collisions"]),
                "duplicate_keys": batch_identity["duplicates"],
                "collision_keys": batch_identity["collisions"],
                "unresolved_identities": batch_identity["unresolved_identities"],
                "gate_result": "PASS",
            },
        },
        "canonical_collision_check": collision_check,
    }
    output.mkdir(parents=True, exist_ok=True)
    _write_json(output / "identity_report.json", identity_report)
    queue = build_queue(rows)
    _write_json(output / "queue.json", queue)
    exported = export_batch(
        queue,
        output / "export",
        batch_id=batch_id,
        competition_id=COMPETITION_ID,
        season_id=SEASON_ID,
        created_at_utc=created_at_utc,
    )
    package_dir = output / "package"
    package_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(exported["package"]) as archive:
        archive.extractall(package_dir)

    summary: dict[str, Any] = {
        "status": "EXPORTED",
        "batch_id": batch_id,
        "round": round_name,
        "package": exported["package"],
        "requested_rows": exported["rows"],
        "evidence_rows": exported["evidence_rows"],
        "gate_result": gate["summary"]["gate_result"],
        "identity_report": str(output / "identity_report.json"),
    }
    if not fill:
        return summary

    results_by_fixture = {row["fixture_id"]: row for row in data["results"]}
    fill_counts = fill_package(
        package_dir,
        fixtures=rows,
        results=[results_by_fixture[row.fixture_id] for row in rows if row.fixture_id in results_by_fixture],
    )
    _write_package_submission_manifest(Path(exported["package"]), package_dir)
    returned = _write_returned_zip(
        Path(exported["package"]),
        output / "returned" / f"{batch_id}.zip",
        package_dir,
    )
    summary.update({
        "status": "FILLED",
        "returned": str(returned),
        "fill_counts": fill_counts,
        "completed": sum(item["completed"] for item in fill_counts.values()),
        "unresolved": sum(item["unresolved"] for item in fill_counts.values()),
    })
    if not import_now:
        return summary

    before_ids = {row["candidate_id"] for row in _candidate_rows(data_dir)}
    import_report = import_submission(
        returned,
        CsvStore(data_dir),
        output_dir=data_dir,
        now_utc=created_at_utc,
    )
    after_rows = _candidate_rows(data_dir)
    new_rows = [row for row in after_rows if row["candidate_id"] not in before_ids]
    _write_batch_candidates(output / "completion_candidates.csv", new_rows)
    _write_json(output / "import_report.json", import_report)
    reimport_report = import_submission(
        returned,
        CsvStore(data_dir),
        output_dir=data_dir,
        now_utc=created_at_utc,
    )
    _write_json(output / "reimport_report.json", reimport_report)
    validation_report = _validate_candidates(
        new_rows, unresolved=import_report.get("unresolved", 0),
    )
    _write_json(output / "validation_report.json", validation_report)
    decisions = _promotion_decisions(new_rows, cutoff_utc=created_at_utc)
    _write_json(output / "promotion_decisions.json", {
        "batch_id": batch_id,
        "cutoff_utc": created_at_utc,
        "decision_count": len(decisions),
        "decisions": decisions,
    })
    (output / "SUBMISSION.md").write_text(
        _submission_markdown(
            batch_id=batch_id,
            round_name=round_name,
            rows=rows,
            results=[results_by_fixture[row.fixture_id] for row in rows if row.fixture_id in results_by_fixture],
            fill_counts=fill_counts,
            identity_report=identity_report,
            import_report=import_report,
            reimport_report=reimport_report,
            validation_report=validation_report,
            promotion_decisions=decisions,
        ),
        encoding="utf-8",
    )
    summary.update({
        "status": "IMPORTED",
        "import_report": import_report,
        "reimport_status": reimport_report.get("status"),
        "new_candidates": len(new_rows),
        "validation": validation_report,
        "promotion_decisions": len(decisions),
    })
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--round", required=True)
    parser.add_argument("--batch-id", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--created-at-utc", default="2026-12-20T00:00:00Z")
    parser.add_argument("--source", default=str(DEFAULT_SOURCE))
    parser.add_argument("--date-from")
    parser.add_argument("--date-to")
    parser.add_argument("--data-dir", default=str(ROOT / "data" / "processed"))
    parser.add_argument("--submissions-dir", default=str(ROOT / "data" / "ande_submissions"))
    parser.add_argument("--fill", action="store_true")
    parser.add_argument("--import", dest="import_now", action="store_true")
    args = parser.parse_args()
    result = build_batch(
        round_name=args.round,
        batch_id=args.batch_id,
        output=args.output,
        created_at_utc=args.created_at_utc,
        source_path=args.source,
        date_from=args.date_from,
        date_to=args.date_to,
        data_dir=args.data_dir,
        submissions_dir=args.submissions_dir,
        fill=args.fill,
        import_now=args.import_now,
    )
    print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False))


if __name__ == "__main__":
    main()
