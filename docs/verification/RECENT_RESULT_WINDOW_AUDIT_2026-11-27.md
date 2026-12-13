# Recent-result window audit — 27 November 2026

## Result

The scheduled qualification run [#45939359065](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45939359065) completed successfully on the merged 27 November baseline. Its raw artifact is 15172465291 (SHA-256 `7682feaebd0404eff008c8803f7dd73643a18dfb2b6fa292bbb74729fd914bb9`).

### Target-competition recent observations

| Provider | Target rows | Score pairs | Explicit final + score | Non-final / postponed |
|---|---:|---:|---:|---:|
| DataSportsAPI | 75 | 66 | 66 | 9 postponed without score |
| Highlightly | 105 | 105 | 105 | 0 |
| football-data.org | 99 | 99 | 99 | 0 |
| **Total observations** | **279** | **270** | **270** | **9** |

There are 270 score-bearing final provider observations. These are not 270 unique matches. The 9 DataSportsAPI postponed rows are all in the Saudi Pro League and have no score pair.

### Offline cross-provider reconciliation

Using target competition, exact UTC kickoff, ordered home/away names after diacritic and generic club-token normalization:

- 270 provider observations form 198 event groups.
- 62 groups have more than one provider: 52 dual-provider and 10 triple-provider.
- 136 groups are source-only.
- All 62 multi-provider groups agree on the score; zero score disagreements.
- This is candidate reconciliation only. It does not create canonical links, prove independent upstream sources or replace official result checks.

### Lifecycle warning

The report's global score-pair totals include non-target matches and are not safe completed-result counts:
- DataSportsAPI: 1,976 score pairs, but 11 have non-final lifecycle states (notstarted, postponed, canceled or interrupted); 15 explicit finished statuses have no score pair.
- Highlightly: 1,399 score pairs include one abandoned match, eight finished-after-penalties and three finished-after-extra-time records. Penalty scores and regulation/full-time scores must remain separate.
- football-data.org: all 99 recent rows are explicitly FINISHED with score pairs.

Within the 20-target-competition subset, all score-bearing rows in this run have explicit final lifecycle states.

## Request coverage and pagination gaps

The run was upcoming-first and allocated 30 upcoming / 15 recent requests to DataSportsAPI and Highlightly.

- **DataSportsAPI:** 45/45 requests. Recent pages covered only 20–21 November (10 pages on the 20th, five on the 21st); recent dates 22–26 November received no request. Upcoming pages covered only 27–28 November (8 and 22 pages); 29 November–4 December received no request. The 28 November date was marked pagination-incomplete.
- **Highlightly:** 40/45 requests: 25 upcoming and 15 recent. Recent pages covered 20–22 November only; 23–26 November received no request. 22 November was marked pagination-incomplete. Upcoming pages covered 27 November–4 December.
- **football-data.org:** three calls; its recent and upcoming windows were not marked pagination-truncated. Recent rows span 20–25 November.

The provider report records incomplete pages but does not enumerate every date that received no request. The missing dates above were reconstructed from the raw request URLs. No row for an unqueried date must be interpreted as "no fixtures."

## Target competition coverage

DataSportsAPI recent results: 11 competitions. Highlightly: 12. football-data.org: eight. The combined observations are not a complete 20-competition history. The 30/30 official completed-score sample in PR #768 validates football-data.org only; independent official score samples for DataSportsAPI and Highlightly remain outstanding.

## Next action

The next natural run must verify the date-balanced pagination change: confirm the 7-day recent and upcoming date coverage, page allocations, per-date completeness, lifecycle values, raw hashes and artifact publication. Do not manually dispatch a provider run to accelerate evidence or exceed the unchanged request caps.

No source promotion, canonical ingestion, training, prediction or model change is authorized.
