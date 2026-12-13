# Layer 4 — OpenLigaDB 2. Bundesliga recheck (23 November 2026)

## Result

**Keep the OpenLigaDB 2. Bundesliga feed and add it to the existing daily quarantine collector.**

A fresh check of Matchdays 12–18 returned 63 fixture records:

- 63/63 ordered home/away pairings match the official DFL 2. Bundesliga schedule.
- 63/63 fixture dates fall inside the corresponding official DFL matchday date ranges.
- No date-range mismatches were observed.
- The official DFL PDF used for comparison publishes date windows rather than exact kickoff times for these rounds, so exact kickoff times remain unverified.

Official reference: [DFL 2. Bundesliga 2026/27 schedule](https://media.dfl.de/sites/2/2026/07/DE_mgKX2qjj_2.-Bundesliga_Spielplan_2026_27.pdf).

## Collection change

The existing daily OpenLigaDB quarantine collector now includes the bl2 2026/27 endpoint alongside its five existing competitions. The source switch remains ON and the permitted operation remains quarantine_collection; this change does not write canonical fixtures or enable predictions.

The API's matchIsFinished boolean still cannot distinguish scheduled, postponed, cancelled or live. A false value remains unknown.

Machine-readable evidence: diagnostics/layer4_openligadb_2bundesliga_recheck_2026-11-23.json.
