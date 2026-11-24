# OpenLigaDB La Liga missing-team fixture reconciliation — 24 November 2026

The retained OpenLigaDB `la1/2026` baseline has 380 rows but only 20 teams: 16 Spanish clubs shared with the CC0 OpenFootball España 2026/27 reference, plus four Dutch clubs (AFC Ajax, AZ Alkmaar, Excelsior Rotterdam and SC Cambuur).

The reference dataset has 380 fixtures, 20 Spanish clubs and 380 unique ordered pairings. The four Spanish clubs present in the reference but absent from the OpenLigaDB roster are:
- Club Atlético de Madrid
- FC Barcelona
- Athletic Club
- CA Osasuna

The reference contains **140 fixtures involving at least one of those four missing Spanish clubs**. Those are missing from the OpenLigaDB La Liga roster. The remaining 240 fixtures form the complete 16-team shared-roster subset (16 × 15 ordered home/away pairings).

This is a cross-source comparison against a public-domain independent dataset, not an official LALIGA verification. The source has 87 explicitly timed fixture rows; no time is inferred for date-only rows. The row-level list, source line numbers and explicitly published local times are in the companion JSON.

The 140 OpenLigaDB rows involving Dutch clubs are classified separately in `OPENLIGADB_LALIGA_140_IDENTITY_RECONCILIATION_2026-11-24.md`. The KNVB comparison found 128 ordered pairings absent from the KNVB programme, 11 date-window mismatches and one provisional candidate. None is confirmed as an Eredivisie fixture by that comparison.

All OpenLigaDB source observations remain quarantined. Do not repair the source rows in place, promote results or standings, or train/predict from this dataset until the complete 20-team roster and fixture coverage are reconciled.
