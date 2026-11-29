"""Build non-decisional official competition-list membership candidates."""
from __future__ import annotations

import argparse
import json
import unicodedata
from pathlib import Path
from typing import Any


def normalize_name(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = value.lower().replace("&", " and ")
    value = "".join(ch if ch.isalnum() else " " for ch in value)
    return " ".join(value.split())


def build_candidates(report: dict[str, Any], registry: dict[str, Any], catalog: dict[str, Any]) -> dict[str, Any]:
    expected_total = sum(len(source["team_names"]) for source in catalog.get("competitions", {}).values())
    if expected_total < 1 or len(report.get("seed_candidates", [])) != expected_total or len(registry.get("canonical_teams", [])) != expected_total:
        raise ValueError("source/registry counts do not match the official competition catalog")
    canonical = {x["canonical_name"]: x for x in registry["canonical_teams"]}
    output = []
    counts: dict[str, int] = {}
    for candidate in report["seed_candidates"]:
        context = candidate.get("fixture_contexts_observed", [])
        if len(context) != 1:
            raise ValueError(f"ambiguous fixture context: {candidate['legacy_team_id']}")
        competition_id = context[0]["competition_id"]
        source = catalog["competitions"].get(competition_id)
        if source is None or source["season_id"] != context[0]["season_id"]:
            raise ValueError(f"official source missing or season mismatch: {competition_id}")
        team = canonical.get(candidate["team_name_exact"])
        if team is None or team["identity_status"] != "source_seeded_unreviewed":
            raise ValueError(f"canonical seed missing or no longer unreviewed: {candidate['team_name_exact']}")
        variant = catalog.get("explicit_name_variants", {}).get(competition_id, {}).get(candidate["team_name_exact"])
        official_name = variant or candidate["team_name_exact"]
        matches = [name for name in source["team_names"] if normalize_name(name) == normalize_name(official_name)]
        if len(matches) != 1:
            raise ValueError(f"official name match not unique for {candidate['team_name_exact']}: {matches}")
        counts[competition_id] = counts.get(competition_id, 0) + 1
        output.append({
            "canonical_team_id": team["canonical_team_id"],
            "legacy_team_id": candidate["legacy_team_id"],
            "candidate_name": candidate["team_name_exact"],
            "official_list_name": matches[0],
            "name_match_method": "explicit_variant_candidate" if variant else "normalized_exact_candidate",
            "competition_id": competition_id,
            "season_id": context[0]["season_id"],
            "official_competition_authority": source["authority"],
            "official_competition_title": source["title"],
            "official_evidence_urls": source["urls"],
            "official_evidence_claim": "candidate appears on the competition organizer's published season team list or table",
            "membership_evidence_status": "official_list_candidate_match",
            "membership_decision": "pending_manual_reviewer_confirmation",
            "identity_decision": "not_reviewed",
            "provider_link_creation_allowed": False,
            "membership_confirmation_allowed": False,
            "alias_acceptance_allowed": False,
        })
    expected = {key: len(value["team_names"]) for key, value in catalog["competitions"].items()}
    if counts != expected:
        raise ValueError(f"candidate counts do not exactly cover official lists: {counts} != {expected}")
    if len({(x["competition_id"], x["official_list_name"]) for x in output}) != len(output):
        raise ValueError("duplicate official competition team match")
    return {
        "audit_version": "openfooty-official-membership-candidates-v1",
        "generated_at_utc": catalog["captured_at_utc"],
        "source_artifact_id": report["source_snapshot"]["artifact_id"],
        "source_artifact_sha256": report["source_snapshot"]["artifact_sha256"],
        "registry_version": registry["registry_version"],
        "decision": "official_membership_evidence_candidates_only",
        "summary": {
            "candidate_rows": len(output),
            "official_list_candidate_matches": len(output),
            "normalized_exact_candidates": sum(x["name_match_method"] == "normalized_exact_candidate" for x in output),
            "explicit_variant_candidates": sum(x["name_match_method"] == "explicit_variant_candidate" for x in output),
            "membership_decisions_confirmed": 0,
            "identity_decisions_made": 0,
            "provider_links_created": 0,
            "aliases_accepted": 0,
            "competition_counts": dict(sorted(counts.items())),
        },
        "limitations": [
            "A competition-list match is candidate evidence for competition participation, not a reviewer decision.",
            "Official list name variants are explicit candidate alignments, not accepted aliases.",
            "A single league-organizer source does not establish upstream independence for other data providers.",
            "No country code, gender, age group, association scope or senior/reserve/youth/womens classification is inferred.",
            "No provider link, alias or confirmed membership is created by this report.",
        ],
        "rows": output,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True)
    parser.add_argument("--registry", required=True)
    parser.add_argument("--catalog", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    def read(path):
        return json.loads(Path(path).read_text(encoding="utf-8"))
    result = build_candidates(read(args.report), read(args.registry), read(args.catalog))
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["summary"], ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
