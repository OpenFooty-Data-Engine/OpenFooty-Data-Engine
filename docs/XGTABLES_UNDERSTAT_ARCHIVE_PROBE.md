# xGTables Understat archive index probe

## Public source documentation

- Data downloads: https://www.xgtables.io/understat-data/
- Historical archive: https://www.xgtables.io/understat-archive/
- Sources and attribution: https://www.xgtables.io/sources/
- Documented index URL: https://www.xgtables.io/history/index.json
- Documented file path pattern: `/history/<league>/<start year>/<file>`
- Target league codes: `epl`, `la-liga`, `serie-a`, `bundesliga`, `ligue-1`.
- 2025/26 advertised coverage: 1,752 fixtures and 44,138 shots across five leagues.

## Source boundaries

xGTables states historical xG and shot locations are from Understat, while 2026/27 data is from Sportmonks and shot locations from FotMob/Opta. The historical Understat xG model differs from the current season model and must not be compared directly.

Known gaps published by xGTables:
- Holstein Kiel v Bochum (Understat match 27930) has no shot map.
- Three match totals are marked `totals_unreliable`.
- UEFA Champions League, Europa League and Conference League are not included.

The reviewed documentation requests attribution to Understat but does not state a clear reuse licence. Under the project's public-access policy this candidate may be privately collected and retained for internal research; public redistribution and commercial use remain separate decisions.

## Probe scope

The first workflow performs exactly one GET request to the documented index, with no retries and no access-control bypass. It records HTTP metadata, response size, SHA-256, schema and exact 2025/26 target paths. It does not download the historical data files, ingest data or enable model use.
