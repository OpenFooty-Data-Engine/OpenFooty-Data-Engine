"""Approve identity for the 57 forward fixtures added after the original 73."""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from openfooty.canonical_fixture_identity import validate_fixture_identity_registry
from openfooty.fixture_readiness_evidence import validate_schedule_evidence_registry
from openfooty.identity_registry import (
    IDENTITY_REGISTRY_VERSION,
    PROJECT_OWNER_REVIEWER_ID,
    validate_identity_registry_snapshot,
)

NOW = "2026-12-19T16:00:00Z"
OWNER_APPROVAL_REF = "owner-approval:all-competitions:2026-12-19"
FORWARD = Path(
    "diagnostics/forward_rebuild_cornerflick250_2026-12-19/"
    "forward_corpus_2026-12-19_793a0ca1ac9eb0f2.json"
)
OLD_TEAM_REGISTRY = Path(
    "data/identity/espn_backfill4_2026-12-19/identity_registry.v1.snapshot.json"
)
BUILT = Path("diagnostics/forward_owner_approved_expanded_all_2026-12-19")
OUTPUT = Path("data/identity/forward_owner_approved_expanded_2026-12-19")

ALIASES = {
    "Liverpool": "Liverpool FC",
    "Osasuna": "CA Osasuna",
    "Villarreal": "Villarreal CF",
    "Barcelona": "FC Barcelona",
    "Real Sociedad": "Real Sociedad de Fútbol",
    "Espanyol": "RCD Espanyol de Barcelona",
    "Hamburg SV": "Hamburger SV",
    "FC Cologne": "1. FC Köln",
    "Borussia M'gladbach": "Borussia Mönchengladbach",
    "Vicenza": "L.R. Vicenza",
    "Excelsior": "SBV Excelsior",
    "Sunderland": "Sunderland AFC",
    "Crystal Palace": "Crystal Palace FC",
    "Aston Villa": "Aston Villa FC",
    "Racing de Santander": "Real Racing Club de Santander",
    "Deportivo de La Coruña": "RC Deportivo La Coruña",
    "Real Madrid": "Real Madrid CF",
    "Getafe": "Getafe CF",
    "Rayo Vallecano": "Rayo Vallecano de Madrid",
    "Real Betis": "Real Betis Balompié",
    "Atalanta": "Atalanta BC",
    "Napoli": "SSC Napoli",
    "Fiorentina": "ACF Fiorentina",
    "Feyenoord": "Feyenoord Rotterdam",
    "Estrela": "CF Estrela da Amadora",
    "Marítimo": "CS Marítimo",
    "Estoril": "GD Estoril Praia",
    "Sporting Braga": "Sporting Clube de Braga",
    "Academico Viseu": "Académico de Viseu FC",
}
MISSING_LINKS = {
    "api-ninjas:team:4e9c6f0bb144cec3361f": "Erzurumspor FK",
    "api-ninjas:team:520fe36fe61f5a1071a2": "UD Las Palmas",
    "api-ninjas:team:a939ea3247c293d93ddb": "CD Sabadell",
    "api-ninjas:team:de658d3186ad3b7f198d": "Real Racing Club de Santander",
}
NEW_TEAM_COUNTRY = {"UD Las Palmas": "ES", "CD Sabadell": "ES"}


def clean(value: object) -> str:
    return str(value or "").strip()


def stable_id(value: str) -> str:
    return str(uuid5(NAMESPACE_URL, value))


def fixture_id(source_id: str, source_fixture_id: str, season_id: str) -> str:
    return stable_id(
        f"openfooty:canonical-fixture:{source_id}:{source_fixture_id}:{season_id}"
    )


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def team_row(name: str, country: str) -> dict:
    return {
        "canonical_team_id": stable_id(
            f"openfooty:canonical-team:{country.casefold()}:{name.casefold()}"
        ),
        "canonical_name": name,
        "country_alpha2": country,
        "association_scope": country,
        "gender": "men",
        "age_group": "senior",
        "team_scope": "first_team",
        "canonical_club_id": None,
        "identity_status": "evidence_reviewed",
        "created_at_utc": NOW,
        "created_by": PROJECT_OWNER_REVIEWER_ID,
        "identity_evidence_refs": [OWNER_APPROVAL_REF],
        "reviewed_at_utc": NOW,
        "reviewer_id": PROJECT_OWNER_REVIEWER_ID,
    }


def link_row(
    *,
    source_id: str,
    source_team_id: str,
    competition_id: str,
    season_id: str,
    canonical_team_id: str,
    observed_name: str,
    source_url: str,
    source_hash: str,
) -> dict:
    return {
        "link_id": stable_id(
            f"openfooty:team-link:{source_id}:{source_team_id}:{competition_id}:{season_id}"
        ),
        "source_id": source_id,
        "source_team_id": source_team_id,
        "source_competition_id": competition_id,
        "source_season_id": season_id,
        "canonical_team_id": canonical_team_id,
        "observed_team_name": observed_name,
        "link_status": "approved",
        "decision_basis": "owner_approved_source_name_and_competition_scope",
        "evidence_refs": [
            f"source-url:{source_url}",
            f"source-row-sha256:{source_hash}",
            OWNER_APPROVAL_REF,
        ],
        "created_at_utc": NOW,
        "created_by": PROJECT_OWNER_REVIEWER_ID,
        "reviewer_id": PROJECT_OWNER_REVIEWER_ID,
        "decided_at_utc": NOW,
    }


def dedupe(rows: list[dict], key: str) -> list[dict]:
    seen: set[str] = set()
    out: list[dict] = []
    for row in rows:
        value = clean(row.get(key))
        if value and value in seen:
            continue
        seen.add(value)
        out.append(row)
    return out


def main() -> None:
    forward = json.loads(FORWARD.read_text(encoding="utf-8"))
    fixtures = {
        row["fixture_id"]: row
        for row in read_csv(Path("data/processed/fixtures.csv"))
    }
    built_fixture_source_ids = {
        row["source_fixture_id"]
        for row in json.loads(
            (BUILT / "fixture_identity_registry.v1.snapshot.json").read_text(
                encoding="utf-8"
            )
        )["canonical_fixtures"]
    }
    selected_ids = {
        row["fixture_id"] for row in forward["records"]
    } | built_fixture_source_ids
    selected = {
        fixture_id: fixtures[fixture_id]
        for fixture_id in selected_ids
        if fixture_id in fixtures
    }
    teams = {
        row["team_id"]: row
        for row in read_csv(Path("data/processed/teams.csv"))
    }
    old = json.loads(OLD_TEAM_REGISTRY.read_text(encoding="utf-8"))
    old_fixture_registry = json.loads(
        Path(
            "data/identity/forward_owner_approved_2026-12-19/"
            "fixture_identity_registry.v1.snapshot.json"
        ).read_text(encoding="utf-8")
    )
    old_fixture_ids = {
        row["source_fixture_id"]
        for row in old_fixture_registry["canonical_fixtures"]
    }
    built = json.loads(
        (BUILT / "identity_registry.v1.snapshot.json").read_text(encoding="utf-8")
    )
    built_fixtures = json.loads(
        (BUILT / "fixture_identity_registry.v1.snapshot.json").read_text(
            encoding="utf-8"
        )
    )
    built_schedule = json.loads(
        (BUILT / "schedule_evidence.v2.snapshot.json").read_text(encoding="utf-8")
    )

    old_team_ids = {row["canonical_team_id"] for row in old["canonical_teams"]}
    by_name = {row["canonical_name"]: row for row in old["canonical_teams"]}
    remap: dict[str, str] = {}
    for row in built["canonical_teams"]:
        if row["canonical_team_id"] in old_team_ids:
            continue
        target = ALIASES.get(row["canonical_name"])
        if target and target in by_name:
            remap[row["canonical_team_id"]] = by_name[target]["canonical_team_id"]

    teams_out = [dict(row) for row in old["canonical_teams"]]
    teams_out += [
        dict(row)
        for row in built["canonical_teams"]
        if row["canonical_team_id"] not in old_team_ids
        and row["canonical_team_id"] not in remap
    ]
    team_by_name = {row["canonical_name"]: row for row in teams_out}

    for name in MISSING_LINKS.values():
        if name not in team_by_name:
            country = NEW_TEAM_COUNTRY.get(name, "GB")
            row = team_row(name, country)
            teams_out.append(row)
            team_by_name[name] = row

    selected_team_ids = {
        fixtures[source_fixture_id][side]
        for source_fixture_id in selected
        for side in ("home_team_id", "away_team_id")
    }
    old_link_ids = {row["link_id"] for row in old["source_links"]}
    links_out = [dict(row) for row in old["source_links"]]
    for row in built["source_links"]:
        if row["link_id"] in old_link_ids or row["source_team_id"] not in selected_team_ids:
            continue
        item = dict(row)
        item["canonical_team_id"] = remap.get(
            item["canonical_team_id"], item["canonical_team_id"]
        )
        links_out.append(item)

    linked_sources = {
        (row["source_id"], row["source_team_id"]) for row in links_out
    }
    for source_team_id, canonical_name in MISSING_LINKS.items():
        source_id = source_team_id.split(":", 1)[0]
        if (source_id, source_team_id) in linked_sources:
            continue
        team = teams[source_team_id]
        fixture = next(
            item
            for item in fixtures.values()
            if item["fixture_id"] in selected
            and source_team_id in {item["home_team_id"], item["away_team_id"]}
        )
        links_out.append(
            link_row(
                source_id=source_id,
                source_team_id=source_team_id,
                competition_id=clean(fixture["competition_id"]),
                season_id=clean(fixture["season_id"]),
                canonical_team_id=team_by_name[canonical_name]["canonical_team_id"],
                observed_name=clean(team.get("name")),
                source_url=clean(team.get("source_url")),
                source_hash=clean(team.get("record_hash")),
            )
        )

    links_out = dedupe(links_out, "link_id")
    kept_team_ids = old_team_ids | {
        row["canonical_team_id"] for row in links_out
    }
    teams_out = [
        row for row in teams_out if row["canonical_team_id"] in kept_team_ids
    ]
    team_by_id = {row["canonical_team_id"]: row for row in teams_out}

    def remap_collection(collection: str) -> list[dict]:
        result: list[dict] = []
        for row in old.get(collection, []):
            if clean(row.get("canonical_team_id")) in team_by_id:
                result.append(dict(row))
        for row in built.get(collection, []):
            item = dict(row)
            item["canonical_team_id"] = remap.get(
                clean(item.get("canonical_team_id")),
                clean(item.get("canonical_team_id")),
            )
            if item["canonical_team_id"] in team_by_id:
                result.append(item)
        if collection == "identity_events":
            result = [
                row
                for row in result
                if row.get("entity_type") != "canonical_team"
                or clean(row.get("entity_id")) in team_by_id
            ]
        return result

    team_registry = {
        "registry_version": IDENTITY_REGISTRY_VERSION,
        "generated_at_utc": NOW,
        "canonical_teams": sorted(
            teams_out, key=lambda row: row["canonical_team_id"]
        ),
        "source_links": sorted(links_out, key=lambda row: row["link_id"]),
        "alias_evidence": dedupe(remap_collection("alias_evidence"), "alias_id"),
        "team_competition_memberships": dedupe(
            remap_collection("team_competition_memberships"), "membership_id"
        ),
        "identity_events": dedupe(remap_collection("identity_events"), "event_id"),
    }

    fixture_records: dict[str, dict] = {}
    for row in built_fixtures["canonical_fixtures"]:
        if row["source_fixture_id"] not in selected:
            continue
        item = dict(row)
        item["home_canonical_team_id"] = remap.get(
            item["home_canonical_team_id"], item["home_canonical_team_id"]
        )
        item["away_canonical_team_id"] = remap.get(
            item["away_canonical_team_id"], item["away_canonical_team_id"]
        )
        fixture_records[item["source_fixture_id"]] = item

    for source_fixture_id in selected:
        if source_fixture_id in fixture_records:
            continue
        fixture = fixtures[source_fixture_id]
        source_id = clean(fixture["source_id"])
        season_id = clean(fixture["season_id"])
        home = clean(fixture["home_team_id"])
        away = clean(fixture["away_team_id"])
        home_link = next(
            (row for row in links_out if row["source_team_id"] == home),
            None,
        )
        away_link = next(
            (row for row in links_out if row["source_team_id"] == away),
            None,
        )
        if not home_link or not away_link:
            raise RuntimeError(f"missing team link for {source_fixture_id}")
        fixture_records[source_fixture_id] = {
            "canonical_fixture_id": fixture_id(
                source_id, source_fixture_id, season_id
            ),
            "source_id": source_id,
            "source_fixture_id": source_fixture_id,
            "source_record_hash": clean(fixture["record_hash"]),
            "competition_id": clean(fixture["competition_id"]),
            "season_id": season_id,
            "home_canonical_team_id": home_link["canonical_team_id"],
            "away_canonical_team_id": away_link["canonical_team_id"],
            "identity_status": "evidence_reviewed",
            "evidence_refs": [
                f"source-url:{clean(fixture['source_url'])}",
                f"source-row-sha256:{clean(fixture['record_hash'])}",
                OWNER_APPROVAL_REF,
            ],
            "created_at_utc": NOW,
            "created_by": PROJECT_OWNER_REVIEWER_ID,
            "reviewer_id": PROJECT_OWNER_REVIEWER_ID,
            "reviewed_at_utc": NOW,
        }

    fixture_registry = {
        "registry_version": "openfooty-fixture-identity-registry-v1",
        "generated_at_utc": NOW,
        "canonical_fixtures": sorted(
            fixture_records.values(),
            key=lambda row: row["canonical_fixture_id"],
        ),
    }

    by_team_date: dict[tuple[str, str], list[str]] = defaultdict(list)
    for source_fixture_id, record in fixture_records.items():
        fixture = fixtures[source_fixture_id]
        for team in (
            record["home_canonical_team_id"],
            record["away_canonical_team_id"],
        ):
            by_team_date[(team, clean(fixture["kickoff_date"]))].append(
                source_fixture_id
            )
    conflicts = {
        source_fixture_id: sorted(set(ids) - {source_fixture_id})
        for ids in by_team_date.values()
        if len(set(ids)) > 1
        for source_fixture_id in ids
    }

    schedule_records: dict[str, dict] = {}
    for row in built_schedule["schedule_evidence"]:
        if row["source_fixture_id"] not in selected:
            continue
        item = dict(row)
        if (
            item["source_fixture_id"] in conflicts
            and item["source_fixture_id"] not in old_fixture_ids
        ):
            item["confirmation_status"] = "conflicted"
        schedule_records[item["source_fixture_id"]] = item

    for source_fixture_id in selected:
        if source_fixture_id in schedule_records:
            continue
        fixture = fixtures[source_fixture_id]
        source_id = clean(fixture["source_id"])
        lifecycle = (
            "live" if clean(fixture["status"]) == "in_progress" else "unknown"
        )
        schedule_records[source_fixture_id] = {
            "source_id": source_id,
            "source_fixture_id": source_fixture_id,
            "source_record_hash": clean(fixture["record_hash"]),
            "competition_id": clean(fixture["competition_id"]),
            "season_id": clean(fixture["season_id"]),
            "lifecycle_status": lifecycle,
            "confirmation_status": (
                "conflicted"
                if source_fixture_id in conflicts or lifecycle != "scheduled"
                else "confirmed"
            ),
            "evidence_refs": [
                f"source-url:{clean(fixture['source_url'])}",
                f"source-row-sha256:{clean(fixture['record_hash'])}",
                f"kickoff-local:{clean(fixture['kickoff_date'])}T"
                f"{clean(fixture['kickoff_time_local'])}",
                OWNER_APPROVAL_REF,
            ],
            "source_publisher": source_id,
            "source_url": clean(fixture["source_url"]),
            "retrieved_at_utc": clean(fixture["retrieved_at_utc"]),
            "payload_sha256": clean(fixture["record_hash"]),
            "retained_artifact_ref": (
                f"data/processed/fixtures.csv#{source_fixture_id}"
            ),
            "reviewer_id": PROJECT_OWNER_REVIEWER_ID,
            "reviewed_at_utc": NOW,
            "kickoff_date": clean(fixture["kickoff_date"]),
            "kickoff_time_local": clean(fixture["kickoff_time_local"]),
            "kickoff_timezone": clean(fixture["kickoff_timezone"]),
            "kickoff_at_utc": None,
        }

    schedule_registry = {
        "registry_version": "openfooty-fixture-schedule-evidence-v2",
        "generated_at_utc": NOW,
        "schedule_evidence": sorted(
            schedule_records.values(),
            key=lambda row: (row["source_id"], row["source_fixture_id"]),
        ),
    }

    validate_identity_registry_snapshot(team_registry)
    validate_fixture_identity_registry(fixture_registry)
    validate_schedule_evidence_registry(schedule_registry)

    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, payload in (
        ("identity_registry.v1.snapshot.json", team_registry),
        ("fixture_identity_registry.v1.snapshot.json", fixture_registry),
        ("schedule_evidence.v2.snapshot.json", schedule_registry),
    ):
        (OUTPUT / name).write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    summary = {
        "status": "APPROVED",
        "selected_fixtures": len(selected),
        "fixture_records": len(fixture_records),
        "schedule_records": len(schedule_records),
        "team_records": len(teams_out),
        "source_links": len(links_out),
        "alias_remaps": len(remap),
        "conflict_fixtures": len(conflicts),
        "conflicts": conflicts,
    }
    (OUTPUT / "approval_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
