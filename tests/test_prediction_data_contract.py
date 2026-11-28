import json
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "contracts" / "prediction-data-response.v1.schema.json"
EXAMPLE_PATH = ROOT / "contracts" / "examples" / "prediction-data-response.v1.example.json"


def test_prediction_data_contract_schema_is_valid_and_example_conforms():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    example = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    errors = sorted(
        Draft202012Validator(schema).iter_errors(example),
        key=lambda error: list(error.absolute_path),
    )
    assert errors == []


def test_data_available_does_not_claim_prediction_readiness():
    example = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
    assert example["response_status"] == "DATA_AVAILABLE"
    assert "prediction_ready" not in example
    assert "prediction_ready" not in example["diagnostics"]


def test_contract_keeps_source_native_and_canonical_fixture_ids_separate():
    example = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
    fixture = example["fixture"]
    provenance = fixture["source_provenance"][0]
    assert fixture["fixture_id"].startswith("canonical-")
    assert provenance["source_record_id"].startswith("native-")
