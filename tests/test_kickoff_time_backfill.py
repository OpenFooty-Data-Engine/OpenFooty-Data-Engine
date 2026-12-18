import json
from pathlib import Path

from openfooty.completion_queue import _load_team_aliases, _name_resolver
from openfooty.csv_store import CsvStore
from openfooty.field_provenance import field_value_hash
from openfooty.kickoff_time_backfill import backfill_kickoff_times


def _store(tmp_path: Path, *, local: str = "") -> CsvStore:
    store = CsvStore(tmp_path)
    store.write_many_atomic(
        {
            "teams": [
                {"team_id": "t1", "name": "FC Barcelona", "country": "Spain"},
                {"team_id": "t2", "name": "Real Sociedad", "country": "Spain"},
            ],
            "fixtures": [
                {
                    "fixture_id": "f1",
                    "competition_id": "es-laliga",
                    "season_id": "es-laliga:2026-27",
                    "home_team_id": "t1",
                    "away_team_id": "t2",
                    "kickoff_date": "2026-12-20",
                    "kickoff_time_local": local,
                    "kickoff_timezone": "Europe/Madrid",
                    "status": "scheduled",
                }
            ],
        }
    )
    return store


def _observation(
    store: CsvStore,
    *,
    source_id: str = "goal-api",
    kickoff_utc: str = "2026-12-20T19:00:00Z",
    kickoff_date: str = "2026-12-20",
    source_url: str = "https://goal-api.com/documentation",
) -> None:
    base = {
        "dataset": "fixtures",
        "entity_key": f"esp-la-liga|{kickoff_date}|barcelona|real sociedad",
        "source_id": source_id,
        "source_url": source_url,
        "source_record_id": f"{source_id}-record-1",
        "retrieved_at_utc": "2026-12-16T00:00:00Z",
    }
    rows = [
        {**base, "field_name": "competition_id", "observed_value": "esp-la-liga"},
        {**base, "field_name": "home_team", "observed_value": "Barcelona"},
        {**base, "field_name": "away_team", "observed_value": "Real Sociedad"},
        {**base, "field_name": "kickoff_date", "observed_value": kickoff_date},
        {**base, "field_name": "kickoff_utc", "observed_value": kickoff_utc},
    ]
    existing = store.read("source_observations")
    store.write("source_observations", [*existing, *rows])


def _aliases(tmp_path: Path) -> Path:
    path = tmp_path / "aliases.json"
    path.write_text(
        json.dumps(
            {
                "aliases": [
                    {"provider_name": "Barcelona", "canonical_display_name": "FC Barcelona"},
                    {"provider_name": "Real Sociedad", "canonical_display_name": "Real Sociedad"},
                ]
            }
        ),
        encoding="utf-8",
    )
    return path


def test_backfill_fills_local_from_unique_utc(tmp_path):
    store = _store(tmp_path)
    _observation(store)

    report = backfill_kickoff_times(
        store, aliases_path=_aliases(tmp_path), generated_at_utc="2026-12-16T00:00:00Z"
    )

    assert report["summary"]["filled"] == 1
    fixture = store.read("fixtures")[0]
    assert fixture["kickoff_time_local"] == "20:00"
    assert report["filled"][0]["sources"] == ["goal-api"]


def test_backfill_skips_conflicting_utc(tmp_path):
    store = _store(tmp_path)
    _observation(store, source_id="goal-api", kickoff_utc="2026-12-20T19:00:00Z")
    _observation(store, source_id="other-provider", kickoff_utc="2026-12-20T20:00:00Z")

    report = backfill_kickoff_times(store, aliases_path=_aliases(tmp_path))

    assert report["summary"]["filled"] == 0
    assert report["summary"]["skipped_conflicting_utc"] == 1
    assert store.read("fixtures")[0]["kickoff_time_local"] == ""


def test_official_name_variants_resolve_to_canonical_names():
    resolve = _name_resolver(_load_team_aliases(None))

    assert resolve("Sport-Club Freiburg") == "sc freiburg"
    assert resolve("SV Elversberg") == "sv 07 elversberg"
    assert resolve("SV 07 Elversberg") == "sv 07 elversberg"
    assert resolve("TSG Hoffenheim") == "tsg 1899 hoffenheim"
    assert resolve("TSG 1899 Hoffenheim") == "tsg 1899 hoffenheim"


def test_backfill_uses_official_canonical_name_variants(tmp_path):
    store = CsvStore(tmp_path)
    store.write_many_atomic(
        {
            "teams": [
                {"team_id": "t1", "name": "SC Freiburg", "country": "Germany"},
                {"team_id": "t2", "name": "SC Paderborn 07", "country": "Germany"},
            ],
            "fixtures": [
                {
                    "fixture_id": "f1",
                    "competition_id": "de-bundesliga",
                    "season_id": "de-bundesliga:2026-27",
                    "home_team_id": "t1",
                    "away_team_id": "t2",
                    "kickoff_date": "2027-01-30",
                    "kickoff_time_local": "",
                    "kickoff_timezone": "Europe/Berlin",
                    "status": "scheduled",
                }
            ],
        }
    )
    base = {
        "dataset": "fixtures",
        "entity_key": "de bundesliga|2027-01-30|sport club freiburg|sc paderborn 07",
        "source_id": "bundesliga-official",
        "source_url": "https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/19",
        "retrieved_at_utc": "2026-12-17T00:00:00Z",
    }
    store.write(
        "source_observations",
        [
            {**base, "field_name": "competition_id", "observed_value": "de-bundesliga"},
            {**base, "field_name": "home_team", "observed_value": "Sport-Club Freiburg"},
            {**base, "field_name": "away_team", "observed_value": "SC Paderborn 07"},
            {**base, "field_name": "kickoff_date", "observed_value": "2027-01-30"},
            {**base, "field_name": "kickoff_utc", "observed_value": "2027-01-30T14:30:00Z"},
        ],
    )

    report = backfill_kickoff_times(store)

    assert report["summary"]["filled"] == 1
    assert store.read("fixtures")[0]["kickoff_time_local"] == "15:30"


def test_backfill_ignores_football_data_midnight_placeholder(tmp_path):
    store = _store(tmp_path)
    _observation(
        store,
        source_id="football-data-org",
        kickoff_utc="2026-12-20T00:00:00Z",
        source_url="https://api.football-data.org/v4/matches",
    )
    _observation(store, source_id="bundesliga-official", kickoff_utc="2026-12-20T19:00:00Z")

    report = backfill_kickoff_times(store, aliases_path=_aliases(tmp_path))

    assert report["summary"]["filled"] == 1
    assert report["summary"]["skipped_conflicting_utc"] == 0
    assert store.read("fixtures")[0]["kickoff_time_local"] == "20:00"


def test_backfill_does_not_fill_from_football_data_midnight_placeholder(tmp_path):
    store = _store(tmp_path)
    _observation(
        store,
        source_id="football-data-org",
        kickoff_utc="2026-12-20T00:00:00Z",
        source_url="https://api.football-data.org/v4/matches",
    )

    report = backfill_kickoff_times(store, aliases_path=_aliases(tmp_path))

    assert report["summary"]["filled"] == 0
    assert report["summary"]["skipped_date_only_utc"] == 1
    assert store.read("fixtures")[0]["kickoff_time_local"] == ""


def test_backfill_skips_ambiguous_dst_clock(tmp_path):
    store = _store(tmp_path)
    fixture = store.read("fixtures")[0]
    fixture["kickoff_date"] = "2026-10-25"
    store.write("fixtures", [fixture])
    _observation(store, kickoff_utc="2026-10-25T00:30:00Z", kickoff_date="2026-10-25")

    report = backfill_kickoff_times(store, aliases_path=_aliases(tmp_path))

    assert report["summary"]["filled"] == 0
    assert report["summary"]["skipped_ambiguous_local_time"] == 1


def test_backfill_skips_utc_that_moves_to_another_local_date(tmp_path):
    store = _store(tmp_path)
    _observation(store, kickoff_utc="2026-12-19T20:00:00Z")

    report = backfill_kickoff_times(store, aliases_path=_aliases(tmp_path))

    assert report["summary"]["filled"] == 0
    assert report["summary"]["skipped_date_mismatch"] == 1


def test_backfill_does_not_overwrite_existing_local_clock(tmp_path):
    store = _store(tmp_path, local="21:00")
    _observation(store)

    report = backfill_kickoff_times(store, aliases_path=_aliases(tmp_path))

    assert report["summary"]["filled"] == 0
    assert store.read("fixtures")[0]["kickoff_time_local"] == "21:00"


def test_backfill_corrects_date_when_two_grounded_sources_agree(tmp_path):
    store = _store(tmp_path)
    _observation(
        store, source_id="goal-api", kickoff_utc="2026-12-19T19:00:00Z", kickoff_date="2026-12-19"
    )
    _observation(
        store,
        source_id="football-data-org",
        kickoff_utc="2026-12-19T19:00:00Z",
        kickoff_date="2026-12-19",
        source_url="https://api.football-data.org/v4/matches",
    )

    report = backfill_kickoff_times(
        store,
        aliases_path=_aliases(tmp_path),
        adjudicate_date_conflicts=True,
    )

    fixture = store.read("fixtures")[0]
    assert report["summary"]["filled"] == 1
    assert report["summary"]["date_corrected"] == 1
    assert report["summary"]["date_corrected_by_two_sources"] == 1
    assert fixture["kickoff_date"] == "2026-12-19"
    assert fixture["kickoff_time_local"] == "20:00"
    assert report["filled"][0]["date_correction_basis"] == "two_sources"


def test_backfill_corrects_date_even_when_local_clock_already_exists(tmp_path):
    store = _store(tmp_path, local="15:00")
    _observation(
        store, source_id="goal-api", kickoff_utc="2026-12-19T19:00:00Z", kickoff_date="2026-12-19"
    )
    _observation(
        store,
        source_id="football-data-org",
        kickoff_utc="2026-12-19T19:00:00Z",
        kickoff_date="2026-12-19",
        source_url="https://api.football-data.org/v4/matches",
    )

    report = backfill_kickoff_times(
        store,
        aliases_path=_aliases(tmp_path),
        adjudicate_date_conflicts=True,
    )

    fixture = store.read("fixtures")[0]
    assert report["summary"]["date_corrected"] == 1
    assert report["summary"]["filled"] == 1
    assert report["summary"]["local_corrected"] == 1
    assert fixture["kickoff_date"] == "2026-12-19"
    assert fixture["kickoff_time_local"] == "20:00"
    assert report["filled"][0]["previous_kickoff_time_local"] == "15:00"


def test_backfill_rejects_single_source_date_correction_by_default(tmp_path):
    store = _store(tmp_path)
    _observation(store, kickoff_utc="2026-12-19T19:00:00Z", kickoff_date="2026-12-19")

    report = backfill_kickoff_times(
        store,
        aliases_path=_aliases(tmp_path),
        adjudicate_date_conflicts=True,
    )

    assert report["summary"]["filled"] == 0
    assert report["summary"]["skipped_date_correction_insufficient_sources"] == 1
    assert store.read("fixtures")[0]["kickoff_date"] == "2026-12-20"


def test_backfill_allows_football_data_single_provider_date_correction(tmp_path):
    store = _store(tmp_path)
    _observation(
        store,
        source_id="football-data-org",
        kickoff_utc="2026-12-18T19:00:00Z",
        kickoff_date="2026-12-18",
        source_url="https://api.football-data.org/v4/matches",
    )

    report = backfill_kickoff_times(
        store,
        aliases_path=_aliases(tmp_path),
        adjudicate_date_conflicts=True,
        allow_single_provider_date_correction=True,
    )

    fixture = store.read("fixtures")[0]
    assert report["summary"]["date_corrected_by_single_provider"] == 1
    assert fixture["kickoff_date"] == "2026-12-18"
    assert report["filled"][0]["date_correction_basis"] == "single_provider"


def test_backfill_allows_official_single_provider_date_correction(tmp_path):
    store = _store(tmp_path)
    _observation(
        store,
        source_id="bundesliga-official",
        kickoff_utc="2026-12-18T19:00:00Z",
        kickoff_date="2026-12-18",
        source_url="https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/15",
    )

    report = backfill_kickoff_times(
        store,
        aliases_path=_aliases(tmp_path),
        adjudicate_date_conflicts=True,
        allow_single_provider_date_correction=True,
    )

    fixture = store.read("fixtures")[0]
    assert report["summary"]["date_corrected_by_single_provider"] == 1
    assert fixture["kickoff_date"] == "2026-12-18"
    assert report["filled"][0]["date_correction_basis"] == "single_provider"


def test_backfill_does_not_correct_date_for_finished_fixture(tmp_path):
    store = _store(tmp_path)
    fixture = store.read("fixtures")[0]
    fixture["status"] = "finished"
    fixture["home_score"] = "2"
    fixture["away_score"] = "1"
    store.write("fixtures", [fixture])
    _observation(
        store, source_id="goal-api", kickoff_utc="2026-12-19T19:00:00Z", kickoff_date="2026-12-19"
    )
    _observation(
        store,
        source_id="football-data-org",
        kickoff_utc="2026-12-19T19:00:00Z",
        kickoff_date="2026-12-19",
        source_url="https://api.football-data.org/v4/matches",
    )

    report = backfill_kickoff_times(
        store,
        aliases_path=_aliases(tmp_path),
        adjudicate_date_conflicts=True,
    )

    assert report["summary"]["skipped_date_correction_unsafe"] == 1
    assert store.read("fixtures")[0]["kickoff_date"] == "2026-12-20"


def test_canonical_collector_ingests_goal_before_backfilling():
    workflow = Path(".github/workflows/collect-football-data.yml").read_text(encoding="utf-8")

    assert "actions: read" in workflow
    assert workflow.index("Ingest GOAL API quarantine observations") < workflow.index(
        "Backfill local kickoff clocks from provider UTC"
    )
    assert workflow.index("Extract football-data.org observations") < workflow.index(
        "Ingest football-data.org observations"
    )
    assert workflow.index("Ingest football-data.org observations") < workflow.index(
        "Backfill local kickoff clocks from provider UTC"
    )
    assert workflow.index("Fetch football-data.org past and upcoming matches") < workflow.index(
        "Extract football-data.org historical observations"
    )
    assert "--days-ahead 45" in workflow
    assert workflow.index("Extract football-data.org historical observations") < workflow.index(
        "Ingest football-data.org historical observations"
    )
    assert workflow.index("Ingest football-data.org historical observations") < workflow.index(
        "Backfill local kickoff clocks from provider UTC"
    )
    assert "openfooty backfill-kickoff-time" in workflow
    assert "--adjudicate-date-conflicts" in workflow
    assert "--allow-single-provider-date-correction" in workflow


def test_backfill_records_official_kickoff_provenance(tmp_path):
    store = _store(tmp_path)
    _observation(
        store,
        source_id="laliga-official",
        source_url="https://www.laliga.com/en-GB/laliga-easports/results?week=10",
    )

    report = backfill_kickoff_times(store, aliases_path=_aliases(tmp_path))

    assert report["summary"]["provenance_rows_written"] == 2
    provenance = store.read("fixture_field_provenance")
    assert len(provenance) == 2
    row = next(item for item in provenance if item["field_name"] == "kickoff_time_local")
    assert row["fixture_id"] == "f1"
    assert row["source_id"] == "laliga-official"
    assert row["source_record_id"] == "laliga-official-record-1"
    assert row["authority_class"] == "OFFICIAL"
    assert row["field_value_hash"] == field_value_hash("20:00")
    assert len(row["evidence_observation_id"]) == 64
    assert row["promotion_id"].startswith("kickoff-backfill:")


def test_backfill_provenance_is_idempotent(tmp_path):
    store = _store(tmp_path)
    _observation(store, source_id="laliga-official")

    backfill_kickoff_times(store, aliases_path=_aliases(tmp_path))
    first = store.read("fixture_field_provenance")
    backfill_kickoff_times(store, aliases_path=_aliases(tmp_path))
    second = store.read("fixture_field_provenance")

    assert len(first) == 2
    assert second == first


def test_backfill_records_date_correction_provenance(tmp_path):
    store = _store(tmp_path)
    _observation(
        store,
        source_id="laliga-official",
        kickoff_utc="2026-12-19T19:00:00Z",
        kickoff_date="2026-12-19",
    )
    _observation(
        store,
        source_id="football-data-org",
        kickoff_utc="2026-12-19T19:00:00Z",
        kickoff_date="2026-12-19",
        source_url="https://api.football-data.org/v4/matches",
    )

    report = backfill_kickoff_times(
        store,
        aliases_path=_aliases(tmp_path),
        adjudicate_date_conflicts=True,
    )

    assert report["summary"]["date_corrected"] == 1
    by_field = {row["field_name"]: row for row in store.read("fixture_field_provenance")}
    assert by_field["kickoff_date"]["source_id"] == "laliga-official"
    assert by_field["kickoff_date"]["field_value_hash"] == field_value_hash("2026-12-19")
    assert by_field["kickoff_time_local"]["source_id"] == "laliga-official"


def test_backfill_skips_provenance_without_source_url(tmp_path):
    store = _store(tmp_path)
    _observation(store, source_id="laliga-official", source_url="")

    report = backfill_kickoff_times(store, aliases_path=_aliases(tmp_path))

    assert report["summary"]["filled"] == 1
    assert report["summary"]["provenance_skipped_missing_evidence"] == 1
    assert store.read("fixture_field_provenance") == []


def test_backfill_does_not_downgrade_official_provenance(tmp_path):
    store = _store(tmp_path, local="20:00")
    store.write(
        "fixture_field_provenance",
        [
            {
                "fixture_id": "f1",
                "field_name": "kickoff_time_local",
                "field_value_hash": field_value_hash("20:00"),
                "source_id": "laliga-official",
                "source_url": "https://www.laliga.com/en-GB/laliga-easports/results?week=10",
                "source_record_id": "official-record",
                "evidence_observation_id": "b" * 64,
                "promotion_id": "official-bootstrap",
                "authority_class": "OFFICIAL",
                "verified_at_utc": "2026-12-15T00:00:00Z",
                "valid_from_utc": "2026-12-15T00:00:00Z",
                "valid_to_utc": "",
                "provenance_status": "VERIFIED",
            }
        ],
    )
    _observation(store, source_id="goal-api")

    report = backfill_kickoff_times(store, aliases_path=_aliases(tmp_path))

    rows = store.read("fixture_field_provenance")
    assert report["summary"]["provenance_backfilled_existing"] == 0
    assert len(rows) == 1
    assert rows[0]["source_id"] == "laliga-official"
    assert rows[0]["provenance_status"] == "VERIFIED"
