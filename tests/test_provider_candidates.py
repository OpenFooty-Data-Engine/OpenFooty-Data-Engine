from openfooty.provider_candidates import candidate_summary, load_provider_candidates, probe_approved


def test_only_pitchapi_candidate_is_activated_for_canonical_ingestion():
    summary = candidate_summary(load_provider_candidates())
    assert summary["canonical_ingestion_enabled"] == ["pitchapi"]
    assert summary["probe_approved"] == []


def test_probe_approval_requires_explicit_status_and_flag():
    assert probe_approved({"status": "PROBE_APPROVED", "probe_approved": True, "canonical_ingestion": False})
    assert not probe_approved({"status": "PROBE_APPROVED", "probe_approved": False, "canonical_ingestion": False})
    assert not probe_approved({"status": "SCREEN_REQUIRED", "probe_approved": True, "canonical_ingestion": False})
    assert not probe_approved({"status": "PROBE_APPROVED", "probe_approved": True, "canonical_ingestion": True})
