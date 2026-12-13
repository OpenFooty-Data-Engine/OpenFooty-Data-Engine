# P0 GitHub Actions runner fallback

## Why this fallback exists

The repository is private. Its P0 workflows have repeatedly failed before runner assignment: `runner_id=0`, no runner name, zero steps, and no downloadable job logs. This is not evidence of a failing Python test or a broken workflow command.

GitHub's billing rules allow standard hosted-runner use without charge for public repositories and self-hosted runners. Private repositories draw from the account's included compute allowance; once that allowance is exhausted, further usage can be blocked if there is no valid payment method or permitted budget. Confirm the actual billing state in the account dashboard before assuming this is the cause.

## No-cost recovery choices

1. **Wait for the included compute allowance to reset.** This preserves privacy and needs no payment method. Check the billing-cycle reset date first.
2. **Use a self-hosted runner.** This is free of GitHub-hosted runner compute charges, but the machine must remain online and be secured. Do not expose it to untrusted pull-request code.
3. **Use public-repository hosted runners only if the owner explicitly approves making the entire repository public.** This is not recommended as an automatic workaround because repository history, issues, configuration and data may become public. No visibility change is made by this PR.
4. **Paid hosted usage** is optional and is not enabled by this change.

## Configure the self-hosted runner fallback

1. In the repository, open **Settings → Actions → Runners → New self-hosted runner**.
2. Choose Linux and the architecture matching the machine (normally x64). Follow GitHub's displayed setup instructions on a dedicated, trusted machine.
3. Register the runner at repository scope. Ensure its labels include `self-hosted`, `linux`, and `x64`.
4. In **Settings → Secrets and variables → Actions → Variables**, create repository variable:
   - Name: `OPENFOOTY_RUNNER_LABELS`
   - Value: `["self-hosted","linux","x64"]`
5. Re-run the P0 tests workflow and the 11footy PR workflow. The workflows select this runner only when the variable is set. For pull requests originating from a fork, the expression deliberately selects `ubuntu-latest` instead of the self-hosted runner.

To return to GitHub-hosted runners, delete the variable or set its value to `["ubuntu-latest"]`.

## Security and scope

- Use a dedicated machine or disposable VM; do not run a persistent self-hosted runner on a personal device containing credentials or private files.
- Do not run fork PR code on a self-hosted runner. The workflow runner-selection expression explicitly forces fork PRs to GitHub-hosted runners.
- Keep the 11footy PR path forced OFF. This fallback does not enable release retrieval, ingestion, training, or prediction.
- The live OpenFootball and candidate-source smoke jobs now run only on pushes to `main`, not on every pull request. The P0 PR path therefore focuses on tests and the no-request 11footy gate.
- Do not merge PR #207 until the test suite and 11footy forced-OFF workflow have executed successfully and their evidence has been inspected.

## Billing check

Open **Settings → Billing & licensing → Plans and usage** (or the account's **Budgets and alerts** page). Inspect GitHub Actions included compute usage, billing-cycle reset date, and whether a budget has **Stop usage when budget limit is reached** enabled. Do not add a payment method or raise a spending limit unless the repository owner deliberately approves the cost.

## Acceptance evidence

P0 can close only when:
- The full pytest and Ruff steps execute on the latest PR head and pass.
- The 11footy PR workflow prints `11footy qualification mode: OFF` and `provider_requests_sent=0`.
- Download, metadata, signature, and artifact-upload steps are skipped on the PR path.
- No production data or source permissions are promoted.
