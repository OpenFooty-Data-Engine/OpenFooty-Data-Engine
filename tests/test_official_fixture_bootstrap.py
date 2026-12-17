import hashlib
import json
from pathlib import Path

from openfooty.csv_store import CsvStore
from openfooty.official_fixture_bootstrap import build_official_fixture_bootstrap

SOURCE_ID = "test-official"
COMPETITION_ID = "test-league"
SEASON_ID = "test-league:2026-27"
RETRIEVED = "2026-12-17T19:14:42Z"
SOURCE_URL = "https://example.test/fixtures"

PROFILE = {
    "schema_version": "federation-source-profiles-v1",
    "profiles": [{
        "source_id": SOURCE_ID,
        "publisher": "Test League",
        "competition_id": COMPETITION_ID,
        "season_id": SEASON_ID,
        "timezone": "Europe/London",
        "pages": [{"url": SOURCE_URL, "parser": "json", "parser_config": {}}],
        "field_map": {},
        "collection_enabled": True,
        "bootstrap_enabled": True,
        "qualification_status": "IDENTITY_QUALIFIED",
        "request_budget": {"max_requests": 1},
    }],
}


def _store(tmp_path: Path) -> CsvStore:
    store = CsvStore(tmp_path / "processed")
    for dataset in (
        "competitions",
        "seasons",
        "teams",
        "team_aliases",
        "fixtures",
        "results",
        "source_observations",
        "fixture_field_provenance",
    ):
        store.write(dataset, [])
    return store


def _profile_path(tmp_path: Path) -> Path:
    path = tmp_path / "profiles.json"
    path.write_text(json.dumps(PROFILE), encoding="utf-8")
    return path


def _observation(
    *,
    source_record_id: str,
    field_name: str,
    value: str,
    dataset: str = "fixtures",
) -> dict[str, str]:
    digest = hashlib.sha256(
        f"{source_record_id}|{field_name}|{value}".encode("utf-8")
    ).hexdigest()
    return {
        "observation_id": digest,
        "dataset": dataset,
        "entity_key": f"{COMPETITION_ID}|{source_record_id}",
        "field_name": field_name,
        "observed_value": value,
        "observed_at_utc": RETRIEVED,
        "source_id": SOURCE_ID,
        "source_url": SOURCE_URL,
        "retrieved_at_utc": RETRIEVED,
        "parser_version": "provider-observation-v1",
        "source_record_id": source_record_id,
        "record_hash": "",
    }


def _fixture(
    store: CsvStore,
    *,
    source_record_id: str,
    home: str = "Alpha",
    away: str = "Beta",
    kickoff_utc: str = "2026-12-19T15:00:00Z",
    local: str = "15:00",
    date: str = "2026-12-19",
    timezone: str = "Europe/London",
    status: str = "scheduled",
    home_score: str = "",
    away_score: str = "",
    result_status: str = "final",
    home_team_id: str = "",
    away_team_id: str = "",
) -> None:
    fields = {
        "competition_id": COMPETITION_ID,
        "season_id": SEASON_ID,
        "home_team": home,
        "away_team": away,
        "kickoff_utc": kickoff_utc,
        "kickoff_date": date,
        "kickoff_time_local": local,
        "kickoff_timezone": timezone,
        "status": status,
        "round": "1",
    }
    if home_score:
        fields["home_score"] = home_score
        fields["away_score"] = away_score
        fields["result_status"] = result_status
    if home_team_id:
        fields["home_team_id"] = home_team_id
        fields["away_team_id"] = away_team_id
    rows = []
    for field_name, value in fields.items():
        dataset = "results" if field_name in {
            "home_score", "away_score", "result_status"
        } else "fixtures"
        rows.append(_observation(
            source_record_id=source_record_id,
            field_name=field_name,
            value=value,
            dataset=dataset,
        ))
    store.append("source_observations", rows)


def test_dry_run_reports_ready_fixture_without_writing(tmp_path):
    store = _store(tmp_path)
    _fixture(store, source_record_id="m1")

    report = build_official_fixture_bootstrap(
        store, profile_path=_profile_path(tmp_path), apply=False
    )

    assert report["summary"]["fixtures_ready"] == 1
    assert report["summary"]["fixtures_written"] == 0
    assert report["summary"]["canonical_writes"] is False
    assert report["competitions"][0]["status"] == "READY"
    assert store.read("fixtures") == []


def test_apply_writes_fixture_result_teams_and_official_provenance(tmp_path):
    store = _store(tmp_path)
    _fixture(
        store,
        source_record_id="m1",
        status="completed",
        home_score="2",
        away_score="1",
        result_status="completed",
    )

    report = build_official_fixture_bootstrap(
        store, profile_path=_profile_path(tmp_path), apply=True
    )

    assert report["summary"]["fixtures_written"] == 1
    assert report["summary"]["results_written"] == 1
    assert report["summary"]["teams_written"] == 2
    assert report["summary"]["canonical_writes"] is True

    fixture = store.read("fixtures")[0]
    assert fixture["fixture_id"].startswith("official:fixture:")
    assert fixture["competition_id"] == COMPETITION_ID
    assert fixture["kickoff_date"] == "2026-12-19"
    assert fixture["kickoff_time_local"] == "15:00"
    assert fixture["kickoff_timezone"] == "Europe/London"
    assert fixture["status"] == "completed"
    assert fixture["source_id"] == SOURCE_ID

    result = store.read("results")[0]
    assert result["fixture_id"] == fixture["fixture_id"]
    assert (result["home_score"], result["away_score"]) == ("2", "1")
    assert result["result_status"] == "final"

    teams = {row["team_id"]: row["name"] for row in store.read("teams")}
    assert teams[fixture["home_team_id"]] == "Alpha"
    assert teams[fixture["away_team_id"]] == "Beta"

    provenance = store.read("fixture_field_provenance")
    assert provenance
    assert {row["authority_class"] for row in provenance} == {"OFFICIAL"}
    assert {row["provenance_status"] for row in provenance} == {"VERIFIED"}
    assert all(row["fixture_id"] == fixture["fixture_id"] for row in provenance)


def test_existing_canonical_competition_is_never_bootstrapped(tmp_path):
    store = _store(tmp_path)
    _fixture(store, source_record_id="m1")
    store.write("fixtures", [{
        "fixture_id": "existing:fixture:1",
        "competition_id": COMPETITION_ID,
        "season_id": SEASON_ID,
        "home_team_id": "existing:team:1",
        "away_team_id": "existing:team:2",
        "kickoff_date": "2026-12-19",
        "kickoff_time_local": "15:00",
        "kickoff_timezone": "Europe/London",
        "status": "scheduled",
        "venue": "",
        "round": "1",
    }])

    report = build_official_fixture_bootstrap(
        store, profile_path=_profile_path(tmp_path), apply=True
    )

    assert report["competitions"][0]["status"] == "SKIPPED_EXISTING_CANONICAL_FIXTURES"
    assert len(store.read("fixtures")) == 1


def test_incomplete_kickoff_is_rejected(tmp_path):
    store = _store(tmp_path)
    _fixture(
        store,
        source_record_id="m1",
        kickoff_utc="",
        local="",
        date="2026-12-19",
    )

    report = build_official_fixture_bootstrap(
        store, profile_path=_profile_path(tmp_path), apply=True
    )

    assert report["summary"]["fixtures_ready"] == 0
    assert report["rejections"][0]["reason"] == "KICKOFF_MISSING"
    assert store.read("fixtures") == []


def test_conflicting_local_clock_is_rejected(tmp_path):
    store = _store(tmp_path)
    _fixture(store, source_record_id="m1", local="16:00")

    report = build_official_fixture_bootstrap(
        store, profile_path=_profile_path(tmp_path), apply=True
    )

    assert report["summary"]["fixtures_ready"] == 0
    assert report["rejections"][0]["reason"] == "KICKOFF_CLOCK_CONFLICT"


def test_completed_fixture_without_score_is_rejected(tmp_path):
    store = _store(tmp_path)
    _fixture(store, source_record_id="m1", status="completed")

    report = build_official_fixture_bootstrap(
        store, profile_path=_profile_path(tmp_path), apply=True
    )

    assert report["summary"]["fixtures_ready"] == 0
    assert report["rejections"][0]["reason"] == "COMPLETED_WITHOUT_SCORE"


def test_invalid_kickoff_timestamp_is_rejected_without_crashing(tmp_path):
    store = _store(tmp_path)
    _fixture(store, source_record_id="m1", kickoff_utc="not-a-timestamp")

    report = build_official_fixture_bootstrap(
        store, profile_path=_profile_path(tmp_path), apply=True
    )

    assert report["summary"]["fixtures_ready"] == 0
    assert report["rejections"][0]["reason"] == "TIMESTAMP_INVALID"


def test_team_ids_are_reused_across_fixtures(tmp_path):
    store = _store(tmp_path)
    _fixture(store, source_record_id="m1")
    _fixture(
        store,
        source_record_id="m2",
        home="Gamma",
        away="Alpha",
        kickoff_utc="2026-12-20T15:00:00Z",
        date="2026-12-20",
    )

    build_official_fixture_bootstrap(
        store, profile_path=_profile_path(tmp_path), apply=True
    )

    fixtures = store.read("fixtures")
    assert len(fixtures) == 2
    assert len(store.read("teams")) == 3
    assert {row["name"] for row in store.read("teams")} == {"Alpha", "Beta", "Gamma"}


def test_second_apply_is_idempotent(tmp_path):
    store = _store(tmp_path)
    _fixture(store, source_record_id="m1")

    build_official_fixture_bootstrap(
        store, profile_path=_profile_path(tmp_path), apply=True
    )
    second = build_official_fixture_bootstrap(
        store, profile_path=_profile_path(tmp_path), apply=True
    )

    assert second["competitions"][0]["status"] == "SKIPPED_EXISTING_CANONICAL_FIXTURES"
    assert len(store.read("fixtures")) == 1


def test_provider_team_ids_are_aliases_not_canonical_identity(tmp_path):
    store = _store(tmp_path)
    _fixture(
        store,
        source_record_id="m1",
        home_team_id="10",
        away_team_id="20",
    )
    _fixture(
        store,
        source_record_id="m2",
        home="Alpha",
        away="Gamma",
        home_team_id="11",
        away_team_id="30",
        kickoff_utc="2026-12-20T15:00:00Z",
        date="2026-12-20",
    )

    build_official_fixture_bootstrap(
        store, profile_path=_profile_path(tmp_path), apply=True
    )

    fixtures = store.read("fixtures")
    assert fixtures[0]["home_team_id"] == fixtures[1]["home_team_id"]
    aliases = store.read("team_aliases")
    alpha_aliases = [
        row for row in aliases
        if row["team_id"] == fixtures[0]["home_team_id"]
    ]
    assert {row["source_team_id"] for row in alpha_aliases} == {"10", "11"}
    assert {row["alias"] for row in alpha_aliases} == {"Alpha"}
