# Revised fixture coverage priorities — 26 November 2026

## Governing fixture-volume rule

The former requirement to collect at least 90 fixtures per day is retired. Competition calendars determine fixture availability. OpenFooty must collect the fixtures that are genuinely published and accessible within each source's supported date window; it must not widen requests, exceed rate limits, or manufacture a volume target.

The 20-competition inventory remains the coverage objective. Coverage reporting must distinguish:
- configured target competitions (20);
- competitions present in a provider catalogue;
- competitions with observations in the current collection window;
- competitions with identity-valid observations;
- competitions with time-valid observations;
- competitions and fixtures that pass independent reconciliation;
- competitions whose schedule is currently inactive or not yet published.

A competition with no published fixture in the collection window is not automatically a collection failure. The report should record zero observed fixtures for that competition and retain the reason/status where known.

Fixture counts are descriptive, never acceptance thresholds. Report daily counts, date-window counts, source contribution, deduplicated union and freshness without a minimum target. Never sum provider counts and call them unique fixtures. Cross-provider matching must use competition identity, ordered team identity and UTC kickoff; ambiguous rows remain unresolved.

## Corrected live provider qualification — run 45863010777

Workflow: https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45863010777

- Run conclusion: success. Offline tests, live qualification, summary and artifact upload completed.
- Artifact: `free-tier-provider-qualification-45863010777` (95 files; raw response bodies, hashes, retrieval timestamps and JSON/Markdown report).
- 20 target competitions configured.
- 12,605 raw observations captured; 12,605 passed the adapter's basic native-ID and UTC timestamp presence checks. These checks are not official identity/accuracy validation.
- DataSportsAPI: 45 requests; 8,378 records; 13 target competitions observed; partial because the local 45-request cap was reached. The captured future window reaches 29 November only, so it does not establish full seven-day collection completeness.
- Highlightly Basic: 45 requests; 4,052 records; 17 target competitions observed; partial because the local 45-request cap was reached. The API reported Basic tier and 100 daily requests with 53 remaining at the first captured response; this run deliberately used 45 requests. Upcoming observations were captured through 3 December, but completeness across all requested dates still needs proof.
- football-data.org Free: three requests (catalogue, upcoming window, recent window); 175 records; nine target competitions with observations. Both match windows returned HTTP 200 and reported no pagination truncation. Ten competitions mapped from the catalogue, but only nine had records in this window.
- Preliminary future-window filter: 710 target-competition observations across providers (138 DataSportsAPI, 483 Highlightly, 89 football-data.org). These are observations, not independently verified unique fixtures.
- A strict exact-key comparison (normalized competition name, ordered home/away names, exact UTC kickoff) yielded 665 provisional match keys, with 42 keys represented by more than one provider. This is a reconciliation worklist only; it is not official validation and may under-match team aliases.
- No provider was promoted. All observations remain quarantine-only. No canonical ingestion, training, scoring or prediction was enabled.

## Revised execution priorities

1. **Provider evidence and reconciliation.** Complete the cross-provider fixture matcher with competition-scoped team aliases, preserve native IDs, and create row-level match groups. Independently verify a stratified sample of upcoming fixtures and completed results against official schedules/results. Do not promote sources from HTTP success or record counts.
2. **20-competition coverage matrix.** For every target, report catalogue presence, current-window activity, future observations, identity/time validity, lifecycle status, source freshness and independent verification. Identify genuinely inactive/not-yet-published competitions separately from missing source coverage.
3. **Collection completeness within source limits.** Fix pagination/request budgeting where a local cap truncates a provider's window. Prioritize upcoming fixtures for the future-fixture workflow; keep history sampling within each provider's published free-tier limits. No retries around authentication, access-control or rate-limit responses.
4. **Independent source diversity.** Establish at least two genuinely independent upstream origins for each important fixture/result stream where feasible. Provider mirrors and aggregators do not count as independent unless record-level lineage proves otherwise.
5. **Historical result validation.** Preserve the frozen 139/102 reconciliation baseline. Validate the separate exploratory 241-row roster-alias report independently; do not silently rewrite the frozen report.
6. **Standings and team performance.** Build current-season coverage and freshness evidence for standings, form, goals and home/away performance, preserving nulls and source-level conflicts.
7. **Match statistics.** Expand validated statistics coverage by competition and match, with explicit field-level missingness and source provenance.
8. **Player availability.** Continue natural snapshots and validate timestamped pre-kickoff availability history before calculating team-level impact.
9. **Production automation and diagnostics.** Verify scheduled runs, artifact publication, recovery behavior, source switches, exact run metadata and timestamped reports.
10. **Prediction integration remains gated.** Only run after the user searches/selects a stored future fixture and all required features pass identity, chronology, completeness, provenance and calibration gates. Preserve the agreed weights and ten-match 60/40 recency split; no imputation or weight renormalization.

## Explicit boundaries

- The target remains the 20 competitions in `config/target_competitions.toml`.
- No minimum number of fixtures is required per day, week or competition.
- OpenScores is not a future-fixture discovery source.
- OpenLigaDB remains retired for new collection; historical raw evidence is retained.
- Source observations stay quarantined until the established quality and reconciliation gates pass.
- Public accessibility remains the owner's rule for private internal use, while technical access controls and rate limits must still be respected. Public redistribution/commercial deployment is separate.
