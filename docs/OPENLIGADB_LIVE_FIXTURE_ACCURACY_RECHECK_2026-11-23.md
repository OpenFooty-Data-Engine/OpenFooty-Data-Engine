# OpenLigaDB live fixture accuracy recheck — 23 November 2026

## Decision

**Retain OpenLigaDB as a candidate fixture source for the Premier League and Bundesliga, with kickoff conflicts flagged.** The bounded tests support further use for fixture discovery in these two competitions; they do not establish complete 20-competition coverage or reliable postponed/cancelled/live state detection.

## Independent comparison results

| Competition | OpenLigaDB sample | Ordered team pairings | Kickoff date/time | Disposition |
|---|---:|---:|---:|---|
| Premier League, 2026/27 Matchday 12 | 10 | 10/10 matched | 10/10 matched | Keep as a strong candidate |
| Bundesliga, 2026/27 Matchdays 12–18 | 63 | 63/63 matched | 62/63 matched | Keep; flag one kickoff conflict |

### Premier League

The OpenLigaDB Matchday 12 endpoint returned ten fixtures. All ten ordered home/away pairings and all ten kickoff date/time values matched the official Premier League 2026/27 fixture schedule for the same matchday.

Official reference: https://www.premierleague.com/en/news/4675097/all-380-fixtures-released-for-the-2026-27-premier-league-season

### Bundesliga

Seven matchdays (12–18) were checked: 63 OpenLigaDB fixtures compared with the DFL's official Matchdays 12–18 schedule. All 63 ordered home/away pairings matched. Sixty-two kickoff date/time values matched. One conflict was found:

- Schalke 04 vs SV Werder Bremen — OpenLigaDB lists 13 January 2027; the DFL schedule lists 14 January 2027.

Do not silently change this record. Preserve both observations, flag it for review, and prefer the official DFL date for any user-facing schedule after reconciliation.

Official reference: https://cdn.bundesligamedia.com/mailfiles/88/88b76cf3-956b-48c7-9321-045a3a6e309a/BL_Spieltage%2012-18.pdf

## What the source can and cannot do

Observed OpenLigaDB fields include a provider match ID, ordered team IDs/names, local kickoff, UTC kickoff, matchday, last-update timestamp, and `matchIsFinished`.

- `matchIsFinished=true` supports a completed flag.
- `matchIsFinished=false` is **unknown**, not proof that a match is scheduled.
- The observed schema does not distinguish scheduled, live, postponed, cancelled, suspended, or abandoned.
- The adapter preserves source event IDs and record hashes and has snapshot change detection. A missing row is not treated as cancellation; a changed kickoff is flagged, not auto-corrected.

## Switch and integration status

The repository's `config/source_controls.json` currently has the OpenLigaDB source switch **ON** and permits `qualification` plus `quarantine_collection`. The source status is `QUARANTINE_ONLY`. The existing `OpenLigaDBAdapter` and snapshot comparator are already implemented. The current switch therefore enables the bounded quarantine collector, not canonical fixture ingestion or prediction.

## Next implementation work

1. Keep OpenLigaDB enabled for its existing bounded collection path.
2. Restrict any schedule promotion to competitions and rows that pass independent comparison; keep the Bundesliga conflict flagged.
3. Add/retain a second independent source for lifecycle states; OpenLigaDB alone cannot satisfy postponed/cancelled/live detection.
4. Expand the same exact-pairing and exact-kickoff checks to the remaining target competitions.
5. Verify the scheduled collector's baseline and subsequent snapshot-diff run from real workflow artifacts.

## Scope limitation

This is a bounded accuracy check, not proof of all-season completeness, full 20-competition coverage, or accurate lifecycle statuses. Layer 4 remains in progress.
