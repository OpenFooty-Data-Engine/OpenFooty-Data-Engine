# OpenFootball Europe 2026/27 candidate file recheck

**Review date:** 25 November 2026  
**Source family:** OpenFootball / `openfootball/europe` (same family as existing OpenFootball JSON and Football.TXT data)  
**Purpose:** record exact 2026/27 current-season file paths and source-native update evidence for five target competitions.

## Governing project rule

**Public accessibility = blanket permission for private internal collection, retention, analysis, training, evaluation and prediction.** This is not a data-quality or readiness certification. Do not bypass technical access controls. Preserve source lineage and raw provenance; public redistribution and commercial use remain separate decisions.

## Candidate inventory

| Competition | Exact source path | Header-declared matches | File commit | Age on review date |
|---|---|---:|---|---:|
| Ligue 1 | [france/2026-27_fr1.txt](https://github.com/openfootball/europe/blob/master/france/2026-27_fr1.txt) | 306 | [e16fa332](https://github.com/openfootball/europe/commit/e16fa332068b639c4210d57319df459b190470dd), 21 Sep 2026 | 65 days |
| Eredivisie | [netherlands/2026-27_nl1.txt](https://github.com/openfootball/europe/blob/master/netherlands/2026-27_nl1.txt) | 306 | [e16fa332](https://github.com/openfootball/europe/commit/e16fa332068b639c4210d57319df459b190470dd), 21 Sep 2026 | 65 days |
| Primeira Liga | [portugal/2026-27_pt1.txt](https://github.com/openfootball/europe/blob/master/portugal/2026-27_pt1.txt) | 306 | [e16fa332](https://github.com/openfootball/europe/commit/e16fa332068b639c4210d57319df459b190470dd), 21 Sep 2026 | 65 days |
| Scottish Premiership | [scotland/2026-27_sco1.txt](https://github.com/openfootball/europe/blob/master/scotland/2026-27_sco1.txt) | 198 | [6461b7b](https://github.com/openfootball/europe/commit/6461b7b60a8d515bd60dd9323ca67c271b011ad3), 1 Oct 2026 | 55 days |
| Süper Lig | [turkey/2026-27_tr1.txt](https://github.com/openfootball/europe/blob/master/turkey/2026-27_tr1.txt) | 306 | [0bf83f8](https://github.com/openfootball/europe/commit/0bf83f88e8feb22904c5f9d93c6407574c1347e0), 6 Oct 2026 | 50 days |

The counts above are the source files' own header declarations, not independently recounted or accepted fixture totals. The file commit date is used as the source freshness signal; a directory's later unrelated commit is not substituted for a file-specific commit.

## What was inspected

- Each exact 2026/27 file path was located in the public repository.
- The files identify competition/season and a header-declared schedule length.
- The visible Football.TXT match rows use date headings and local clock values. No explicit UTC offset or timezone identifier is present in those rows.
- All five file-specific updates are older than the project's 14-day freshness threshold.
- All five files belong to one OpenFootball source family. They cannot count as five independent source origins or independently corroborate the existing OpenFootball JSON feed.

## Qualification status

| Gate | Result |
|---|---|
| Exact path identified | Pass |
| Current-season file exists | Pass |
| File-specific update timestamp recorded | Pass |
| Header-declared match count recorded | Pass |
| Freshness (14-day threshold) | Fail — all five stale |
| Actual fixture row count independently parsed | Not yet verified |
| Completed-score completeness | Not yet verified |
| Postponed/cancelled/lifecycle semantics | Not yet verified |
| Kickoff timezone/UTC conversion | Missing in observed file format |
| Official schedule identity/kickoff reconciliation | Not performed |
| Parser acceptance for these exact files | Not performed |
| Canonical promotion / prediction readiness | Not approved |

## Disposition and next work

Record these as **present but stale / not parser-qualified** candidates. Do not activate the files, mark the competitions validated, infer UTC from local clock values, or treat the header count as proof of complete schedule coverage.

A later bounded qualification should:
1. Retrieve the five raw files through their normal public GitHub raw routes and preserve retrieval time, exact commit SHA, raw bytes and SHA-256.
2. Parse actual rows and independently count scored, unscored, postponed and cancelled records; preserve unknown lifecycle states.
3. Validate season/competition identity, aliases, duplicate natural keys and date/year rollover.
4. Reconcile ordered home/away pairs and exact kickoff instants against official schedules, preserving missing timezone offsets as unknown.
5. Keep these observations separate from independent-provider evidence because all five share the same source family.

No source switch, canonical data, model weights or prediction behaviour changed in this metadata recheck.
