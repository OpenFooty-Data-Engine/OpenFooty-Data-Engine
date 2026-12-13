# OpenFootball collection and canonical promotion boundary

OpenFootball retrieval currently stores exact source bytes under
`data/quarantine/openfootball/raw/` and normalized, provenance-bearing envelopes
under `data/quarantine/openfootball/observations/`. Collection and canonical
promotion are separate operations: the collector does not update canonical CSV
datasets, derive standings, or mark records prediction-ready.

Each envelope keeps the adapter's provider source ID, the explicit registry source
ID, exact source URL, UTC retrieval timestamp, competition and season, raw payload
SHA-256, relative raw evidence path, normalized observations, and historical
`canonical_ingestion=false` / `prediction_use_authorized=false` metadata. Those
flags describe the state at collection time; they are not a current private-use
permission decision.

The only source-ID bridge is the explicit mapping
`openfootball_football_json -> openfootball`. Unknown IDs are rejected; no fuzzy
matching or inference is performed.

## Promotion boundary

`promote-staged-openfootball` is a separate operation from retrieval. The scheduled and manually dispatched **Collect Football Data** workflow invokes it only after the OpenFootball collector succeeds. Before any canonical write,
it verifies every raw payload hash, validates the source mapping and staged status,
checks the complete batch's record integrity and natural keys, and refuses
conflicting natural keys rather than silently overwriting them.

Under the governing project policy, public-access evidence supplies blanket
permission for private internal canonical ingestion. Legacy activity-permission
flags and lifecycle labels do not veto that private use. The source-control layer
also retains global/source ON/OFF switches for new network retrieval; an OFF
switch does not erase or block offline use of already-retained observations.

The workflow captures the promotion decision in `data/processed/openfootball_promotion_report.json` and publishes the canonical CSV snapshot in the run artifact. The read-only fixture catalogue selects only a fresh successful run and independently validates non-empty `fixtures.csv` and `teams.csv` before serving candidates. The prediction-data adapter also requires `results.csv` and `match_statistics.csv`; when a source has no rows for either dataset, promotion preserves any existing rows or creates a header-only schema file. A header-only file represents no observations, not zero-valued match data.

A successful promotion is not a prediction-readiness decision. Every row must
still pass the applicable identity, competition/season, score, kickoff, chronology,
freshness, completeness, duplicate and provenance checks. Missing or ambiguous
fields remain null; conflicting observations remain visible. Model features
remain incomplete where required inputs are absent, and no training or prediction
is activated by this promotion command.

The promotion service validates the whole batch before its first write, builds complete
replacement snapshots, and commits them through the CSV store's recoverable multi-dataset
transaction. Staged files and backups are prepared before replacement; an interrupted
transaction is rolled back on the next store open/read. This protects against partial
commits after process interruption, but several CSV files cannot be made simultaneously
visible to concurrent readers by ordinary filesystem renames. A transactional database
remains the stronger option before broad concurrent production promotion is enabled.
