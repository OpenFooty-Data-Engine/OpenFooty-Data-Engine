# OpenFooty-Data-Engine — revised priorities, 27 November 2026

## Latest verified snapshot

Scheduled qualification run: [#45939359065](https://github.com/OpenFooty-Data-Engine/OpenFooty-Data-Engine/actions/runs/45939359065), artifact `15172465291`, retrieved 27 November 2026.

- DataSportsAPI: 45 requests, 8,274 provider records, 64 future target observations.
- Highlightly: 40 requests, 3,650 provider records, 150 future target observations; the run stopped at HTTP 429 without retry.
- football-data.org: 3 requests, 189 provider records, 90 future target observations.
- Total future target observations: **304**. These are provider observations, not unique fixtures.
- Strict reconciliation: 277 identity/time groups; 25 cross-provider groups; 252 source-only groups; zero kickoff conflicts.
- Competition activity: 14/20 target competitions had target observations; four had no target observations in this run window (UEFA Champions League, Europa League, Conference League and Türkiye Süper Lig); FIFA World Cup had no upcoming fixtures in the window; AFCON awaited the final draw/match schedule.

## Collection reliability and result-validation updates

### 1. Date-balanced provider pagination — merged PR #791

- DataSportsAPI and Highlightly now allocate each reserved upcoming/recent request window round-robin across dates before taking additional pages for high-volume dates.
- Reports now expose per-date request counts, record counts, completion state, pagination-incomplete dates and unqueried dates.
- Request caps, upcoming-first order, rate-limit spacing and no-retry behavior are unchanged.
- The next natural scheduled run must verify the new date distribution; no extra provider calls were made to force an early test.

### 2. Official completed-result audit — merged PR #792

- 30 unique official results across five competitions (six each: Premier League, Bundesliga, Serie A, La Liga and Scottish Premiership).
- 55 provider observations: 25 DataSportsAPI and 30 Highlightly.
- All selected provider observations matched ordered teams, exact UTC kickoff and official final score; zero score conflicts.
- DataSportsAPI was absent for five selected fixtures; these are missing observations, not score disagreements. Highlightly supplied all 30.
- Raw response filenames, request URLs, retrieval timestamps and SHA-256 values are preserved in `data/verification/official_provider_result_audit_2026-11-27.json.gz`; official source URLs are in `docs/verification/OFFICIAL_PROVIDER_RESULT_AUDIT_2026-11-27.md`.
- This is bounded sample evidence only; it does not establish upstream independence or promote either provider.

## Completed evidence milestones

### 1. Official fixture identity review — merged PR #784

- Official fixture register: **122** season-scoped event contexts, **255** provider observations and **363** provider-team aliases.
- Candidate review: **93** unique pairs across **68** official event contexts.
- The latest run contained 81 pair rows: 56 overlapped the previous review; 25 were new. All 25 new pairs received official context checks.
- Zero pending candidate pairs; zero automatic links; zero canonical team IDs assigned.
- This is evidence-only identity work, not automatic entity linking.

### 2. Official completed-result validation — merged PR #786

- Stratified sample: **30 completed fixtures for DataSportsAPI** and **30 for Highlightly**, across nine competitions.
- Official score agreement: 30/30 for each provider; 60 provider observations; zero score conflicts.
- The original 24-fixture audit is retained in run artifact 15172465291; the six-fixture expansion is stored in `data/verification/official_result_audit_expansion_datasports_highlightly_2026-11-27.json`.
- This is a sample, not a full provider accuracy audit and not evidence of upstream independence or data-use rights.

### 3. Source terms, upstream lineage and operational metadata — merged PR #788

- Merged PR #788 adds the source activity matrix separating discovery, technical testing, existing quarantined observations, new collection/retention, canonical ingestion, analytics, redistribution and model use.
- DataSportsAPI: reviewed public terms remain incomplete; record this as source context, not a private-use veto.
- Highlightly: reviewed terms describe API-access resale/proxying and competing-service restrictions; retain these as source context. Public accessibility remains the project's blanket private-use rule.
- football-data.org: published terms describe API-key use and attribution conditions; retain attribution/source terms as provenance context. They do not create a separate private-use permission gate under the project rule.
- Per-record/per-field upstream lineage remains NOT_ESTABLISHED for all three.
- Public accessibility supplies blanket permission for private internal use; source activity and model-readiness metadata are informational. Source switches gate new retrieval only. Record-level quality controls still determine which observations/features are usable. The scheduled workflow remains unchanged.

## Next priorities

1. **Broaden independent completed-result validation.** Expand provider-specific official score samples beyond the current 30-fixture/5-competition audit, measure missingness separately from score conflicts, and preserve raw response provenance.
2. **Implement Layers 6–8 data contracts.** The feature data quality specification defines standings/team performance, match statistics, player availability, freshness, provenance and missingness rules. Public accessibility remains blanket private-use permission; implementation must preserve record-level quality gates.
3. **Assess official sources and upstream lineage.** Verify public route availability, update cadence, exact metric definitions, source timestamps, coverage and upstream lineage. Source terms/activity labels are provenance context, not private-use permission vetoes.
4. **Measure 20-competition coverage using unique reconciled fixtures and field-level completeness.** Do not use provider row counts or an arbitrary minimum fixtures-per-day target as coverage evidence.
5. **Keep prediction gated.** No prediction-ready feature record is established by this work. Preserve all agreed weights; no missing-value imputation, silent window extension or weight renormalization.

## Layer status relevant to this update

| Layer | Current status |
|---|---|
| 6 — Standings and team performance | Not complete; data contract specified, implementation and record-level quality validation pending |
| 7 — Match statistics | Not complete; field-level definitions and coverage controls specified, collection/field-level validation pending |
| 8 — Player information | Not complete; official status and identity requirements specified, collection/field-level validation pending |
| 9 — Identity and verification | Partial; 122 official event contexts, no automatic canonical links |
| 10 — Automated collection | Daily scheduled qualification exists; source switches gate retrieval and record-level quality governs use |
| 11 — Diagnostics and reporting | Active; scheduled reports and provenance artifacts are generated |
| 12 — Production readiness | Not complete; lineage confidence, coverage and record-level feature-readiness gates remain |

No source promotion, canonical ingestion, model training, prediction activation or model-weight changes are authorized by these milestones.
