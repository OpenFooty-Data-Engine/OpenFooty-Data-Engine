# DataSportsAPI standings — official validation audit, 27 November 2026

## Scope and provenance

- DataSportsAPI feature snapshot workflow: run 45955383797, artifact 15179070900.
- Report generated at 06:59:31 UTC; standings responses were retrieved between 07:00:51 and 07:02:04 UTC on 27 November 2026.
- All 13 current-season standings endpoints returned HTTP 200 and provider meta.source=upstream.
- The provider's upstream label is not per-record lineage proof; upstream independence remains unresolved.
- Raw response bodies and SHA-256 hashes are retained in the workflow artifact.

## Official comparisons

**Same-day official table evidence: 42 of 42 team rows exact, zero conflicts.**

| Competition | Provider rows | Official rows compared | Exact | Result |
|---|---:|---:|---:|---|
| Bundesliga | 18 | 18 | 18 | Full table exact |
| Serie A | 20 | 20 | 20 | Full table exact |
| La Liga | 20 | 4 | 4 | Current official top four exact; full table not counted |

Fields compared: position, played, wins, draws, losses, goals for, goals against, goal difference and points.

Official evidence:
- Bundesliga official 2026/27 table, crawled 27 November: https://www.bundesliga.com/en/bundesliga/table
- Lega Serie A official 2026/27 standings, crawled 27 November: https://en.legaseriea.it/serie-a/standings
- LALIGA official 2026/27 standings, crawled 27 November: https://www.laliga.com/en-GB/laliga-easports/standing

The current LALIGA search result exposed the first four rows, all exact. A separate official LALIGA full-table page crawled three days earlier also matched 20/20 rows, but it is recorded as an older cross-check and excluded from the same-day denominator.

## Broader DataSportsAPI standings coverage

The same snapshot returned 13 current-season tables:
- 2. Bundesliga 18 rows
- Bundesliga 18
- Championship 24
- La Liga 20
- Ligue 1 18
- Premier League 20
- Scottish Premiership 12
- Saudi Pro League 18
- Segunda División 22
- Serie A 20
- Serie B 20
- UEFA Conference League 36
- UEFA Europa League 36

All 13 were provider-labelled upstream. The API did not return overall/group/tie-break metadata in the captured response; these remain null rather than inferred.

## Decision

This is positive evidence for DataSportsAPI standings accuracy in the three sampled competitions, not full provider qualification. Continue official validation for the other ten tables and for match-statistics fields. No source promotion, canonical ingestion or model activation follows from this audit.
