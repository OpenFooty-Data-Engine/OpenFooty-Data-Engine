"""OpenLigaDB public no-key API adapter.

Collect provider-native current-season match observations across configured
competitions. Keep the provider response structure available to the project without
requiring canonical team or fixture mapping during collection.
"""

from __future__ import annotations

from ..source_control import require_source_operation

from collections import Counter
import csv
import hashlib
import io
import json
import os
import random
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from ..csv_store import CsvStore
from ..roster_validation import COMPETITION_ROSTERS, audit_competition_roster
from ..laliga_identity_overlay import build_laliga_fixture_identity_outputs
from ..openligadb_model_features import (
    build_openligadb_model_feature_rows,
    summarize_worldcup_model_features,
)

SOURCE_ID = "openligadb"
PARSER_VERSION = "2"
SUPPLEMENTAL_COLLECTION_VERSION = 1
API_ROOT = "https://api.openligadb.de"
SEASON = 2026
CANDIDATE_SHORTCUTS = (
    "pl", "la1", "bl1", "bl2", "it1", "fr1", "nl1", "pt1",
    "ucl", "uel2026", "uecl2026", "wm26",
)
USER_AGENT = (
    "OpenFootyDataEngine/0.2 "
    "(+https://github.com/Cyber-Ghorst/OpenFooty-Data-Engine; contact: repository maintainer)"
)

RETAINED_LALIGA_SNAPSHOT_ARTIFACT_RUN_ID = 44079406971
RETAINED_LALIGA_SNAPSHOT_ARTIFACT_ID = 14327160033
RETAINED_LALIGA_SNAPSHOT_ARTIFACT_NAME = "openfooty-csv-44079406971"
RETAINED_LALIGA_SNAPSHOT_PATH = Path(
    "data/reference/openligadb-laliga-snapshot/provider_match_observations.csv"
)
RETAINED_LALIGA_SNAPSHOT_CSV_SHA256 = (
    "5dc0a07e40d4eda6af019ab2145a83ba874aaf3ab10b877369d5acf0675363d6"
)
RETAINED_LALIGA_SNAPSHOT_TOTAL_ROWS = 1066
RETAINED_LALIGA_SNAPSHOT_LALIGA_ROWS = 380


def fetch_json(path: str, *, timeout: int = 25, opener=urlopen):
    """Fetch a documented public endpoint with bounded retry/backoff."""
    require_source_operation("openligadb", "quarantine_collection")
    request = Request(
        f"{API_ROOT}{path}",
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
    )
    for attempt in range(3):
        try:
            with opener(request, timeout=timeout) as response:
                if response.status != 200:
                    raise RuntimeError(f"HTTP {response.status} for {path}")
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            if error.code != 429 and error.code < 500:
                raise
            if attempt == 2:
                raise
            retry_after = error.headers.get("Retry-After")
            delay = (
                float(retry_after)
                if retry_after and retry_after.isdigit()
                else (2 ** attempt) + random.random()
            )
            time.sleep(min(delay, 30))
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep((2 ** attempt) + random.random())
    raise RuntimeError(f"Unable to retrieve {path}")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def load_retained_laliga_snapshot(
    path: str | Path | None = None,
    *,
    required: bool = False,
) -> tuple[list[dict[str, str]], str | None]:
    """Load the retained La Liga provider snapshot without adding it to the live raw store."""
    snapshot_path = Path(path) if path is not None else RETAINED_LALIGA_SNAPSHOT_PATH
    if not snapshot_path.exists():
        if required:
            raise RuntimeError(
                "Required retained La Liga provider snapshot is missing: "
                f"{snapshot_path}"
            )
        return [], None

    payload = snapshot_path.read_bytes()
    digest = hashlib.sha256(payload).hexdigest()
    if digest != RETAINED_LALIGA_SNAPSHOT_CSV_SHA256:
        raise RuntimeError(
            "Retained La Liga provider snapshot SHA-256 mismatch: "
            f"expected={RETAINED_LALIGA_SNAPSHOT_CSV_SHA256}; actual={digest}"
        )

    rows = list(
        csv.DictReader(io.StringIO(payload.decode("utf-8-sig")))
    )
    if len(rows) != RETAINED_LALIGA_SNAPSHOT_TOTAL_ROWS:
        raise RuntimeError(
            "Retained La Liga provider snapshot row-count mismatch: "
            f"expected={RETAINED_LALIGA_SNAPSHOT_TOTAL_ROWS}; actual={len(rows)}"
        )

    laliga_rows = [
        row for row in rows
        if row.get("source_id") == SOURCE_ID
        and row.get("league_shortcut") == "la1"
        and row.get("league_season") == str(SEASON)
    ]
    if len(laliga_rows) != RETAINED_LALIGA_SNAPSHOT_LALIGA_ROWS:
        raise RuntimeError(
            "Retained La Liga provider snapshot competition-row mismatch: "
            f"expected={RETAINED_LALIGA_SNAPSHOT_LALIGA_ROWS}; "
            f"actual={len(laliga_rows)}"
        )

    keys = {
        (
            row.get("source_id"),
            row.get("league_shortcut"),
            row.get("league_season"),
            row.get("match_id"),
        )
        for row in laliga_rows
    }
    if len(keys) != RETAINED_LALIGA_SNAPSHOT_LALIGA_ROWS:
        raise RuntimeError("Retained La Liga provider snapshot contains duplicate fixture keys")
    if any(not row.get("record_hash") for row in laliga_rows):
        raise RuntimeError("Retained La Liga provider snapshot contains rows without record hashes")

    return laliga_rows, digest


def _merge_provider_observations(
    primary_rows: list[dict[str, str]],
    additional_rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    """Merge by provider-native key, preferring the current persisted raw observation."""
    merged = {}
    for row in [*primary_rows, *additional_rows]:
        key = (
            row.get("source_id"),
            row.get("league_shortcut"),
            row.get("league_season"),
            row.get("match_id"),
        )
        merged.setdefault(key, row)
    return list(merged.values())


def _hash(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _group_order_id(group: dict) -> str | None:
    value = group.get("groupOrderID", group.get("groupOrderId"))
    return str(value) if value is not None else None


def _last_changed_text(value: object) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return str(value.get("lastChangeDateTime") or value.get("dateTime") or value)
    return str(value)


def parse_match_observations(
    league: dict,
    matches: list,
    *,
    retrieved_at_utc: str,
    result_type_catalogue: list | None = None,
) -> list[dict[str, str]]:
    """Preserve provider-native match/result payloads without canonical mapping."""
    rows = []
    for match in matches:
        if not isinstance(match, dict):
            continue
        team1 = match.get("team1") if isinstance(match.get("team1"), dict) else {}
        team2 = match.get("team2") if isinstance(match.get("team2"), dict) else {}
        results = match.get("matchResults")
        if not isinstance(results, list):
            results = []
        result_type_ids_for_match = [
            str(result["resultTypeID"])
            for result in results
            if isinstance(result, dict) and result.get("resultTypeID") is not None
        ]
        match_id = match.get("matchID")
        if match_id is None:
            continue
        rows.append({
            "source_id": SOURCE_ID,
            "league_id": str(league.get("leagueId") or ""),
            "league_name": str(league.get("leagueName") or ""),
            "league_shortcut": str(league.get("leagueShortcut") or ""),
            "league_season": str(league.get("leagueSeason") or ""),
            "match_id": str(match_id),
            "kickoff_utc": str(match.get("matchDateTimeUTC") or ""),
            "match_finished_flag": str(match.get("matchIsFinished") is True).lower(),
            "team1_id": str(team1.get("teamId") or ""),
            "team1_name": str(team1.get("teamName") or ""),
            "team2_id": str(team2.get("teamId") or ""),
            "team2_name": str(team2.get("teamName") or ""),
            "match_results_json": json.dumps(results, sort_keys=True, ensure_ascii=False),
            "result_type_ids_json": json.dumps(result_type_ids_for_match),
            "result_type_catalogue_json": json.dumps(result_type_catalogue or [], sort_keys=True, ensure_ascii=False),
            "last_update_utc": str(match.get("lastUpdateDateTime") or ""),
            "result_verification_status": "unverified",
            "source_url": (
                f"{API_ROOT}/getmatchdata/"
                f"{league.get('leagueShortcut')}/{league.get('leagueSeason')}"
            ),
            "retrieved_at_utc": retrieved_at_utc,
            "parser_version": PARSER_VERSION,
            "source_record_id": str(match_id),
            "record_hash": _hash(match),
        })
    return rows


def parse_shared_observations(match_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Flatten collected OpenLigaDB match data into the shared project observations dataset."""
    observations = []
    for row in match_rows:
        entity_key = (
            f"openligadb:{row['league_shortcut']}:"
            f"{row['league_season']}:{row['match_id']}"
        )
        fixture_fields = {
            "competition_id": row["league_id"],
            "competition_name": row["league_name"],
            "competition_shortcut": row["league_shortcut"],
            "season": row["league_season"],
            "kickoff_utc": row["kickoff_utc"],
            "match_finished_flag": row["match_finished_flag"],
            "home_team_id": row["team1_id"],
            "home_team_name": row["team1_name"],
            "away_team_id": row["team2_id"],
            "away_team_name": row["team2_name"],
            "last_update_utc": row["last_update_utc"],
        }
        result_fields = {}
        result_rows = [
            (index, result)
            for index, result in enumerate(json.loads(row["match_results_json"]))
            if isinstance(result, dict)
        ]
        result_key_counts = Counter(
            (
                str(result.get("resultTypeKind") or result.get("resultTypeID") or "unknown"),
                str(result.get("resultOrderID") or index),
            )
            for index, result in result_rows
        )
        seen_result_keys = Counter()
        for index, result in result_rows:
            kind = str(result.get("resultTypeKind") or result.get("resultTypeID") or "unknown")
            order = str(result.get("resultOrderID") or index)
            result_key = (kind, order)
            field_name = f"score:{kind}:{order}"
            duplicate_index = seen_result_keys[result_key]
            seen_result_keys[result_key] += 1
            if result_key_counts[result_key] > 1 and duplicate_index > 0:
                # Keep the legacy key for the first row so parser migration can
                # replace the old flattened value; suffix subsequent rows so
                # every provider-native duplicate survives without collision.
                duplicate_id = result.get("resultID")
                suffix = f"{duplicate_id if duplicate_id is not None else 'missing'}:row:{index}"
                field_name = f"{field_name}:duplicate:{suffix}"
            result_fields[field_name] = json.dumps(
                result, sort_keys=True, ensure_ascii=False
            )
        for dataset, fields in (("fixtures", fixture_fields), ("results", result_fields)):
            for field_name, observed_value in fields.items():
                stable_key = (SOURCE_ID, dataset, entity_key, field_name)
                observation_id = f"{SOURCE_ID}:{_hash(stable_key)}"
                record = {
                    "observation_id": observation_id,
                    "dataset": dataset,
                    "entity_key": entity_key,
                    "field_name": field_name,
                    "observed_value": str(observed_value),
                    "observed_at_utc": row["retrieved_at_utc"],
                    "source_id": SOURCE_ID,
                    "source_url": row["source_url"],
                    "retrieved_at_utc": row["retrieved_at_utc"],
                    "parser_version": PARSER_VERSION,
                    "source_record_id": row["source_record_id"],
                }
                record["record_hash"] = _hash(record)
                observations.append(record)
    return observations


class OpenLigaDBAdapter:
    source_id = SOURCE_ID
    parser_version = PARSER_VERSION

    def __init__(
        self,
        *,
        fetcher: Callable[[str], object] = fetch_json,
        sleeper: Callable[[float], None] = time.sleep,
    ):
        self.fetcher = fetcher
        self.sleeper = sleeper

    def collect(
        self,
        store: CsvStore,
        *,
        state_path: str | Path,
        force: bool = False,
        telemetry_path: str | Path | None = None,
    ) -> dict:
        """Poll group change markers and refresh changed seasons into the project collection CSV."""
        from ..source_control import require_source_operation

        require_source_operation(SOURCE_ID, "quarantine_collection")
        state_file = Path(state_path)
        state_file.parent.mkdir(parents=True, exist_ok=True)
        retained_laliga_rows, retained_laliga_snapshot_sha256 = load_retained_laliga_snapshot(
            required=os.getenv("OPENLIGADB_REQUIRE_RETAINED_LALIGA_SNAPSHOT", "").casefold()
            in {"1", "true", "yes"}
        )
        # A change-marker cache without its matching observation CSV cannot
        # reconstruct the full dataset, so force a complete refresh in that case.
        force = force or not store.path_for("provider_match_observations").exists()
        try:
            state = json.loads(state_file.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            state = {"last_changed": {}, "supplemental_versions": {}}
        parser_migration_needed = state.get("parser_version") != PARSER_VERSION

        telemetry = {
            "source_id": SOURCE_ID,
            "endpoint_calls_attempted": 0,
            "endpoint_calls_succeeded": 0,
            "endpoint_calls_failed": 0,
            "records_observed": 0,
            "last_endpoint": None,
            "last_outcome": "NOT_STARTED",
        }
        telemetry_file = Path(telemetry_path) if telemetry_path is not None else None

        def persist_telemetry() -> None:
            if telemetry_file is None:
                return
            telemetry_file.parent.mkdir(parents=True, exist_ok=True)
            temporary = telemetry_file.with_suffix(telemetry_file.suffix + ".tmp")
            temporary.write_text(
                json.dumps(telemetry, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            temporary.replace(telemetry_file)

        def fetch(endpoint: str):
            telemetry["endpoint_calls_attempted"] += 1
            telemetry["last_endpoint"] = endpoint
            telemetry["last_outcome"] = "IN_PROGRESS"
            persist_telemetry()
            try:
                payload = self.fetcher(endpoint)
            except Exception:
                telemetry["endpoint_calls_failed"] += 1
                telemetry["last_outcome"] = "FAILED"
                persist_telemetry()
                raise
            telemetry["endpoint_calls_succeeded"] += 1
            telemetry["last_outcome"] = "SUCCEEDED"
            persist_telemetry()
            return payload

        persist_telemetry()
        catalogue = fetch(f"/getavailableleagues/{SEASON}")
        if not isinstance(catalogue, list):
            raise TypeError("OpenLigaDB season catalogue must be a JSON array")
        by_shortcut = {
            str(row.get("leagueShortcut", "")).casefold(): row
            for row in catalogue
            if isinstance(row, dict) and row.get("leagueShortcut")
        }
        # This endpoint documents the semantic kinds for result IDs. We preserve
        # result payloads unchanged until independent score reconciliation.
        result_types = fetch("/getresulttypes")
        if not isinstance(result_types, list):
            result_types = []

        updated = []
        skipped = []
        all_rows = []
        all_supplemental_rows = []
        all_goal_rows = []
        all_match_detail_rows = []
        supplemental_dataset_counts = {}
        supplemental_errors_by_competition = []
        changed_state = dict(state.get("last_changed", {}))
        supplemental_versions = dict(state.get("supplemental_versions", {}))
        for shortcut in CANDIDATE_SHORTCUTS:
            league = by_shortcut.get(shortcut)
            if league is None:
                skipped.append({"shortcut": shortcut, "reason": "not_in_season_catalogue"})
                continue
            current_group = fetch(f"/getcurrentgroup/{shortcut}")
            if not isinstance(current_group, dict):
                skipped.append({"shortcut": shortcut, "reason": "current_group_unavailable"})
                continue
            group_id = _group_order_id(current_group)
            if group_id is None:
                skipped.append({"shortcut": shortcut, "reason": "current_group_id_missing"})
                continue
            marker = fetch(
                f"/getlastchangedate/{shortcut}/{SEASON}/{group_id}"
            )
            markers = {
                "current_group_id": group_id,
                "last_changed": _last_changed_text(marker),
            }
            # One change-marker poll per league per run. This follows the
            # provider's "few requests per day" guidance outside live matches.
            self.sleeper(1.0)
            state_key = f"{shortcut}:{SEASON}"
            prior = changed_state.get(state_key, {})
            has_change = force or not prior or markers != prior
            needs_supplemental_refresh = (
                force
                or supplemental_versions.get(state_key) != SUPPLEMENTAL_COLLECTION_VERSION
            )
            if not has_change and not needs_supplemental_refresh:
                skipped.append({
                    "shortcut": shortcut,
                    "reason": "unchanged_since_last_poll",
                })
                continue
            self.sleeper(1.0)
            matches = fetch(f"/getmatchdata/{shortcut}/{SEASON}")
            if not isinstance(matches, list):
                raise TypeError(f"Match data for {shortcut} must be a JSON array")
            retrieved_at = _utc_now()
            rows = parse_match_observations(
                league,
                matches,
                retrieved_at_utc=retrieved_at,
                result_type_catalogue=result_types,
            )
            all_rows.extend(rows)
            telemetry["records_observed"] += len(rows)
            persist_telemetry()
            supplemental_payloads = {}
            supplemental_errors = []
            supplemental_endpoints = {
                "teams": f"/getavailableteams/{shortcut}/{SEASON}",
                "standings": f"/getbltable/{shortcut}/{SEASON}",
                "group_standings": f"/getgrouptable/{shortcut}/{SEASON}",
                "goalgetters": f"/getgoalgetters/{shortcut}/{SEASON}",
                "matchdays": f"/getavailablegroups/{shortcut}/{SEASON}",
            }
            for dataset, endpoint in supplemental_endpoints.items():
                self.sleeper(1.0)
                try:
                    payload = fetch(endpoint)
                    if isinstance(payload, list):
                        supplemental_payloads[dataset] = payload
                    else:
                        supplemental_errors.append({
                            "dataset": dataset,
                            "endpoint": endpoint,
                            "reason": "unexpected_response_shape",
                        })
                except Exception as error:
                    supplemental_errors.append({
                        "dataset": dataset,
                        "endpoint": endpoint,
                        "reason": f"{type(error).__name__}: {error}",
                    })
            supplemental_payloads["result_types"] = result_types
            supplemental_rows = parse_supplemental_observations(
                league, supplemental_payloads, retrieved_at_utc=retrieved_at
            )
            goal_rows = parse_goal_observations(
                league, matches, retrieved_at_utc=retrieved_at
            )
            match_detail_rows = parse_match_detail_observations(
                league, matches, retrieved_at_utc=retrieved_at
            )
            all_supplemental_rows.extend(supplemental_rows)
            all_goal_rows.extend(goal_rows)
            all_match_detail_rows.extend(match_detail_rows)
            supplemental_dataset_counts[shortcut] = {
                dataset: len(records)
                for dataset, records in supplemental_payloads.items()
            }
            supplemental_errors_by_competition.extend(
                {"shortcut": shortcut, **item} for item in supplemental_errors
            )
            # Version the supplemental collection independently of matchday
            # markers. This performs a one-time backfill after deploying new
            # dataset categories, even when the provider's match data is unchanged.
            # Failed or malformed endpoints remain unversioned and are retried
            # on the next scheduled run.
            if not supplemental_errors:
                supplemental_versions[state_key] = SUPPLEMENTAL_COLLECTION_VERSION
            updated.append({
                "shortcut": shortcut,
                "refresh_reason": (
                    "matchday_changed" if has_change else "supplemental_schema_backfill"
                ),
                "match_rows": len(rows),
                "goal_events": sum(
                    len(match.get("goals", []))
                    for match in matches
                    if isinstance(match, dict) and isinstance(match.get("goals"), list)
                ),
                "supplemental_rows": {
                    dataset: len(records)
                    for dataset, records in supplemental_payloads.items()
                },
                "finished_flags": sum(
                    row["match_finished_flag"] == "true" for row in rows
                ),
                "result_objects": sum(
                    row["match_results_json"] != "[]" for row in rows
                ),
            })
            changed_state[state_key] = markers

        records_written_or_updated = 0
        if all_rows:
            observation_keys = {
                (
                    row["source_id"],
                    row["league_shortcut"],
                    row["league_season"],
                    row["match_id"],
                )
                for row in all_rows
            }
            store.upsert(
                "provider_match_observations",
                all_rows,
                ("source_id", "league_shortcut", "league_season", "match_id"),
            )
            records_written_or_updated = len(observation_keys)
        records_retained = len(store.read("provider_match_observations"))

        # The shared observations dataset makes every collected field available
        # alongside observations from the other source adapters.
        # Rebuild shared match observations once when the parser changes.
        # This is local-only: use persisted provider-native rows, not another
        # provider fetch, so existing records receive the duplicate-preserving
        # representation even when change markers are unchanged.
        match_rows_for_shared = (
            store.read("provider_match_observations")
            if parser_migration_needed
            else all_rows
        )
        shared_rows = (
            parse_shared_observations(
                _merge_provider_observations(
                    match_rows_for_shared,
                    retained_laliga_rows,
                )
            )
            + all_supplemental_rows
            + all_goal_rows
            + all_match_detail_rows
        )
        if shared_rows:
            store.upsert("source_observations", shared_rows, ("observation_id",))
        shared_observations_retained = len(store.read("source_observations"))

        # Re-audit every supported persisted competition on every run,
        # including when its provider change marker is unchanged. The roster
        # references are manually maintained season registers; no league-site
        # crawling is performed. Raw provider observations remain untouched.
        persisted_observations = store.read("provider_match_observations")
        feature_source_observations = _merge_provider_observations(
            persisted_observations,
            retained_laliga_rows,
        )
        roster_summaries = []
        roster_rows = []
        for shortcut, roster_config in COMPETITION_ROSTERS.items():
            competition_observations = [
                row for row in feature_source_observations
                if row.get("league_shortcut") == shortcut
                and row.get("league_season") == str(SEASON)
            ]
            if not competition_observations:
                continue
            summary, audit_records = audit_competition_roster(
                competition_observations,
                **roster_config,
            )
            roster_summaries.append(summary)
            roster_rows.extend(audit_records)

        if roster_rows:
            store.upsert(
                "provider_roster_audits",
                roster_rows,
                ("source_id", "league_shortcut", "league_season", "match_id"),
            )

        # La Liga has a separate fixture-identity overlay and CC0 reference-only
        # additions. These datasets never mutate provider-native observations.
        (
            fixture_identity_rows,
            reference_fixture_additions,
            fixture_identity_summary,
        ) = build_laliga_fixture_identity_outputs(
            feature_source_observations,
            roster_rows,
        )
        if fixture_identity_rows:
            store.upsert(
                "provider_fixture_identity_audits",
                fixture_identity_rows,
                ("source_id", "league_shortcut", "league_season", "match_id"),
            )
        if reference_fixture_additions:
            store.upsert(
                "model_feature_fixture_additions",
                reference_fixture_additions,
                ("source_id", "competition_id", "season_id", "source_record_id"),
            )

        # Independently materialize model features from all retained provider rows.
        # Corrections are validated by event ID, competition and ordered teams;
        # raw provider observations and result arrays remain untouched.
        model_feature_rows = build_openligadb_model_feature_rows(
            feature_source_observations,
            fixture_identity_rows,
        )
        if model_feature_rows:
            store.upsert(
                "model_feature_match_observations",
                model_feature_rows,
                ("source_id", "league_shortcut", "league_season", "match_id"),
            )

        # Verify the feature dataset from disk, not only from the in-memory
        # rows used for the upsert. This makes scheduled-run diagnostics
        # evidence of persistence rather than evidence of attempted writes.
        persisted_model_feature_rows = store.read("model_feature_match_observations")
        persisted_feature_by_key = {
            (
                row["source_id"],
                row["league_shortcut"],
                row["league_season"],
                row["match_id"],
            ): row
            for row in persisted_model_feature_rows
        }
        expected_feature_by_key = {
            (
                row["source_id"],
                row["league_shortcut"],
                row["league_season"],
                row["match_id"],
            ): row
            for row in model_feature_rows
        }
        def matches_persisted_feature(persisted: dict, expected: dict) -> bool:
            if not persisted.get("record_hash"):
                return False
            return all(
                str(persisted.get(field) or "") == str(value or "")
                for field, value in expected.items()
                if field != "record_hash"
            )

        read_back_verified = sum(
            matches_persisted_feature(persisted_feature_by_key.get(key, {}), row)
            for key, row in expected_feature_by_key.items()
        )
        model_feature_persistence_verified = (
            read_back_verified == len(expected_feature_by_key)
        )
        if not model_feature_persistence_verified:
            expected_key_sample = next(iter(expected_feature_by_key), None)
            persisted_key_sample = next(iter(persisted_feature_by_key), None)
            expected_sample = expected_feature_by_key.get(expected_key_sample, {})
            persisted_sample = persisted_feature_by_key.get(persisted_key_sample, {})
            mismatch_fields = [
                field
                for field, value in expected_sample.items()
                if field != "record_hash"
                and str(persisted_sample.get(field) or "") != str(value or "")
            ]
            raise RuntimeError(
                "OpenLigaDB model-feature persistence read-back failed: "
                f"{read_back_verified}/{len(expected_feature_by_key)} rows verified; "
                f"persisted_rows={len(persisted_model_feature_rows)}; "
                f"mismatch_fields={mismatch_fields}"
            )

        corrected_feature_count = sum(
            json.loads(row["model_feature_correction_json"]) is not None
            for row in model_feature_rows
        )
        provider_correction_count = sum(
            (
                correction := json.loads(row["model_feature_correction_json"])
            ) is not None
            and str(correction.get("correction_id", "")).endswith(
                (
                    "-official-result",
                    "-official-after90-correction",
                    "-independent-halftime-adjudication",
                )
            )
            for row in persisted_model_feature_rows
        )
        laliga_kickoff_correction_count = sum(
            row["league_shortcut"] == "la1"
            and bool(row["model_feature_kickoff_utc"])
            and row["model_feature_kickoff_utc"] != row["kickoff_utc"]
            for row in persisted_model_feature_rows
        )
        bundesliga_kickoff_correction_count = sum(
            row["league_shortcut"] == "bl1"
            and bool(row["model_feature_kickoff_utc"])
            and row["model_feature_kickoff_utc"] != row["kickoff_utc"]
            for row in persisted_model_feature_rows
        )
        worldcup_feature_summary = summarize_worldcup_model_features(
            persisted_model_feature_rows
        )

        state_file.write_text(
            json.dumps(
                {
                    "last_changed": changed_state,
                    "supplemental_versions": supplemental_versions,
                    "parser_version": PARSER_VERSION,
                },
                indent=2,
                sort_keys=True,
            ) + "\n",
            encoding="utf-8",
        )
        return {
            "source_id": SOURCE_ID,
            "season": SEASON,
            "target_shortcuts_configured": list(CANDIDATE_SHORTCUTS),
            "target_shortcuts_in_catalogue": [
                shortcut for shortcut in CANDIDATE_SHORTCUTS if shortcut in by_shortcut
            ],
            "target_shortcuts_missing_from_catalogue": [
                shortcut for shortcut in CANDIDATE_SHORTCUTS if shortcut not in by_shortcut
            ],
            "updated_competitions": updated,
            "skipped_competitions": skipped,
            "records_seen": len(all_rows),
            "requests_attempted": telemetry["endpoint_calls_attempted"],
            "requests_succeeded": telemetry["endpoint_calls_succeeded"],
            "requests_failed": telemetry["endpoint_calls_failed"],
            "records_observed": telemetry["records_observed"],
            "request_count_scope": "logical_endpoint_calls; internal HTTP retries are not counted separately",
            "records_written_or_updated": records_written_or_updated,
            "records_retained": records_retained,
            "retained_laliga_snapshot_rows_loaded": len(retained_laliga_rows),
            "retained_laliga_snapshot_sha256": retained_laliga_snapshot_sha256,
            "retained_laliga_snapshot_artifact_run_id": (
                RETAINED_LALIGA_SNAPSHOT_ARTIFACT_RUN_ID
                if retained_laliga_rows else None
            ),
            "model_feature_source_observations": len(feature_source_observations),
            "shared_observations_seen": len(shared_rows),
            "shared_observations_retained": shared_observations_retained,
            "supplemental_dataset_counts": supplemental_dataset_counts,
            "supplemental_collection_version": SUPPLEMENTAL_COLLECTION_VERSION,
            "supplemental_competitions_current": sum(
                version == SUPPLEMENTAL_COLLECTION_VERSION
                for version in supplemental_versions.values()
            ),
            "supplemental_errors": supplemental_errors_by_competition,
            "goal_observations_seen": len(all_goal_rows),
            "match_detail_observations_seen": len(all_match_detail_rows),
            "roster_audits": roster_summaries,
            "roster_audit_rows_written_or_updated": len(roster_rows),
            "fixture_identity_overlay": fixture_identity_summary,
            "fixture_identity_audit_rows_written_or_updated": len(fixture_identity_rows),
            "model_feature_fixture_additions_seen": len(reference_fixture_additions),
            "model_feature_fixture_additions_retained": len(
                store.read("model_feature_fixture_additions")
            ),
            "model_feature_match_observations_written_or_updated": len(model_feature_rows),
            "model_feature_match_observations_retained": len(persisted_model_feature_rows),
            "model_feature_rows_read_back_verified": read_back_verified,
            "model_feature_persistence_verified": model_feature_persistence_verified,
            "model_feature_corrections_applied": corrected_feature_count,
            "provider_correction_rows_persisted": provider_correction_count,
            "laliga_scheduled_kickoff_corrections_persisted": laliga_kickoff_correction_count,
            "bundesliga_kickoff_corrections_persisted": bundesliga_kickoff_correction_count,
            "worldcup_model_feature_summary": worldcup_feature_summary,
            "prediction_ready": False,
            "result_verification_status": "unverified",
            "attribution": (
                "Data from OpenLigaDB (www.openligadb.de), licensed under ODbL 1.0"
            ),
        }


def _observation_records(
    dataset: str,
    entity_key: str,
    fields: dict,
    *,
    source_url: str,
    retrieved_at_utc: str,
    source_record_id: str,
) -> list[dict[str, str]]:
    """Create stable shared observations from one provider-native entity."""
    rows = []
    for field_name, raw_value in fields.items():
        if raw_value is None or raw_value == "":
            continue
        observed_value = (
            json.dumps(raw_value, sort_keys=True, ensure_ascii=False)
            if isinstance(raw_value, (dict, list))
            else str(raw_value)
        )
        stable_key = (SOURCE_ID, dataset, entity_key, field_name)
        record = {
            "observation_id": f"{SOURCE_ID}:{_hash(stable_key)}",
            "dataset": dataset,
            "entity_key": entity_key,
            "field_name": field_name,
            "observed_value": observed_value,
            "observed_at_utc": retrieved_at_utc,
            "source_id": SOURCE_ID,
            "source_url": source_url,
            "retrieved_at_utc": retrieved_at_utc,
            "parser_version": PARSER_VERSION,
            "source_record_id": source_record_id,
        }
        record["record_hash"] = _hash(record)
        rows.append(record)
    return rows


def parse_supplemental_observations(
    league: dict,
    datasets: dict[str, list],
    *,
    retrieved_at_utc: str,
) -> list[dict[str, str]]:
    """Flatten season teams, standings, scorers, groups and result types."""
    shortcut = str(league.get("leagueShortcut") or "")
    season = str(league.get("leagueSeason") or "")
    league_id = str(league.get("leagueId") or "")
    league_name = str(league.get("leagueName") or "")
    metadata = {
        "competition_id": league_id,
        "competition_name": league_name,
        "competition_shortcut": shortcut,
        "season": season,
    }
    id_fields = {
        "teams": ("teamId", "id"),
        "standings": ("teamInfoId", "teamId", "id"),
        "group_standings": ("teamInfoId", "teamId", "id"),
        "goalgetters": ("goalGetterId", "id", "playerId"),
        "matchdays": ("groupID", "groupId", "groupOrderID", "groupOrderId"),
        "result_types": ("id", "resultTypeID", "resultTypeId"),
    }
    endpoint_names = {
        "teams": "getavailableteams",
        "standings": "getbltable",
        "group_standings": "getgrouptable",
        "goalgetters": "getgoalgetters",
        "matchdays": "getavailablegroups",
        "result_types": "getresulttypes",
    }
    observations: list[dict[str, str]] = []
    for dataset, records in datasets.items():
        if not isinstance(records, list):
            continue
        for index, item in enumerate(records):
            if not isinstance(item, dict):
                continue
            entity_id = next(
                (item.get(field) for field in id_fields.get(dataset, ()) if item.get(field) is not None),
                None,
            )
            if entity_id is None:
                entity_id = _hash(item)[:20]
            entity_key = f"openligadb:{shortcut}:{season}:{dataset}:{entity_id}"
            fields = {**metadata, **item}
            endpoint_path = f"/{endpoint_names[dataset]}"
            if dataset != "result_types":
                endpoint_path += f"/{shortcut}/{season}"
            observations.extend(_observation_records(
                dataset,
                entity_key,
                fields,
                source_url=f"{API_ROOT}{endpoint_path}",
                retrieved_at_utc=retrieved_at_utc,
                source_record_id=str(entity_id),
            ))
    return observations


def parse_goal_observations(
    league: dict,
    matches: list,
    *,
    retrieved_at_utc: str,
) -> list[dict[str, str]]:
    """Preserve every goal event and its provider-supplied attributes."""
    observations: list[dict[str, str]] = []
    shortcut = str(league.get("leagueShortcut") or "")
    season = str(league.get("leagueSeason") or "")
    for match in matches:
        if not isinstance(match, dict):
            continue
        match_id = match.get("matchID")
        goals = match.get("goals")
        if match_id is None or not isinstance(goals, list):
            continue
        for index, goal in enumerate(goals):
            if not isinstance(goal, dict):
                continue
            goal_id = goal.get("goalID", goal.get("goalId", index))
            entity_key = f"openligadb:{shortcut}:{season}:{match_id}:goal:{goal_id}"
            fields = {
                "competition_id": str(league.get("leagueId") or ""),
                "competition_name": str(league.get("leagueName") or ""),
                "competition_shortcut": shortcut,
                "season": season,
                "match_id": str(match_id),
                **goal,
            }
            observations.extend(_observation_records(
                "goals",
                entity_key,
                fields,
                source_url=f"{API_ROOT}/getmatchdata/{shortcut}/{season}",
                retrieved_at_utc=retrieved_at_utc,
                source_record_id=str(goal_id),
            ))
    return observations


def parse_match_detail_observations(
    league: dict,
    matches: list,
    *,
    retrieved_at_utc: str,
) -> list[dict[str, str]]:
    """Preserve each complete provider match payload in the shared observation ledger."""
    shortcut = str(league.get("leagueShortcut") or "")
    season = str(league.get("leagueSeason") or "")
    observations: list[dict[str, str]] = []
    for match in matches:
        if not isinstance(match, dict) or match.get("matchID") is None:
            continue
        match_id = str(match["matchID"])
        entity_key = f"openligadb:{shortcut}:{season}:{match_id}:match_details"
        fields = {
            "competition_id": str(league.get("leagueId") or ""),
            "competition_name": str(league.get("leagueName") or ""),
            "competition_shortcut": shortcut,
            "season": season,
            "match_id": match_id,
            "raw_payload": match,
        }
        observations.extend(_observation_records(
            "match_details",
            entity_key,
            fields,
            source_url=f"{API_ROOT}/getmatchdata/{shortcut}/{season}",
            retrieved_at_utc=retrieved_at_utc,
            source_record_id=match_id,
        ))
    return observations
