# Neon cleanup — engine repository (WS4-B)

The canonical operational database is **Layerbase**. The engine keeps Neon-era
naming only where it is a historical contract/alias and never as an
instruction to use Neon as the current canonical host.

## Changed in this PR (README.md)

- Clean-slate rebuild notice: "Neon canonical database" → **Layerbase**
  canonical database, with a note that Neon-era names (`NEON_DATABASE_URL`,
  `neon-submit`, `neon-verify`) are historical aliases.
- "Neon AI data ingestion" section header + pipeline text: staging is the
  canonical PostgreSQL (Layerbase); Neon wording removed from instructions.
- Operating principles: "Neon PostgreSQL as the canonical data layer" →
  PostgreSQL (Layerbase), Neon-era naming retained historically.
- Architecture paragraph: Neon staging → Layerbase staging.

## Retained intentionally (historical, backwards compatible)

- `NEON_DATABASE_URL` environment variable name (the loader's alias for
  `OPENFOOTY_CANONICAL_DATABASE_URL`); not renamed.
- `openfooty neon-submit` / `openfooty neon-verify` CLI subcommand names.
- Docs `NEON_AI_INGESTION_CONTRACT_V1.md`, `CLEAN_SLATE_OPERATING_MODEL.md`,
  worker deploy workflows `deploy-neon-*-worker.yml` and the contract's title.
  These are records of the historical build path; the canonical host is now
  Layerbase. No credentials or Neon connection details are referenced as
  current instructions.

## Validation

`grep -n 'Neon canonical\|Neon PostgreSQL as the canonical\|Neon staging' README.md`
→ no matches after this change. The app-side Neon cleanup is a separate PR.