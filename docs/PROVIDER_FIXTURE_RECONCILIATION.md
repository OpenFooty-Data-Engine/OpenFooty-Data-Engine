# Free-tier provider fixture reconciliation

Run the offline reconciliation against a retained qualification artifact:

    python scripts/reconcile_free_tier_provider_artifact.py path/to/free-tier-provider-qualification.zip

The script reads the qualification report and raw response bodies from the ZIP. It links each normalized provider event ID back to the exact raw response URL, retrieval timestamp, response SHA-256, raw filename and a per-record SHA-256. It does not make network requests.

Matching is fail-closed. It requires the configured target competition, target season, ordered home/away names after Unicode/punctuation normalization, and exact timezone-aware UTC kickoff. It does not infer team aliases, fuzzy-match, apply kickoff tolerance, infer reschedules, rank providers or promote records. Duplicate provider rows for an ordered pairing are held as ambiguous. Different UTC instants for the same ordered pairing are reported as kickoff conflicts.

The report also produces an activity matrix for all 20 configured competitions. Zero observations means only that no mapped fixture was observed in this bounded query window. Existing explicit schedule states such as a completed tournament or a finals schedule awaiting publication are preserved. Fixture counts are descriptive only; there is no daily, weekly or per-competition minimum.

Outputs:
- provider_fixture_reconciliation.json
- provider_fixture_reconciliation.md

All outputs are diagnostic and quarantine-only. They do not authorize canonical ingestion, model training or prediction.
