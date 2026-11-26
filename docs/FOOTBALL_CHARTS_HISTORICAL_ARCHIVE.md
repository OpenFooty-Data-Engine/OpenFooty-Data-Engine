# Football Charts historical results archive

## Source and scope

- Publisher: Football Charts / Damir Devetak.
- Dataset: *Football Match Results and Goal Timing*, release 2026.10.
- Immutable dataset revision: `58fb2c95c88635843e68639cad13d20d6f4b315d`.
- Source file: `football_charts_matches.csv` (published as a 9.8 MB UTF-8 CSV).
- Coverage described by the dataset card: 76,991 completed matches, 92 leagues, 42 countries, 2023-02-17 through 2026-07-05.
- Licence: CC BY 4.0. Required attribution: **Data by football-charts.com**.
- Fields: league/country/season, UTC kickoff/date, home/away teams, half-time/full-time scores, numeric goals/result, first-goal minute and all goal minutes.

## Intended use

Historical results backfill and independent cross-check only. The dataset is a static snapshot and cannot supply 2026/27 current-season fixtures/results. It is not a player, lineup, xG, event-timeline or tracking source.

The first retrieval is stored in the private `source-archive` branch and audited into a dated report on `diagnostics-reports`. It remains quarantined until the score/identity audit, exact 20-competition coverage mapping and stratified official-result validation are reviewed. No canonical ingestion, feature promotion, training or prediction is enabled by the collector.

## Known limitations

- Goal-time fields are missing on a material minority of rows; blank does not mean goalless.
- The dataset card reports 83 rows with goal-minute-count/FT-score disagreement in release 2026.10.
- Stoppage-time goals use continuous minute numbering (e.g. 47, not 45+2); half-time score is authoritative for half boundaries.
- Play-off ties decided after extra time or penalties are excluded.
- Publisher describes an independent daily pipeline compiled from public match reports and daily score-agreement checks, but does not expose exact upstream match-report lineage for every row.

## Audit rules

- Preserve the exact downloaded bytes and SHA-256.
- Validate CSV schema, match identity keys, numeric score fields, result codes, kickoff UTC/date agreement, duplicate keys and missingness.
- Keep goal-time integrity separate from score integrity; never impute missing goal times.
- Report exact target competition coverage; do not infer a missing competition from a similar name.
- Do not use this snapshot to reconstruct the frozen 2026/27 139/102 comparison baseline.
