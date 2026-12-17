from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "api-ninjas-daily-fixture-snapshot.yml"


def test_api_ninjas_daily_collection_uses_the_authoritative_registry():
    text = WORKFLOW.read_text(encoding="utf-8")
    gate = text.index("Enforce authoritative source registry")
    collection = text.index("Collect one-day snapshot across 20 project competition codes")
    assert gate < collection
    assert "API_NINJAS_QUARANTINE_ENABLED" not in text
    assert "RESTRICTED_PENDING_WRITTEN_PROVIDER_PERMISSION" not in text
    assert "id: registry_gate" in text
    assert "if: steps.registry_gate.outputs.enabled == 'true'" in text
    assert "provider_requests_attempted\": 0" in text
    assert "No API Ninjas request was sent." in text
    assert "if: always()" in text
    assert "api_ninjas_daily_snapshot_skip.json" in text
    assert "api_ninjas_daily_snapshot_skip.md" in text
