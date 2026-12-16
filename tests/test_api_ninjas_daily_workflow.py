from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "api-ninjas-daily-fixture-snapshot.yml"


def test_api_ninjas_daily_collection_requires_explicit_quarantine_switch():
    text = WORKFLOW.read_text(encoding="utf-8")
    gate = text.index("Read explicit API Ninjas quarantine switch")
    collection = text.index("Collect one-day snapshot across 20 project competition codes")
    assert gate < collection
    assert "API_NINJAS_QUARANTINE_ENABLED: ${{ vars.API_NINJAS_QUARANTINE_ENABLED }}" in text
    assert "id: collection_gate" in text
    assert "if: steps.collection_gate.outputs.enabled == 'true'" in text
    assert "id: registry_gate" in text
    assert "provider_requests_attempted\": 0" in text
    assert "No API Ninjas request was sent." in text
    assert "if: always()" in text
    assert "api_ninjas_daily_snapshot_skip.json" in text
    assert "api_ninjas_daily_snapshot_skip.md" in text
