# Football Charts natural fixture probe — 28 November 2026

**Decision: natural collection succeeded; Football Charts remains QUARANTINE_ONLY / candidate-only. The 90-fixture-per-day and empirical timezone gates remain unmet.**

## Run and provenance

- Workflow: Football Charts daily fixture quarantine probe
- Event: scheduled natural run (not manually dispatched)
- Run: [#46120703887](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46120703887)
- Artifact: [#15253072821](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/46120703887)
- Run commit: 6e5011b5bba43dec9ce681f5eb6b898f1e29b1f9
- Run created: 2026-11-28T07:19:56Z
- Probe report generated: 2026-11-28T07:20:05.388327Z
- Artifact SHA-256: 96b1bb43e89f8f2bd7227d706440a1cd934cea442f87e8627c725169c60d657d
- Source switch: enabled, status QUARANTINE_ONLY
- API key used: no
- Requests: 15 attempted, 15 successful, zero failed, zero retries, zero rate-limit stops.

All 15 raw response payloads were re-hashed offline and match the report manifest. The workflow uploaded the artifact, published raw observations to the private source-archive branch, and published the dated report to diagnostics-reports. Every workflow job/step completed successfully.

## Coverage and volume

| Measure | Result |
|---|---:|
| Domestic competitions queried | 15/15 |
| Fixture rows | 248 |
| Unique fixture keys | 248 |
| Duplicate rows | 0 |
| Missing required fields | 0 |
| Scheduled fixtures | 248 |
| Fixtures in next 7 source-calendar dates (28 Nov–4 Dec) | 138 |
| Peak daily count in that window | 53 |
| Days reaching 90 fixtures | 0/7 |
| Fixtures in next 30 source-calendar dates | 248 |
| Provider-native kickoff_utc fields | 0 |
| UTC values derived under documented API contract | 248 |
| Empirically timezone-verified across all rows | 0 |
| Rows containing provider model_predictions | 240 |
| Provider model_predictions used | 0 |

Daily counts for the next seven source-calendar dates:

| Date | Fixtures |
|---|---:|
| 28 Nov | 53 |
| 29 Nov | 40 |
| 30 Nov | 7 |
| 1 Dec | 1 |
| 2 Dec | 16 |
| 3 Dec | 4 |
| 4 Dec | 17 |

The seven-day pool of 138 is **not** equivalent to 90 fixtures per day. The best day has 53, so the user's 90-unique-fixtures/day acceptance target remains unmet.

Per-competition counts:

| Competition | Rows | Next 7 days |
|---|---:|---:|
| Premier League | 29 | 19 |
| Championship | 23 | 12 |
| La Liga | 19 | 11 |
| Segunda División | 19 | 9 |
| Bundesliga | 15 | 8 |
| 2. Bundesliga | 14 | 7 |
| Serie A | 19 | 10 |
| Serie B | 16 | 8 |
| Ligue 1 | 17 | 9 |
| Ligue 2 | 9 | 5 |
| Eredivisie | 17 | 9 |
| Primeira Liga | 15 | 8 |
| Scottish Premiership | 18 | 12 |
| Süper Lig | 10 | 5 |
| Saudi Pro League | 8 | 6 |

The catalogue still lacks five of the 20 project targets: UEFA Champions League, UEFA Europa League, UEFA Conference League, FIFA World Cup and Africa Cup of Nations.

## Date and timezone qualification

The provider OpenAPI documents dates and times as UTC. The probe therefore records 248 provisional kickoff values derived under that documented contract, while preserving original match_date/time values. There are no provider-native kickoff_utc fields, and the report correctly leaves empirical timezone verification pending.

There are **21 mismatches** between the date embedded in the provider fixture slug and match_date, across four competitions:

| Competition | Mismatches |
|---|---:|
| Saudi Pro League | 8 |
| Segunda División | 5 |
| Ligue 2 | 4 |
| Serie B | 4 |

Examples include five Segunda fixtures whose slug date is 29 November while match_date is 28 November, four Serie B fixtures whose slug date is 28 November while match_date is 29 November, and eight Saudi fixtures whose slug date is 20 November while match_date is 3–5 December. These are unresolved source metadata differences. Neither field is silently selected as authoritative; no lifecycle or rescheduling inference is made.

The prior 26 November natural probe had 221 rows, 130 in its seven-day window, a peak day of 57, and 14 slug/date mismatches. The 28 November run adds 27 total rows and 8 seven-day rows, but the peak day is lower (53) and the mismatch count is higher (21). This does not establish stable daily volume or date semantics.

## Model-output exclusion and rights/use boundary

- 240 fixture rows contain provider model_predictions. Their values are excluded from OpenFooty features, labels, calibration and evaluation.
- The free tier is personal/research only; the provider says a public app/site/bot/channel requires its commercial plan. This source is therefore not approved as a public-app feed under the free tier.
- Private internal research/qualification remains within the current project-owner rule for publicly accessible sources. Do not bypass access controls or rate limits.
- Required attribution for permitted uses: **Data by football-charts.com**.
- The source refreshes daily and is not live.

## Decision and next gates

1. Keep source status QUARANTINE_ONLY. Do not create canonical fixture/team links or source promotion.
2. Resolve the 21 slug-date discrepancies with official schedules, preserving raw source values.
3. Complete empirical timezone validation across competitions and date boundaries before accepting derived kickoff instants.
4. Continue official fixture reconciliation; the earlier 44/47 candidate pairing result is not automatically extended to this new 248-row artifact.
5. The 90-fixtures-per-day gate remains unmet. Combine qualified independent sources only after their own identity, lifecycle, time and coverage checks.
6. Keep provider model_predictions excluded.
7. Do not use the free tier as a public-app feed; public use requires a separately approved commercial plan or another source.

No canonical writes, source promotion, model feature activation, training, prediction, ledger writes or model-weight changes occurred.
