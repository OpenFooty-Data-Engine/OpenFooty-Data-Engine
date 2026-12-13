# OpenFooty Data Engine — Project Guideline

**Objective:** build a reliable independent football data collector requiring no sports API keys and storing traceable football data in CSV files.

## 1. Non-negotiable requirements

1. No paid sports APIs, paid subscription feeds or paid upgrades. Free-tier APIs and free API keys are permitted where technically available; keep credentials in GitHub Actions/Streamlit secrets and never commit them.
2. Collect from publicly accessible websites and documented public APIs without bypassing technical access controls. Under the project owner's instruction, public accessibility is blanket authorization for all intended project uses, including collection, canonical ingestion, analytics, training, evaluation, prediction, public app use, redistribution and commercial use. The project owner makes legal/rights decisions; this project performs technical work only.
3. Treat website and API adapters as separate source classes with source-specific technical-access checks, polling rules, caching, provenance, and attribution metadata. Record licence/terms context, but do not make it a private internal-use permission gate.
4. Support scheduled and user-triggered/on-demand collection.
5. Cover top domestic leagues and major international competitions through a configurable catalogue.
6. Store data in documented, versioned CSV schemas.
7. Preserve provenance for every collected observation.
8. Missing, ambiguous, or conflicting values must be explicit; never guess or silently fill them.
9. Keep collection, normalization, storage, and prediction logic separate.
10. Never bypass authentication, paywalls, CAPTCHAs, robots restrictions, rate limits, or other access controls.
11. New functionality requires tests and documented operational impact.

## 2. Data scope and priority

1. Competition and season catalogue
2. Teams and team aliases
3. Upcoming fixtures and fixture status
4. Completed match results and scores
5. League standings
6. Match-level statistics, limited to fields actually published
7. Player availability, injuries, and suspensions (optional and source-dependent)
8. Team performance summaries (overall/home/away record, goals, clean sheets, and last-five/last-ten form) derived only from completed validated results
9. Collection-run and source-observation audit records

A competition is not supported merely because its name appears on a page. Track support per dataset/source using statuses such as `discovered`, `access_checked`, `parser_tested`, `validated`, and `active`. Provider-native records must remain quarantined until competition, team, fixture, kickoff, and result semantics are independently reconciled. Calculated standings must be labelled provisional and include their deterministic ranking method; never imply they are official when competition-specific tie-break rules are unavailable.

## 3. Collection modes and cadence

- Scheduled mode: recurring refreshes, with separate cadences for fixtures, results, standings, and metadata.
- On-demand mode: refresh a competition, season, team, match, or date window.
- Use conservative configurable defaults per source.
- Apply per-domain rate limiting, bounded exponential backoff, caching, and `Retry-After` handling.
- Honour provider change-marker endpoints; do not download full season payloads when the provider says nothing changed.
- Avoid overlapping jobs for the same source/competition scope unless explicitly supported.

## 4. Source adapter contract

Every adapter declares its stable source ID and public base URL, dataset types, competition/season coverage and evidence URLs, access-policy review date/result, minimum request interval, concurrency limit, parser version, known gaps, and unsupported fields.

Website and API adapters must use publicly accessible routes and must not bypass logins, paywalls, CAPTCHAs, anti-bot controls, rate limits, or other technical restrictions. Record robots.txt, terms and licence notices as provenance/context; do not create separate source-specific legal permission gates under the project-owner rule. Honour reasonable request pacing, caching, User-Agent, rate-limit and backoff controls. Do not activate an adapter until technical access, parser output, coverage, freshness and identity assumptions have been checked. Provider-native observations must remain separate from canonical fixtures/results until independently reconciled.

## 5. CSV storage contract

Use UTF-8 CSV with a header row, ISO-8601 UTC timestamps, stable column order, and empty cells for unknown values. Keep one canonical row per entity/current state where appropriate; preserve repeated source observations in append-only audit files.

Common provenance fields: `source_id`, `source_url`, `retrieved_at_utc`, `parser_version`, `source_record_id` (when available), and `record_hash`.

Core files: `competitions.csv`, `seasons.csv`, `teams.csv`, `team_aliases.csv`, `fixtures.csv`, `results.csv`, `standings.csv`, `match_statistics.csv`, `source_observations.csv`, and `collection_runs.csv`. Source-specific quarantine files (for example `provider_match_observations.csv`) retain provider-native IDs and raw result payloads without creating canonical entity links or prediction-ready scores.

Optional datasets require a documented schema and verified source support. Do not overload one CSV with unrelated data types.

## 6. Identity and conflict handling

- Keep source-native IDs separate from canonical IDs.
- Never join teams based on name alone when ambiguous.
- Use competition, country, season, gender/age category, and context for resolution.
- Preserve competing source observations; do not overwrite evidence with unverified values.
- Quarantine ambiguous mappings for review.

## 7. Quality gates

Every PR must test schema validation, stable CSV headers/encoding, deduplication/idempotence, atomic writes, provenance completeness, missing-value handling, parser fixtures from publicly accessible sources, and rate limiting/retries.

A source/competition is production-ready only when access policy, parser, coverage, freshness, and identity mapping are verified. Report coverage by dataset, not only competition count.

## 8. Security, ethics, and operations

No paid API keys are required. Never commit cookies, session tokens, personal data, or browser profiles. Do not scrape private/authenticated pages or bypass technical access controls. Record terms, robots.txt, copyright, licences and attribution as provenance/context. The project owner's blanket authorization covers intended project uses, including public-facing app deployment, redistribution and commercial use. Do not make independent legal determinations or add source-specific legal vetoes; keep technical access controls and record-level quality checks. Use a descriptive User-Agent, keep request volume low, cache aggressively, and avoid logging sensitive headers.

## 9. Milestones

- M0 — Repository foundation: docs, package layout, schemas, CSV repository, tests, CI.
- M1 — Source discovery: identify candidate websites and public APIs, verify public accessibility and technical access constraints, record evidence and coverage.
- M2 — First adapters: implement high-quality adapters; validate fixtures and results, then derive provisional standings/team performance with full provenance.
- M3 — Multi-source coverage: independent corroboration and safe entity resolution.
- M4 — Scheduler and on-demand interface: configurable jobs, locks, run history, CLI/UI triggers.
- M5 — Data-quality monitoring: freshness, completeness, duplicates, conflicts, parser drift, source health.
- M6 — Prediction-app integration: read-only consumption interface; do not alter prediction model weights as part of collector work.

## 10. Definition of done

A feature is complete only when code, tests, documentation, and reproducible validation results are present. Never claim a source, league, or dataset is supported without current evidence. Report blockers and unverified assumptions explicitly.
