# End-to-End Readiness Task Hub — 2026-12-06

**Evidence cutoff:** 2026-12-06.  
**Overall status: NO END-TO-END PASS.** The next preferred candidate is Everton–Fulham from GOAL API because one source already supplies a provider-native fixture ID, provider team IDs, scheduled lifecycle, exact UTC kickoff, retrieval timestamp and payload hash. No second source is required to establish fixture existence. Canonical team links, history, model-component scores, prediction storage, result verification and learning remain separate gates.

## 1. Preferred candidate — GOAL API Everton vs Fulham

- Provider/source namespace: `goal_api`
- Request: `GET /v1/fixtures/date/2026-12-06`
- Request outcome: HTTP 200 / COMPLETE
- Fixture: Everton vs Fulham
- Provider fixture ID: `cmu74jmj3p3u8qu07wiaw9f4i`
- Everton provider team ID: `cmr7hvaw43yv8rx0660amc6is`
- Fulham provider team ID: `cmr7hvaw63yvarx06ut7n85z0`
- Competition mapping candidate: Premier League / `eng-pl`
- Season mapping candidate: 2026/2027 / `eng-pl:2026-27`
- Kickoff: `2026-12-06T14:00:00Z`
- Provider lifecycle: `SCHEDULED`
- Retrieved at: `2026-12-05T12:38:56.626309Z`
- Raw artifact: `#15932846882`, `raw/003_544e33edf516.json`
- Response SHA-256: `544e33edf5160c0e6cb93739d9cead83ba6cc214c16f41654bf3653a777223bd`
- Cache marker: `source=cache`

**What is proven:** one GOAL API response contains the fixture, native fixture/team IDs, scheduled lifecycle, exact UTC kickoff, fetch time and payload hash. This is sufficient evidence of fixture existence under the one-source rule.

**What is not proven:** the candidate Engine canonical team UUIDs are proposed targets only. No GOAL API team-source links are approved and no canonical fixture ID is assigned. The retained artifact is schedule-only; GOAL API team-results, team-statistics, fixture-statistics and lineups endpoints have not been probed. Endpoint documentation is not response evidence.

## 2. App identity bridge prerequisite

The active App bridge file `data/openfooty_app_team_identity_bridge.v1.json` has an empty `mappings` array. No Engine canonical team UUID is currently mapped to an App `football_teams.team_id` through the active bridge.

App PR #979 adds a manual-only, read-only identity probe for Everton, Fulham, Millwall and Sheffield United. It uses `PROVIDER_DATABASE_URL`, begins a read-only transaction, selects only team/provider-link/approval-audit evidence, and never creates or approves a mapping. Its exact head SHA is `2b842ba85475e35582320ba2c32e9fa6efd0e8e4`; checks and Independent Auditor passed, and it is READY FOR HUMAN REVIEW ONLY. It has not been merged or run. The repository owner must review and post the exact-SHA signoff command in PR #979 before it can be merged. Even after it runs, its report is evidence only; any identity approval remains a separate owner action.

## 3. Alternative candidate — OpenFootball Millwall vs Sheffield United

- Source namespace: `openfootball_football_json`
- Retained fixture key: `openfootball:fixture:071b0b4702a2656a88f0`
- Competition/season: `eng-championship` / `eng-championship:2026-27`
- Source calendar date/time: 2026-12-08, 19:45 local
- Retained artifact: `openfooty-csv-47603544671`, retrieved `2026-12-06T03:30:10Z`
- Fixture existence: present in one source
- Source status: unknown
- Source timezone: blank
- Separate source-native record ID: blank

This is valid one-source evidence that a future fixture candidate exists. The collector-generated fixture key is not a provider-native fixture ID, and the local time must not be converted to UTC without source-reported timezone evidence. It is not admitted for prediction.

### History volume versus eligibility

The retained 2026/27 artifact has 8 completed Millwall results and 6 completed Sheffield United results; the latest result rows stop at 2026-09-19. The upstream `2026-27/en.2.json` commit `e6744429ee395bc86f247348c6184bb08d4eb361` is dated 2026-09-22, explaining why the December artifact does not contain later current-season results.

The same source's immediately preceding-season file `2025-26/en.2.json`, commit `f27dcbef681db2c3195f9def62316ce497278781` dated 2026-05-26, contains 557 match rows, including 44 full-time-score rows involving Millwall and 45 involving Sheffield United. These are raw source counts, **not eligible model-history records**: OpenFootball supplies no native match ID or declared timezone for those rows, and the current adapter leaves `source_record_id`, `kickoff_timezone` and row `record_hash` blank. Do not synthesize a native ID, infer a timezone or pass these rows into the strict UTC/provenance history window.

## 4. Binding history rule

- Target fixtures must belong to the current season.
- Historical inputs may use the current season and the immediately preceding season only.
- Each side requires ten unique, completed, strictly pre-kickoff eligible matches.
- Latest five matches carry 60%; preceding five carry 40%.
- If the two-season scope does not provide ten eligible matches, preserve the shortfall. Do not impute, infer timezone or reach further back.

For Everton–Fulham, the retained OpenFootball artifact has only four current-season completed results per team; these are not GOAL API history and do not establish GOAL API coverage. GOAL API history remains unknown until its manual probe returns actual responses.

## 5. Seven-family model evidence

The Engine feature-record/evidence producer has not approved a score vector. All ten fixed component entries remain null and `scoring_enabled=false`. The required families are:

| Required family | Fixed weight | Current status |
|---|---:|---|
| Recent form | 20% | No approved score; eligible 10-match window not established |
| Goals scored | 10% | Raw score observations exist for some sources; no approved score |
| Goals conceded | 10% | Raw score observations exist for some sources; no approved score |
| Home/away | 10% | Venue-role evidence exists; no approved score |
| Strength of schedule | 15% | Full as-of-kickoff opponent-strength evidence not established |
| Player availability | 5% | No validated player-to-team impact score |
| Playing style | 6% | No approved tactical score |
| Defensive structure | 7% | No approved tactical score |
| Attacking approach | 7% | No approved tactical score |
| Tactical compatibility | 10% | Not validated for production; no score |

The ten weights total 100%. Preserve them. Do not alter weights, derive scores from mere feature completeness, or treat missingness as zero. The retained OpenFootball `processed/match_statistics.csv` has a header only (zero records). The FPL availability artifact is not a validated player-impact score.

## 6. Active App path and downstream E2E state

- `app.py` selects the OpenFooty main picker, calls `render_openfooty_picker(st)`, then `st.stop()`; the legacy provider-specific prediction path below the stop is unreachable in the active configuration.
- The OpenFooty v2 picker is read-only. It displays descriptive fixture/feature evidence and does not populate model inputs, invoke the model or write the prediction ledger.
- The Engine component evidence producer intentionally sets every score to null and `scoring_enabled=false`.
- No model prediction has been created; no durable prediction-ledger record exists; no final result has been verified against a stored prediction; no learning-eligible event or training run exists.

## 7. Ordered next actions

1. **Owner review of App PR #979.** Merge only through the exact-SHA owner command. Then run its manual read-only identity probe once and inspect the artifact. Do not auto-approve mappings.
2. **Run the existing manual GOAL API history probe once** from Engine GitHub Actions: `.github/workflows/goal-api-history-probe.yml`. It is read-only and bounded. Preserve response status, provider-native result IDs, timestamps, payload hashes and exact counts. Do not infer success if the secret is missing or a request fails.
3. **Validate canonical identity separately.** Review the Engine canonical team UUID candidates against the App team IDs and provider-link/approval-audit evidence. Any approval is an owner action, not a probe side effect.
4. **Establish eligible ten-match windows** for both teams using current plus immediately preceding season only, strict pre-kickoff UTC ordering and full row provenance. If GOAL API does not return enough valid history, retain the shortfall and investigate the existing source pipeline; do not relax the rule.
5. **Complete seven-family feature evidence and scoring.** Audit existing App scoring functions for reuse, validate algorithms and tests, then implement only after review. Preserve the fixed weights and null missing values.
6. **Only after all prior gates pass**, prepare the fixture-bound model-component evidence artifact and update the App gate to consume it. A prediction invocation and ledger write require their separate explicit authorization.
7. After a prediction is stored, verify the final result from an identified source and only then evaluate learning eligibility.

## 8. Gate status

| Gate | Status |
|---|---|
| One-source fixture existence | **Evidenced** for GOAL API Everton–Fulham and OpenFootball Millwall–Sheffield United |
| Provider-native fixture identity / UTC kickoff | GOAL API candidate evidenced; OpenFootball candidate incomplete |
| Approved canonical team and fixture identity | **Blocked** |
| Ten eligible completed matches per side | **Unknown for GOAL API; blocked for OpenFootball** |
| Seven approved component scores | **Blocked; all scores null, scoring disabled** |
| Active App model invocation | **Not reached; picker read-only** |
| Durable prediction ledger record | **Not reached** |
| Verified final result | **Not reached** |
| Learning eligibility | **Not reached** |

**Overall: NO E2E PASS.** Fixture existence is not fixture admission, prediction readiness or learning eligibility. No identity approval, database write, prediction, ledger record, training, imputation, weight change or TVD change was performed.

## Evidence references

- `docs/verification/E2E_BEST_NATIVE_FIXTURE_CANDIDATE_AUDIT_2026-12-06.md` — exact GOAL API fixture IDs, kickoff, retrieval/hash and candidate comparison.
- `docs/verification/E2E_CURRENT_UPCOMING_FIXTURE_AUDIT_2026-12-06.md` — retained OpenFootball fixture and current-season history evidence.
- `docs/verification/E2E_HISTORY_WINDOW_POLICY_AUDIT_2026-12-06.md` — binding two-season scope and raw prior-season eligibility limitations.
- `docs/verification/E2E_MODEL_COMPONENT_EVIDENCE_NEXT_STEPS_2026-12-06.md` — active App path, null score vector, fixed weights and downstream gate behavior.
