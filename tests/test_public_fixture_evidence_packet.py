import json
import re
from pathlib import Path

from openfooty.fixture_verification import FIELD_NAMES

REGISTER = (
    Path(__file__).resolve().parents[1]
    / "docs"
    / "SOURCE_FAMILY_LINEAGE_REGISTER_2026-11-21.md"
)

PACKET = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "public_evidence"
    / "fixture_anomaly_observations_2026-11-21.json"
)


def test_public_evidence_packet_has_unique_fixture_keys_and_valid_fields():
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    cases = packet["cases"]
    assert len(cases) == 74

    keys = []
    source_families = {}
    for case in cases:
        fixture = case["fixture"]
        key = (
            fixture["home_team_name"],
            fixture["away_team_name"],
            fixture["tournament_name"],
            fixture["date_utc"],
        )
        keys.append(key)
        assert set(case["field_results"]).issubset(set(FIELD_NAMES))
        for field_name, result in case["field_results"].items():
            assert result["outcome"] in {
                "match", "alias_only", "mismatch", "uncertain", "not_found", "not_checked"
            }
            if "adjudication" in result:
                assert field_name == "status"
            for evidence in result.get("evidence", []):
                assert evidence["source_id"]
                assert evidence["source_family_id"]
                assert evidence["independence_status"] == "unknown"
                assert evidence["url"].startswith(("https://", "http://"))
                assert evidence["retrieved_at_utc"].endswith("Z")
                assert evidence["observed_value"].strip()
                previous = source_families.setdefault(
                    evidence["source_id"], evidence["source_family_id"]
                )
                assert previous == evidence["source_family_id"]

    assert len(keys) == len(set(keys))



def test_source_family_aliases_do_not_double_count_publishers():
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    family_by_source = {}
    for case in packet["cases"]:
        for result in case["field_results"].values():
            for evidence in result.get("evidence", []):
                family_by_source[evidence["source_id"]] = evidence["source_family_id"]

    assert family_by_source["insport-macedonia"] == "unresolved:insport"
    assert family_by_source["rethnea-sports"] == "unresolved:rethnea"
    assert family_by_source["epsm-program"] == family_by_source["eps-macedonia"]
    assert family_by_source["fshf"] == family_by_source["fshf-official"]
    assert family_by_source["fshf-match-search"] == family_by_source["fshf-official"]



def test_packet_has_expected_publisher_family_count_after_alias_grouping():
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    families = {
        evidence["source_family_id"]
        for case in packet["cases"]
        for result in case["field_results"].values()
        for evidence in result.get("evidence", [])
    }
    assert len(families) == 82



def test_new_official_fixture_cases_preserve_alias_and_uncertainty_outcomes():
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    cases = {
        item["fixture"]["home_team_name"]: item
        for item in packet["cases"]
    }

    baynounah = cases["Baynounah SC"]["field_results"]
    assert baynounah["home_team"]["outcome"] == "alias_only"
    assert baynounah["competition"]["outcome"] == "alias_only"
    assert baynounah["status"]["outcome"] == "match"

    dibba = cases["Dibba Al-Hisn"]["field_results"]
    assert dibba["away_team"]["outcome"] == "alias_only"
    assert dibba["competition"]["outcome"] == "alias_only"
    assert dibba["status"]["outcome"] == "match"

    turbina = cases["KF Turbina Cërrik"]["field_results"]
    assert turbina["home_team"]["outcome"] == "alias_only"
    assert turbina["kickoff_utc"]["outcome"] == "uncertain"
    assert turbina["status"]["outcome"] == "match"

    etropole = cases["PFC Etropole Etropole"]["field_results"]
    assert etropole["home_team"]["outcome"] == "alias_only"
    assert etropole["away_team"]["outcome"] == "alias_only"
    assert etropole["kickoff_utc"]["outcome"] == "match"
    assert etropole["status"]["outcome"] == "match"

    ludogorets = cases["Ludogorets II"]["field_results"]
    assert ludogorets["home_team"]["outcome"] == "alias_only"
    assert ludogorets["away_team"]["outcome"] == "alias_only"
    assert ludogorets["kickoff_utc"]["outcome"] == "match"
    assert ludogorets["status"]["outcome"] == "match"

    olympia = cases["Olympia Yerevan"]["field_results"]
    assert olympia["away_team"]["outcome"] == "alias_only"
    assert olympia["kickoff_utc"]["outcome"] == "match"

    veleciku = cases["FK Veleçiku Koplik"]["field_results"]
    assert veleciku["kickoff_utc"]["outcome"] == "uncertain"
    assert veleciku["status"]["outcome"] == "match"

    vllaznia = cases["KFF Vllaznia"]["field_results"]
    assert vllaznia["kickoff_utc"]["outcome"] == "uncertain"
    assert vllaznia["status"]["outcome"] == "uncertain"

    central = cases["Central Argentino de La Banda"]["field_results"]
    assert central["home_team"]["outcome"] == "alias_only"
    assert central["kickoff_utc"]["outcome"] == "match"
    assert central["status"]["adjudication"] == "scheduled"

    andorra = cases["UE Santa Coloma"]["field_results"]
    assert andorra["away_team"]["outcome"] == "alias_only"
    assert andorra["kickoff_utc"]["outcome"] == "match"

    albania = cases["Partizani U17"]["field_results"]
    assert albania["kickoff_utc"]["outcome"] == "uncertain"
    assert albania["status"]["outcome"] == "match"

    armenia = cases["FC Ararat"]["field_results"]
    assert armenia["away_team"]["outcome"] == "alias_only"
    assert armenia["competition"]["outcome"] == "alias_only"
    assert armenia["kickoff_utc"]["outcome"] == "match"

    argentina = cases["Talleres Remedios de Escalada"]["field_results"]
    assert argentina["home_team"]["outcome"] == "alias_only"
    assert argentina["competition"]["outcome"] == "alias_only"
    assert argentina["kickoff_utc"]["outcome"] == "match"

    spartak = cases["FK Spartak Varna"]["field_results"]
    assert spartak["home_team"]["outcome"] == "alias_only"
    assert spartak["away_team"]["outcome"] == "alias_only"
    assert spartak["kickoff_utc"]["outcome"] == "match"

    bermuda = cases["Devonshire Cougars"]["field_results"]
    assert bermuda["kickoff_utc"]["outcome"] == "match"
    assert bermuda["status"]["outcome"] == "uncertain"

    orient = cases["Oriente Petrolero"]["field_results"]
    assert orient["away_team"]["outcome"] == "alias_only"
    assert orient["kickoff_utc"]["outcome"] == "match"
    assert orient["status"]["outcome"] == "match"

    sloga_case = cases["FK Sloga Doboj U17"]
    assert sloga_case["fixture"]["tournament_name"] == "Premijer omladinska liga BiH U-17"
    sloga = sloga_case["field_results"]
    assert sloga["home_team"]["outcome"] == "alias_only"
    assert sloga["away_team"]["outcome"] == "alias_only"
    assert sloga["kickoff_utc"]["outcome"] == "not_found"
    assert sloga["status"]["outcome"] == "not_found"

    houtvenne = cases["KFC Houtvenne"]["field_results"]
    assert houtvenne["home_team"]["outcome"] == "alias_only"
    assert houtvenne["competition"]["outcome"] == "alias_only"
    assert houtvenne["kickoff_utc"]["outcome"] == "match"

    jedinstvo = cases["NK Jedinstvo Bihać"]["field_results"]
    assert jedinstvo["home_team"]["outcome"] == "alias_only"
    assert jedinstvo["away_team"]["outcome"] == "match"
    assert jedinstvo["kickoff_utc"]["outcome"] == "match"

    unis = cases["FK UNIS Vogošća"]["field_results"]
    assert unis["home_team"]["outcome"] == "alias_only"
    assert unis["away_team"]["outcome"] == "alias_only"
    assert unis["kickoff_utc"]["outcome"] == "match"

    kas_eupen = cases["KAS Eupen"]["field_results"]
    assert kas_eupen["away_team"]["outcome"] == "alias_only"
    assert kas_eupen["kickoff_utc"]["outcome"] == "mismatch"
    assert kas_eupen["status"]["outcome"] == "match"

    marconi = cases["Marconi Stallions"]["field_results"]
    assert marconi["status"]["outcome"] == "uncertain"
    assert all(marconi[field]["evidence"] for field in FIELD_NAMES)

    new_families = {
        evidence["source_family_id"]
        for case in packet["cases"]
        for result in case["field_results"].values()
        for evidence in result.get("evidence", [])
    }
    assert {
        "unresolved:legentusfc",
        "unresolved:club-marconi",
        "unresolved:australian-championship",
        "unresolved:proleague",
        "unresolved:kfchoutvenne",
        "unresolved:skroeselare",
        "unresolved:fkigman",
        "unresolved:chernomorepfc",
        "unresolved:bermudafa",
        "unresolved:royalgazette",
        "unresolved:orientepetrolero",
        "unresolved:diez",
        "unresolved:ffa",
        "unresolved:360flashgramshit",
        "unresolved:abc-futbol",
        "unresolved:soloascenso",
        "unresolved:bfu-tournaments",
        "unresolved:marek1915",
        "unresolved:fcbansko",
    }.issubset(new_families)


def test_every_packet_source_family_has_a_lineage_register_entry():
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    families = {
        evidence["source_family_id"]
        for case in packet["cases"]
        for result in case["field_results"].values()
        for evidence in result.get("evidence", [])
    }
    register = REGISTER.read_text(encoding="utf-8")
    registered = set(
        re.findall(r"^\|\s*`(unresolved:[^`]+)`\s*\|", register, flags=re.MULTILINE)
    )

    assert families == registered


def test_three_partial_country_fields_have_official_federation_evidence():
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    cases = {
        item["fixture"]["home_team_name"]: item
        for item in packet["cases"]
    }

    chadlington = cases["Chadlington"]["field_results"]["country"]
    assert chadlington["outcome"] == "match"
    assert {item["source_id"] for item in chadlington["evidence"]} == {
        "witney-league",
        "the-fa",
    }

    chios = cases["AO Pyrgos Pyrgiou"]["field_results"]["country"]
    assert chios["outcome"] == "match"
    assert "epo" in {item["source_id"] for item in chios["evidence"]}

    macedonia = cases["AMS Nikopoli B"]["field_results"]["country"]
    assert macedonia["outcome"] == "match"
    assert "epo" in {item["source_id"] for item in macedonia["evidence"]}

def test_carshalton_aveley_alias_preserves_exact_provider_fixture_key():
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    case = next(
        item
        for item in packet["cases"]
        if item["fixture"]["home_team_name"] == "Carshalton Athletic"
    )
    assert case["fixture"]["away_team_name"] == "Aveley FC"
    away = case["field_results"]["away_team"]
    assert away["outcome"] == "alias_only"
    assert {item["observed_value"] for item in away["evidence"]} == {"Aveley"}

def test_fussball_de_provisional_fixture_remains_uncertain():
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    case = next(
        item
        for item in packet["cases"]
        if item["fixture"]["home_team_name"] == "Viktoria Mitte U17"
    )
    assert case["fixture"]["away_team_name"] == "SC Borsigwalde U17"
    assert case["field_results"]["kickoff_utc"]["outcome"] == "uncertain"
    status = case["field_results"]["status"]
    assert status["outcome"] == "uncertain"
    assert "vorläufige Spiele" in status["evidence"][0]["observed_value"]



def test_fpf_camacha_fixture_is_fully_corroborated_without_independence_credit():
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    case = next(
        item for item in packet["cases"]
        if item["fixture"]["home_team_name"] == "AD Camacha"
    )
    assert case["fixture"]["away_team_name"] == "CD Cinfães"
    fields = case["field_results"]
    assert set(fields) == set(FIELD_NAMES)
    assert all(fields[name]["outcome"] == "match" for name in FIELD_NAMES)
    assert fields["status"]["adjudication"] == "scheduled"
    for result in fields.values():
        for evidence in result["evidence"]:
            assert evidence["source_id"] == "fpf-official"
            assert evidence["source_family_id"] == "unresolved:fpf"
            assert evidence["independence_status"] == "unknown"
            assert evidence["event_context"]["kickoff_utc"] == "2026-11-21T15:00:00Z"


def test_v10_lineage_registry_keeps_fpf_upstream_independence_unknown():
    registry_path = (
        Path(__file__).resolve().parents[1]
        / "data" / "public_evidence" / "source_lineage_registry_2026-11-24.json"
    )
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    status = {
        item["source_family_id"]: item["status"]
        for item in registry["provider_independence"]
    }
    assert status["unresolved:fpf"] == "unknown"
    inventory = {
        item["source_family_id"]: item
        for item in registry["source_family_inventory"]
    }
    assert inventory["unresolved:fpf"]["source_ids"] == ["fpf-official"]
    assert registry["scope"]["full_packet_case_count"] == 71
    assert registry["scope"]["full_packet_evidence_observation_count"] == 504
    assert registry["scope"]["sample_metrics_status"] == "baseline_before_v10_update_pending_offline_rebuild"


def test_fpf_covilha_fixture_uses_club_kickoff_and_federation_result():
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    case = next(
        item for item in packet["cases"]
        if item["fixture"]["home_team_name"] == "SC Covilhã"
    )
    assert case["fixture"]["away_team_name"] == "Lusitano Ginásio Clube"
    fields = case["field_results"]
    assert fields["home_team"]["outcome"] == "match"
    assert fields["away_team"]["outcome"] == "alias_only"
    assert fields["competition"]["outcome"] == "alias_only"
    assert fields["country"]["outcome"] == "match"
    assert fields["kickoff_utc"]["outcome"] == "match"
    assert fields["status"]["outcome"] == "match"
    assert fields["status"]["adjudication"] == "scheduled"
    assert fields["kickoff_utc"]["evidence"][0]["source_id"] == "sportingdacovilha"
    assert fields["kickoff_utc"]["evidence"][0]["event_context"]["kickoff_utc"] == "2026-11-21T16:00:00Z"
    assert fields["away_team"]["evidence"][0]["source_family_id"] == "unresolved:fpf"


def test_v11_lineage_registry_keeps_fpf_and_club_upstream_unknown():
    registry_path = (
        Path(__file__).resolve().parents[1]
        / "data" / "public_evidence" / "source_lineage_registry_2026-11-24_v11.json"
    )
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    status = {
        item["source_family_id"]: item["status"]
        for item in registry["provider_independence"]
    }
    assert status["unresolved:fpf"] == "unknown"
    assert status["unresolved:sportingdacovilha"] == "unknown"
    inventory = {
        item["source_family_id"]: item
        for item in registry["source_family_inventory"]
    }
    assert inventory["unresolved:fpf"]["observation_count"] == 12
    assert inventory["unresolved:sportingdacovilha"]["observation_count"] == 1
    assert registry["scope"]["full_packet_case_count"] == 72
    assert registry["scope"]["full_packet_evidence_observation_count"] == 510
    assert registry["scope"]["sample_metrics_status"] == "baseline_before_v11_update_pending_offline_rebuild"


def test_afbraga_fixture_uses_official_scheduled_programme():
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    case = next(
        item for item in packet["cases"]
        if item["fixture"]["home_team_name"] == "Santiago Mascotelos"
    )
    assert case["fixture"]["away_team_name"] == "FC Marinhas"
    fields = case["field_results"]
    assert fields["home_team"]["outcome"] == "alias_only"
    assert fields["away_team"]["outcome"] == "match"
    assert fields["competition"]["outcome"] == "alias_only"
    assert fields["country"]["outcome"] == "match"
    assert fields["kickoff_utc"]["outcome"] == "match"
    assert fields["status"]["outcome"] == "match"
    assert fields["status"]["adjudication"] == "scheduled"
    for result in fields.values():
        evidence = result["evidence"][0]
        assert evidence["source_id"] == "afbraga"
        assert evidence["source_family_id"] == "unresolved:afbraga"
        assert evidence["independence_status"] == "unknown"
        assert evidence["event_context"]["kickoff_utc"] == "2026-11-21T15:00:00Z"


def test_v12_lineage_registry_keeps_afbraga_upstream_unknown():
    registry_path = (
        Path(__file__).resolve().parents[1]
        / "data" / "public_evidence" / "source_lineage_registry_2026-11-24_v12.json"
    )
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    status = {
        item["source_family_id"]: item["status"]
        for item in registry["provider_independence"]
    }
    assert status["unresolved:afbraga"] == "unknown"
    inventory = {
        item["source_family_id"]: item
        for item in registry["source_family_inventory"]
    }
    assert inventory["unresolved:afbraga"]["observation_count"] == 6
    assert registry["scope"]["full_packet_case_count"] == 73
    assert registry["scope"]["full_packet_evidence_observation_count"] == 516
    assert registry["scope"]["sample_metrics_status"] == "baseline_before_v12_update_pending_offline_rebuild"


def test_afalgarve_fixture_preserves_updated_and_superseded_schedule_dates():
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    case = next(
        item for item in packet["cases"]
        if item["fixture"]["home_team_name"] == "Lusitano FC VRSA"
    )
    assert case["fixture"]["away_team_name"] == "GD Lagoa"
    fields = case["field_results"]
    assert fields["home_team"]["outcome"] == "alias_only"
    assert fields["away_team"]["outcome"] == "match"
    assert fields["competition"]["outcome"] == "alias_only"
    assert fields["country"]["outcome"] == "match"
    assert fields["kickoff_utc"]["outcome"] == "match"
    assert fields["status"]["outcome"] == "match"
    assert fields["status"]["adjudication"] == "scheduled"
    kickoff_evidence = fields["kickoff_utc"]["evidence"]
    assert len(kickoff_evidence) == 3
    assert kickoff_evidence[0]["event_context"]["kickoff_utc"] == "2026-11-21T15:00:00Z"
    assert kickoff_evidence[2]["event_context"]["rescheduled_from_kickoff_utc"] == "2026-11-22T15:00:00Z"
    assert kickoff_evidence[2]["event_context"]["rescheduled_to_kickoff_utc"] == "2026-11-21T15:00:00Z"
    assert all(item["source_family_id"] == "unresolved:afalgarve" for item in kickoff_evidence)


def test_v13_lineage_registry_keeps_afalgarve_upstream_unknown():
    registry_path = (
        Path(__file__).resolve().parents[1]
        / "data" / "public_evidence" / "source_lineage_registry_2026-11-24_v13.json"
    )
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    status = {
        item["source_family_id"]: item["status"]
        for item in registry["provider_independence"]
    }
    assert status["unresolved:afalgarve"] == "unknown"
    inventory = {
        item["source_family_id"]: item
        for item in registry["source_family_inventory"]
    }
    assert inventory["unresolved:afalgarve"]["observation_count"] == 9
    assert registry["scope"]["full_packet_case_count"] == 74
    assert registry["scope"]["full_packet_evidence_observation_count"] == 525
    assert registry["scope"]["sample_metrics_status"] == "baseline_before_v13_update_pending_offline_rebuild"


def test_afsetubal_withdrawal_supports_cancelled_paio_pires_fixture():
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    case = next(
        item for item in packet["cases"]
        if item["fixture"]["home_team_name"] == "Paio Pires FC U16"
    )
    assert case["fixture"]["away_team_name"] == "Charneca U16"
    fields = case["field_results"]
    assert fields["home_team"]["outcome"] == "alias_only"
    assert fields["away_team"]["outcome"] == "alias_only"
    assert fields["competition"]["outcome"] == "alias_only"
    assert fields["country"]["outcome"] == "match"
    assert fields["kickoff_utc"]["outcome"] == "match"
    assert fields["status"]["outcome"] == "match"
    assert fields["status"]["adjudication"] == "cancelled"
    assert fields["status"]["evidence"][1]["event_context"]["status"] == "not_assessed"
    assert fields["status"]["evidence"][1]["source_family_id"] == "unresolved:afsetubal"


def test_v14_lineage_registry_keeps_afsetubal_upstream_unknown():
    registry_path = (
        Path(__file__).resolve().parents[1]
        / "data" / "public_evidence" / "source_lineage_registry_2026-11-24_v14.json"
    )
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    status = {
        item["source_family_id"]: item["status"]
        for item in registry["provider_independence"]
    }
    assert status["unresolved:afsetubal"] == "unknown"
    inventory = {
        item["source_family_id"]: item
        for item in registry["source_family_inventory"]
    }
    assert inventory["unresolved:afsetubal"]["observation_count"] == 7
    assert registry["scope"]["full_packet_case_count"] == 75
    assert registry["scope"]["full_packet_evidence_observation_count"] == 532
    assert registry["scope"]["sample_metrics_status"] == "baseline_before_v14_update_pending_offline_rebuild"


def test_fferj_botafogo_vasco_fixture_has_exact_brt_to_utc_conversion():
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    case = next(
        item for item in packet["cases"]
        if item["fixture"]["home_team_name"] == "Botafogo U20"
    )
    assert case["fixture"]["away_team_name"] == "Vasco da Gama U20"
    fields = case["field_results"]
    assert fields["home_team"]["outcome"] == "alias_only"
    assert fields["away_team"]["outcome"] == "alias_only"
    assert fields["competition"]["outcome"] == "alias_only"
    assert fields["country"]["outcome"] == "match"
    assert fields["kickoff_utc"]["outcome"] == "match"
    assert fields["status"]["outcome"] == "match"
    assert fields["status"]["adjudication"] == "scheduled"
    assert fields["kickoff_utc"]["evidence"][0]["event_context"]["kickoff_utc"] == "2026-11-21T18:00:00Z"
    assert all(e["source_family_id"] == "unresolved:fferj" for f in fields.values() for e in f["evidence"])


def test_v15_lineage_registry_keeps_fferj_upstream_unknown():
    registry_path = (
        Path(__file__).resolve().parents[1]
        / "data" / "public_evidence" / "source_lineage_registry_2026-11-24_v15.json"
    )
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    status = {
        item["source_family_id"]: item["status"]
        for item in registry["provider_independence"]
    }
    assert status["unresolved:fferj"] == "unknown"
    inventory = {
        item["source_family_id"]: item
        for item in registry["source_family_inventory"]
    }
    assert inventory["unresolved:fferj"]["observation_count"] == 7
    assert registry["scope"]["full_packet_case_count"] == 76
    assert registry["scope"]["full_packet_evidence_observation_count"] == 539
    assert registry["scope"]["sample_metrics_status"] == "baseline_before_v15_update_pending_offline_rebuild"
