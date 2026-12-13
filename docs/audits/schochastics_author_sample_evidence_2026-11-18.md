# schochastics/football-data — author-published sample evidence addendum

**Audit date:** 2026-11-18  
**Purpose:** Record additional evidence located after the initial documentation-only audit. This addendum does not claim that the Parquet payload was downloaded or independently parsed.

## Additional source located

David Schoch's 10 March 2025 article, *A practical benchmark of duckplyr*, describes the football results file as part of the author's World Club Ratings side project and publishes the output of reading the Parquet file in R.

Source: https://blog.schochastics.net/posts/2025-03-10_practical-benchmark-duckplyr/

The article reports a data frame with **1,237,935 observations and 17 variables**. It shows example values for the first displayed records, including:

- `home_ident`: values such as `Bolton Wanderers (England)` and `Everton FC (England)`
- `away_ident`: values such as `Derby County (England)` and `Accrington FC (England)`
- `date`: Date-typed values beginning `1888-09-08`
- `gh` and `ga`: integer score columns
- `full_time`: character values such as `F`
- `competition`, country, country-code and continent fields, plus `level`

## Audit implications

1. The author-published output corroborates the stated row count and 17-column schema at the time of the article. It is still not an independent file-hash or current-HEAD verification.
2. The displayed `home_ident` and `away_ident` examples are human-readable team-and-country labels, not visibly opaque provider IDs. This increases the need to test uniqueness and temporal continuity; it does **not** prove that every value in either column follows this exact pattern.
3. The article says the dataset belongs to the World Club Ratings side project. This identifies a project-level relationship, but does not provide a per-competition/per-season source inventory or establish the rights status of all upstream records.
4. The sample shown in the article is only a printed preview. It cannot support duplicate-rate, null-rate, invalid-score, competition-season coverage, or team-lineage statistics.

## Updated decision

**Remain conditional; no ingestion approval.** The article improves confidence that the documented Parquet schema and aggregate row count were actually loaded by the maintainer, while leaving the central provenance, underlying-record rights, row-level quality and identity-continuity gates unresolved.

## Next verification steps

- Obtain the actual Parquet bytes in a controlled environment; record SHA-256, size, schema and row count.
- Run the planned null, duplicate, score-validity, date-range and competition-season audits against the full file.
- Inspect whether `home_ident`/`away_ident` are unique only within country, across seasons, and across club renames/mergers.
- Ask the maintainer for upstream source families, collection methods and rights/permission basis, preferably with a competition-season source inventory.
- Keep the dataset quarantined from canonical and prediction-ready CSVs until all gates pass.

## Source

- David Schoch, “A Practical Benchmark of Duckplyr,” 10 March 2025: https://blog.schochastics.net/posts/2025-03-10_practical-benchmark-duckplyr/