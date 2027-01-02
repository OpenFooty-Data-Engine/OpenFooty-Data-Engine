"""Pure, dependency-free predicates for Engine migration readiness.

Kept free of psycopg so every test/drift runner (including Buildkite, which
only installs stdlib for test discovery) can import it.
"""
from __future__ import annotations

from collections.abc import Iterable


def ledger_ready(versions: Iterable[str]) -> tuple[bool, str]:
    """Ledger readiness: migration 055 not yet recorded (gate for applying it).

    Written before 055 was deployed; on a database where 055 is already recorded
    it returns False, which is the gate refusing a second application.

    Later versions (056-059) may legitimately be recorded even though 055 is
    missing, so "latest < 055" is the wrong gate. Only 055's own presence
    blocks deployment.
    """
    recorded = {
        str(version).zfill(3) if str(version).isdigit() else str(version)
        for version in versions
    }
    if "055" in recorded:
        return False, "055 is already recorded in the ledger"
    return True, "055 is not yet recorded"