# schochastics/football-data — provenance and reuse audit

**Audit date:** 2026-11-18  
**Scope:** repository documentation, published codebook, data-release date, and the exact ODC-By licence linked by the repository.  
**Not performed:** the Parquet payload was not downloaded or parsed in this pass. No row-level quality, duplicate, season-coverage, or score-consistency claim is made.

## Findings

### 1. Dataset identity and schema

The repository README identifies `data/results/games.parquet` as a dataset of 1,237,935 matches across 207 top-tier domestic leagues and 20 international tournaments, covering 1888–2023. The latest stated results update is November 2024, with results through the end of 2023.

The documented columns are:

- Match identity/context: `date`, `competition`, `level`
- Teams: `home`, `away`, `home_ident`, `away_ident`
- Score/outcome: `gh`, `ga`, `full_time`
- Geography: home/away country, country code and continent, plus competition continent

The README explicitly warns that team names are not necessarily unique, older games may contain errors, and team mergers/splits/dissolutions were not consistently resolved. It describes `home_ident` and `away_ident` as unique team identifiers, but does not document the identity-resolution method, temporal stability rules, or how IDs behave across club renames, mergers and successor clubs.

### 2. Licence clarification

The repository links directly to **Open Data Commons Attribution License (ODC-By) v1.0**.

The official licence grants database-level rights that include commercial use, extraction, reuse, and creation of derivative databases, subject to attribution and other conditions. If a database or substantial part/derivative database is publicly conveyed, the required licence notice and licence URI must accompany it. Publicly used produced works also need an appropriate source notice.

**Critical boundary:** ODC-By expressly does not automatically clear separate rights in individual contents. Its section 2.4 says contents may be subject to other rights, including copyright, privacy and other rights, which the database licence does not cover. Therefore, the repository's ODC-By notice is meaningful evidence for reuse of the database structure/database rights, but is not by itself proof that every underlying match record was lawfully sourced or that no third-party contractual restrictions apply.

### 3. Provenance and collection-method gap

The README says the maintainer assembled the dataset over approximately ten years and links to World Club Ratings. It does not provide:

- a per-competition or per-season source inventory;
- source URLs or source-provider names for individual records;
- collection dates or source retrieval timestamps;
- a documented correction/reconciliation process;
- a provenance field or source record ID in the published codebook;
- evidence that all upstream sources permit bulk extraction and downstream commercial reuse.

This is the principal blocker. The project cannot independently trace a disputed result to its original source using the published schema alone.

### 4. Suitability for OpenFooty

| Requirement | Audit finding | Status |
|---|---|---|
| Historical results breadth | Claimed 1.24m records, 207 domestic leagues + 20 international competitions | Promising, unverified at row level |
| Latest season | Results through 2023; no current/future fixtures | Historical only |
| Score and outcome fields | Home/away goals and full-time/extra-time/penalty indicator documented | Schema suitable |
| Stable canonical team identity | IDs provided, but identity methodology and continuity undocumented; README warns about club lineage errors | Unverified |
| Competition/season identity | Competition and level fields documented; no season ID or canonical competition key described | Needs normalization |
| Source-level lineage | No per-record source/provider provenance in documented schema | Fails current auditability gate |
| Database licence | ODC-By v1.0 linked; commercial database reuse and derivative databases permitted with conditions | Positive, database-level only |
| Rights in underlying records | Not cleared by ODC-By itself | Unresolved |
| CSV integration | Parquet can be transformed, but row-level validation and attribution/provenance columns are required first | Not approved |

## Decision

**RETAIN AS A CONDITIONAL HISTORICAL-RESULTS CANDIDATE — DO NOT INGEST INTO CANONICAL CSVs YET.**

This dataset may eventually help bootstrap historical form and strength-of-schedule calculations, and provide a historical baseline for backtesting. It cannot provide current fixtures, current form after 2023, or broad match statistics. Its aggregate coverage claim must not be counted as verified OpenFooty competition coverage.

## Required next checks

1. Ask the maintainer to identify the underlying source families/providers and explain whether any records were copied from sources with contractual or access restrictions.
2. Request the competition/season source inventory, collection methodology, and clarification of whether the maintainer has rights to license the complete database under ODC-By v1.0.
3. Obtain and parse the Parquet file in a controlled audit environment. Record file hash, byte size, row count, column types, null counts, date range, competition-season counts, duplicate keys and invalid scores.
4. Sample recent seasons from several continents and compare selected fixtures/results against independently documented primary sources. Keep an evidence log with source URLs and retrieval timestamps.
5. Audit team-ID continuity for renamed, merged, dissolved and successor clubs; never merge identities solely on matching names.
6. If approved later, retain original rows unchanged in a raw snapshot and create normalized derivative CSVs with dataset attribution, licence URI, source repository URL, dataset version/commit, retrieval timestamp, parser version and validation status.
7. Keep the source quarantined from prediction-ready data until the rights, provenance and quality gates all pass.

## Sources

- Repository README and codebook: https://github.com/schochastics/football-data
- Results Parquet file listing: https://github.com/schochastics/football-data/blob/master/data/results/games.parquet
- ODC-By v1.0 full licence: https://opendatacommons.org/licenses/by/1-0/index.html
- ODC-By v1.0 summary: https://opendatacommons.org/licenses/by/summary/index.html
