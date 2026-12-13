# Supersession notice: legacy source-permission interpretation

**Effective 24 November 2026**

The earlier 23–24 November wording that public accessibility is not permission is superseded by the explicit project-owner direction reaffirmed on 25 November 2026. This owner direction also supersedes conflicting wording in the uploaded OpenFooty Data Access & Rights Handling Guideline v1.0.

## Current governing rule

**Public accessibility = blanket permission** for OpenFooty's intended private internal collection, retention, canonical ingestion, analytics, research, training, evaluation and prediction. Do not impose a separate private-use licence approval gate solely because a publicly accessible source's terms are restrictive or unclear.

This is a project operating assumption, not a legal opinion and not permission to bypass logins, paywalls, CAPTCHAs, anti-bot controls, IP blocks, rate limits or other technical restrictions. Public redistribution, resale, sublicensing and commercial deployment remain separate decisions.

## What remains unchanged

- Source switches control new network retrieval.
- Technical availability and lifecycle state determine whether a public route can be safely used.
- Record-level identity, freshness, completeness, result, kickoff, duplicate, leakage and feature-quality gates determine what can enter canonical datasets or models.
- Preserve raw observations and provenance; corrections remain separate overlays.
- Do not rewrite historical diagnostics or raw provider observations.

## Current authoritative artifacts

- `config/source_controls.json` — source registry and operational state.
- `schemas/source_controls.v2.schema.json` — source-control contract.
- `docs/source_capability_matrix.v2.json` — source capability and operational-state matrix.
- `docs/PUBLIC_ACCESSIBILITY_COLLECTION_POLICY.md` — current public-access policy.
- `docs/SOURCE_CONTROL.md` — runtime and operational controls.

Historical reports that state the previous restrictive interpretation remain dated evidence snapshots; they do not supersede the current project rule.
