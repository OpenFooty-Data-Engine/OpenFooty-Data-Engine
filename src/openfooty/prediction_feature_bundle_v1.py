"""Build a companion, versioned feature-contract bundle for one v2 fixture response.

The bundle is transport and validation metadata only. It never calculates model
scores, calls providers, writes canonical data, or makes a fixture prediction.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

from openfooty.cross_source_fixture_identity import (
    CrossSourceFixtureIdentityError,
    validate_cross_source_fixture_identity,
)
from openfooty.prediction_contract_v2 import validate_prediction_response_v2

CONTRACT_SCHEMAS = {
    "strength_of_schedule": "strength-of-schedule-feature.v1.schema.json",
    "standings_reconstruction": "standings-reconstruction.v1.schema.json",
    "official_standings_comparison": "official-standings-comparison.v1.schema.json",
    "table_ranking": "table-ranking.v1.schema.json",
}
IDENTITY_FIELDS = (
    "fixture_id", "competition_id", "season_id",
    "home_team_id", "away_team_id", "kickoff_at_utc",
    "source_id", "source_fixture_id",
)


class PredictionFeatureBundleError(ValueError):
    """Raised when a prediction feature bundle cannot be safely constructed."""


def _canonical_bytes(value: Mapping[str, Any]) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"),
        ensure_ascii=False, allow_nan=False,
    ).encode("utf-8")


def _sha256(value: Mapping[str, Any]) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _parse_utc(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _fixture_identity(response: Mapping[str, Any]) -> dict[str, Any] | None:
    fixture = response.get("fixture")
    if not isinstance(fixture, Mapping):
        return None
    canonical = fixture.get("canonical_identity")
    kickoff = fixture.get("kickoff")
    source = fixture.get("source_identity")
    if not isinstance(canonical, Mapping) or not isinstance(kickoff, Mapping):
        return None
    source = source if isinstance(source, Mapping) else {}
    return {
        "fixture_id": canonical.get("fixture_id"),
        "competition_id": fixture.get("competition_id"),
        "season_id": fixture.get("season_id"),
        "home_team_id": canonical.get("home_team_id"),
        "away_team_id": canonical.get("away_team_id"),
        "kickoff_at_utc": kickoff.get("kickoff_at_utc"),
        "source_id": source.get("source_id"),
        "source_fixture_id": source.get("source_fixture_id"),
    }


def _not_supplied() -> dict[str, Any]:
    return {
        "status": "NOT_SUPPLIED",
        "binding_status": "NOT_CHECKED",
        "contract_version": None,
        "feature_eligible": False,
        "binding": None,
        "payload": None,
        "payload_sha256": None,
        "validation_errors": [],
    }


def _contract_entry(
    name: str,
    wrapper: Any,
    fixture: Mapping[str, Any],
    schema_dir: Path,
) -> dict[str, Any]:
    if wrapper is None:
        return _not_supplied()
    if not isinstance(wrapper, Mapping):
        entry = _not_supplied()
        entry.update(status="INVALID", validation_errors=["wrapper_must_be_object"])
        return entry

    binding = wrapper.get("binding")
    payload = wrapper.get("payload")
    binding_copy = dict(binding) if isinstance(binding, Mapping) else None
    payload_copy = dict(payload) if isinstance(payload, Mapping) else None
    contract_version = None
    if isinstance(payload, Mapping):
        contract_version = payload.get("contract_version") or payload.get("feature_version")
    payload_hash = None
    if isinstance(payload, Mapping):
        try:
            payload_hash = _sha256(payload)
        except (TypeError, ValueError):
            pass

    if not isinstance(binding, Mapping) or not isinstance(payload, Mapping):
        return {
            "status": "INVALID", "binding_status": "NOT_CHECKED",
            "contract_version": contract_version, "feature_eligible": False,
            "binding": binding_copy, "payload": payload_copy,
            "payload_sha256": payload_hash,
            "validation_errors": ["wrapper_requires_binding_and_payload_objects"],
        }

    schema_path = schema_dir / CONTRACT_SCHEMAS[name]
    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        Draft202012Validator(
            schema, format_checker=FormatChecker()
        ).validate(dict(payload))
    except (OSError, json.JSONDecodeError) as error:
        return {
            "status": "INVALID", "binding_status": "NOT_CHECKED",
            "contract_version": contract_version, "feature_eligible": False,
            "binding": binding_copy, "payload": payload_copy,
            "payload_sha256": payload_hash,
            "validation_errors": [f"schema_unavailable:{type(error).__name__}"],
        }
    except Exception as error:
        return {
            "status": "INVALID", "binding_status": "NOT_CHECKED",
            "contract_version": contract_version, "feature_eligible": False,
            "binding": binding_copy, "payload": payload_copy,
            "payload_sha256": payload_hash,
            "validation_errors": [f"schema_validation_failed:{type(error).__name__}"],
        }

    mismatches = [
        field for field in IDENTITY_FIELDS
        if (
            not fixture.get(field)
            or field not in binding
            or binding.get(field) != fixture.get(field)
        )
    ]
    if mismatches:
        return {
            "status": "MISMATCHED", "binding_status": "MISMATCHED",
            "contract_version": contract_version, "feature_eligible": False,
            "binding": binding_copy, "payload": payload_copy,
            "payload_sha256": payload_hash,
            "validation_errors": ["fixture_binding_mismatch:" + ",".join(mismatches)],
        }

    kickoff = _parse_utc(fixture.get("kickoff_at_utc"))
    if kickoff is None:
        return {
            "status": "NOT_PRE_KICKOFF", "binding_status": "MATCHED",
            "contract_version": contract_version, "feature_eligible": False,
            "binding": binding_copy, "payload": payload_copy,
            "payload_sha256": payload_hash,
            "validation_errors": ["fixture_kickoff_not_timezone_aware"],
        }

    if name == "strength_of_schedule":
        target = payload.get("target_fixture", {})
        home = payload.get("home_team", {})
        away = payload.get("away_team", {})
        # SoS target fixture IDs remain source-native. Bind them through the
        # v2 response's explicit source identity, while team IDs are canonical.
        exact = (
            target.get("fixture_id") == fixture.get("source_fixture_id")
            and target.get("source_id") == fixture.get("source_id")
            and target.get("competition_id") == fixture.get("competition_id")
            and target.get("season_id") == fixture.get("season_id")
            and target.get("kickoff_utc") == fixture.get("kickoff_at_utc")
            and payload.get("as_of_kickoff_utc") == fixture.get("kickoff_at_utc")
            and home.get("team_id") == fixture.get("home_team_id")
            and away.get("team_id") == fixture.get("away_team_id")
        )
        if not exact:
            return {
                "status": "MISMATCHED", "binding_status": "MISMATCHED",
                "contract_version": contract_version, "feature_eligible": False,
                "binding": binding_copy, "payload": payload_copy,
                "payload_sha256": payload_hash,
                "validation_errors": ["strength_of_schedule_target_identity_mismatch"],
            }
        eligible = all(
            team.get("team_history_complete") is True
            and team.get("opponent_ratings_complete") is True
            and team.get("weighted_strength_of_schedule") is not None
            for team in (home, away)
        )
        return {
            "status": "VALIDATED", "binding_status": "MATCHED",
            "contract_version": contract_version, "feature_eligible": eligible,
            "binding": binding_copy, "payload": payload_copy,
            "payload_sha256": payload_hash, "validation_errors": [],
        }

    if (
        payload.get("competition") != binding.get("competition")
        or payload.get("season") != binding.get("season")
    ):
        return {
            "status": "MISMATCHED", "binding_status": "MISMATCHED",
            "contract_version": contract_version, "feature_eligible": False,
            "binding": binding_copy, "payload": payload_copy,
            "payload_sha256": payload_hash,
            "validation_errors": ["competition_or_season_label_binding_mismatch"],
        }

    as_of = _parse_utc(payload.get("as_of_utc"))
    knowledge_cutoff = _parse_utc(payload.get("knowledge_cutoff_utc")) if name == "standings_reconstruction" else as_of
    if as_of is None or knowledge_cutoff is None or as_of >= kickoff or knowledge_cutoff >= kickoff:
        return {
            "status": "NOT_PRE_KICKOFF", "binding_status": "MATCHED",
            "contract_version": contract_version, "feature_eligible": False,
            "binding": binding_copy, "payload": payload_copy,
            "payload_sha256": payload_hash,
            "validation_errors": ["standings_evidence_not_strictly_pre_kickoff"],
        }

    # These competition/season-scoped contracts have no canonical ID fields.
    # Their display-label binding is retained, but cannot be independently
    # verified against the canonical registry in this bundle builder yet.
    return {
        "status": "SCOPE_UNVERIFIED", "binding_status": "SCOPE_UNVERIFIED",
        "contract_version": contract_version, "feature_eligible": False,
        "binding": binding_copy, "payload": payload_copy,
        "payload_sha256": payload_hash,
        "validation_errors": ["competition_season_label_to_canonical_id_mapping_unverified"],
    }


def build_prediction_feature_bundle_v1(
    response: Mapping[str, Any],
    *,
    contracts_dir: str | Path | None = None,
    contract_wrappers: Mapping[str, Any] | None = None,
    cross_source_identity_registry: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build and schema-validate the companion bundle from retained contract files."""
    if not isinstance(response, Mapping):
        raise PredictionFeatureBundleError("v2 response must be an object.")
    # The validator returns a validation summary, not the original response.
    validate_prediction_response_v2(dict(response))
    validated_response = dict(response)
    if (
        not isinstance(validated_response.get("request_correlation_id"), str)
        or not validated_response.get("request_correlation_id")
    ):
        raise PredictionFeatureBundleError("v2 response requires a request_correlation_id.")
    fixture = _fixture_identity(validated_response)
    available = validated_response.get("response_status") == "DATA_AVAILABLE" and fixture is not None
    root = Path(__file__).resolve().parents[2]
    schema_dir = root / "contracts"
    registry_path = root / "data" / "identity" / "cross_source_fixture_identity.v1.snapshot.json"
    try:
        if cross_source_identity_registry is None:
            cross_source_identity_registry = json.loads(
                registry_path.read_text(encoding="utf-8")
            )
        cross_source_identity_registry = dict(cross_source_identity_registry)
        validate_cross_source_fixture_identity(cross_source_identity_registry)
    except (OSError, json.JSONDecodeError, TypeError, CrossSourceFixtureIdentityError) as error:
        raise PredictionFeatureBundleError(
            f"Cross-source fixture identity registry is invalid or unavailable: {error}"
        ) from error
    wrappers = dict(contract_wrappers or {})
    if contracts_dir is not None and fixture and fixture.get("fixture_id"):
        folder = Path(contracts_dir) / str(fixture["fixture_id"])
        for name in CONTRACT_SCHEMAS:
            path = folder / f"{name}.json"
            if name not in wrappers and path.is_file():
                try:
                    wrappers[name] = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    wrappers[name] = {"invalid_file": str(path)}

    entries = {}
    for name in CONTRACT_SCHEMAS:
        if not available:
            entries[name] = _not_supplied()
        else:
            entries[name] = _contract_entry(name, wrappers.get(name), fixture, schema_dir)

    bundle: dict[str, Any] = {
        "schema_version": "openfooty-prediction-feature-bundle-v1",
        "request_correlation_id": validated_response["request_correlation_id"],
        "generated_at_utc": validated_response["generated_at_utc"],
        "response_status": validated_response["response_status"],
        "bundle_status": "BUNDLE_AVAILABLE" if available else "BLOCKED_RESPONSE",
        "fixture_identity": fixture if available else None,
        "cross_source_fixture_identity_registry": cross_source_identity_registry,
        "contracts": entries,
    }
    bundle["bundle_sha256"] = _sha256(bundle)
    bundle_schema = json.loads(
        (schema_dir / "prediction-feature-bundle.v1.schema.json").read_text(encoding="utf-8")
    )
    Draft202012Validator(
        bundle_schema, format_checker=FormatChecker()
    ).validate(bundle)
    return bundle


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--response-json", required=True)
    parser.add_argument("--contracts-dir", default="data/prediction_feature_contracts")
    parser.add_argument("--cross-source-identity-registry")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    response = json.loads(Path(args.response_json).read_text(encoding="utf-8"))
    registry = (
        json.loads(Path(args.cross_source_identity_registry).read_text(encoding="utf-8"))
        if args.cross_source_identity_registry else None
    )
    bundle = build_prediction_feature_bundle_v1(
        response, contracts_dir=args.contracts_dir,
        cross_source_identity_registry=registry,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "bundle_status": bundle["bundle_status"],
        "bundle_sha256": bundle["bundle_sha256"],
        "cross_source_identity_link_count": len(bundle["cross_source_fixture_identity_registry"]["links"]),
        "contract_statuses": {
            name: entry["status"] for name, entry in bundle["contracts"].items()
        },
        "output": str(output),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
