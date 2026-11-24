# OpenLigaDB EPL integrity reconciliation — 24 November 2026

## Snapshot

- Scheduled run: [#45288984305](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45288984305)
- Artifact: `14871689885`
- 1,276 rows across six competitions: 424 completed, 852 lifecycle-unknown, 810 future-kickoff candidates.
- Zero duplicate source event IDs and zero duplicate natural keys.
- 371 records lack `timezone_id`; all 1,276 have `kickoff_utc`.
- The scheduled collector's Champions League response contains 32 not-finished rows, all dated 8 September 2026, with zero future-kickoff candidates. A previous probe recorded 144 UCL rows; the discrepancy between the scheduled collector and earlier probe needs investigation.

## Ten stale Premier League result rows

The OpenLigaDB snapshot still marks these ten past fixtures as `matchIsFinished=false`, `status=unknown`, with no full-time score. The Guardian confirms all ten results; RTE independently confirms the nine 21–22 November results.

| OpenLigaDB event ID | Fixture | Kickoff UTC | Verified result |
|---:|---|---|---:|
| 86635 | Manchester City vs Fulham | 21 Nov, 12:30 | 1-1 |
| 86628 | AFC Bournemouth vs Nottingham Forest | 21 Nov, 15:00 | 2-0 |
| 86629 | Aston Villa vs Sunderland | 21 Nov, 15:00 | 0-0 |
| 86631 | Chelsea vs Leeds United | 21 Nov, 15:00 | 1-4 |
| 86632 | Coventry City vs Crystal Palace | 21 Nov, 15:00 | 3-2 |
| 86637 | Tottenham Hotspur vs Ipswich Town | 21 Nov, 15:00 | 2-0 |
| 86636 | Newcastle United vs Arsenal | 21 Nov, 17:30 | 2-2 |
| 86633 | Hull City vs Brighton & Hove Albion | 22 Nov, 14:00 | 2-0 |
| 86634 | Liverpool vs Manchester United | 22 Nov, 16:30 | 4-0 |
| 86630 | Brentford vs Everton | 23 Nov, 20:00 | 4-0 |

Evidence: [The Guardian — Premier League results](https://www.theguardian.com/football/premierleague/results) and [RTE — Premier League results](https://www.rte.ie/sport/results/soccer/premier-league/36781/results/?page=1).

A separate completed-result conflict exists for OpenLigaDB event **86558**, AFC Bournemouth vs Brentford on 12 September: OpenLigaDB says 2-1, while the official Premier League match page confirms **2-2**. The 11footy match record (ID 58120) also says 2-2.

The corrections are recorded in [the private result correction overlay](../data/corrections/openligadb_epl_2026-11-24.json). Raw OpenLigaDB observations remain unchanged.

## Twenty-one future kickoff differences

The 2026/27 11footy schedule contains 21 future kickoff conflicts against OpenLigaDB. The official Premier League fixture list, published 19 October 2026, confirms the OpenLigaDB dates and times for all 21. The 11footy file retains 15:00 placeholders and, for some matches, the wrong date.

| OpenLigaDB ID | Fixture | Official/OpenLigaDB UTC | 11footy UTC |
|---:|---|---|---|
| 86733 | Coventry City vs Everton | 16 Jan 12:30 | 16 Jan 15:00 |
| 86730 | Aston Villa vs Man United | 16 Jan 17:30 | 16 Jan 15:00 |
| 86729 | Bournemouth vs Ipswich | 17 Jan 14:00 | 16 Jan 15:00 |
| 86738 | Tottenham vs Leeds | 17 Jan 16:30 | 16 Jan 15:00 |
| 86731 | Brentford vs Brighton | 18 Jan 20:00 | 16 Jan 15:00 |
| 86739 | Arsenal vs Newcastle | 23 Jan 17:30 | 23 Jan 15:00 |
| 86740 | Brighton vs Man City | 23 Jan 20:00 | 23 Jan 15:00 |
| 86741 | Crystal Palace vs Tottenham | 24 Jan 14:00 | 23 Jan 15:00 |
| 86743 | Everton vs Brentford | 24 Jan 14:00 | 23 Jan 15:00 |
| 86748 | Nottingham Forest vs Bournemouth | 24 Jan 14:00 | 23 Jan 15:00 |
| 86749 | Sunderland vs Coventry | 24 Jan 14:00 | 23 Jan 15:00 |
| 86747 | Man United vs Liverpool | 24 Jan 16:30 | 23 Jan 15:00 |
| 86746 | Leeds vs Chelsea | 25 Jan 20:00 | 23 Jan 15:00 |
| 86756 | Liverpool vs Everton | 30 Jan 12:30 | 30 Jan 15:00 |
| 86753 | Chelsea vs Nottingham Forest | 30 Jan 17:30 | 30 Jan 15:00 |
| 86750 | Bournemouth vs Fulham | 31 Jan 14:00 | 30 Jan 15:00 |
| 86754 | Coventry vs Leeds | 31 Jan 14:00 | 30 Jan 15:00 |
| 86755 | Hull vs Crystal Palace | 31 Jan 14:00 | 30 Jan 15:00 |
| 86759 | Tottenham vs Sunderland | 31 Jan 14:00 | 30 Jan 15:00 |
| 86757 | Man City vs Arsenal | 31 Jan 16:30 | 30 Jan 15:00 |
| 86752 | Brentford vs Man United | 1 Feb 20:00 | 30 Jan 15:00 |

Official evidence: [Premier League — all 380 fixtures for 2026/27](https://www.premierleague.com/en/news/4675097/all-380-fixtures-for-the-202627-premier-league-season).

## Handling

- Public accessibility = blanket permission for private use. No source-level status or operation-list hold applies.
- Use the correction overlay for private model features; keep raw source observations and evidence links.
- Treat `matchIsFinished=false` as unknown, not scheduled.
- The 21 kickoff values above are reconciled in favour of OpenLigaDB/official Premier League; 11footy's future kickoff fields are placeholders.
- Keep the UCL 32-row snapshot visible as incomplete; do not invent future UCL fixtures.
- Preserve unknown lifecycle states and missing timezones; do not impute them.

Machine-readable report: [openligadb_epl_reconciliation_2026-11-24.json](openligadb_epl_reconciliation_2026-11-24.json).
