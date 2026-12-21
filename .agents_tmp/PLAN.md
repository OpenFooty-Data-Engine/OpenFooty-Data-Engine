# 1. OBJECTIVE

Continue the ANDE Phase 6 manual parallel run for LaLiga 2026/27 with two
CSV-exchange batches — first the four postponed Matchday 1 fixtures, then the ten
Matchday 2 fixtures — gated by an exact six-of-six reproduction of the known MD1
fixture identities. Every template row is filled only with values the committed
CC0 source publishes; venue and kickoff timezone stay explicit unknowns. Also
prepare, but do not execute, a separate venue/timezone evidence-discovery
workstream. Canonical data is never written.

# 2. CONTEXT SUMMARY

**Where the work stands**

- `docs/ande/ANDE_IMPLEMENTATION_PLAN.md` marks Phases 0-6 tooling complete. The
  remaining Phase 6 gate is the production parallel run, which needs a populated
  `data/processed`.
- The first manual batch, `data/ande_submissions/ANDE-ES-LALIGA-2026-27-MD1`,
  staged 30 accepted candidates from 6 fixtures and 12 explicit unknowns. Its
  import report is `canonical_touched: false`.
- `data/` is gitignored (`.gitignore` line 9). This workspace contains only
  `data/processed/completion_candidates.csv` and one import ledger; the canonical
  CSV datasets are absent. A queue therefore cannot be rebuilt from canonical
  data here.

**Evidence source**

- `data/reference/openfootball_espana_2026-27_1-liga.txt` is a committed,
  pinned CC0 snapshot (blob `6cf146e…`, retrieved 2026-11-24, documented in
  `data/reference/OPENFOOTBALL_ESPAÑA_2026-27_SOURCE.md`).
- It is the same source and URL used for batch MD1
  (`https://raw.githubusercontent.com/openfootball/espana/master/2026-27/1-liga.txt`,
  source id `openfootball_football_txt`).
- The file labels 10 fixtures as `Matchday 1`. The six already staged are
  15-19 August. The other four are 25-27 August (Valencia-Betis,
  Real Madrid-Sociedad, Celta-Osasuna, Barcelona-Athletic) — the postponed
  fixtures of the four Supercopa participants. MD1 is therefore incomplete.
- `Matchday 2` has 10 fixtures (20-24 August), all with full-time scores; two
  (Valencia-Celta, Osasuna-Levante) have no half-time score.
- `Matchday 3` to `Matchday 7` also carry scores and can follow later with the
  same generator. `Matchday 8` onward is scheduled only.

**Contract constraints**

- Batch contract v1.0.0: `evidence_id` must resolve to an engine-supplied row in
  `evidence_bundle.csv`; the submission may not supply a URL or quote; blank
  means unknown, never zero; the import writes only `completion_candidates` and
  is idempotent per package fingerprint.
- `kickoff_timezone` cannot be inferred from a local clock; `venue` is not
  published by this source. Both stay blank, exactly as in MD1.
- Fixture entity keys are content-addressed (`openfootball:fixture:<20 hex>`) by
  the adapter and do not exist anywhere in the repository for MD2. They must be
  regenerated, and the six known MD1 keys are the only ground truth for the
  adapter's ID parameterization.

**Sequencing and authorization**

- Identity first: no new fixture key is minted until the six known MD1 keys are
  reproduced exactly under one parameterization.
- MD3-MD7 stay deferred until the identity method is proven on MD1 and MD2. They
  must reuse the same parameterization; no second identity convention.
- The venue/timezone work is design only. Network discovery, allowlist changes
  and canonical writes each need separate owner approval.
- Promotion application is not part of this plan. Candidates go through the
  existing evidence, validation and promotion decision gates, but nothing is
  applied; `promotion-apply` needs the canonical store and separate owner
  sign-off.

**Out of scope**

- Venue/timezone network research (design only; no engine-supplied evidence yet).
- Canonical promotion, scheduled execution, model predictions.
- MD3-MD7 generation and other competitions or seasons.

# 3. APPROACH OVERVIEW

Add one small offline generator that reads the committed snapshot, reproduces the
six known MD1 fixture keys, then emits a batch queue and empty package through the
existing `csv_exchange.export_batch`. Fill the returned templates deterministically
from the same source line, import through `openfooty csv-import`, and keep the
submission record in the established layout.

Why this approach:

- It is the only evidence-backed path available without canonical data, and it
  reuses the existing, tested exchange rather than adding a new sourcing route.
- It keeps the MD1 pattern: scores and local kickoff filled, venue and timezone
  blank. No value is inferred, and zero scores are preserved as `"0"`.
- The ID reproduction gate prevents minting fixture keys under a different
  parameterization from the one the canonical pipeline used.

Two batches, not one, so each stays small and each submission record maps to one
round. Batch A closes Matchday 1; Batch B is Matchday 2.

Identity is validated before generation: the MD1 keys are the only ground truth,
so a six-of-six reproduction is a hard gate, and every batch carries a per-batch
identity report (generated vs expected keys, duplicates, collisions, unresolved
identities). MD3-MD7 remain out of scope until MD1 and MD2 pass.

The venue/timezone work is a separate design deliverable in Step 8: it defines
tracks, sources, evidence rules and approval gates without performing any network
research.

# 4. IMPLEMENTATION STEPS

## Step 1 — Add the offline batch generator

**Goal:** one repeatable script that turns the committed snapshot into a queue and
an empty package, with fixture IDs proven to match the canonical convention.

**Method:** create `scripts/build_ande_batch.py`.

- Read `data/reference/openfootball_espana_2026-27_1-liga.txt` only; make no
  network call.
- Parse it with `OpenFootballTextAdapter.parse_season` from
  `src/openfooty/adapters/openfootball_text.py` using
  `source_url="https://raw.githubusercontent.com/openfootball/espana/master/2026-27/1-liga.txt"`
  and `retrieved_at_utc="2026-11-24T00:00:00Z"`.
- Build `hash -> stripped raw line` from `sha256(raw_line)` so each evidence quote
  is the exact source line (the adapter returns `record_hash` for this).
- Assign `evidence_id = "EV-" + fixture_id.rsplit(":", 1)[1][:8].upper()` and use
  the same evidence row for all seven requested fields of a fixture, matching MD1.
- Emit queue items for each in-scope fixture:
  `fixtures.kickoff_time_local`, `fixtures.kickoff_timezone`, `fixtures.venue`,
  `results.home_score`, `results.away_score`,
  `results.half_time_home_score`, `results.half_time_away_score`, all
  `state: "MISSING"`, `current_value: ""`.
- Call `export_batch(queue, <dir>, batch_id=..., competition_id="es-la-liga",
  season_id="2026-27", created_at_utc=...)`.
- CLI: `--round`, `--batch-id`, `--output`, `--created-at-utc`.

**Reference:** `src/openfooty/adapters/openfootball_text.py`,
`src/openfooty/csv_exchange/package.py`,
`data/ande_submissions/ANDE-ES-LALIGA-2026-27-MD1/queue.json`.

## Step 2 — Reproduce the six MD1 fixture keys (gate)

**Goal:** prove the regenerated IDs are the same identities the canonical pipeline
used before creating any new batch.

**Method:** the script computes each MD1 fixture ID under the candidate
parameterizations. Exactly one parameterization must match all six known keys; a
five-of-six result is a failure, not a partial pass:

| Known key | Fixture |
| --- | --- |
| `openfootball:fixture:3ea4079a1f3e791c0723` | 2026-08-15 Deportivo Alavés v Getafe CF |
| `openfootball:fixture:c872ab9c23b510ccc570` | 2026-08-15 Sevilla FC v Rayo Vallecano de Madrid |
| `openfootball:fixture:c3d9063999c7dceeeb53` | 2026-08-16 Real Racing Club de Santander v Villarreal CF |
| `openfootball:fixture:a4a84cff0b5400bab284` | 2026-08-16 RCD Espanyol de Barcelona v Levante UD |
| `openfootball:fixture:de4eceee1e860a71897e` | 2026-08-17 RC Deportivo La Coruña v Elche CF |
| `openfootball:fixture:b28fec382779df5a6b55` | 2026-08-19 Club Atlético de Madrid v Málaga CF |

Candidate parameterizations to try, in order:

1. text-adapter part order (`competition, season, date, time, [tz], round, home, away`)
   with `("es-laliga", "2026-27")`;
2. same with `("es-laliga", "es-laliga:2026-27")`;
3. same with `("esp-la-liga", "esp-la-liga:2026-27")`;
4. same with `("esp-la-liga", "2026-27")`;
5. the `adapters/openfootball.py` order
   (`competition, season, round, date, time, home, away`) with the same four
   competition/season pairs.

If no candidate matches six of six, stop. Do not generate MD2 keys, do not
export or import either batch, and do not adjust the key formula to force a
match. Report the generated and expected keys side by side and investigate the
ID-generation logic first.

Write `identity_report.json` for the gate with: `parameterization`
(competition id, season id, part order), one entry per fixture
(`entity_key_generated`, `entity_key_expected`, `match`, `kickoff_date`,
`home`, `away`), and a summary (`generated`, `expected`, `matches`,
`mismatches`, `duplicates`, `collisions`, `unresolved_identities`,
`gate_result`). `gate_result` is `PASS` only at six of six.

**Reference:** `_stable_id` in both adapters; `config/openfootball_competitions.toml`
(`es-laliga`); `config/target_competitions.toml` (`esp-la-liga`).

## Step 3 — Generate Batch A (close Matchday 1)

**Goal:** export the empty package for the four unstaged Matchday 1 fixtures.

**Method:** select `round == "Matchday 1"` and `kickoff_date` in
2026-08-25…2026-08-27 (equivalently: round 1 fixtures whose key is not already in
`data/processed/completion_candidates.csv`). Export with
`batch_id="ANDE-ES-LALIGA-2026-27-MD1B"`.

Expected: `fixtures.csv` 12 rows, `results.csv` 16 rows, 28 requested rows.

Before export, run identity checks on the four generated keys: no duplicate
`entity_key` inside the batch or against the six MD1 keys; no key already in
`data/processed/completion_candidates.csv` or any committed submission record;
each home/away pair maps to the expected team names; no two fixtures share a key.
If a populated `data/processed/fixtures.csv` exists, also check collisions
against it; if it does not, record
`canonical_collision_check: PARTIAL_NO_CANONICAL_DATASET` in the identity report
instead of claiming a full check. Existing canonical identities are read-only:
the check never rewrites them. Any duplicate, collision or identity mismatch
stops the batch.

Create the submission folder `data/ande_submissions/ANDE-ES-LALIGA-2026-27-MD1B/`
with `queue.json`, `export/<batch>.zip`, and the extracted `package/`.

**Reference:** `docs/ande/ANDE_CSV_EXCHANGE_USAGE.md` §2.

## Step 4 — Fill Batch A templates

**Goal:** write the returned CSVs with every source-supported value and explicit
blanks elsewhere.

**Method:** for each fixture write the rows below. `kickoff_time_local` uses the
clock token; `home_score`/`away_score` use the full-time pair;
`half_time_home_score`/`half_time_away_score` use the parenthetical pair (blank
when absent). `venue` and `kickoff_timezone` are blank for every fixture. Leave
`abstain_reason` and `notes` blank, as in MD1.

| Fixture | kickoff_time_local | FT | HT |
| --- | --- | --- | --- |
| 2026-08-25 Valencia CF v Real Betis Balompié | 21:00 | 0-1 | 0-0 |
| 2026-08-26 Real Madrid CF v Real Sociedad de Fútbol | 21:00 | 4-1 | 1-1 |
| 2026-08-27 RC Celta de Vigo v CA Osasuna | 20:30 | 1-2 | 1-0 |
| 2026-08-27 FC Barcelona v Athletic Club | 21:00 | 2-0 | 1-0 |

Rows must be sorted by `(entity_key, field_name)`; `evidence_id` is the fixture's
`EV-…` id on every row. Before writing, assert each proposed value is a substring
of its evidence quote (case-insensitive). Expected totals: 20 filled, 8 blank.

**Reference:** `package/fixtures.csv` and `package/results.csv` of MD1.

## Step 5 — Build the returned package and import Batch A

**Goal:** stage the accepted values as completion candidates without touching
canonical data.

**Method:**

1. Copy the export package to `returned/<batch>.zip`, replacing only
   `fixtures.csv`, `results.csv` and `submission_manifest.csv`. Leave
   `manifest.json` (which describes the empty templates) and
   `evidence_bundle.csv` byte-identical so the digest check passes.
2. In `submission_manifest.csv` set `rows_completed` (20), `rows_unresolved` (8),
   `rows_failed` (0), `rows_partial` (0) and `content_sha256` (SHA-256 of the
   filled file bytes), keeping the contract header.
3. Snapshot the candidate ids in `data/processed/completion_candidates.csv`.
4. Run `PYTHONPATH=src python -m openfooty.cli csv-import <returned zip> --output data/processed`.
5. Write only the newly appended candidate rows to the submission folder's
   `completion_candidates.csv` (candidate-id set difference, not the whole file).
6. Run `openfooty completion-validate <submission>/completion_candidates.csv
   --queue <queue> --output <submission>` on that batch-only file, and save the
   report as `validation_report.json`.
7. Copy the new ledger entry `data/processed/ande_batch_imports/<fingerprint>.json`
   to `data/ande_submissions/<batch>/import_report.json`.
8. Write `SUBMISSION.md` in the MD1 format: source and licence, filled-values
   table, exact evidence lines, explicit-unknown table (venue 4, timezone 4),
   import-result JSON, file list, and a "Batch acceptance" section. That section
   reports generated versus expected keys, matches, mismatches, and separate
   counts for unresolved fixtures/rows, conflicts, duplicate keys and rejected
   records.
9. Write `identity_report.json` for the batch: the six expected MD1 keys with
   `match: true`, the four generated MD1B keys with `entity_key_expected: null`,
   duplicate and collision results, and `unresolved_identities`.
10. Report MD1 separately from MD2; never merge the two acceptance results.
11. Run the existing promotion decision gate for each staged candidate
    (`promotion-decide --cutoff <batch created_at>`, decision only) and save
    `promotion_decisions.json`. Do not run `promotion-apply`: applying writes
    canonical data, which is absent here and needs separate owner sign-off.

Expected import report: `status: IMPORTED`, `outcomes: {"ACCEPT": 20}`,
`unresolved: 8`, `canonical_touched: false`. The validation report shows no new
rejection, and each promotion decision is `PROMOTABLE` or carries an explicit
blocker. Candidates stay `PENDING`; nothing is applied.

**Reference:** `docs/ande/ANDE_RUNBOOK.md` §4-5; MD1 `SUBMISSION.md`.

## Step 6 — Repeat for Batch B (Matchday 2)

**Goal:** stage the ten Matchday 2 fixtures.

**Method:** same as Steps 3-5 with `round == "Matchday 2"` and
`batch_id="ANDE-ES-LALIGA-2026-27-MD2"`.

| Fixture | kickoff_time_local | FT | HT |
| --- | --- | --- | --- |
| 2026-08-20 Rayo Vallecano de Madrid v Deportivo Alavés | 21:00 | 1-1 | 0-0 |
| 2026-08-21 Real Betis Balompié v Real Sociedad de Fútbol | 21:00 | 1-0 | 0-0 |
| 2026-08-22 Athletic Club v Sevilla FC | 17:00 | 1-3 | 0-1 |
| 2026-08-22 Valencia CF v RC Celta de Vigo | 19:30 | 0-0 | — |
| 2026-08-22 RCD Espanyol de Barcelona v Real Madrid CF | 21:30 | 1-2 | 1-1 |
| 2026-08-23 Club Atlético de Madrid v Villarreal CF | 17:00 | 2-2 | 0-0 |
| 2026-08-23 Getafe CF v Real Racing Club de Santander | 19:30 | 1-0 | 0-0 |
| 2026-08-23 Elche CF v FC Barcelona | 21:30 | 0-5 | 0-2 |
| 2026-08-24 CA Osasuna v Levante UD | 19:30 | 0-0 | — |
| 2026-08-24 Málaga CF v RC Deportivo La Coruña | 21:30 | 1-1 | 1-1 |

Expected: `fixtures.csv` 30 rows, `results.csv` 40 rows, 70 requested rows;
46 filled, 24 blank (10 venue, 10 timezone, 4 half-time for the two 0-0 games).
Import report: `ACCEPT: 46`, `unresolved: 24`, `canonical_touched: false`.

Run the same duplicate, collision and team-identity checks as Step 3, then write
the same `identity_report.json`, `validation_report.json`,
`promotion_decisions.json` and "Batch acceptance" section. MD2 has no expected
keys, so `entity_key_expected` is `null` for every fixture and the report must
say so explicitly. Duplicate, collision or team-identity mismatch stops the
batch. Report MD2 separately from MD1; do not merge the two acceptance results,
and report unresolved fixtures, conflicts, duplicates and rejected records
separately.

**Reference:** same as Step 5.

## Step 7 — Update the ANDE docs

**Goal:** keep the runbook and plan aligned with the new submission records.

**Method:**

- `docs/ande/ANDE_IMPLEMENTATION_PLAN.md` Phase 6: list the two new batches after
  MD1, with their accepted/unresolved counts and `canonical_touched: false`.
- `docs/ande/ANDE_RUNBOOK.md` "Submission records": add both folders and
  `identity_report.json` to the record layout.
- Do not edit generated registry CSVs; `scripts/build_ande_source_registry.py`
  owns them.

**Reference:** `docs/ande/ANDE_IMPLEMENTATION_PLAN.md` lines 97-107.

## Step 8 — Separate follow-up: venue and timezone evidence discovery (design only)

**Goal:** prepare the research plan and source requirements for fixture venue and
kickoff timezone. This step performs no network request, changes no allowlist and
writes no canonical data.

**Method:** write `docs/ande/ANDE_VENUE_TIMEZONE_PLAN.md` with two independent
tracks that are never merged.

Track V — venue:

- actual fixture stadium assignment (`venue`, `venue_id`, `venue_name`);
- team registered home grounds (`team_home_venues`, `PRIMARY`/`SECONDARY`);
- `HOME`/`AWAY`/`SECONDARY` classification with `venue_owner_team_id`;
- neutral-ground status (`is_neutral_venue`), independent of `SECONDARY`;
- stadium address and WGS84 coordinates, with precision and datum recorded;
- `team_home_venue_conflicts` when two teams claim one PRIMARY ground.

Track T — timezone:

- IANA zone per fixture (`kickoff_timezone`), never inferred from a local clock;
- the quote must carry an explicit offset or IANA zone;
- daylight-saving check at the kickoff instant (reject ambiguous folds) and the
  tz database version recorded;
- historical offset validation for past fixtures.

Source and evidence requirements (both tracks):

- allowlisted HTTPS host from `config/completion_evidence_hosts.json`;
- verbatim quote containing the value (except identity/enum fields);
- source id, independence group, publication date and retrieval timestamp;
- a second source in a different independence group before any promotion;
- conflicts are reported, not resolved; an unknown value stays `UNRESOLVED`;
- venue classification never sets `kickoff_timezone`, and timezone verification
  never sets venue fields.

Candidate source classes to document, not fetch:

- competition official (`www.laliga.com`): fixture venue and kickoff, already
  allowlisted;
- club official (`www.realmadrid.com`, `www.fcbarcelona.com`): registered ground
  and address, already allowlisted; other LaLiga clubs would need an
  owner-approved allowlist addition;
- venue/coordinate references (`www.wikidata.org`, `query.wikidata.org`):
  coordinates and addresses as research cross-checks only, not sole evidence
  (historical-only, lower authority);
- independent verification: two sources from different independence groups, for
  example one club page and one competition page.

Delivery and gates:

1. inventory fixtures missing venue/timezone and teams without registered grounds;
2. qualify candidate sources (what each actually publishes, robots, terms,
   request budget) without fetching pages;
3. design discovery patterns and the evidence schema per field;
4. owner review of this design;
5. only after written owner approval, a bounded robots-aware dry run that writes
   evidence reports only;
6. a separate promotion gate for any canonical change.

**Authorization boundary:** this step ends at a reviewed design. Network-based
discovery, allowlist edits and canonical-data changes each require separate owner
approval.

**Reference:** `docs/ande/ANDE_BATCH_CONTRACT.md` §3.1,
`src/openfooty/venue_classification.py`, `src/openfooty/evidence_discovery.py`,
`config/evidence_sources.json`, `config/completion_evidence_hosts.json`.

# 5. TESTING AND VALIDATION

**Automated**

- New `tests/test_ande_next_batches.py`:
  - the generator reproduces all six MD1 fixture keys;
  - a deliberately altered expected key makes the gate fail closed, and no
    package or MD2 key is produced;
  - Batch A selects exactly the four 25-27 August Matchday 1 fixtures;
  - Batch B selects exactly the ten Matchday 2 fixtures;
  - a repeated key and a key already present in `completion_candidates.csv` are
    both rejected by the duplicate/collision check;
  - `identity_report.json` carries `parameterization`, per-fixture
    generated/expected/match and the summary counts, with `gate_result` `PASS`
    only at six of six;
  - no key is generated for Matchday 3-7;
  - filling Batch A/B yields `ACCEPT` 20/46, `unresolved` 8/24, `REJECT` 0;
  - zero scores are stored as `"0"`, never blank;
  - a second import returns `ALREADY_IMPORTED` and adds no rows;
  - each staged candidate gets a promotion decision, and no
    `promotion-apply`/canonical write occurs;
  - the batch acceptance report carries separate unresolved, conflict,
    duplicate and rejected counts;
  - no `fixtures.csv`/`results.csv` is written to the output data directory
    (canonical untouched).
- `python -m pytest tests/test_ande_next_batches.py -q`
- `python -m pytest -q` (full suite must stay green)
- `python -m py_compile scripts/build_ande_batch.py`
- Step 8 design check: `docs/ande/ANDE_VENUE_TIMEZONE_PLAN.md` exists and covers
  both tracks, stadium address and coordinates, DST and historical offset
  validation, evidence publication dates, independent verification, and the
  evidence rules. The suite still runs with sockets blocked and
  `config/completion_evidence_hosts.json` is unchanged.

**Manual checks**

- `import_report.json` for each batch shows the expected counts and
  `canonical_touched: false`.
- `validation_report.json` shows no new rejection.
- `promotion_decisions.json` records one decision per candidate; no
  `promotion-apply` is run and no canonical row is written.
- MD1 and MD2 are reported separately, each with generated versus expected keys,
  matches, mismatches, and separate counts for unresolved fixtures/rows,
  conflicts, duplicate keys and rejected records.
- `data/processed/completion_candidates.csv` grows by 20, then 46, and every new
  row keeps its engine `evidence_id`, source URL and quoted line.
- Each `SUBMISSION.md` lists the exact source lines and the explicit unknowns.
- Re-importing either returned ZIP is a no-op.
- No promotion command is run; every new candidate stays `PENDING`.
- The venue/timezone document is a design only: no network call, no allowlist
  edit, no canonical write.

**Success looks like**

- MD1 identity reproduction is six of six under one parameterization before any
  new key exists.
- 66 new source-backed candidates staged across the two batches (20 + 46), with
  no rejected rows, no duplicate key and no fabricated value.
- All 32 blank rows are documented as explicit unknowns, not zeros or guesses.
- Each batch has its own identity and acceptance report; no unsupported fixture
  is promoted.
- The venue/timezone follow-up is delivered as a reviewed design with an explicit
  owner-approval gate, and nothing was fetched or written.
- Canonical fixtures, results and statistics are unchanged.
