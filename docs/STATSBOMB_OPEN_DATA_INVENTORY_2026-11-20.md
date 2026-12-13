# StatsBomb Open Data — repository inventory

**Inventory date:** 2026-11-20 UTC  
**Repository:** https://github.com/hudl/open-data  
**Pinned commit:** `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`  
**Scope:** repository tree and `data/competitions.json` metadata only. No bulk match, event, lineup or 360 payloads were downloaded in this inventory.

## What is available

The pinned repository tree contains 8,977 files under `data/`, with a combined declared size of 16,126,670,930 bytes (about 16.1 GB).

| Dataset category | Files | Declared bytes |
|---|---:|---:|
| Competition catalogue | 1 | 34,887 |
| Match metadata | 80 | 7,243,210 |
| Event streams | 4,235 | 12,824,330,591 |
| Lineups | 4,235 | 83,203,954 |
| Selected-match StatsBomb 360 | 426 | 3,211,858,288 |
| **Total** | **8,977** | **16,126,670,930** |

The competition catalogue contains 80 competition-season entries across 24 distinct competitions.

## Relevant target-competition coverage

The catalogue includes historical datasets for these OpenFooty target competitions:

- Premier League
- La Liga
- 1. Bundesliga
- Serie A
- Ligue 1
- UEFA Champions League
- UEFA Europa League
- African Cup of Nations
- FIFA World Cup

The catalogue also includes competitions outside the initial 20-target list. The dataset is historical and season-specific; it is not a live fixture or future-schedule feed. Availability varies by competition and season.

## Data categories

StatsBomb's repository README describes these structures:

- `competitions.json`: competition and season metadata
- `matches/<competition_id>/<season_id>.json`: match records
- `events/<match_id>.json`: match event streams
- `lineups/<match_id>.json`: match lineups
- `three-sixty/<match_id>.json`: 360 data for selected matches

The event and lineup directories each contain 4,235 files; the 360 directory contains 426 selected-match files. The presence of a file path is not proof that its payload has been downloaded, validated or reconciled.

## Rights and use

StatsBomb describes the open repository as available for public research and genuine football-analytics interest. Its README requires attribution to StatsBomb and use of its logo when publishing, sharing or distributing research, analysis or insights based on the data. The OpenFooty control therefore remains limited to non-commercial research, and production prediction use is not approved.

## Engineering decision

Do not attempt a single 16.1 GB dump into the repository or a GitHub Actions artifact. Build a resumable, competition-aware downloader that:

1. pins the upstream commit;
2. selects only the eligible target competitions and seasons;
3. downloads match metadata, events, lineups and every available selected-match 360 file;
4. supports bounded batches and resume state;
5. stores raw files separately from normalized/research tables;
6. records source path, competition/season/match IDs, retrieval timestamp, byte count, SHA-256 and outcome for every file;
7. validates JSON structure without filling missing values;
8. reports absent/failed files separately from successful files; and
9. preserves StatsBomb attribution and non-commercial research restrictions.

The first implementation should provide a dry-run inventory and batch-size estimate before any bulk download. It must not write to canonical prediction datasets.
