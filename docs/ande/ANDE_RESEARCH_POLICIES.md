# ANDE Research Policies

Version: `ande-research-policies-v1`
Date: 2026-12-20
Scope: ANDE Phase 1 research-source registry and multi-source research

These rules govern how ANDE selects research sources, records evidence and
decides whether a submitted observation may enter the verification pipeline.
They do not replace the existing evidence allowlist, validation rules or
canonical promotion gate.

## 1. Core rules

1. AI may research, extract, reconcile and structure football facts.
2. AI must never invent a value to fill a blank.
3. An unknown value stays explicitly unknown.
4. Every factual observation needs evidence that the engine can inspect.
5. A source's reputation never substitutes for field-level evidence.
6. A completed CSV is a submission, not an accepted dataset.
7. Two websites that repeat the same upstream data are one evidence lineage,
   not two independent confirmations.
8. A prediction may use only information available at its prediction cutoff.
9. No AI agent may qualify a source or promote its own observation into
   canonical data.
10. Paid search, paid model access or a paid data provider must not be required
    for the core workflow.

## 2. Registry files

| File | Purpose |
| --- | --- |
| `ANDE_SOURCE_REGISTRY.csv` | Master source directory. |
| `ANDE_SOURCE_COVERAGE.csv` | Competition × season × perimeter × metric coverage. |
| `ANDE_SOURCE_QUALIFICATION.csv` | Qualification decision, reviewer and limitations. |
| `ANDE_SOURCE_INDEPENDENCE.csv` | Independence group and known shared lineage. |
| `ANDE_SOURCE_GAPS.csv` | Fields with insufficient source coverage. |
| `ANDE_RESEARCH_POLICIES.md` | This policy. |

The registry is a catalogue. A source can be useful for research without being
eligible as evidence. Missing coverage rows mean `NOT_ASSESSED`, never
"covered".

## 3. Qualification states

| State | Meaning |
| --- | --- |
| `CANDIDATE` | A research lead. Not evidence-eligible. |
| `TESTED` | Registered or inspected, but not on the current evidence allowlist. |
| `QUALIFIED` | On the evidence allowlist, non-aggregator, with a declared evidence role. |
| `RESTRICTED` | Usable only within stated limits. |
| `UNAVAILABLE` | Not currently usable. |

Qualification is per competition × season × perimeter × metric. A source that
publishes Premier League fixtures is not thereby qualified for LaLiga player
statistics.

`QUALIFIED` is not a self-declaration. It requires all of:

- the host is on the evidence allowlist;
- the host is not an aggregator;
- the source has a declared `PRIMARY` or `CORROBORATING` evidence role;
- the qualification record names the reviewer and limitations.

New sources enter as `CANDIDATE`. Their `evidence_role` records the intended
use, but no candidate is evidence-eligible until it is qualified. The
multi-source planner cannot change either field.

## 4. Evidence roles

| Role | Use |
| --- | --- |
| `PRIMARY` | Official competition, club or governing-body record for the field. |
| `CORROBORATING` | Independent dataset or historical record used for cross-checking. |
| `RESEARCH_ONLY` | Research lead, analyst interpretation or geographic cross-check. |

A `RESEARCH_ONLY` source may inform a research note. It may not supply the
evidence row that promotes a factual observation.

## 5. Multi-source research workflow

1. Identify the exact entity, field, competition, season and prediction cutoff.
2. Select registered sources that support the field's perimeter and competition.
3. Prefer an official source for the field.
4. Select at least one source from a different independence group for important
   facts.
5. Compare values, identities, definitions, publication dates and timezones.
6. Record evidence separately for each observation.
7. Preserve disagreements and submit them as conflicts; do not pick a winner by
   majority vote.
8. Leave unsupported values unknown and create a gap or correction task.

The planner returns a status such as `READY`, `NEEDS_INDEPENDENT_SOURCE`,
`NO_EVIDENCE_ELIGIBLE_SOURCE`, `COVERAGE_NOT_VERIFIED`,
`KNOWN_GAP_UNRESOLVED` or `NO_SOURCE_REGISTERED`. These statuses describe
research readiness, not the probability that a prediction is correct.

## 6. Source hierarchy

1. Official competition and governing-body records.
2. Official club records.
3. Established statistical databases that publish the requested metric.
4. Established sports publications and match reports.
5. Specialist tactical analysis.
6. Other documented sources.

The hierarchy is a starting preference, not a blanket qualification. Access,
coverage, definitions and freshness must be checked for the specific field.

## 7. Independence

Every source has an `independence_group`. Two sources in the same group are one
lineage for corroboration purposes.

Examples:

- A league website and the league's official API share an organisation.
- StatsBomb data and StatsBomb articles share an organisation.
- A site that republishes another site's fixtures does not add independence.
- Several commercial statistical sites may share an upstream event-data
  provider. If that lineage is not established, the registry records
  `PROBABLE_SHARED_UPSTREAM` and the planner does not count them as independent.

An official source can be authoritative for its own competition without being
independent of that competition's data. Independence is about separate
information lineages, not about the number of URLs.

## 8. Field rules

### Fixtures, results and kickoff

- Use the official competition or club announcement first.
- A structured dataset can corroborate identity and scores.
- A kickoff time must carry an explicit timezone or offset.
- Venue and timezone are separate facts. A venue's location does not establish
  `kickoff_timezone`.
- An ambiguous or offset-less timestamp stays unresolved.

### Venues

- Distinguish the team's registered home ground from the stadium assigned to
  the actual fixture.
- Classify the fixture venue as `HOME`, `AWAY` or `SECONDARY` only after the
  relationship is established.
- `is_neutral_venue` is independent. `SECONDARY` does not mean neutral.
- A shared ground or ambiguous owner is flagged for verification.
- Geographic sources can verify a stadium's identity, address and coordinates.
  They cannot establish which stadium a future fixture will use.

### Statistics

- The source must actually publish the requested metric.
- Record the metric definition and provider lineage where known.
- Do not convert a missing statistic to zero.
- A value that looks unusual is flagged for review, not deleted.

### Tactical information

- Distinguish a documented fact, such as a manager describing a system, from an
  analyst's interpretation of match footage.
- Record the observation period and methodology.
- Label analytical observations as analytical; do not present them as measured
  facts.

### Player availability

- Record when an injury or availability statement became public.
- A lineup published after the prediction cutoff cannot be used to reconstruct
  an earlier prediction.
- Absence of a published injury does not prove a player is available.

### Weather

- Tie weather to the stadium coordinates and the prediction cutoff.
- A forecast retrieved today is not evidence of the forecast available seven
  days before a historical fixture.

### Timezones

- Use the IANA time zone database for rules and historical daylight-saving
  changes.
- Preserve the source's original local time and timezone context.
- Do not silently interpret a timezone-less timestamp as UTC.

## 9. Conflict handling

When credible sources disagree:

1. Preserve both observations.
2. Check publication dates and whether a fixture was rescheduled.
3. Check timezone interpretation.
4. Check that both sources refer to the same fixture, competition and season.
5. Check whether one source republishes the other.
6. Quarantine the conflict and create a reconciliation task.

Do not select a value solely because more sites repeat it.

## 10. Agent boundaries

The Multi-Source Research Agent may:

- select sources for a missing field;
- propose new candidate sources;
- explain coverage, independence and known gaps;
- prepare research assignments and evidence requirements.

It may not:

- change a source's qualification state;
- declare a candidate source qualified;
- author evidence URLs or quotes outside the engine's evidence flow;
- bypass the evidence allowlist;
- promote observations into canonical data;
- fill an unknown value with a plausible estimate.

Candidate discovery returns a `CANDIDATE` record only. An operator must review
and qualify it before it can supply evidence.

## 11. Simulated and unpublished data

The simulated 2026/27 LaLiga season is a known limitation. Adding more websites
does not create independently verifiable evidence for fixtures, kickoff times or
venue assignments that have not actually been published.

For that season:

- fixtures and results may be corroborated where a structured dataset exists;
- venue classification and kickoff timezone remain unresolved unless an
  official, offset-bearing source is found;
- the planner reports `KNOWN_GAP_UNRESOLVED` rather than inventing a value.

## 12. Maintenance

- Update `last_checked_at` when availability is actually checked.
- Add coverage only after inspecting the specific competition, season and field.
- Record limitations when a source is partial, stale or provider-dependent.
- Keep qualification and independence records consistent with the registry.
- Run `PYTHONPATH=src python3 scripts/build_ande_source_registry.py` only to
  regenerate the bootstrap catalogue; review the diff before committing.
- Validate every change with `tests/test_research_source_registry.py`.

## 13. Prohibited anti-patterns

- Filling a blank with a plausible value.
- Treating a successful import as proof of correctness.
- Counting republished data as independent corroboration.
- Treating a source's brand as field-level evidence.
- Using a post-cutoff lineup, injury or result.
- Overwriting a conflicting canonical value silently.
- Deleting historical observations because a new source disagrees.
- Requiring a paid API to complete the core workflow.
- Declaring a perimeter covered because it has many rows.
