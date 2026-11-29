from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_official_membership_candidates import build_candidates  # noqa: E402, E501


def sample():
    names = ["Club A", "Club B"]
    candidates = []
    teams = []
    for i, name in enumerate(names):
        candidates.append({
            "legacy_team_id": f"openfootball:team:{i:020x}",
            "team_name_exact": name,
            "fixture_contexts_observed": [{"competition_id":"eng-pl","season_id":"eng-pl:2026-27"}],
        })
        teams.append({"canonical_name":name,"canonical_team_id":f"00000000-0000-4000-8000-{i:012x}","identity_status":"source_seeded_unreviewed"})
    return (
        {"source_snapshot":{"artifact_id":123,"artifact_sha256":"a"*64},"seed_candidates":candidates},
        {"registry_version":"v1","canonical_teams":teams},
        {"captured_at_utc":"2026-11-29T12:55:00Z","competitions":{"eng-pl":{"season_id":"eng-pl:2026-27","authority":"PL","title":"PL 2026/27","urls":["https://example.invalid/pl"],"team_names":names}},"explicit_name_variants":{}},
    )


def test_matches_exact_official_list_candidates_without_deciding_membership():
    report, registry, catalog = sample()
    result = build_candidates(report, registry, catalog)
    assert result["summary"]["official_list_candidate_matches"] == 2
    assert result["summary"]["membership_decisions_confirmed"] == 0
    assert all(row["membership_decision"] == "pending_manual_reviewer_confirmation" for row in result["rows"])
    assert all(row["membership_confirmation_allowed"] is False for row in result["rows"])


def test_explicit_name_variant_is_not_accepted_as_alias():
    report, registry, catalog = sample()
    catalog["explicit_name_variants"] = {"eng-pl":{"Club A":"Club B"}}
    with pytest.raises(ValueError, match="duplicate official competition team match"):
        build_candidates(report, registry, catalog)


def test_ambiguous_or_missing_official_name_fails_closed():
    report, registry, catalog = sample()
    catalog["competitions"]["eng-pl"]["team_names"] = ["Club A", "Different Club"]
    with pytest.raises(ValueError, match="official name match not unique"):
        build_candidates(report, registry, catalog)


def test_season_mismatch_fails_closed():
    report, registry, catalog = sample()
    catalog["competitions"]["eng-pl"]["season_id"] = "eng-pl:2025-26"
    with pytest.raises(ValueError, match="season mismatch"):
        build_candidates(report, registry, catalog)


def test_registry_team_must_remain_unreviewed():
    report, registry, catalog = sample()
    registry["canonical_teams"][0]["identity_status"] = "verified"
    with pytest.raises(ValueError, match="no longer unreviewed"):
        build_candidates(report, registry, catalog)
