# Automated OpenFooty build

## Build pipeline

The existing **Tests** workflow runs on pull requests to `main` and pushes to `main`. It executes pytest and Ruff, publishes JUnit/JSON/text evidence, and fails the check if either test or lint fails.

The **Verified package build** workflow runs automatically only after a successful `Tests` workflow for a push to `main`. It checks out the exact commit that passed tests, builds the Python wheel, installs that wheel in a clean virtual environment, and smoke-checks all three installed command-line entry points:

- `openfooty --help`
- `openfooty-extract-public-source --help`
- `openfooty-elevenfooty-archive --help`

It creates a SHA-256 checksum and machine-readable build report, then uploads the wheel and reports as a 90-day GitHub Actions artifact. It can also be run manually from the Actions tab.

## Release boundary

This is an automatic **build and verification** pipeline, not an automatic public release. It does not publish to PyPI or another package index. Package publication, installation in production, or downstream activation remain separate decisions.

## Collection and data safety

The package build does not run collector commands, contact football providers, scrape public websites, or trigger natural collection. It does not modify CSV datasets, identity decisions, canonical records, production databases, prediction ledgers, model weights, training state, or predictions. The separate canonical strength-of-schedule offline workflow remains responsible for its own retained-artifact audit.

## Required merge protection

The repository's `main` branch was reported as unprotected during setup. Configure a branch rule requiring pull requests and the **Tests / test** status check before merging. The verified package build is downstream of successful main-branch tests and is not a substitute for the PR test gate.
