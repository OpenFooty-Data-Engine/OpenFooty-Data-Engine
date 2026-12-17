import json

from openfooty.official_source_discovery import (
    FEDERATION_SOURCE_AVAILABLE,
    OFFICIAL_SOURCE_REGISTERED,
    build_official_source_discovery,
    write_discovery_reports,
)


def test_inventory_marks_registered_and_discovered_competitions():
    fixtures = [
        {
            "fixture_id": "f1",
            "competition_id": "eng-pl",
            "season_id": "eng-pl:2026-27",
            "kickoff_date": "2027-01-01",
            "kickoff_time_local": "",
            "kickoff_timezone": "Europe/London",
        },
        {
            "fixture_id": "f2",
            "competition_id": "pt-primeira-liga",
            "season_id": "pt-primeira-liga:2026-27",
            "kickoff_date": "2027-01-02",
            "kickoff_time_local": "20:00",
            "kickoff_timezone": "Europe/Lisbon",
        },
    ]
    targets = [
        {"competition_id": "eng-premier-league", "name": "Premier League", "coverage_ids": ["eng-pl"]},
        {"competition_id": "pt-primeira-liga", "name": "Primeira Liga", "coverage_ids": ["pt-primeira-liga"]},
    ]
    official = [
        {"source_id": "liga-portugal-official", "competition_id": "pt-primeira-liga", "adapter": "liga_portugal"}
    ]
    candidates = [
        {
            "source_id": "premierleague-official",
            "name": "Premier League",
            "competition_ids": ["eng-pl"],
            "url": "https://www.premierleague.com/fixtures",
            "collector_type": "embedded_data",
            "candidate_state": FEDERATION_SOURCE_AVAILABLE,
            "technical_status": "TECHNICALLY_ACCESSIBLE",
        }
    ]

    report = build_official_source_discovery(
        fixtures, targets, official, candidates
    )

    by_id = {row["competition_id"]: row for row in report["competitions"]}
    assert by_id["eng-pl"]["state"] == FEDERATION_SOURCE_AVAILABLE
    assert by_id["eng-pl"]["missing_kickoff_clock"] == 1
    assert by_id["pt-primeira-liga"]["state"] == OFFICIAL_SOURCE_REGISTERED
    assert report["summary"]["fixtures_missing_kickoff_clock"] == 1
    assert report["summary"]["by_state"][OFFICIAL_SOURCE_REGISTERED] == 1


def test_discovery_writes_all_five_reports(tmp_path):
    report = build_official_source_discovery(
        [{"fixture_id": "f1", "competition_id": "eng-pl", "kickoff_date": "2027-01-01"}],
        [{"competition_id": "eng-premier-league", "coverage_ids": ["eng-pl"]}],
        [],
        [],
    )
    paths = write_discovery_reports(report, tmp_path)
    assert set(paths) == {"catalogue", "registry", "coverage", "health", "collection"}
    assert all(path.exists() for path in paths.values())
    assert json.loads(paths["catalogue"].read_text())["schema_version"] == "official-source-discovery-v1"
