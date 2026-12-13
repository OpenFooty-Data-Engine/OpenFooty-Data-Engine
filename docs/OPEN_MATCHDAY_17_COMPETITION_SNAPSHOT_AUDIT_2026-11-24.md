# Open-matchday 17-competition snapshot audit

**Audit date:** 24 November 2026  
**Publisher snapshot:** `oladeeayo/open-matchday` commit `96677da89111985ef0b445ba45012b00d60d0490` (daily build commit timestamp 09:23:30 UTC; build summary generated 09:12:24 UTC)  
**Disposition:** Source-level structure passes for all 17 configured competition files. Private use is permitted under the project-owner rule, subject to record-level quality checks. This is not a full official schedule verification of all 3,410 rows.

## Aggregate result

| Check | Result |
|---|---:|
| Configured target competition files | 17/17 |
| Fixture rows in current pinned snapshot | 3,410 |
| Duplicate ordered date/home/away keys | 0 |
| Blank time fields | 0 |
| Explicit `00:00` placeholders | 215 |
| Non-zero times with timezone unverified | 3,195 |
| Rows with derived `kickoff_utc` | 0 |
| Competitions containing `00:00` placeholders | 3 |
| Publisher index | 75 competitions |

The 215 zero-time rows are concentrated in:
- Ligue 1: 62/207
- Primeira Liga: 63/208
- Ligue 2: 90/189

A `00:00` value is not accepted as a real kickoff. The collector retains it as `unverified_00_00` and leaves `kickoff_utc` null. The other 3,195 non-empty, non-zero times are `time_present_timezone_unverified`; `kickoff_utc` remains null for those rows too. The collector now uses `kickoff_source_time` rather than `kickoff_local_time`, so the fixed CET-1 clock is not misrepresented as venue-local time.

## Per-competition snapshot

| Competition | Rows | `00:00` | Distinct team names | Git blob SHA-1 |
|---|---:|---:|---:|---|
| Premier League | 270 | 0 | 20 | `97dd8da6d529abeae1269a5bee2e7ddbad6d99e4` |
| La Liga | 251 | 0 | 20 | `0bfd20e2df5d2cb4c4189728b105283eca2dbddf` |
| Bundesliga | 216 | 0 | 18 | `af0f095b882a9d0ca40eb219deecac86931550d1` |
| Serie A | 260 | 0 | 20 | `3dc47d6673868c95dfc7491e6ec16f3222767a83` |
| Ligue 1 | 207 | 62 | 19 | `0104767b10f4f47b8000c4911f1083e32c7d1fe7` |
| UEFA Champions League | 72 | 0 | 36 | `63d5e9e35513f7e95ed6b2290a33a000fc4b3109` |
| UEFA Europa League | 72 | 0 | 36 | `2d9f5d6b949a735f5f3483357d68966b279b92ee` |
| UEFA Conference League | 54 | 0 | 36 | `639a17e92e1fcb0f47fa87ea5fcffa63d4f89d61` |
| EFL Championship | 360 | 0 | 24 | `c977211a54fdd21cb1d7c4002e8c464531cbe65f` |
| Scottish Premiership | 117 | 0 | 12 | `59ac145f3b620acfab75f98d547a0214ed808d9f` |
| 2. Bundesliga | 198 | 0 | 18 | `dcc7bfba11a27419274e3f27eb419af282d26acd` |
| Primeira Liga | 208 | 63 | 18 | `466ba94c2833f5599a2dbd70a4e85e575ae4f3b7` |
| Eredivisie | 189 | 0 | 18 | `86eb530c82c2fcbc61d47dc43ae942cfab7ba529` |
| Segunda División | 289 | 0 | 22 | `9b14da5711aa20ff1934b40ab32319348a22a80f` |
| Serie B | 260 | 0 | 20 | `5311af27bd69a9217503bce342c0aaa2dbd7e3be` |
| Ligue 2 | 189 | 90 | 18 | `83256a1058739177dd8f2df7617a1532fb5a7f27` |
| Süper Lig | 198 | 0 | 18 | `88b96623844be821e806c56b991e72abb4a34547` |

All 17 exact folder paths are present in the publisher's live `LEAGUE_INDEX.md`. The UEFA folders are `UEFA_1_champions-league`, `UEFA_1_europa-league`, and `UEFA_1_conference-league`; the registry has been corrected to these exact paths.

## Structural and provenance findings

The fixture CSV schema is exactly:

`gw,date,time,home,away`

The publisher's data dictionary states that `date` is a UTC date but `time` uses a fixed CET-1 (UTC+1) clock convention. This is not venue-local time. It also states that blank means unavailable, not zero. The files do not supply:
- provider-native fixture IDs;
- a timezone identifier per row;
- explicit fixture lifecycle status.

The source therefore cannot independently establish canonical fixture identity, venue-local kickoff, UTC kickoff instant, or whether a row is scheduled, postponed, cancelled, live or completed. The date and time fields have different documented bases; preserve them separately and do not combine them into a timestamp without validated conversion and date-boundary handling. The source's published upstream declarations (ESPN, fixturedownload, OpenLigaDB, football-data.co.uk and Soccerway, depending on competition) are retained as provenance metadata; they are not independent verification.

The publisher's `build_summary.json` was generated at `2026-11-24T09:12:24Z`. The pinned master commit was created at `2026-11-24T09:23:30Z`.

## Change from the 23 November screen

The previous aggregate-only screen recorded 3,417 fixture rows, of which 3,410 had dates after 23 November. The current 24 November fixture files contain 3,410 rows. The seven-row reduction cannot be classified row by row because the earlier diagnostic retained aggregate counts only, not raw CSVs or a row-level baseline. Missing rows must not be interpreted as completed, postponed or cancelled.

GitHub blob SHA-1 values are recorded for reproducibility. They are **not** raw-payload SHA-256 values. The scheduled collector remains responsible for retaining raw payloads and computing SHA-256 hashes.

## Permission and execution state

- Private collection, retention, analysis, internal canonical ingestion, training, evaluation and prediction are permitted under the project-owner rule.
- The `QUARANTINE_ONLY` label describes the current collector's evidence-storage boundary; it does not deny private-use permission.
- Record-level identity, kickoff, freshness and lifecycle checks remain mandatory.
- This audit did not execute canonical ingestion, analytics, training or prediction.
- Public redistribution is not authorized by this audit. The publisher describes the compilation as informational, non-commercial and attribution-required; it disallows resale, sublicensing and paid access, and states that upstream provider rights remain applicable.

## Coverage gaps

The 17-folder Open-matchday allowlist does not include:
- Saudi Pro League;
- FIFA World Cup;
- Africa Cup of Nations 2027.

Belgian Pro League remains excluded from the project's current target allowlist.

## Next actions

1. Run the scheduled collector to retain all raw CSVs, publisher metadata and SHA-256 payload hashes for 30 days.
2. Reconcile candidate fixtures against official competition schedules and validate team identities and exact kickoff times.
3. Keep `00:00` rows unverified and leave UTC kickoff null.
4. Keep lifecycle status unknown unless an independent official source supports a separate status feature.
5. Use rows privately after their individual quality gates pass; do not treat missing rows as cancellations or completions.
6. Complete the three separate competition coverage gaps.

**Subtask result:** the 17-file snapshot is structurally captured and audited at a pinned publisher commit. The source is usable for private project work under the agreed policy, but the 215 zero-time rows and the source's missing identity/timezone/status fields prevent blanket fixture-level verification.
