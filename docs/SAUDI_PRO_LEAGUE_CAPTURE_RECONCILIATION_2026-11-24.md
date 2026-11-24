# Saudi Pro League capture and mirror reconciliation

**Audit date:** 24 November 2026  
**Scope:** SportsEvents24 Saudi Pro League capture, TopMarx/spl Fantasy SPL mirror capture, and comparison with the official SPL 2026/27 revised calendar.  
**Disposition:** Both scheduled captures are verified. The two sources agree on the nine Matchweek 13 fixtures. All 85 fixtures listed in the official revised calendar (81 Matchweeks 13–21 fixtures, three postponed Matchweek 9 fixtures, and one postponed Matchweek 10 fixture) match the mirror by ordered teams, date and kickoff instant. One completed fixture has a stale `finished=false` flag and must not be treated as an authoritative lifecycle state. The remaining 117 future-dated mirror rows beyond the published revised-calendar window are not yet independently schedule-verified.

## 1. SportsEvents24 Saudi capture

GitHub Actions run [#45288760322](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45288760322) completed successfully on 23 November 2026 at 23:25:59 UTC, checked out at `7f6828d1ca1ebcf200b4bb3f23960f0461140c3c`.

Artifact:
- ID: `14871809028`
- Name: `sportsevents24-saudi-quarantine-45288760322-1`
- GitHub artifact digest: `sha256:6c47a62cacca1eac8e0d2230f6406775c81bc0e269e30ef588c33079c0dbdbd4`
- `collection_report.json` SHA-256: `bd00d3e469bce6b951c82c88aa4d4a2ab7fc37ea8688cfe0302b57d972a51e37`
- Raw page SHA-256: `9cf5a4a2b3149fc8d325b9e39bb63a277a31cf741bb56c313c189f98928ab8b2`

Observed capture:
- 9 fixtures, one HTTP request, HTTP 200.
- No duplicate provider event IDs, duplicate natural keys or collection failures.
- Tournament ID `5473` (Roshn Saudi League 2026/27) was used; duplicate catalogue ID `158003` was not used.
- The response reported 99 requests remaining for the day and 4,991 rows remaining for the month.
- All nine rows carry `Asia/Riyadh` and high timezone confidence.
- All nine provider `updatedAt` values were 10 November 2026 02:04:52.095627 UTC; the capture therefore proves retrieval on 23 November, not that the provider had refreshed those rows recently.
- Provider category `upcoming` is retained as supplied. It is not mapped to an official scheduled/live/postponed/cancelled lifecycle status.

The nine ordered pairings, dates, kickoff times and venues match the official SPL Matchweek 13 revised schedule (26–28 November). See the [official SPL revised calendar announcement](https://www.spl.com.sa/en/news/rsl-schedule-2026-27), [official fixtures page](https://www.spl.com.sa/en/fixtures-results), and [official revised schedule PDF](https://images.spl.com.sa/image/private/fl_attachment/prd/m54jmnwpd2embhoz8bvb.pdf).

## 2. Fantasy SPL mirror capture

GitHub Actions run [#45289160486](https://github.com/jacksonader003-ship-it/OpenFooty-Data-Engine/actions/runs/45289160486) completed successfully on 23 November 2026 at 23:28:48 UTC, checked out at the same SHA `7f6828d1ca1ebcf200b4bb3f23960f0461140c3c`.

Artifact:
- ID: `14873910333`
- Name: `spl-fantasy-mirror-45289160486`
- GitHub artifact digest: `sha256:a5eea307d492e9765ecf0fc6cf96b348b47a60b641b0a724a7c8efc95e125288`
- Raw CSV SHA-256: `f5e1e8fd7e03c96ca4b91f0a0f85f6b5033bc5fc3ea8fc8adb62a76549d27b45`
- Raw fetch-manifest SHA-256: `8b92367381b6fe2faf8f1033790c90561f69b3f7a7c41f09b88ecf97985d73ec`
- Normalized JSON SHA-256: `844c7a89e4fdc19c746608e897ad59661187e2f5389dfdaf1c0e589c0fc99e5c`

Observed capture:
- 306 fixtures across all 34 gameweeks.
- 306 unique source fixture IDs and 306 unique source Opta IDs.
- No missing source fixture IDs, Opta IDs, home/away team IDs or kickoff timestamps.
- No duplicate source fixture IDs or duplicate ordered-team/kickoff natural keys.
- 201 future-dated candidates, 104 rows with `finished=true`, and 202 rows with `finished=false` (one row has both scores populated despite `finished=false`).
- The CSV has no venue field. The manifest reports `last_run=2026-11-21T02:34:22.157593Z`, `current_gw=13`, 76/76 player records fetched and no failed player IDs. The 76 figure is a player-fetch count, not a fixture count.
- The 23 November artifact retrieval timestamp is not evidence that the upstream mirror data itself was refreshed on 23 November; the manifest's last run is 21 November.

## 3. Reconciliation against the official SPL revised calendar

The official revised PDF lists 81 fixtures for Matchweeks 13–21, three postponed Matchweek 9 fixtures (20 November and two on 21 December), and one postponed Matchweek 10 fixture (7 December): 85 fixture rows in total.

The breakdown matters: the 7 December Abha–Al Kholood match is Matchweek 10, not Matchweek 9. The three Matchweek 9 postponements are Al Ahli–Al Nassr (20 November), Al Riyadh–Al Hilal (21 December), and Al Ittihad–Al Shabab (21 December).

Independent row-by-row comparison against the 306-row mirror found:
- 81/81 Matchweeks 13–21 fixtures matched by ordered home/away teams, date and kickoff instant.
- 3/3 postponed Matchweek 9 fixtures (20 November and two on 21 December) matched by ordered teams, date and kickoff instant.
- 1/1 postponed Matchweek 10 fixture (7 December: Abha vs Al Kholood) matched by ordered teams, date and kickoff instant.
- The 20 November Al Ahli–Al Nassr fixture also matched the official date and kickoff. Its score, 3–1, agrees with the official SPL match centre.
- Therefore, 85/85 official revised-calendar fixtures match the mirror on ordered teams, date and kickoff. The official PDF is the schedule authority; the Fantasy mirror remains a secondary copy, not independent corroboration of itself.

For UTC comparison, official Saudi local kickoff times were interpreted in `Asia/Riyadh` (UTC+03:00). The two provider naming variants `Al Diraiyah` / `Diriyah Club` and `Al Qadisiyah` / `Al Qadsiah` were normalized only for comparison; no provider IDs or source names were rewritten.

The nine Matchweek 13 fixtures were also compared across SportsEvents24 and the Fantasy SPL mirror. All 9/9 agree on ordered teams, date and UTC kickoff after the same transparent name normalization. The official SPL schedule independently confirms those same nine fixtures.

## 4. Lifecycle quality exception

The Fantasy mirror row for Al Ahli–Al Nassr (20 November; source fixture ID `73`, Opta ID `2672700`) contains:
- home score 3, away score 1;
- `started=true`;
- `finished=false`;
- normalized `status=unknown`.

The official SPL match centre records Al Ahli 3–1 Al Nassr as **Full Time**: https://www.spl.com.sa/en/match/ed04c47b2d9e4684b1a27de38775df5b/ahl-vs-nas

This is the one row in the 306-row snapshot where a false `finished` flag coexists with populated scores. It demonstrates that the mirror's boolean must not be treated as a complete or authoritative lifecycle feed. Preserve the raw fields; any internally adjudicated completion status must be a separate, source-linked feature and must not rewrite the mirror row.

## 5. Remaining boundaries and next action

- The 117 future-dated mirror candidates not covered by the currently published revised calendar remain unverified against exact official dates/times. Do not treat their mirror timestamps as official schedule confirmation.
- The mirror's source README identifies the Fantasy SPL API as its upstream; it is an aggregator/mirror, not a second independent official source.
- The mirror has no venue field, so venue reconciliation is not possible from this CSV.
- The SportsEvents24 capture is a one-window sample and its event-level `updatedAt` values are stale relative to retrieval. Continue checking update freshness and the provider's lifecycle semantics.
- Keep both raw artifacts, IDs and hashes as the evidence baseline. No raw provider row, source-native ID or team identity was rewritten.

Under `docs/PUBLIC_ACCESSIBILITY_COLLECTION_POLICY.md`, public accessibility is the project owner's blanket permission for private collection, retention, analysis, internal canonical ingestion, training, evaluation and prediction. Source lifecycle labels are descriptive; data-quality checks remain separate. Public redistribution remains a separate question.

**Subtask result:** Saudi capture verified; Fantasy SPL mirror capture verified; all currently published official revised-calendar fixtures reconciled; the shared nine-fixture window agrees 9/9 across both sources and the official schedule. The 117 later future candidates remain pending publication/reconciliation, and the lifecycle exception must be handled separately.
