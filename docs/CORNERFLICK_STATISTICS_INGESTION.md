# Cornerflick statistics ingestion

Cornerflick is supported as an offline, statistics-only source adapter. The
importer accepts supplied per-match stats.csv and data.json files and writes
source-specific quarantine output. It makes zero network requests and never
writes the canonical match_statistics.csv dataset.

## Supported content

- Team-level match statistics as home/away metric pairs.
- Nested data.json statistics when represented as a metric with home and away values.
- Units, periods, competition/season identifiers and source URLs when supplied.
- Source-native match ID, retrieval timestamp, SHA-256 of each input file,
  parser version and upstream provider/record lineage.
- Attribution: Data by Cornerflick — cornerflick.com.

Missing values remain missing, not zero. Values remain text to avoid silently
changing units or percentages. Different file hashes remain separately
traceable. If upstream lineage names another provider, the row is not counted
as independent corroboration of that provider.

## Run

Put each match's data.json and stats.csv together in its own directory:

    PYTHONPATH=src python scripts/ingest_cornerflick_statistics.py \
      --input data/incoming/cornerflick \
      --output data/quarantine/cornerflick/match_statistics.csv \
      --retrieved-at-utc 2026-12-19T08:00:00Z

Optional reviewed identity mapping CSV:

    source_record_id,canonical_fixture_id
    cornerflick-match-slug,canonical-fixture-uuid

Pass it with --crosswalk reviewed_crosswalk.csv. Unmapped records remain
unlinked; the importer never invents canonical IDs from names, dates or scores.

## Downstream

The output is not canonical match_statistics.csv. Validate metric semantics,
competition/season coverage, fixture identity, value ranges, completeness,
corrections and lineage before any future promotion. Compare with ESPN without
overwriting either source. Canonical promotion remains behind the existing
statistics promotion gate.
