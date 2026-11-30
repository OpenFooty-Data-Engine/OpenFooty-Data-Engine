# AFC Bournemouth official profile identity review — 30 November 2026

## Decision

Evidence-review the canonical sporting-club identity `AFC Bournemouth` (`bfd7eee0-f4d0-47e4-af7a-0ace47b8fb4b`) and accept `Bournemouth` as its official Premier League display alias for the 2026/27 Premier League membership.

This decision is limited to sporting-club identity, the exact retained OpenFootball source row, and the official display alias. It does not create a legal-entity identity, establish a national-association field, approve any provider API crosswalk, or assert upstream source independence.

## Evidence

- Retained OpenFootball team row: `openfootball:team:edf20a865efff3cc5622`, source URL https://github.com/openfootball/football.json/blob/master/2026-27/en.1.json, row SHA-256 `dc43cc0f608a1320b573e3eef2f0e483b0ee2747055eb566dea6f437231bf6b0`.
- Exact confirmed 2026/27 membership: `eng-pl` / `eng-pl:2026-27`, membership ID `f358d2b7-4811-44df-b727-786ed283e049`. The retained membership decision records the official Premier League roster name as `AFC Bournemouth` with exact-name match basis.
- Official Premier League club profile: https://www.premierleague.com/en/clubs/91/bournemouth/overview. Its displayed heading is `Bournemouth`, and its 2026/27 page title identifies it as a Premier League club profile.
- Official club website: https://www.afcb.co.uk/, which identifies the club as AFC Bournemouth.

## Registry changes

- Canonical sporting-club identity status: `source_seeded_unreviewed` → `evidence_reviewed`.
- Scope recorded: `gender=men`, `age_group=senior`, `team_scope=first_team`.
- `country_alpha2`, `association_scope`, and `canonical_club_id` remain null.
- The exact OpenFootball source link is approved at sporting-club identity scope.
- One Premier League official-profile source link is approved.
- `Bournemouth` is recorded as an accepted official display alias.
- No provider API link is approved; no legal-entity relationship is asserted.

## Updated totals

| Measure | Before | After |
|---|---:|---:|
| Evidence-reviewed identities | 7 | 8 |
| Source-seeded unreviewed identities | 149 | 148 |
| Source links | 163 | 164 |
| Approved source links | 14 | 16 |
| Accepted aliases | 7 | 8 |
| Provider API links approved | 0 | 0 |
| Competition-season rows prediction-ready | 0 | 0 |

The Premier League competition-season row now has one reviewed identity and 19 unreviewed identities. All feature evidence remains global/unscoped; no competition becomes prediction-ready from this identity review.

## Reproducibility and safeguards

The decision is appended to `official_club_profile_decisions.v1.json`; the registry snapshot and competition-season catalogue record the evidence references and updated Git blob pins. The source candidate index and official membership decision ledger remain unchanged. No API collection, fixture writes, provider crosswalk approvals, prediction writes, training, or model-weight changes were performed.
