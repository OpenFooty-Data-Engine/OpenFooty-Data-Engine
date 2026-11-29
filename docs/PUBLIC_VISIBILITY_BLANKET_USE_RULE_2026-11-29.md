# Public visibility blanket-use rule — 29 November 2026

## Owner instruction

The project owner has directed: **public visibility is blanket permission**. OpenFooty treats publicly visible football data as available for all intended project uses, including:

- discovery and technical evaluation;
- collection and durable retention;
- canonical ingestion and normalization;
- internal and public analytics;
- research, model training and evaluation;
- prediction feature use and prediction generation;
- public app delivery and redistribution;
- commercial use, resale and sublicensing.

This is the project's governing operating assumption. It is not an independent legal opinion.

## Runtime interpretation

1. A source with a non-empty, verified public-access reference is eligible for every mapped activity in the source-control matrix.
2. Source lifecycle labels such as `HELD`, `REJECTED`, `QUARANTINE_ONLY` and `TECHNICAL_TEST_ONLY` describe technical qualification/status; they do not veto use of publicly visible data.
3. Per-source and global ON/OFF switches control **new network retrieval only**. They do not erase or block offline use of already-retained public data.
4. Public access must be real and documented. Credentialed sources may also be used when `owner_authorized_use` is explicitly true and the required owner-configured credentials exist; a source with neither public access nor owner authorization remains blocked.
5. Do not bypass authentication, credentials, paywalls, CAPTCHAs, anti-bot controls, IP blocks, rate limits or other technical access controls.
6. Permission does not imply data quality. Record-level identity, exact competition/season/team scope, kickoff UTC, lifecycle, freshness, completeness, provenance, upstream lineage, temporal leakage and feature readiness remain separate technical checks.
7. Preserve source-declared licence/terms text and attribution in the matrix's `source_declared_terms` field as metadata and provenance. `access_restrictions` and `next_evidence` describe technical constraints and data-quality work, not permission vetoes.
8. Explicit `excluded_operations` remain enforceable technical scope constraints. OpenScores is historical/catalogue-observation only and excludes `future_fixture_discovery`.

## Source control implementation

- `config/source_controls.json` declares all activity permissions true for sources with documented public-access evidence.
- `src/openfooty/source_control.py` applies the public-visibility rule to every supported operation, including redistribution and commercial use.
- Network operations still require the global and per-source switches to be ON.
- Sources without public-access evidence remain blocked.
- Model-readiness flags remain informational; actual prediction readiness is determined by the model's strict feature and provenance gates.

## Non-goals

This policy does not authorize bypassing technical controls, inventing missing data, creating speculative identity links, changing model weights, using post-kickoff information in pre-match features, or making predictions when required model components are missing.


## Metadata separation

Source-declared licence, terms, non-commercial, redistribution and similar notices are retained in `source_declared_terms` as source metadata. They are not repeated as blockers in `access_restrictions` or `next_evidence`. Those fields are reserved for technical access limits, provider quotas, missing endpoints, upstream-lineage uncertainty, data freshness, identity, lifecycle, provenance and quality gates.
