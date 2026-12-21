# Phase 1 — Existing team identity mapping audit

**Database:** `openfooty`  
**Neon branch:** `rebuild-schema-dev` (`br-polished-block-biwg82yd`)  
**Audit date:** 2026-12-21  
**Status:** Read-only audit of existing mappings. No new team merges were applied.

## Summary

- Existing `team_identity_merges` rows: **412**
- Distinct old team IDs: **412**
- Distinct canonical team IDs: **266**
- Old IDs still present in `teams`: **412**
- Old IDs still referenced by fixtures: **230**
- Old IDs still referenced by team-season memberships: **412**
- Missing canonical target IDs: **0**
- Unmerged duplicate normalized-name groups: **0**

The merge table is a **logical identity map**, not a physical consolidation. The function `openfooty.canonical_team_id(uuid)` maps an old team ID to its canonical ID. The prediction-readiness view applies this map when grouping recent team history and statistics. Other prediction views still expose raw team IDs, so consumers outside the readiness view must not assume all team IDs are already physically rewritten.

**Auditability gap:** `team_identity_merges` has no per-mapping evidence ID or approval reference. The table stores old/canonical IDs, names and timestamp only. Result evidence URLs below are supporting evidence attached to matches involving the old team; they do not independently prove the identity mapping.

## Athletic Club — three-ID case

- Old ID `78d0029f-99d8-4c50-a397-8eaf5b6ca697` (Athletic Club) → canonical `93519f33-f4d6-4245-b2dd-8bd9bfa79755` (Athletic Club); fixture references: 38; accepted-result fixtures: 16; accepted team-stat fixtures: 16; memberships: 1.
- Old ID `9d8267a5-3981-457c-bacc-d6563489ed84` (Athletic Club) → canonical `93519f33-f4d6-4245-b2dd-8bd9bfa79755` (Athletic Club); fixture references: 0; accepted-result fixtures: 0; accepted team-stat fixtures: 0; memberships: 2.

Canonical Athletic Club ID `93519f33-f4d6-4245-b2dd-8bd9bfa79755` currently has 60 fixture references and 60 accepted-result fixtures. The mapped ID `78d0029f-99d8-4c50-a397-8eaf5b6ca697` has 38 fixture references, 16 accepted-result fixtures and 16 accepted team-stat fixtures. The other mapped ID `9d8267a5-3981-457c-bacc-d6563489ed84` has no fixture references. These records remain present; the map handles logical identity.

## Full existing mapping list

| Old team ID | Old name | Canonical team ID | Canonical name | Old fixture refs | Accepted result fixtures | Accepted team-stat fixtures | Accepted player-stat fixtures | Tactical rows | Memberships | Old canonical keys | Example result evidence URLs |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---|
| `096953e4-3273-4882-b8b3-7ae2f1159c6f` | 1. FC Heidenheim | `f971be9d-4b9f-4ca3-b398-143ab19f1c70` | 1. FC Heidenheim 1846 | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `e7ffdbde-ec96-4b54-b5de-23dda21923cb` | 1. FC Köln | `c3b5e81d-12c9-4bf6-b032-20af88fd538f` | 1. FC Köln | 0 | 0 | 0 | 0 | 0 | 2 | — | — |
| `0dc3b307-09a9-40b6-8b20-f39fd840f34f` | 1. FSV Mainz 05 | `5bd83556-fef2-423d-8221-d3f3618a0665` | 1. FSV Mainz 05 | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `95dc3eed-097f-4c93-bea3-242997fe982a` | 1899 Hoffenheim | `a8872f87-8895-4a6e-bc99-1454753ab8a3` | TSG 1899 Hoffenheim | 8 | 8 | 0 | 0 | 0 | 2 | — | https://github.com/openfootball/champions-league/blob/master/2024-25/el.txt |
| `ff74f226-4e34-4449-a743-6e53e4ea13b9` | ADO Den Haag | `0ce0a4ea-374b-4857-ba06-9cf73a7c7b28` | ADO Den Haag | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `42ef7de4-d9df-4987-ae34-cd3cb24dfb20` | AZ Alkmaar | `d6af779b-85a5-482a-8b91-c77cdc0e817b` | AZ Alkmaar | 34 | 17 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/23/schedule/Eredivisie-Scores-and-Fixtures |
| `1cd07589-23e2-47e3-a584-743cf931098c` | Aberdeen | `67402daa-c657-4bfa-9cbb-dcf8c7c0f15e` | Aberdeen | 33 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/40/2026-2027/schedule/2026-2027-Scottish-Premiership-Scores-and-Fixtures |
| `5b11be3a-998f-4722-9bb6-0709960afd79` | Abha | `abe95ce4-b1dc-4424-8416-f4aac601bf6d` | Abha | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `2f81ca08-9e27-4e95-900e-7c6bbeafdf95` | Ajax | `253187ac-5cab-4159-9e55-04d4cd80ac62` | AFC Ajax | 6 | 6 | 0 | 0 | 0 | 2 | — | https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--202627-conference-league-all-the-league-phase-fixtures-a/ |
| `40ba2a4f-5b85-482e-9543-5641f39482d7` | Ajax | `253187ac-5cab-4159-9e55-04d4cd80ac62` | AFC Ajax | 34 | 17 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/23/schedule/Eredivisie-Scores-and-Fixtures |
| `4f6ba679-cea6-48f9-9e42-ed2cfae2ae3b` | Al-Ahli | `f67d77d5-5898-421c-a77b-4ce4f6fd1158` | Al Ahli SC | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/70/schedule/Saudi-Pro-League-Scores-and-Fixtures |
| `7a34f9ad-e161-4c95-a47e-2a2fb486e032` | Al-Ahli | `f67d77d5-5898-421c-a77b-4ce4f6fd1158` | Al Ahli SC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `812a6731-bfd5-44e6-b80f-44d93dd99502` | Al-Ettifaq | `ee8d9c05-7b8b-452d-8be2-4b6cc95e2fd7` | Al Ettifaq | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `b23036a3-b6a6-45b9-8fcd-60af801a75b9` | Al-Ettifaq | `ee8d9c05-7b8b-452d-8be2-4b6cc95e2fd7` | Al Ettifaq | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/70/schedule/Saudi-Pro-League-Scores-and-Fixtures |
| `c2fd8f6b-d505-4234-80db-5ce81342b95c` | Al-Faisaly | `2e69e040-ab86-4664-8af6-4c26e68125fc` | Al-Faisaly | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `2b82329c-cd42-49c7-b653-6322e44ff3cb` | Al-Fateh | `ff0e9e3a-8364-493d-bb68-6ace7b30116e` | Al Fateh | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/70/schedule/Saudi-Pro-League-Scores-and-Fixtures |
| `5d719119-fe57-4285-a645-9361c0c202f4` | Al-Fateh | `ff0e9e3a-8364-493d-bb68-6ace7b30116e` | Al Fateh | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `0de1c404-ec9d-4913-ae26-ff941c244ab5` | Al-Fayha | `67df55d1-bd9b-4d8b-a50b-a0627e01f021` | Al Fayha | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `8d553a2a-9fd5-40b0-a483-aa67642f26bc` | Al-Fayha | `67df55d1-bd9b-4d8b-a50b-a0627e01f021` | Al Fayha | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/70/schedule/Saudi-Pro-League-Scores-and-Fixtures |
| `2c747f15-112b-43e7-814c-89a14a87f3a3` | Al-Hazem | `7b192ddd-dcc4-4100-9675-5ab582bc7f02` | Al Hazem | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `77535714-778f-449d-aee4-23e7c2e0d9f5` | Al-Hazem | `7b192ddd-dcc4-4100-9675-5ab582bc7f02` | Al Hazem | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/70/schedule/Saudi-Pro-League-Scores-and-Fixtures |
| `1f06e364-397f-4f88-8b68-4ae01fb26ec8` | Al-Hilal | `201b46c5-44c9-4bd2-ab6b-d69649eeb870` | Al Hilal | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/70/schedule/Saudi-Pro-League-Scores-and-Fixtures |
| `4daf6443-9c9f-46c9-8e36-b796c00c3dd6` | Al-Hilal | `201b46c5-44c9-4bd2-ab6b-d69649eeb870` | Al Hilal | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `46c217db-5d83-4f98-9ed0-3121f43fd50f` | Al-Ittihad | `441d4f41-2d89-4c4c-9759-61aa5717f2e5` | Al Ittihad | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `8c7d0b40-496b-4f98-8e25-adea5631e542` | Al-Ittihad | `441d4f41-2d89-4c4c-9759-61aa5717f2e5` | Al Ittihad | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/70/schedule/Saudi-Pro-League-Scores-and-Fixtures |
| `596a10db-a449-4904-ac82-7d63e5ab1b20` | Al-Khaleej | `31133293-0d24-4183-a417-a84041296e2c` | Al Khaleej | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `c811752a-e7b5-4801-9aae-b191732a8b69` | Al-Khaleej | `31133293-0d24-4183-a417-a84041296e2c` | Al Khaleej | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/70/schedule/Saudi-Pro-League-Scores-and-Fixtures |
| `40e81d01-4c66-4a23-a902-a54c53dd34ca` | Al-Kholood | `f0d1276d-d8c9-49eb-bdc2-642406366ea4` | Al Kholood | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/70/schedule/Saudi-Pro-League-Scores-and-Fixtures |
| `78d70a1f-ed0c-4757-b84b-018495aef2ba` | Al-Kholood | `f0d1276d-d8c9-49eb-bdc2-642406366ea4` | Al Kholood | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `0cb07940-86a1-439c-be54-b089eae0fb49` | Al-Nassr | `91fbbba0-7686-4881-a9f5-6d6ef40485f9` | Al Nassr | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `cbf066fb-b6c6-443e-bc15-93587f462352` | Al-Nassr | `91fbbba0-7686-4881-a9f5-6d6ef40485f9` | Al Nassr | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/70/schedule/Saudi-Pro-League-Scores-and-Fixtures |
| `2f4b881c-fcfe-48a5-a3cf-5f6c644ce2ff` | Al-Qadsiah | `70aa413c-e2e2-45af-985e-811b5800ff43` | Al Qadsiah | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `44840e9e-f111-4072-8727-272682e936e7` | Al-Qadsiah | `70aa413c-e2e2-45af-985e-811b5800ff43` | Al Qadsiah | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/70/schedule/Saudi-Pro-League-Scores-and-Fixtures |
| `14aa399f-b162-417b-bb27-30f057ecc2c4` | Al-Riyadh | `15b7bda1-b01a-4dc9-873f-3138387e6097` | Al Riyadh | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `9976582c-bb55-4fd8-bc25-e21d81607143` | Al-Riyadh | `15b7bda1-b01a-4dc9-873f-3138387e6097` | Al Riyadh | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/70/schedule/Saudi-Pro-League-Scores-and-Fixtures |
| `1929c101-1a9d-41b0-a226-e828388bad6e` | Al-Shabab | `78a627a4-2175-425d-9d8d-9e1bbd336038` | Al Shabab | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/70/schedule/Saudi-Pro-League-Scores-and-Fixtures |
| `b0e5e6e1-82ba-428b-a36f-efab3c588d08` | Al-Shabab | `78a627a4-2175-425d-9d8d-9e1bbd336038` | Al Shabab | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `614c14d1-98c9-4ff9-b840-358c2b4b5073` | Al-Taawoun | `37c153ec-3dbc-4591-a786-f49545bdfdb5` | Al-Taawoun | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `6bd07629-7498-471c-b17c-996e140a3ca0` | Alanyaspor | `53e7175d-42cd-4c34-8754-83ab357fc217` | Alanyaspor | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/26/schedule/Super-Lig-Scores-and-Fixtures |
| `81a8e312-67f3-45e6-8de2-9da7478af591` | Albacete | `93956ae8-01ba-450b-a482-96ce91f14e4d` | Albacete | 42 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/17/2026-2027/schedule/2026-2027-Segunda-Division-Scores-and-Fixtures |
| `b94e8d62-c8ad-467f-b995-09d8d2792e90` | Almeria | `5daa406e-a314-4301-a086-69fa698e0f89` | UD Almería | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `b07b2ada-2f30-4a72-98b7-4b654ccedf41` | Almería | `5daa406e-a314-4301-a086-69fa698e0f89` | UD Almería | 42 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/17/2026-2027/schedule/2026-2027-Segunda-Division-Scores-and-Fixtures |
| `776985d1-33e4-42b7-ba87-02ac4d353088` | Alverca | `dd34e72a-1ed2-42d2-a37c-153dae70d102` | FC Alverca | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/32/schedule/Primeira-Liga-Scores-and-Fixtures |
| `8c68381a-cc89-47d2-865d-d143ddc0d729` | Angers | `1b15f2f7-6e2a-4117-859a-77ba733dcd1c` | Angers | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `d59044d6-e27e-41a9-bfb6-991b704939d0` | Annecy | `e0bb0048-e239-48ba-8f73-ee7f40593053` | FC Annecy | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `5cb91da2-38eb-45d6-a961-c880021f82a8` | Annecy FC | `e0bb0048-e239-48ba-8f73-ee7f40593053` | FC Annecy | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/60/schedule/Ligue-2-Scores-and-Fixtures |
| `e0fb5c1a-bd44-4ec2-b40f-7c5e1f5ffe92` | Arezzo | `70dc9d92-58c7-4e94-b9fa-a47f4ea9749e` | Arezzo | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `04a45cee-601e-4c7e-9937-7fce1e4ed346` | Arouca | `17cae42d-9632-480b-8f2f-6e2c90133416` | FC Arouca | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `2c0c2d3f-6a00-4572-a398-0449f0ba2813` | Arouca | `17cae42d-9632-480b-8f2f-6e2c90133416` | FC Arouca | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/32/schedule/Primeira-Liga-Scores-and-Fixtures |
| `06414eff-8b9c-47a9-a5bd-bd98d1dc1262` | Arsenal FC | `6e8ad19c-57f1-46e9-b868-6332f07c58df` | Arsenal | 67 | 67 | 0 | 0 | 0 | 3 | — | https://api.football-charts.com/api/v1/leagues/premier/results/?season=2025-2026<br>https://github.com/openfootball/champions-league/blob/master/2024-25/cl.txt<br>https://github.com/openfootball/champions-league/blob/master/2025-26/cl.txt |
| `e0597d77-3c7a-48a5-b378-d41ee36110d0` | Ascoli | `eb916e07-508a-488e-848d-31c3542dadd7` | Ascoli | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `f2f4d471-86be-4e15-ab5c-55d9af5cec19` | Aston Villa FC | `ee4f11f8-cb42-4f4c-a793-645eefcdb0af` | Aston Villa | 50 | 50 | 0 | 0 | 0 | 2 | — | https://api.football-charts.com/api/v1/leagues/premier/results/?season=2025-2026<br>https://github.com/openfootball/champions-league/blob/master/2024-25/cl.txt |
| `37ee3793-2ecf-4d79-a690-5f4f37e1b98e` | Atalanta | `89686257-c673-4338-93a1-a5b175632c0f` | Atalanta | 6 | 6 | 0 | 0 | 0 | 2 | — | https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--202627-conference-league-all-the-league-phase-fixtures-a/ |
| `78d0029f-99d8-4c50-a397-8eaf5b6ca697` | Athletic Club | `93519f33-f4d6-4245-b2dd-8bd9bfa79755` | Athletic Club | 38 | 16 | 16 | 0 | 40 | 1 | — | https://fbref.com/en/comps/12/2026-2027/schedule/2026-2027-La-Liga-Scores-and-Fixtures |
| `9d8267a5-3981-457c-bacc-d6563489ed84` | Athletic Club | `93519f33-f4d6-4245-b2dd-8bd9bfa79755` | Athletic Club | 0 | 0 | 0 | 0 | 0 | 2 | — | — |
| `bc0131fe-b844-4a25-8eac-9b767c2eac35` | Atletico Madrid | `d5adf78c-4d49-4249-9bfa-93c2a7e607cb` | Club Atlético de Madrid | 8 | 6 | 6 | 0 | 10 | 1 | — | https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--2026-27-champions-league-all-the-league-phase-fixtures-a/ |
| `2f5297ac-bcce-44a6-a28c-1e0c5a1faeb0` | Atlético Madrid | `d5adf78c-4d49-4249-9bfa-93c2a7e607cb` | Club Atlético de Madrid | 38 | 18 | 18 | 0 | 40 | 1 | — | https://fbref.com/en/comps/12/2026-2027/schedule/2026-2027-La-Liga-Scores-and-Fixtures |
| `372e6c91-b8e8-4f49-8421-4eb96736740c` | Atlético Madrid | `d5adf78c-4d49-4249-9bfa-93c2a7e607cb` | Club Atlético de Madrid | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `eb81fdb5-876f-47db-af37-159700298d9a` | Atlético de Madrid | `d5adf78c-4d49-4249-9bfa-93c2a7e607cb` | Club Atlético de Madrid | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `69b8a716-0d93-4863-9496-e39dfb2ccb72` | Augsburg | `01d8ebf6-9716-4e9b-9a6e-fa1de05c5990` | FC Augsburg | 34 | 14 | 14 | 0 | 36 | 1 | — | https://fbref.com/en/comps/20/schedule/Bundesliga-Scores-and-Fixtures |
| `022a91a6-3142-43c3-9521-87da0bb9e578` | Auxerre | `d58886b9-e63f-44cc-a116-dcc69eb043df` | Auxerre | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `6bf6ffe0-d82c-4708-a2ad-e75b0ffc1aab` | Avellino | `516e1600-f2fc-41e7-8eab-c2cedc1c8507` | US Avellino | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `d48069f3-8c71-4954-9f3b-26c02bb7be2f` | Avellino | `516e1600-f2fc-41e7-8eab-c2cedc1c8507` | US Avellino | 38 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/18/schedule/Serie-B-Scores-and-Fixtures |
| `26b008dc-bc0a-4cd4-b1c7-30a99be6f82e` | Barcelona | `0bf0a1e4-f587-4335-b025-41c8c766f8e3` | FC Barcelona | 38 | 18 | 18 | 0 | 40 | 1 | — | https://fbref.com/en/comps/12/2026-2027/schedule/2026-2027-La-Liga-Scores-and-Fixtures |
| `39bba00d-7fd5-4956-9a3b-75b43f0536cb` | Barcelona | `0bf0a1e4-f587-4335-b025-41c8c766f8e3` | FC Barcelona | 8 | 6 | 6 | 0 | 10 | 2 | — | https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--2026-27-champions-league-all-the-league-phase-fixtures-a/ |
| `69764928-785a-48e0-ad5c-ad66295b316f` | Bayer Leverkusen | `8fe1242f-9bc0-47f8-8e60-0678324f8f2e` | Bayer 04 Leverkusen | 8 | 6 | 1 | 0 | 0 | 3 | — | https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-league-phase-fixtures-and-results/ |
| `dfcc9f5e-642a-4446-9fe8-2b6cacea4381` | Bayern München | `37895d90-579c-4c63-871c-d49b17d7c85c` | FC Bayern München | 8 | 6 | 6 | 0 | 10 | 2 | — | https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--2026-27-champions-league-all-the-league-phase-fixtures-a/ |
| `16123d6d-6c1a-4e4e-b20c-bb7a6c69df92` | Benevento | `4da3f451-dcdd-4613-bedd-d465047aa373` | Benevento | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `f1027a0f-b3e7-414b-8bb7-971a4cd5837e` | Benfica | `67b3d439-9a49-4a78-82c0-75177f0fa877` | Benfica | 8 | 6 | 1 | 0 | 0 | 2 | — | https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-league-phase-fixtures-and-results/ |
| `156dfaf6-fed3-42a3-b93d-c721f39de39b` | Beşiktaş | `a7537dff-3843-4895-9908-9f2df75f53fa` | Beşiktaş | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/26/schedule/Super-Lig-Scores-and-Fixtures |
| `5a25a843-18e0-4225-a968-d197f7b68589` | Birmingham City | `29a73041-71dc-4458-9326-58812c18b6c1` | Birmingham City FC | 46 | 22 | 22 | 0 | 48 | 1 | — | https://fbref.com/en/comps/10/schedule/Championship-Scores-and-Fixtures |
| `990fb0bb-116c-43c4-9208-58bee575a2dc` | Birmingham City | `29a73041-71dc-4458-9326-58812c18b6c1` | Birmingham City FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `ce8513cd-858c-43c3-819c-8bda13881946` | Blackburn Rovers | `76fb9a95-6f3c-4922-95ea-edd8a02f2c2e` | Blackburn Rovers FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `e0acc0e5-39ce-4f50-9a9b-b48450695bb4` | Bochum | `9a4d4298-b2fd-4b82-acaa-6a545170d976` | VfL Bochum | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/33/2026-2027/schedule/2026-2027-2-Bundesliga-Scores-and-Fixtures |
| `6ab1836b-6bd2-40fc-9d0a-9d05e960b561` | Bologna | `d512c967-1410-40bb-a6fb-9afafd7eb100` | Bologna FC 1909 | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `9401da55-6dbc-49f1-ad3a-f5a80381ef90` | Bologna | `d512c967-1410-40bb-a6fb-9afafd7eb100` | Bologna FC 1909 | 38 | 16 | 16 | 0 | 40 | 1 | — | https://fbref.com/en/comps/11/2026-2027/schedule/2026-2027-Serie-A-M-Scores-and-Fixtures |
| `c27cab15-0f44-42ee-a4cc-cc22409b25ea` | Borussia Dortmund | `010df99b-f22c-4ad3-b359-01539a0cc5d1` | Borussia Dortmund | 0 | 0 | 0 | 0 | 0 | 2 | — | — |
| `09303545-d904-47ec-bf1d-5803c66928fc` | Borussia M'gladbach | `0e26ca40-1b3f-43ec-8930-4febf021bf1d` | Borussia Mönchengladbach | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `bf237625-c8b9-45fb-80be-eb542a170864` | Boulogne | `770881e6-e174-450b-848c-fd5e5d26016a` | US Boulogne | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `24e9ceb8-755b-4d3c-9c32-814c86720f37` | Braga | `b8378f59-dcf1-4a7c-8560-6932fbeac44e` | Braga | 6 | 6 | 0 | 0 | 0 | 1 | — | https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--202627-conference-league-all-the-league-phase-fixtures-a/ |
| `dcfc684b-808a-454c-a884-62ac3414d20e` | Brentford FC | `1f8ff1ca-29e6-4241-96c1-e489d8f2a683` | Brentford | 38 | 38 | 0 | 0 | 0 | 1 | — | https://api.football-charts.com/api/v1/leagues/premier/results/?season=2025-2026 |
| `ab2df799-a073-4432-a887-b3ac8d544b55` | Brest | `61952f48-141b-45de-a85b-eaac71d6fe36` | Brest | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `74f46dfa-d396-4e97-92ad-c2a5ebf019f3` | Brighton & Hove Albion FC | `f7a36e34-1c9c-4ff7-9248-5361d34552d4` | Brighton & Hove Albion | 38 | 38 | 0 | 0 | 0 | 1 | — | https://api.football-charts.com/api/v1/leagues/premier/results/?season=2025-2026 |
| `2bad6a40-fd19-48e7-b9dc-59457dccdd7c` | Bristol City | `169cffa0-c871-4461-80fe-ed4a99621a7b` | Bristol City FC | 46 | 22 | 22 | 0 | 48 | 1 | — | https://fbref.com/en/comps/10/schedule/Championship-Scores-and-Fixtures |
| `68f70105-98a2-4b02-bbdb-ab748bdb7689` | Bristol City | `169cffa0-c871-4461-80fe-ed4a99621a7b` | Bristol City FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `2dc55883-881e-4123-bd46-2962607dd32d` | Burgos | `a8447173-7922-479d-8f4d-c4c8df65a677` | Burgos CF | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `7a261605-19cb-4b78-82a1-327bd3212ba9` | Burgos | `a8447173-7922-479d-8f4d-c4c8df65a677` | Burgos CF | 42 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/17/2026-2027/schedule/2026-2027-Segunda-Division-Scores-and-Fixtures |
| `14588863-9d53-4a6d-89b3-25a4190aad11` | Burnley | `7cabdbf0-2589-4294-a3bb-f2d8b142f103` | Burnley FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `8e987bdf-0d04-496e-8057-65b5cc011dbc` | Burnley | `7cabdbf0-2589-4294-a3bb-f2d8b142f103` | Burnley FC | 46 | 22 | 22 | 0 | 48 | 1 | — | https://fbref.com/en/comps/10/schedule/Championship-Scores-and-Fixtures |
| `90f60b81-c40a-4db6-8614-6a45fde690b9` | CA Osasuna | `9a3028ae-d456-4ba0-aa44-fffe47825071` | CA Osasuna | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `9bacc622-9d2d-4284-b36d-8737697f6315` | Cadiz | `d47b21f6-5f72-4c3f-9fb5-5519733ecfb8` | Cádiz CF | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `892f634c-964f-4bab-afd6-1de064dfdf84` | Cagliari | `07b0984c-55a0-4376-9e97-5457c02c6969` | Cagliari Calcio | 38 | 16 | 16 | 0 | 40 | 1 | — | https://fbref.com/en/comps/11/2026-2027/schedule/2026-2027-Serie-A-M-Scores-and-Fixtures |
| `bf7ab127-c1b3-4a98-87af-fdf476a2e9af` | Cagliari | `07b0984c-55a0-4376-9e97-5457c02c6969` | Cagliari Calcio | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `e6889c56-dc74-46d0-b8bd-d6b3744abba1` | Cambuur | `5d2b05c7-2796-48bf-a5d7-c17771853649` | Cambuur | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `dfc55160-ad8d-4a9f-9aae-cd7ad8a7bc00` | Cardiff City | `50eab0ba-4b33-492b-b93c-e73dfcd92ff1` | Cardiff City | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `2eec30a5-2e48-4844-976b-9f134c57b70e` | Carrarese | `628d3b66-797f-406f-8618-c271783544b2` | Carrarese Calcio | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `c7068732-84ab-45f9-b073-22fa49ada3d4` | Carrarese | `628d3b66-797f-406f-8618-c271783544b2` | Carrarese Calcio | 38 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/18/schedule/Serie-B-Scores-and-Fixtures |
| `5d354a3d-9334-4dcf-89d1-79b93a23e849` | Casa Pia | `da9971f7-7227-40b1-8474-6d1ccb7d9dfd` | Casa Pia AC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `cd187b22-fdd9-49eb-b5ce-3874bbb5088c` | Casa Pia | `da9971f7-7227-40b1-8474-6d1ccb7d9dfd` | Casa Pia AC | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/32/schedule/Primeira-Liga-Scores-and-Fixtures |
| `19836404-e49f-47aa-8baf-b2efd0eafda4` | Castellón | `216f4526-3638-41ae-85a2-dd45737aee1f` | CD Castellón | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `532e3458-2bd8-451b-a55b-789491b600f8` | Castellón | `216f4526-3638-41ae-85a2-dd45737aee1f` | CD Castellón | 42 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/17/2026-2027/schedule/2026-2027-Segunda-Division-Scores-and-Fixtures |
| `28b8a216-96d9-49ee-90d5-f87865ef8e5a` | Catanzaro | `700c7d73-0643-4cf2-b8c6-abc612df1525` | US Catanzaro | 38 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/18/schedule/Serie-B-Scores-and-Fixtures |
| `c1a6b345-70c6-446a-95ef-c536a0682612` | Catanzaro | `700c7d73-0643-4cf2-b8c6-abc612df1525` | US Catanzaro | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `0a1f1b64-a6ad-4aac-acc6-a1864c97a640` | Celta Vigo | `c2b7c2d1-47ba-4918-b50f-ee6d1a7c6244` | RC Celta de Vigo | 38 | 17 | 17 | 0 | 40 | 1 | — | https://fbref.com/en/comps/12/2026-2027/schedule/2026-2027-La-Liga-Scores-and-Fixtures |
| `93a37734-13f2-4513-98ee-e5d327ea7bea` | Celta Vigo | `c2b7c2d1-47ba-4918-b50f-ee6d1a7c6244` | RC Celta de Vigo | 8 | 6 | 1 | 0 | 0 | 2 | — | https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-league-phase-fixtures-and-results/ |
| `fbcaa11b-de7f-4106-ba0c-2ea276b34e6e` | Celtic | `30067545-fde1-40da-9aff-199353af8825` | Celtic | 33 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/40/2026-2027/schedule/2026-2027-Scottish-Premiership-Scores-and-Fixtures |
| `0898d779-b986-4ed4-9d40-2b38748182f2` | Cesena | `94ee034c-23a6-4231-9206-dbf464dc0629` | Cesena FC | 38 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/18/schedule/Serie-B-Scores-and-Fixtures |
| `3169a1d4-3ebe-4c3e-b797-aa545035df43` | Cesena | `94ee034c-23a6-4231-9206-dbf464dc0629` | Cesena FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `4d3152a3-d11a-43bc-a919-b15488a8733e` | Charlton Athletic | `4fec2dfa-7a6b-46a4-9e48-77fdaec50a0a` | Charlton Athletic FC | 46 | 22 | 22 | 0 | 48 | 1 | — | https://fbref.com/en/comps/10/schedule/Championship-Scores-and-Fixtures |
| `4e6aa17e-2f69-4dca-a2c2-774ec890f415` | Charlton Athletic | `4fec2dfa-7a6b-46a4-9e48-77fdaec50a0a` | Charlton Athletic FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `ddf57d02-a602-4648-8479-bd3897d3d7ac` | Chelsea FC | `bf31654d-b912-499d-ba6c-679b6a4f6d09` | Chelsea | 61 | 61 | 0 | 0 | 0 | 3 | — | https://api.football-charts.com/api/v1/leagues/premier/results/?season=2025-2026<br>https://github.com/openfootball/champions-league/blob/master/2024-25/conf.txt<br>https://github.com/openfootball/champions-league/blob/master/2025-26/cl.txt |
| `6279d062-1b14-41c7-a208-174c2907f0d9` | Clermont Foot | `7f2d6e5c-c4e4-4ace-9ca3-dfcd371fa56e` | Clermont Foot 63 | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/60/schedule/Ligue-2-Scores-and-Fixtures |
| `37be55f7-bb08-499d-b3e9-64670796f334` | Como | `7e9f0bb3-e1a2-4f97-ae7e-19215e7f79f1` | Como 1907 | 8 | 6 | 6 | 0 | 10 | 2 | — | https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--2026-27-champions-league-all-the-league-phase-fixtures-a/ |
| `f763540c-d0ce-4aeb-b686-b487533ae235` | Como | `7e9f0bb3-e1a2-4f97-ae7e-19215e7f79f1` | Como 1907 | 38 | 16 | 16 | 0 | 40 | 1 | — | https://fbref.com/en/comps/11/2026-2027/schedule/2026-2027-Serie-A-M-Scores-and-Fixtures |
| `76185611-a52d-4d47-8f79-ba06eb08c7a7` | Cordoba | `405264e2-7e56-4761-8c11-60761aee813f` | Córdoba CF | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `d85db723-89ca-4402-8d5b-3f100675f3a8` | Coventry City FC | `b94aec4c-8872-4fca-bb81-1470b56074a8` | Coventry City | 46 | 46 | 0 | 0 | 0 | 1 | — | https://api.football-charts.com/api/v1/leagues/cha/results/?season=2025-2026 |
| `51ecc6c4-9218-4fd4-8d02-81718769c647` | Cremonese | `9dade19b-47e4-4bf8-afcb-0a13dbc0c174` | US Cremonese | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `c93a7209-af91-4d38-a919-af9876e46d7d` | Cremonese | `9dade19b-47e4-4bf8-afcb-0a13dbc0c174` | US Cremonese | 38 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/18/schedule/Serie-B-Scores-and-Fixtures |
| `445952d2-6a70-4c1a-8f8d-16ba3f20e435` | Crystal Palace FC | `4723f364-a991-400c-9852-0864212aa491` | Crystal Palace | 38 | 38 | 0 | 0 | 0 | 1 | — | https://api.football-charts.com/api/v1/leagues/premier/results/?season=2025-2026 |
| `ba73c348-2207-40cb-a8d2-a2c403075dee` | Cádiz | `d47b21f6-5f72-4c3f-9fb5-5519733ecfb8` | Cádiz CF | 42 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/17/2026-2027/schedule/2026-2027-Segunda-Division-Scores-and-Fixtures |
| `df3a5c6f-d04f-42b8-9622-eed67eaff5c0` | Córdoba | `405264e2-7e56-4761-8c11-60761aee813f` | Córdoba CF | 42 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/17/2026-2027/schedule/2026-2027-Segunda-Division-Scores-and-Fixtures |
| `bb50ce9c-3c2f-4c5e-8af7-b909607c9627` | Darmstadt 98 | `c0576619-36de-4d0c-95b6-8b35e56ba187` | SV Darmstadt 98 | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `f11d83bd-af08-49f4-8465-eb3c550265aa` | Darmstadt 98 | `c0576619-36de-4d0c-95b6-8b35e56ba187` | SV Darmstadt 98 | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/33/2026-2027/schedule/2026-2027-2-Bundesliga-Scores-and-Fixtures |
| `1ad957e2-1605-4cd8-803a-c1ae8b862461` | Deportivo Alavés | `5e5dbbcc-2835-4a22-8f9f-bbfad0c9b672` | Deportivo Alavés | 0 | 0 | 0 | 0 | 0 | 2 | — | — |
| `9a247e80-3c33-4384-ab09-c3bf8cc28935` | Derby County | `7d981c45-7412-4716-b336-d6a3ec47b702` | Derby County FC | 46 | 22 | 22 | 0 | 48 | 1 | — | https://fbref.com/en/comps/10/schedule/Championship-Scores-and-Fixtures |
| `e046123b-bca1-455b-8d0f-75faaa9a34ee` | Derby County | `7d981c45-7412-4716-b336-d6a3ec47b702` | Derby County FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `a88bb812-56e1-4f68-a6d9-d8a6c4d05e6d` | Dijon | `4aba0610-99b4-4e63-8b83-b6fb2d30eef7` | Dijon | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `879529d6-36a9-4dc8-8eb5-cb54a3aeb541` | Dundee | `57c81126-20f0-4a60-b2e8-11450b84dece` | Dundee FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `c8c758a0-6966-473c-8d46-f02bad770b5a` | Dundee | `57c81126-20f0-4a60-b2e8-11450b84dece` | Dundee FC | 33 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/40/2026-2027/schedule/2026-2027-Scottish-Premiership-Scores-and-Fixtures |
| `60f5a9b5-b40d-4233-8f60-c92eb02d9580` | Dundee United | `05988812-e0f0-4313-ad47-bb45689bf84b` | Dundee United | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `44bf74bc-edce-4368-8e55-2b8663bd46f0` | Eibar | `c2246a0f-0a95-4cc7-98e5-f7e3aa90992f` | SD Eibar | 42 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/17/2026-2027/schedule/2026-2027-Segunda-Division-Scores-and-Fixtures |
| `efd52496-9d00-4885-a19c-729919275cd4` | Eibar | `c2246a0f-0a95-4cc7-98e5-f7e3aa90992f` | SD Eibar | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `c09d32d3-e31d-4e46-b110-dd01fee27329` | Eintracht Frankfurt | `e09fc227-0e0b-411d-a0c6-9c53d94746c7` | Eintracht Frankfurt | 0 | 0 | 0 | 0 | 0 | 2 | — | — |
| `911f4ce0-6f06-4d78-868b-9738b003ebe4` | Elche | `488c47ce-158e-47a1-b586-7b248d5f4d82` | Elche CF | 38 | 17 | 17 | 0 | 40 | 1 | — | https://fbref.com/en/comps/12/2026-2027/schedule/2026-2027-La-Liga-Scores-and-Fixtures |
| `e0b26743-33bd-44e8-9232-f04800002455` | Elche | `488c47ce-158e-47a1-b586-7b248d5f4d82` | Elche CF | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `2358df18-795d-45cd-a08b-9c401accf66d` | Elche CF | `488c47ce-158e-47a1-b586-7b248d5f4d82` | Elche CF | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `7dea6f45-dd99-4e27-8587-e72ee540f20d` | Eldense | `d227dab9-62b6-434c-a9c8-20909ded8122` | Eldense | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `51bd39b3-13da-46a2-9217-12eaf677f594` | Elversberg | `60065b1c-c80b-4b12-974d-0192df5bc7ed` | SV 07 Elversberg | 34 | 14 | 14 | 0 | 36 | 1 | — | https://fbref.com/en/comps/20/schedule/Bundesliga-Scores-and-Fixtures |
| `06358249-0862-43e5-ad94-614482ed61f8` | Empoli | `ed72c78f-fd01-4720-be30-14a65340b604` | Empoli FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `138a484e-d014-492e-9ff1-47ffb87ee37d` | Empoli | `ed72c78f-fd01-4720-be30-14a65340b604` | Empoli FC | 38 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/18/schedule/Serie-B-Scores-and-Fixtures |
| `44bd3529-45ff-4d6a-9bf2-cc59536734b0` | Energie Cottbus | `01b53665-1dd3-4c82-9b6f-196d69ec81d5` | Energie Cottbus | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `5ce5614b-e80a-4765-b6d4-67b4d2dffd26` | Erzurum BB | `ff9559d8-03ab-4fdd-9a56-653b90fb0517` | Erzurum BB | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `5fd975b9-e4bc-4b41-8a5d-473c118b97e0` | Espanyol | `ad438b8d-c278-4e87-8747-b863c9c6de5f` | Espanyol | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `b67375a6-5d70-45fc-bca2-9bd0542b207f` | Estrela Amadora | `676e880b-15d9-4def-804d-6f2f536ba486` | CF Estrela da Amadora | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `18e01c43-b9fe-4385-b350-bf70cf148985` | Everton FC | `97b2ac22-df55-4794-8eb0-37d65cc94ef8` | Everton | 38 | 38 | 0 | 0 | 0 | 1 | — | https://api.football-charts.com/api/v1/leagues/premier/results/?season=2025-2026 |
| `0a904df0-e4d5-4201-ba2c-2370fcc0febb` | Excelsior | `1dcd385c-a8fa-4119-a5f1-aa7cb2f5a249` | Excelsior | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `4508dd5a-437b-48c9-9971-0e337c3731bd` | Eyüpspor | `c222bc48-a73b-41d1-aba7-387c4a992e6d` | Eyüpspor | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/26/schedule/Super-Lig-Scores-and-Fixtures |
| `73ebff5d-ff5a-490a-ab55-00aae9912e23` | FC Andorra | `a4648b3b-5664-4c4e-8eb3-4237787be178` | FC Andorra | 42 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/17/2026-2027/schedule/2026-2027-Segunda-Division-Scores-and-Fixtures |
| `f5c3193c-d3f2-4ff4-9c37-4d52c1d74265` | FC Augsburg | `01d8ebf6-9716-4e9b-9a6e-fa1de05c5990` | FC Augsburg | 0 | 0 | 0 | 0 | 0 | 2 | — | — |
| `8bedc6f8-c897-4b5b-a36a-3bcc9be928e4` | FC Bayern München | `37895d90-579c-4c63-871c-d49b17d7c85c` | FC Bayern München | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `c6089286-8e9f-47de-a833-2cd5c13ced2a` | FC St. Pauli | `2c7a0d89-cb8c-4994-acd9-5c2463db9da2` | FC St. Pauli 1910 | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `e71ca22e-850d-4b7c-8111-8264da625dfc` | FC Südtirol | `cea3ba1e-ddd2-41d3-9cfc-e4777b8a2eeb` | FC Südtirol | 38 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/18/schedule/Serie-B-Scores-and-Fixtures |
| `b033e712-91e7-41b8-ada3-007ad76854fd` | FC Twente | `8338ec01-39e8-4258-b0da-ef6b72ab8338` | FC Twente '65 | 16 | 16 | 0 | 0 | 0 | 2 | — | https://github.com/openfootball/champions-league/blob/master/2024-25/el.txt<br>https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--202627-conference-league-all-the-league-phase-fixtures-a/ |
| `3f80bbf4-6361-43fa-a7fc-442d4d3a1ab8` | FSV Mainz 05 | `5bd83556-fef2-423d-8221-d3f3618a0665` | 1. FSV Mainz 05 | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `97109f3a-b1e7-418d-922a-82250e489dd9` | Falkirk | `0b166f42-c52b-4c4a-9b53-e20cf20f205f` | Falkirk | 33 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/40/2026-2027/schedule/2026-2027-Scottish-Premiership-Scores-and-Fixtures |
| `335c204e-5f06-4efa-89b0-1242d03f7e78` | Famalicão | `be2b2d49-88aa-45ad-8869-b6d0ce7a01eb` | FC Famalicão | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `58724b4d-a844-4be1-b6fd-ffdf9ad39dc7` | Famalicão | `be2b2d49-88aa-45ad-8869-b6d0ce7a01eb` | FC Famalicão | 34 | 14 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/32/schedule/Primeira-Liga-Scores-and-Fixtures |
| `9a8dc96a-4f30-4776-a318-85413aeb46c0` | Fenerbahçe | `3743e44e-fcd6-4701-af90-ccdb30861698` | Fenerbahçe | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/26/schedule/Super-Lig-Scores-and-Fixtures |
| `276cbcd7-7c49-45c4-93ee-2d70b6694d0a` | Feyenoord | `fe1cc152-2d6a-4d21-9c29-6326532504fd` | Feyenoord | 8 | 6 | 6 | 0 | 10 | 2 | — | https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--2026-27-champions-league-all-the-league-phase-fixtures-a/ |
| `c5124742-2432-45e2-8e52-94c3d46cf1f7` | Fiorentina | `aa056f8c-ec13-4ef2-89c4-1d0e2a59cbf4` | Fiorentina | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `12607863-1f4e-450f-8e41-4b920e9322eb` | Fortuna Sittard | `c5ead0ab-f89d-4d5c-a929-9d5dc4adc790` | Fortuna Sittard | 34 | 17 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/23/schedule/Eredivisie-Scores-and-Fixtures |
| `abcbf696-2112-4212-a11f-74dedf6cdc17` | Freiburg | `dfbc508e-670f-4bc9-b60b-16ea838064f4` | SC Freiburg | 34 | 14 | 14 | 0 | 36 | 1 | — | https://fbref.com/en/comps/20/schedule/Bundesliga-Scores-and-Fixtures |
| `d10fa6fb-0853-4ea3-b91b-776268b2df13` | Freiburg | `dfbc508e-670f-4bc9-b60b-16ea838064f4` | SC Freiburg | 6 | 6 | 0 | 0 | 0 | 1 | — | https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--202627-conference-league-all-the-league-phase-fixtures-a/ |
| `489decf7-2155-4910-b40d-d9a49806af6b` | Frosinone | `112fcf13-7d21-4b6f-945e-55c1d295d577` | Frosinone Calcio | 38 | 16 | 16 | 0 | 40 | 1 | — | https://fbref.com/en/comps/11/2026-2027/schedule/2026-2027-Serie-A-M-Scores-and-Fixtures |
| `5b8cb638-9a9f-43d5-84c6-d9d8c413f142` | Frosinone | `112fcf13-7d21-4b6f-945e-55c1d295d577` | Frosinone Calcio | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `05fc1c61-25ef-45a9-a384-2609e2d78f25` | Fulham FC | `52e35ad9-9966-4dc6-be95-c1bfab0595bf` | Fulham | 38 | 38 | 0 | 0 | 0 | 1 | — | https://api.football-charts.com/api/v1/leagues/premier/results/?season=2025-2026 |
| `8c5c8b9c-0bbc-477c-a74f-f9ee4565d39c` | GO Ahead Eagles | `363b926c-2915-4303-b515-1c094546d3d4` | Go Ahead Eagles | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `62c998d4-52be-4407-ac32-7a3449c9e5e7` | Galatasaray | `0f4a12bd-e9a2-4dd2-88a3-1e6549c93014` | Galatasaray | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/26/schedule/Super-Lig-Scores-and-Fixtures |
| `47a7487d-aaf4-49e9-a1b5-b323e2b4e3bb` | Galatasaray SK | `0f4a12bd-e9a2-4dd2-88a3-1e6549c93014` | Galatasaray | 12 | 12 | 0 | 0 | 0 | 1 | — | https://github.com/openfootball/champions-league/blob/master/2025-26/cl.txt |
| `5c653674-978e-44fd-9e16-a231a21db34e` | Genoa | `8efec6aa-1953-4ea9-8145-6d6e4bd0584a` | Genoa CFC | 38 | 16 | 16 | 0 | 40 | 1 | — | https://fbref.com/en/comps/11/2026-2027/schedule/2026-2027-Serie-A-M-Scores-and-Fixtures |
| `b8044635-402f-4a58-869c-ed24978b83eb` | Genoa | `8efec6aa-1953-4ea9-8145-6d6e4bd0584a` | Genoa CFC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `e8785686-ada8-424d-b702-5a751cb27a3b` | Gençlerbirliği | `2cbb243c-6349-4fee-83d2-ed515ea8d082` | Gençlerbirliği | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/26/schedule/Super-Lig-Scores-and-Fixtures |
| `7d3a6e12-8662-4875-9150-cd67b098b357` | Getafe | `23023439-11d3-4666-accd-064b73d0146a` | Getafe CF | 6 | 6 | 0 | 0 | 0 | 2 | — | https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--202627-conference-league-all-the-league-phase-fixtures-a/ |
| `b5a96d78-70f8-4167-afda-eec3b96d41c7` | Getafe | `23023439-11d3-4666-accd-064b73d0146a` | Getafe CF | 38 | 17 | 17 | 0 | 40 | 1 | — | https://fbref.com/en/comps/12/2026-2027/schedule/2026-2027-La-Liga-Scores-and-Fixtures |
| `756a57e2-7463-4a5e-9f4d-2a2b3086d994` | Getafe CF | `23023439-11d3-4666-accd-064b73d0146a` | Getafe CF | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `3f83e5fe-93f5-4586-bca2-dfe03de5ad7f` | Gil Vicente | `0cadbdad-97bf-4585-bcde-ad3f09ed6062` | Gil Vicente FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `88be2fd0-3b4b-487c-8daa-8cb065d443f5` | Gil Vicente FC | `0cadbdad-97bf-4585-bcde-ad3f09ed6062` | Gil Vicente FC | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/32/schedule/Primeira-Liga-Scores-and-Fixtures |
| `58421a64-940d-4601-abe9-d086f5924e32` | Girona | `4ca0e9bf-585b-4119-9506-e4580a34e618` | Girona FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `f6263986-22fc-422b-8a62-ca46d8f54513` | Girona | `4ca0e9bf-585b-4119-9506-e4580a34e618` | Girona FC | 42 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/17/2026-2027/schedule/2026-2027-Segunda-Division-Scores-and-Fixtures |
| `2dd077a3-06ec-4c97-b430-32dc7a1b8ff3` | Girona FC | `4ca0e9bf-585b-4119-9506-e4580a34e618` | Girona FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `6ebf9975-7a6d-4496-827a-a24bc6e41349` | Go Ahead Eagles | `363b926c-2915-4303-b515-1c094546d3d4` | Go Ahead Eagles | 34 | 17 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/23/schedule/Eredivisie-Scores-and-Fixtures |
| `e20f184c-92ed-458b-aa51-604448ca66fa` | Granada | `90460fc5-54e6-492c-b815-78475b4a19ce` | Granada CF | 42 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/17/2026-2027/schedule/2026-2027-Segunda-Division-Scores-and-Fixtures |
| `f64affd5-6240-4d70-a91d-cdde0cf49237` | Grenoble Foot | `3b852cbf-0ffd-4480-be72-5a5b4d53c760` | Grenoble Foot 38 | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/60/schedule/Ligue-2-Scores-and-Fixtures |
| `17e0bb18-6d04-4fcf-8338-18b765c6838c` | Groningen | `26b33651-7d55-42ab-a3d8-b2e134c6567c` | FC Groningen | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `404d9654-046e-44ac-b844-845c82bcc3e1` | Groningen | `26b33651-7d55-42ab-a3d8-b2e134c6567c` | FC Groningen | 34 | 17 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/23/schedule/Eredivisie-Scores-and-Fixtures |
| `a8764a76-615c-43e6-a169-a4a09a728cb3` | Guingamp | `5a3cb8d6-5634-41a3-aa16-ae00a6e77531` | Guingamp | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `a06d8da4-ed6a-489a-a96c-9696446d3d14` | Göztepe | `2543a779-eff5-408a-80c2-c7467eed0583` | Göztepe | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/26/schedule/Super-Lig-Scores-and-Fixtures |
| `2111b59d-cdd9-44e7-bca6-ef290c519878` | Hamburger SV | `87d4c396-61e1-4e24-8030-7b1c3ba1d534` | Hamburger SV | 34 | 14 | 14 | 0 | 36 | 1 | — | https://fbref.com/en/comps/20/schedule/Bundesliga-Scores-and-Fixtures |
| `680e25e1-5dd4-4bd8-a427-0a13e32e3bef` | Hamburger SV | `87d4c396-61e1-4e24-8030-7b1c3ba1d534` | Hamburger SV | 0 | 0 | 0 | 0 | 0 | 2 | — | — |
| `91aa502a-7d01-4fff-b6db-b03b3634ae9d` | Hannover 96 | `971e8d52-a001-44da-83e3-716a2f00d305` | Hannover 96 | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/33/2026-2027/schedule/2026-2027-2-Bundesliga-Scores-and-Fixtures |
| `b99c07d6-2066-44ba-954f-56632713b3a2` | Hearts | `550e56fb-2d4b-4a06-b645-5dc3842cf265` | Hearts | 33 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/40/2026-2027/schedule/2026-2027-Scottish-Premiership-Scores-and-Fixtures |
| `e704f224-638e-433a-bbdd-a927447d1ccb` | Heerenveen | `a93f41e8-3602-4129-ba22-ffb2c892d2e9` | SC Heerenveen | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `e9c4e2ac-5e5b-49a4-a48a-24aa04cbf298` | Heerenveen | `a93f41e8-3602-4129-ba22-ffb2c892d2e9` | SC Heerenveen | 34 | 17 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/23/schedule/Eredivisie-Scores-and-Fixtures |
| `67fd22c5-45cf-4cd4-9d61-a7e1643a1bd6` | Heidenheim | `f971be9d-4b9f-4ca3-b398-143ab19f1c70` | 1. FC Heidenheim 1846 | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `a3c4a634-789c-4bcd-bb74-896acebbc934` | Heidenheim | `f971be9d-4b9f-4ca3-b398-143ab19f1c70` | 1. FC Heidenheim 1846 | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/33/2026-2027/schedule/2026-2027-2-Bundesliga-Scores-and-Fixtures |
| `0f166951-071a-481e-a66b-64e11c7deb5b` | Hellas Verona | `ce99f62d-3fda-496f-bc2a-82a010874110` | Hellas Verona FC | 38 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/18/schedule/Serie-B-Scores-and-Fixtures |
| `686f242d-fc93-42d5-9e76-8260ffd7c26c` | Hellas Verona | `ce99f62d-3fda-496f-bc2a-82a010874110` | Hellas Verona FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `12fee603-85b0-4ba6-b4ff-df512debe8f0` | Hertha BSC | `bc2917c8-5be3-4b09-b069-8b62671c6d51` | Hertha BSC | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/33/2026-2027/schedule/2026-2027-2-Bundesliga-Scores-and-Fixtures |
| `12056b00-e50b-4319-b199-6467f4e7308e` | Hibernian | `7a9189d3-1fa5-49e3-acbb-d28ae9b0c488` | Hibernian | 33 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/40/2026-2027/schedule/2026-2027-Scottish-Premiership-Scores-and-Fixtures |
| `3dbf222d-7a1f-4c41-9433-26810a4e31f5` | Hoffenheim | `a8872f87-8895-4a6e-bc99-1454753ab8a3` | TSG 1899 Hoffenheim | 8 | 6 | 1 | 0 | 0 | 1 | — | https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-league-phase-fixtures-and-results/ |
| `8797cd16-c710-4037-891d-0362cbdfeeab` | Hoffenheim | `a8872f87-8895-4a6e-bc99-1454753ab8a3` | TSG 1899 Hoffenheim | 34 | 14 | 14 | 0 | 36 | 1 | — | https://fbref.com/en/comps/20/schedule/Bundesliga-Scores-and-Fixtures |
| `1cd0e31b-741e-4ea7-b67b-1c4204838b46` | Holstein Kiel | `8537a1ce-707e-447d-989a-e73a0bbbc28e` | Holstein Kiel | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/33/2026-2027/schedule/2026-2027-2-Bundesliga-Scores-and-Fixtures |
| `134ddc55-473b-4af0-b9ab-b161479514cc` | Hull City AFC | `bcbc098d-c347-45a1-8ad3-5d2a2266ea85` | Hull City | 49 | 49 | 0 | 0 | 0 | 1 | — | https://api.football-charts.com/api/v1/leagues/cha/results/?season=2025-2026<br>https://www.efl.com/news/2026/may/23/sky-bet-championship--post-match-stat-pack/<br>https://www.millwallfc.co.uk/news/2026/may/11/report---millwall-v-hull-city/ |
| `4499cd73-3f1e-4e47-b74f-2c866becd321` | Inter | `75eff877-db13-4641-863d-a805bc85da86` | Inter | 8 | 6 | 6 | 0 | 10 | 2 | — | https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--2026-27-champions-league-all-the-league-phase-fixtures-a/ |
| `9faaca32-9484-4681-a137-af76c41bbfa3` | Ipswich Town FC | `34d37788-99e8-49ef-b119-a21fec60bee2` | Ipswich Town | 46 | 46 | 0 | 0 | 0 | 1 | — | https://api.football-charts.com/api/v1/leagues/cha/results/?season=2025-2026 |
| `decb6ea5-3d4b-4873-a4ea-072d3a38ec60` | Juve Stabia | `efec58b8-b841-4d95-b3e2-b7efff5032b4` | Juve Stabia | 38 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/18/schedule/Serie-B-Scores-and-Fixtures |
| `d61fddab-8cfc-4a75-80e1-bded54ab76a0` | Juventus | `0d91dcec-9a10-4845-82b2-31e3557cbffb` | Juventus FC | 8 | 6 | 1 | 0 | 0 | 2 | — | https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-league-phase-fixtures-and-results/ |
| `e5f75c7c-5deb-4ea2-a88b-8d624657b652` | Juventus | `0d91dcec-9a10-4845-82b2-31e3557cbffb` | Juventus FC | 38 | 16 | 16 | 0 | 40 | 1 | — | https://fbref.com/en/comps/11/2026-2027/schedule/2026-2027-Serie-A-M-Scores-and-Fixtures |
| `96a0d7f9-8b76-41a9-8626-7958ac3b9b49` | Kaiserslautern | `b6b8b66b-9590-43e9-9f5b-b3f050be1c90` | 1. FC Kaiserslautern | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/33/2026-2027/schedule/2026-2027-2-Bundesliga-Scores-and-Fixtures |
| `314c82b9-97e6-435e-ab0b-9b4eadef6737` | Karlsruher | `5704cbf6-7d16-4845-94da-7f5c8940ee1c` | Karlsruher SC | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/33/2026-2027/schedule/2026-2027-2-Bundesliga-Scores-and-Fixtures |
| `ef213da0-545e-4522-b0f1-0c70f3ff62fe` | Kasımpaşa | `2faf18e7-31b4-423c-b827-3fa31af33d8d` | Kasımpaşa | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `138779cc-812d-4cbc-8e64-bc46f2866649` | Kilmarnock | `0c9d01ae-f4bc-42e5-a0fb-5573ac705f48` | Kilmarnock | 33 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/40/2026-2027/schedule/2026-2027-Scottish-Premiership-Scores-and-Fixtures |
| `e3eb65c6-1d85-4181-90e4-b7ac586cf1ce` | Kocaelispor | `c1242503-ddea-451c-ba97-03e5052e32bf` | Kocaelispor | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/26/schedule/Super-Lig-Scores-and-Fixtures |
| `f8a0b193-3540-439a-aa9e-62dc81857be7` | Konyaspor | `391a18f2-9888-4f93-893b-ea186de930ea` | Konyaspor | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/26/schedule/Super-Lig-Scores-and-Fixtures |
| `299cf9b8-8947-4b20-b005-4dd48e1782f5` | Köln | `c3b5e81d-12c9-4bf6-b032-20af88fd538f` | 1. FC Köln | 34 | 14 | 14 | 0 | 36 | 1 | — | https://fbref.com/en/comps/20/schedule/Bundesliga-Scores-and-Fixtures |
| `75b637b6-dfd0-4faf-b48b-463f144ea289` | Las Palmas | `b8cd6b35-7cba-494a-8861-56419ca4ca96` | UD Las Palmas | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `8f9f180d-2448-4801-a3d7-d3ca8dda01dd` | Las Palmas | `b8cd6b35-7cba-494a-8861-56419ca4ca96` | UD Las Palmas | 42 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/17/2026-2027/schedule/2026-2027-Segunda-Division-Scores-and-Fixtures |
| `0458ea9a-216c-4391-b6ad-63dfffda3487` | Lazio | `e9c0abd2-f392-4a7e-be1a-bad553cf2b98` | Lazio | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `491e4b99-30de-4246-a689-4d7a12536691` | Le Havre | `6b5c9cc7-15c3-4371-99ed-6fed46c19938` | Le Havre AC | 34 | 14 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/13/2026-2027/schedule/2026-2027-Ligue-1-Scores-and-Fixtures |
| `e1d39ee0-0ec7-4fec-9b43-d585978ab411` | Le Havre | `6b5c9cc7-15c3-4371-99ed-6fed46c19938` | Le Havre AC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `11b5fa93-41f8-44f1-949c-b06c5675db3b` | Le Mans | `1c5ec1b8-2000-44a2-a6d2-5494d4f88e32` | Le Mans FC | 34 | 14 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/13/2026-2027/schedule/2026-2027-Ligue-1-Scores-and-Fixtures |
| `10c6b7d2-ed5d-4180-aa05-2056d2b7feb0` | Lecce | `5fa74813-09ab-4424-87a7-c661edc3e855` | US Lecce | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `2f3f4b67-e725-4c55-b3fe-df0f726ba31e` | Lecce | `5fa74813-09ab-4424-87a7-c661edc3e855` | US Lecce | 38 | 16 | 16 | 0 | 40 | 1 | — | https://fbref.com/en/comps/11/2026-2027/schedule/2026-2027-Serie-A-M-Scores-and-Fixtures |
| `f48d77a2-afe8-4908-8e75-01a6f4368616` | Leeds United FC | `98ff3a47-47e4-4d48-b66f-8c202e5df73c` | Leeds United | 38 | 38 | 0 | 0 | 0 | 1 | — | https://api.football-charts.com/api/v1/leagues/premier/results/?season=2025-2026 |
| `ac961233-f9cf-434d-80f6-197273ad6ea4` | Leganes | `eddfcc14-ba17-417e-9be0-b450dcdaf8f5` | CD Leganés | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `c381c839-573d-4adf-9b00-cfa5155f99c7` | Leganés | `eddfcc14-ba17-417e-9be0-b450dcdaf8f5` | CD Leganés | 42 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/17/2026-2027/schedule/2026-2027-Segunda-Division-Scores-and-Fixtures |
| `b743e0f1-90c9-4850-9dd6-d26163fc6ed7` | Lens | `3445a954-f504-46ab-8105-15e68a181fc8` | Lens | 8 | 6 | 6 | 0 | 10 | 2 | — | https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--2026-27-champions-league-all-the-league-phase-fixtures-a/ |
| `6f94a3e6-65c8-44da-bc8c-79cf9aa3bc46` | Levante | `751a64d3-f3c5-4c4b-85b5-61aa4b423729` | Levante UD | 38 | 17 | 17 | 0 | 40 | 1 | — | https://fbref.com/en/comps/12/2026-2027/schedule/2026-2027-La-Liga-Scores-and-Fixtures |
| `f191109d-8e6b-44d9-8f7b-b6d60abf4fe8` | Levante UD | `751a64d3-f3c5-4c4b-85b5-61aa4b423729` | Levante UD | 0 | 0 | 0 | 0 | 0 | 2 | — | — |
| `7441f5e1-0acd-4a69-b8b1-cea1103d1f15` | Lille | `f5313b4c-759a-4329-a050-a553d24b5c4e` | Lille | 8 | 6 | 6 | 0 | 10 | 2 | — | https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--2026-27-champions-league-all-the-league-phase-fixtures-a/ |
| `ee39e224-43fc-4bba-94e3-f442cd22add6` | Lincoln City | `04e495ff-b422-491d-956f-634d267fca35` | Lincoln City | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `7bb9da89-2738-41fc-99e5-0f5368d6d864` | Liverpool FC | `af0f688d-179e-4908-8472-957ff43b10c5` | Liverpool | 60 | 60 | 0 | 0 | 0 | 3 | — | https://api.football-charts.com/api/v1/leagues/premier/results/?season=2025-2026<br>https://github.com/openfootball/champions-league/blob/master/2024-25/cl.txt<br>https://github.com/openfootball/champions-league/blob/master/2025-26/cl.txt |
| `ae29120b-0eb7-4bb7-954a-f5f11c766df2` | Lorient | `984b858b-81fb-44f4-859d-4b51ed321eaf` | FC Lorient | 34 | 14 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/13/2026-2027/schedule/2026-2027-Ligue-1-Scores-and-Fixtures |
| `bc4608f5-7973-45e1-af18-8425df83b777` | Lorient | `984b858b-81fb-44f4-859d-4b51ed321eaf` | FC Lorient | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `c04d8862-0405-40dc-a1f9-5216a1610516` | Lugano | `55f5ca00-6edc-47ad-b004-75270339181b` | FC Lugano | 6 | 6 | 0 | 0 | 0 | 1 | — | https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--202627-conference-league-all-the-league-phase-fixtures-a/ |
| `5be259d4-73c9-46b0-a2e1-c2a3ed9f6e71` | Lyon | `7eddc617-c6be-4ad8-aefa-0195431f80f6` | Lyon | 8 | 6 | 0 | 0 | 0 | 2 | — | https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-league-phase-fixtures-and-results/ |
| `f00cfa63-19ab-472b-95e4-d6100671a3a2` | Magdeburg | `aa4dee82-b0d0-4ef8-9a21-bf91862a2ad7` | 1. FC Magdeburg | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/33/2026-2027/schedule/2026-2027-2-Bundesliga-Scores-and-Fixtures |
| `50664c00-35b3-40e9-a454-0ea5e5dd1609` | Mainz 05 | `5bd83556-fef2-423d-8221-d3f3618a0665` | 1. FSV Mainz 05 | 34 | 14 | 14 | 0 | 36 | 1 | — | https://fbref.com/en/comps/20/schedule/Bundesliga-Scores-and-Fixtures |
| `17eb891c-3a81-4803-87b1-8166171a9b85` | Mallorca | `a9f55248-2325-4fd3-9f71-160d3b0aad41` | Mallorca | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `98c9e921-ec75-46c7-8c46-25d0014a8b1b` | Manchester City FC | `eed5c8f8-2248-4015-ab81-2529044e2f6a` | Manchester City | 58 | 58 | 0 | 0 | 0 | 3 | — | https://api.football-charts.com/api/v1/leagues/premier/results/?season=2025-2026<br>https://github.com/openfootball/champions-league/blob/master/2024-25/cl.txt<br>https://github.com/openfootball/champions-league/blob/master/2025-26/cl.txt |
| `d7136b32-3f3b-4b4e-8412-bacce7820a97` | Manchester United FC | `97387fa5-5397-4447-8132-a16640be7c02` | Manchester United | 38 | 38 | 0 | 0 | 0 | 1 | — | https://api.football-charts.com/api/v1/leagues/premier/results/?season=2025-2026 |
| `06b92a57-4b6f-41f4-91b2-aa3f503bea12` | Mantova | `38977ed9-626a-4c47-9365-3d1e6a658c5d` | Mantova 1911 SSD | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `42d95e3b-88a3-40e8-9237-caa34930a78c` | Mantova | `38977ed9-626a-4c47-9365-3d1e6a658c5d` | Mantova 1911 SSD | 38 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/18/schedule/Serie-B-Scores-and-Fixtures |
| `cf1f0c57-a363-425a-8446-46527251fa6d` | Marseille | `704fc706-8f46-458a-a227-6166b5c6eccc` | Marseille | 8 | 6 | 1 | 0 | 0 | 2 | — | https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-league-phase-fixtures-and-results/ |
| `997307ab-6624-4cd2-bdab-29a087f45944` | Metz | `a8cdad0b-c06e-4826-8210-21e2efa97b4f` | FC Metz | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/60/schedule/Ligue-2-Scores-and-Fixtures |
| `f5f81e1a-dc6c-435e-ac4e-5340f3b1c30b` | Metz | `a8cdad0b-c06e-4826-8210-21e2efa97b4f` | FC Metz | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `0ba4e446-32c0-413e-93ed-d210b78a105e` | Middlesbrough | `67a77244-028a-4e67-b09e-efcb7d4634be` | Middlesbrough FC | 46 | 22 | 22 | 0 | 48 | 1 | — | https://fbref.com/en/comps/10/schedule/Championship-Scores-and-Fixtures |
| `8b320d78-91ab-447a-9540-5300d47a0ad3` | Middlesbrough | `67a77244-028a-4e67-b09e-efcb7d4634be` | Middlesbrough FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `0e0bb3be-5339-4cf5-b07b-a4fcbd86b24a` | Midtjylland | `2c349d93-3c2c-4f5e-a1d2-e4f0e9aaf128` | FC Midtjylland | 6 | 6 | 0 | 0 | 0 | 1 | — | https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--202627-conference-league-all-the-league-phase-fixtures-a/ |
| `189a716c-29d9-4a27-8ab2-44e671668aa2` | Milan | `440e2431-ba2c-4f30-8c4a-643a4ba7c13d` | AC Milan | 8 | 6 | 1 | 0 | 0 | 2 | — | https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-league-phase-fixtures-and-results/ |
| `37c0102f-a0db-424a-aadd-bc07fd039d4e` | Milan | `440e2431-ba2c-4f30-8c4a-643a4ba7c13d` | AC Milan | 38 | 16 | 16 | 0 | 40 | 1 | — | https://fbref.com/en/comps/11/2026-2027/schedule/2026-2027-Serie-A-M-Scores-and-Fixtures |
| `c008ae3a-b6da-48d5-bd67-abb882c99487` | Millwall | `8d870578-0127-4a6a-ab13-20c85d04aea8` | Millwall FC | 46 | 22 | 22 | 0 | 48 | 1 | — | https://fbref.com/en/comps/10/schedule/Championship-Scores-and-Fixtures |
| `e57b28b9-8834-4682-ad55-bff3a2f9acdf` | Millwall | `8d870578-0127-4a6a-ab13-20c85d04aea8` | Millwall FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `018b5184-f240-469e-bfc7-815e48f4b8bc` | Modena | `ac6f57f2-2d29-470b-b2b8-508967b0a8d3` | Modena FC | 38 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/18/schedule/Serie-B-Scores-and-Fixtures |
| `671c7818-e005-458c-af7a-5ed8c97a25f8` | Modena | `ac6f57f2-2d29-470b-b2b8-508967b0a8d3` | Modena FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `3a4c543d-6b66-41b1-9b92-4c2935bd3448` | Monaco | `cea08629-4bda-4106-ad3a-a0302d89f6c3` | AS Monaco FC | 34 | 14 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/13/2026-2027/schedule/2026-2027-Ligue-1-Scores-and-Fixtures |
| `858bbad8-f884-4b44-beac-5dc820017256` | Monaco | `cea08629-4bda-4106-ad3a-a0302d89f6c3` | AS Monaco FC | 6 | 6 | 0 | 0 | 0 | 2 | — | https://www.uefa.com/uefaconferenceleague/news/02a8-2174cb200f25-b94693ddff4e-1000--202627-conference-league-all-the-league-phase-fixtures-a/ |
| `3e838cab-cad3-4397-9ff9-001334652a0e` | Montpellier | `27489d90-a7e7-47a5-8cf0-eed6d840ac5b` | Montpellier | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `3423b210-938e-47c0-967e-5c6f0c04f80e` | Monza | `5791868b-1391-4627-b47e-093ea99766de` | AC Monza | 38 | 16 | 16 | 0 | 40 | 1 | — | https://fbref.com/en/comps/11/2026-2027/schedule/2026-2027-Serie-A-M-Scores-and-Fixtures |
| `e4332c09-f9c4-4046-809d-b5063387cb1e` | Monza | `5791868b-1391-4627-b47e-093ea99766de` | AC Monza | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `ade378fb-ff24-4a9a-8307-77eef79c3b23` | Moreirense | `dda2ca6d-5194-4310-9ca5-19ecc8a4e7fa` | Moreirense FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `d93b45bb-3352-4c04-bd29-ad1a1c10fea0` | Moreirense | `dda2ca6d-5194-4310-9ca5-19ecc8a4e7fa` | Moreirense FC | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/32/schedule/Primeira-Liga-Scores-and-Fixtures |
| `397df0f3-b673-414d-a0a5-643b805525de` | Motherwell | `5597e4e2-f495-468d-82a1-a29f6ff3b332` | Motherwell | 33 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/40/2026-2027/schedule/2026-2027-Scottish-Premiership-Scores-and-Fixtures |
| `c292289d-53e3-4c6c-a44b-f8b4e3524da9` | Málaga | `cdccc2b2-763c-494c-bde8-e3dca4860b7b` | Málaga CF | 38 | 17 | 17 | 0 | 40 | 1 | — | https://fbref.com/en/comps/12/2026-2027/schedule/2026-2027-La-Liga-Scores-and-Fixtures |
| `b7a9c091-b187-4f7d-90e3-da0dc91a704a` | NEC Nijmegen | `e5880e94-371e-4193-bea4-e7617d952ebb` | NEC Nijmegen | 8 | 6 | 1 | 0 | 0 | 2 | — | https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-league-phase-fixtures-and-results/ |
| `784c2b3d-6b09-4b58-a2df-f388eedfb2db` | Nacional | `9f1b953e-cccf-457c-b5c0-4994a7419f30` | CD Nacional | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/32/schedule/Primeira-Liga-Scores-and-Fixtures |
| `e2ab2339-3255-4cde-88de-295f669fa5cc` | Nacional | `9f1b953e-cccf-457c-b5c0-4994a7419f30` | CD Nacional | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `971d6e01-180b-4816-9e15-2fd874cb0268` | Nancy | `9e83be61-2e56-4333-b048-7fe817de5c58` | Nancy | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `148ca65f-26ca-414b-9c32-8962842a8d0b` | Nantes | `33b14d12-0cad-4ff4-bca6-7eca0fea1620` | FC Nantes | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `4a2e8292-f108-4673-a0f9-4c90ac12ad15` | Nantes | `33b14d12-0cad-4ff4-bca6-7eca0fea1620` | FC Nantes | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/60/schedule/Ligue-2-Scores-and-Fixtures |
| `2f99c886-7d95-4174-9c9d-cc2f2f5adf85` | Napoli | `f2c6fcd7-8e63-4410-99af-4307cf353503` | SSC Napoli | 8 | 6 | 6 | 0 | 10 | 2 | — | https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--2026-27-champions-league-all-the-league-phase-fixtures-a/ |
| `c2ce621b-2c01-48a0-b9ff-8bd93d052bd4` | Napoli | `f2c6fcd7-8e63-4410-99af-4307cf353503` | SSC Napoli | 38 | 16 | 16 | 0 | 40 | 1 | — | https://fbref.com/en/comps/11/2026-2027/schedule/2026-2027-Serie-A-M-Scores-and-Fixtures |
| `df8db649-ed85-4a3e-8311-6ef3d5375261` | Neom | `024fd814-a13d-450b-bc57-180796a48cb5` | Neom SC | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/70/schedule/Saudi-Pro-League-Scores-and-Fixtures |
| `4c07696c-017c-48a1-9ad5-2ce61b27c140` | Newcastle United FC | `10b3e425-aa96-4a5d-b074-436429055807` | Newcastle United | 50 | 50 | 0 | 0 | 0 | 2 | — | https://api.football-charts.com/api/v1/leagues/premier/results/?season=2025-2026<br>https://github.com/openfootball/champions-league/blob/master/2025-26/cl.txt |
| `228e2575-8b02-471e-b974-a0488f54ce05` | Nice | `3b8d5373-634b-43d6-87b6-6af7be441335` | Nice | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `db74daf4-3ae7-472c-9dd8-cc0281875e10` | Norwich City | `58ac2098-fd1c-4fb9-9fd5-c5ce471a485d` | Norwich City FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `eb8ae499-66f7-4b6d-9c1a-e16e84031b2e` | Norwich City | `58ac2098-fd1c-4fb9-9fd5-c5ce471a485d` | Norwich City FC | 46 | 22 | 22 | 0 | 48 | 1 | — | https://fbref.com/en/comps/10/schedule/Championship-Scores-and-Fixtures |
| `7910d9ad-4641-47f0-ba88-fc3832dbfab6` | Nottingham Forest FC | `d2683e4f-aa90-4184-b2ff-db1ffbf73bbe` | Nottingham Forest | 38 | 38 | 0 | 0 | 0 | 1 | — | https://api.football-charts.com/api/v1/leagues/premier/results/?season=2025-2026 |
| `4f76736e-e5e6-4ae7-a86e-2848ee94a18c` | Nürnberg | `498595e9-2b47-4f3c-8d7a-146fc03c0577` | 1. FC Nürnberg | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/33/2026-2027/schedule/2026-2027-2-Bundesliga-Scores-and-Fixtures |
| `b7382c04-57b1-45b8-a3a2-11a55cd2a054` | Osasuna | `0764338c-cb48-400b-af2b-f2997b5f643c` | Osasuna | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `32643888-aa83-484c-b265-eed4539823b0` | Oviedo | `af9642b9-e4b6-4d60-aceb-1886e5364a10` | Oviedo | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `1da3fb04-5141-43d6-aac6-9d83b54cd1f8` | PSV | `a3e3032c-d12b-4ece-b498-b379d7d97e9a` | PSV | 34 | 17 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/23/schedule/Eredivisie-Scores-and-Fixtures |
| `8100ea48-ac85-4932-9051-c5e9093bd257` | Paderborn 07 | `c1cd470d-5bc8-4222-8876-aafc7fc0a6ac` | SC Paderborn 07 | 34 | 14 | 14 | 0 | 36 | 1 | — | https://fbref.com/en/comps/20/schedule/Bundesliga-Scores-and-Fixtures |
| `025e9337-0d98-4d78-904c-fda9444720ee` | Padova | `d31f79b2-7367-4777-a4a9-8167a497ced5` | Calcio Padova | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `ecc707cd-f26c-4ec8-b604-33259ef391a6` | Padova | `d31f79b2-7367-4777-a4a9-8167a497ced5` | Calcio Padova | 38 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/18/schedule/Serie-B-Scores-and-Fixtures |
| `6a6c4fc2-7aaa-4cc0-8ff2-930564336fe2` | Palermo | `be074203-3b82-44b6-add0-4c0e549bc3c5` | Palermo FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `d3eadc74-1894-4e93-bad7-2c3849946f9c` | Palermo | `be074203-3b82-44b6-add0-4c0e549bc3c5` | Palermo FC | 38 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/18/schedule/Serie-B-Scores-and-Fixtures |
| `3794bd68-80b1-4fb8-b6fe-f0ad1ae49771` | Paris FC | `66f763a3-9f05-4d13-9cd6-aae7f8bed572` | Paris FC | 34 | 14 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/13/2026-2027/schedule/2026-2027-Ligue-1-Scores-and-Fixtures |
| `df00107e-7012-4ba3-b186-9cfca33d7b19` | Paris Saint Germain | `852dbbf3-08a5-4274-a0dc-d488f8689e3f` | Paris Saint-Germain FC | 8 | 6 | 6 | 0 | 10 | 1 | — | https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--2026-27-champions-league-all-the-league-phase-fixtures-a/ |
| `534260b2-bdad-41db-97b8-c801a7dbfb31` | Paris Saint-Germain | `852dbbf3-08a5-4274-a0dc-d488f8689e3f` | Paris Saint-Germain FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `8ea481b5-1f81-4f3b-afe2-fad9137d262c` | Parma | `bf44246d-3e61-498b-b529-eeb1f24d941e` | Parma Calcio 1913 | 38 | 16 | 16 | 0 | 40 | 1 | — | https://fbref.com/en/comps/11/2026-2027/schedule/2026-2027-Serie-A-M-Scores-and-Fixtures |
| `bfe7c92c-bb4d-4f86-807e-96ec91fa0b7a` | Parma | `bf44246d-3e61-498b-b529-eeb1f24d941e` | Parma Calcio 1913 | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `ed4c6a93-7df9-4205-9545-dba503929fd6` | Pau | `dd1f6bc4-1a47-4a82-8c6c-bbcbd678c0d4` | Pau FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `d21c9713-2b0b-42cc-8789-5d5a214f389c` | Pau FC | `dd1f6bc4-1a47-4a82-8c6c-bbcbd678c0d4` | Pau FC | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/60/schedule/Ligue-2-Scores-and-Fixtures |
| `ba327220-3859-46a4-9de7-01f09d225cb1` | Pisa | `ef961805-c325-4271-9779-ae1caa9599da` | AC Pisa 1909 | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `ff1a43a1-b470-4139-9c6a-adfc93b61792` | Pisa | `ef961805-c325-4271-9779-ae1caa9599da` | AC Pisa 1909 | 38 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/18/schedule/Serie-B-Scores-and-Fixtures |
| `af80f44a-9bd1-4244-9913-39ea257c73e3` | Porto | `33f7e9fe-1e88-40d3-8327-4f7cf6f9b320` | FC Porto | 34 | 14 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/32/schedule/Primeira-Liga-Scores-and-Fixtures |
| `0a18921f-eccb-452f-933e-40d31955899d` | Portsmouth | `76c934ba-c7e4-441e-b2ad-1314ba098b9f` | Portsmouth FC | 46 | 22 | 22 | 0 | 48 | 1 | — | https://fbref.com/en/comps/10/schedule/Championship-Scores-and-Fixtures |
| `a48df61d-2c00-4ffe-9f38-84d2d723b343` | Portsmouth | `76c934ba-c7e4-441e-b2ad-1314ba098b9f` | Portsmouth FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `2d431e5f-b6f4-412e-be7d-0e0e6a6523b2` | Preston North End | `787df19f-dd68-4e3c-9f5c-1b200241265d` | Preston North End FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `d27dfc11-7c89-4526-b808-0e06c65f6c47` | Queens Park Rangers | `4dd2ba89-0382-4020-a223-90dae8dbe1de` | Queens Park Rangers FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `2615e964-03d8-42c9-99d3-509e2bd2aee4` | RB Leipzig | `e9b5bcbf-3b68-4700-abe8-1d5946ff1ed8` | RB Leipzig | 0 | 0 | 0 | 0 | 0 | 2 | — | — |
| `56a180bf-1dcf-4bfa-8e7e-5dd2f064c9c6` | RB Leipzig | `e9b5bcbf-3b68-4700-abe8-1d5946ff1ed8` | RB Leipzig | 34 | 14 | 14 | 0 | 36 | 1 | — | https://fbref.com/en/comps/20/schedule/Bundesliga-Scores-and-Fixtures |
| `2a06781a-3b1e-4428-997f-d121d03cd09f` | RC Celta | `c2b7c2d1-47ba-4918-b50f-ee6d1a7c6244` | RC Celta de Vigo | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `503d2aa7-033c-4558-8155-98103d04b7c4` | RCD Espanyol | `bade7f73-5260-4142-9f1e-9bb82cd9fb87` | RCD Espanyol de Barcelona | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `d1a2d177-c60f-4a1b-8a8d-8b2be840d1d7` | RCD Mallorca | `03271085-9f72-4564-8d2a-05553c125cd0` | RCD Mallorca | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `bf8d6025-2b9d-4179-aacf-e08926a8c685` | Rangers | `b764ed0a-b71e-430c-9e23-f04643d925db` | Rangers | 33 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/40/2026-2027/schedule/2026-2027-Scottish-Premiership-Scores-and-Fixtures |
| `18dd2b56-66df-4b35-90b7-84deec822907` | Rayo Vallecano | `4fc63b2e-18ed-4ce8-8176-4048decaa613` | Rayo Vallecano de Madrid | 0 | 0 | 0 | 0 | 0 | 2 | — | — |
| `deb8114f-786e-47c4-a8d6-08498197fbf3` | Rayo Vallecano | `4fc63b2e-18ed-4ce8-8176-4048decaa613` | Rayo Vallecano de Madrid | 38 | 17 | 17 | 0 | 40 | 1 | — | https://fbref.com/en/comps/12/2026-2027/schedule/2026-2027-La-Liga-Scores-and-Fixtures |
| `4672a3d6-a21d-4e28-9334-e8a5dccde30a` | Real Betis | `56bd7971-0096-4c5a-8462-5f3bd5a61ce1` | Real Betis Balompié | 23 | 21 | 6 | 0 | 10 | 3 | — | https://github.com/openfootball/champions-league/blob/master/2024-25/conf.txt<br>https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--2026-27-champions-league-all-the-league-phase-fixtures-a/ |
| `9ea77bd8-dbde-492f-9e7d-c1579a4188e0` | Real Betis | `56bd7971-0096-4c5a-8462-5f3bd5a61ce1` | Real Betis Balompié | 0 | 0 | 0 | 0 | 0 | 2 | — | — |
| `fab88987-b92c-476c-8cf0-44c8fa9ac78f` | Real Betis | `56bd7971-0096-4c5a-8462-5f3bd5a61ce1` | Real Betis Balompié | 38 | 16 | 16 | 0 | 40 | 1 | — | https://fbref.com/en/comps/12/2026-2027/schedule/2026-2027-La-Liga-Scores-and-Fixtures |
| `4ffd7b83-21ec-4e0a-b40e-c04c89efe567` | Real Madrid | `80cf81ec-5a24-4093-845f-2e32567893a3` | Real Madrid CF | 38 | 18 | 18 | 0 | 40 | 1 | — | https://fbref.com/en/comps/12/2026-2027/schedule/2026-2027-La-Liga-Scores-and-Fixtures |
| `cc558084-77f7-4c1e-93f0-02831a0c4b33` | Real Madrid | `80cf81ec-5a24-4093-845f-2e32567893a3` | Real Madrid CF | 8 | 6 | 6 | 0 | 10 | 2 | — | https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--2026-27-champions-league-all-the-league-phase-fixtures-a/ |
| `5be004ed-34f1-4672-b646-d1b80214691d` | Real Madrid C.F. | `80cf81ec-5a24-4093-845f-2e32567893a3` | Real Madrid CF | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `7a8bad36-53f6-4b6a-88de-4533eee3771c` | Real Oviedo | `06813a4d-04e5-47f8-8d62-373d06b9b9bd` | Real Oviedo | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `6a1b962e-a623-4f09-bb6b-9f3258a4e924` | Real Sociedad | `5e417978-26a3-41de-9c7c-a5e2ecae9e5f` | Real Sociedad de Fútbol | 0 | 0 | 0 | 0 | 0 | 2 | — | — |
| `bb358b06-2991-41f8-9022-a74330aa8894` | Real Sociedad | `5e417978-26a3-41de-9c7c-a5e2ecae9e5f` | Real Sociedad de Fútbol | 20 | 18 | 1 | 0 | 0 | 3 | — | https://github.com/openfootball/champions-league/blob/master/2024-25/el.txt<br>https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-league-phase-fixtures-and-results/ |
| `fabcb301-dead-42f9-93e9-d12850519183` | Real Sociedad | `5e417978-26a3-41de-9c7c-a5e2ecae9e5f` | Real Sociedad de Fútbol | 38 | 18 | 18 | 0 | 40 | 1 | — | https://fbref.com/en/comps/12/2026-2027/schedule/2026-2027-La-Liga-Scores-and-Fixtures |
| `bfc8012f-6ef1-4978-b115-201fe88c5cfe` | Real Sociedad B | `9c9b70b0-aa7f-4c3e-9fea-af248a9613e6` | Real Sociedad B | 42 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/17/2026-2027/schedule/2026-2027-Segunda-Division-Scores-and-Fixtures |
| `781539ce-a50e-492f-ae2e-eb7769892202` | Red Star | `f2a3f4b2-ae44-4299-aec9-708ef1f56f2c` | Red Star FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `8b2b3d6b-ac8b-4172-a75c-e92065ad01ca` | Red Star | `f2a3f4b2-ae44-4299-aec9-708ef1f56f2c` | Red Star FC | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/60/schedule/Ligue-2-Scores-and-Fixtures |
| `d04783a4-d73c-4abb-a71c-12005405fd4f` | Reims | `b1fac92c-2abc-44e5-a774-956616f63f4f` | Reims | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `0a1be57a-9573-4a59-a68f-92dc3e852ea3` | Rennes | `2c542069-7910-44e5-83c4-a9ffd9bfcede` | Rennes | 8 | 6 | 1 | 0 | 0 | 2 | — | https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-league-phase-fixtures-and-results/ |
| `0ca60947-9252-43ef-b354-1c9e55eda5f6` | Rio Ave | `42634386-1ea0-4974-8ec9-da539abaef8c` | Rio Ave FC | 34 | 14 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/32/schedule/Primeira-Liga-Scores-and-Fixtures |
| `a2f0b55e-03b9-47b7-8c59-a6e479bba444` | Rio Ave | `42634386-1ea0-4974-8ec9-da539abaef8c` | Rio Ave FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `6fc03b6d-a26c-4453-b64f-fede86d7ff49` | Rodez AF | `2174df3d-93b7-4720-8131-3cbe6ed10390` | Rodez AF | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/60/schedule/Ligue-2-Scores-and-Fixtures |
| `2058f714-d43c-4c16-8b30-cb81521a6862` | Roma | `c45dc372-3302-4a6e-9720-ac9a834e24ce` | AS Roma | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `857871bd-8c15-46fa-b5ac-fd4cf17eb923` | Roma | `c45dc372-3302-4a6e-9720-ac9a834e24ce` | AS Roma | 38 | 16 | 16 | 0 | 40 | 1 | — | https://fbref.com/en/comps/11/2026-2027/schedule/2026-2027-Serie-A-M-Scores-and-Fixtures |
| `18176dae-1d28-4f29-a590-3fa55e31a826` | SC Braga | `b8378f59-dcf1-4a7c-8560-6932fbeac44e` | Braga | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `55f71e03-2505-425b-a9c6-af3ea3bd1517` | SC Freiburg | `dfbc508e-670f-4bc9-b60b-16ea838064f4` | SC Freiburg | 0 | 0 | 0 | 0 | 0 | 2 | — | — |
| `5daf052c-6f08-4d6d-8291-ddc8dad99055` | SK Slavia Praha | `bacadc51-fb57-4209-8417-ab59657bc181` | Slavia Praha | 8 | 8 | 0 | 0 | 0 | 1 | — | https://github.com/openfootball/champions-league/blob/master/2025-26/cl.txt |
| `4265e9f2-7f8b-48d5-a8bd-3ab6380bffe2` | SV Elversberg | `60065b1c-c80b-4b12-974d-0192df5bc7ed` | SV 07 Elversberg | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `1bdec30c-9b0a-4ef6-816f-0558f45a02a2` | Sabadell | `3b1aab64-4664-46b0-be23-b79287ef1802` | Sabadell | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `0a16ebe1-ef11-45d0-b784-23d7e400f55a` | Saint-Étienne | `826e8525-8d11-46fd-9296-48b04e8a6139` | AS Saint-Étienne | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/60/schedule/Ligue-2-Scores-and-Fixtures |
| `c952c0a6-1f65-478a-86fc-ca2945ac4e0a` | Saint-Étienne | `826e8525-8d11-46fd-9296-48b04e8a6139` | AS Saint-Étienne | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `80e149aa-a84f-4ec5-ad8c-ab4c904a7f66` | Sampdoria | `145df2ab-4f3b-42ec-acd4-81fa56f81b49` | Sampdoria | 38 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/18/schedule/Serie-B-Scores-and-Fixtures |
| `8c85fb8b-690f-48ea-817a-b2365a4db205` | Samsunspor | `ab8c6301-3162-40bf-9b42-98507c171c2b` | Samsunspor | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/26/schedule/Super-Lig-Scores-and-Fixtures |
| `48faf31c-fa96-4bba-a7c7-d22e2273f68a` | Santa Clara | `717b90aa-d0ad-4896-b4c1-d566511dfbe0` | CD Santa Clara | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `df39c6ad-8017-42f8-a5ad-14a84f564186` | Santa Clara | `717b90aa-d0ad-4896-b4c1-d566511dfbe0` | CD Santa Clara | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/32/schedule/Primeira-Liga-Scores-and-Fixtures |
| `e1bafcea-721c-42d9-a0e1-0b63cfe5d24f` | Sassuolo | `716f7276-152e-4a43-980a-35149d2fbec5` | US Sassuolo Calcio | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `e8a722cb-933d-4dc2-b482-bb7008abcbc2` | Sassuolo | `716f7276-152e-4a43-980a-35149d2fbec5` | US Sassuolo Calcio | 38 | 16 | 16 | 0 | 40 | 1 | — | https://fbref.com/en/comps/11/2026-2027/schedule/2026-2027-Serie-A-M-Scores-and-Fixtures |
| `76cdd3a4-a266-4ef4-843e-292a90713217` | Schalke 04 | `b9a6ac09-ba76-45eb-96da-d8529c476cdb` | FC Schalke 04 | 34 | 14 | 14 | 0 | 36 | 1 | — | https://fbref.com/en/comps/20/schedule/Bundesliga-Scores-and-Fixtures |
| `2794e3c0-bdc7-4db8-bf58-5085ec19c7e3` | Sevilla | `641b769a-e077-4dae-921d-efb9ddafbee1` | Sevilla FC | 38 | 17 | 17 | 0 | 40 | 1 | — | https://fbref.com/en/comps/12/2026-2027/schedule/2026-2027-La-Liga-Scores-and-Fixtures |
| `55f2b8ec-7ac6-4059-9966-98cc48b33a03` | Sevilla | `641b769a-e077-4dae-921d-efb9ddafbee1` | Sevilla FC | 0 | 0 | 0 | 0 | 0 | 2 | — | — |
| `bd812036-a3d6-43d4-94c0-44e80d4570ad` | Sheffield United | `600f5e81-75e7-4d9c-a4fe-c3095abb06fb` | Sheffield United FC | 46 | 22 | 22 | 0 | 48 | 1 | — | https://fbref.com/en/comps/10/schedule/Championship-Scores-and-Fixtures |
| `c921ec3c-f549-4318-9eb3-d59bef83abdb` | Sheffield United | `600f5e81-75e7-4d9c-a4fe-c3095abb06fb` | Sheffield United FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `17ab71f3-2fa8-45dd-8d38-d275c6a7f833` | Sochaux | `206ae262-4338-47c5-85e3-147a814c27c4` | Sochaux | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `772b852d-6f4e-40db-84e2-864ae28f7691` | Southampton | `6ca001d5-f7ff-413c-a5aa-b81108480bd0` | Southampton FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `f648c1ee-a3a2-442e-9864-e8485fe21fbd` | Southampton | `6ca001d5-f7ff-413c-a5aa-b81108480bd0` | Southampton FC | 46 | 22 | 22 | 0 | 48 | 1 | — | https://fbref.com/en/comps/10/schedule/Championship-Scores-and-Fixtures |
| `2d043c94-f82f-41be-bcd2-5ccac0ce5ba1` | Sparta Praha | `28cdb1e4-8b09-449d-993a-53153b1bf075` | AC Sparta Praha | 8 | 6 | 1 | 0 | 0 | 1 | — | https://www.uefa.com/uefaeuropaleague/news/02a8-2174cafa5bb6-82bbc20c9b92-1000--2026-27-europa-league-all-league-phase-fixtures-and-results/ |
| `c2daac63-1193-4180-bd1b-b8118142fc0f` | Sporting CP | `6d71e793-9541-4e94-a8da-9fb19f4c885d` | Sporting CP | 8 | 6 | 6 | 0 | 10 | 2 | — | https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--2026-27-champions-league-all-the-league-phase-fixtures-a/ |
| `72f53056-762c-4690-bc86-2e3209bf6a5f` | Sporting Gijon | `003c289a-524b-436c-ac8d-8e6b7b7f84fc` | Sporting Gijón | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `710659a5-81ca-44e0-8e54-bd337cd4086a` | Sporting Gijón | `003c289a-524b-436c-ac8d-8e6b7b7f84fc` | Sporting Gijón | 42 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/17/2026-2027/schedule/2026-2027-Segunda-Division-Scores-and-Fixtures |
| `e62d93e4-9ed5-4fa1-b0d3-bcb7e6a03a3d` | St Johnstone | `4e637933-2912-46ae-bd40-bb2c2677bbe3` | St Johnstone | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `0ae1be25-a61e-4ba5-ade6-4f08b44f784d` | St Mirren | `e68fe009-696d-42ff-94d3-73b0656c5316` | St. Mirren | 33 | 19 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/40/2026-2027/schedule/2026-2027-Scottish-Premiership-Scores-and-Fixtures |
| `7e3967d8-d975-4b48-a14e-b9bf0c509d98` | St Mirren | `e68fe009-696d-42ff-94d3-73b0656c5316` | St. Mirren | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `fc42a576-9889-4c10-98dc-2b97b5ceca78` | St Pauli | `2c7a0d89-cb8c-4994-acd9-5c2463db9da2` | FC St. Pauli 1910 | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/33/2026-2027/schedule/2026-2027-2-Bundesliga-Scores-and-Fixtures |
| `d5476266-87c5-4997-b307-c34a47bb2ce0` | St. Pauli | `2c7a0d89-cb8c-4994-acd9-5c2463db9da2` | FC St. Pauli 1910 | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `4fb60fa0-9b1a-4128-8dc8-b375c3c254f0` | Stoke City | `ded1d9ed-bc9d-48ab-8dfd-eb7ef9565a1c` | Stoke City FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `5b00e773-4df6-4a9e-8b45-c3e1be145d08` | Stoke City | `ded1d9ed-bc9d-48ab-8dfd-eb7ef9565a1c` | Stoke City FC | 46 | 22 | 22 | 0 | 48 | 1 | — | https://fbref.com/en/comps/10/schedule/Championship-Scores-and-Fixtures |
| `07b5e49e-cd39-4aa5-9cd8-4ef9170840ae` | Strasbourg | `95bb13b0-32b9-4c5b-ab59-b5e273e8d19b` | Strasbourg | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `5820f5e1-e873-412f-9d61-00f35e48e7e0` | Stuttgart | `21d5da28-72b7-4571-933d-a1bd0d909fd2` | VfB Stuttgart | 34 | 14 | 14 | 0 | 36 | 1 | — | https://fbref.com/en/comps/20/schedule/Bundesliga-Scores-and-Fixtures |
| `bf3eaa2f-c7fa-4934-8823-50210d3193da` | Sunderland AFC | `8213ae8b-2387-44c3-8b01-d74219aab09d` | Sunderland | 38 | 38 | 0 | 0 | 0 | 1 | — | https://api.football-charts.com/api/v1/leagues/premier/results/?season=2025-2026 |
| `1b9ccf1f-24d2-4830-b17c-90df7ca0b1a2` | Swansea City | `637ef8b7-7de1-44a0-9e7d-b3568b3267bd` | Swansea City AFC | 46 | 22 | 22 | 0 | 48 | 1 | — | https://fbref.com/en/comps/10/schedule/Championship-Scores-and-Fixtures |
| `7fab9e60-80cb-47c2-9b00-75bdd28756ed` | Swansea City | `637ef8b7-7de1-44a0-9e7d-b3568b3267bd` | Swansea City AFC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `88db89da-8434-498a-a731-693a02ae8ff8` | Südtirol | `cea3ba1e-ddd2-41d3-9cfc-e4777b8a2eeb` | FC Südtirol | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `77b93842-cf4b-44c7-b357-4998bb846289` | TSG 1899 Hoffenheim | `a8872f87-8895-4a6e-bc99-1454753ab8a3` | TSG 1899 Hoffenheim | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `1504cc59-5b07-4329-8245-0dd422e5cb6e` | Telstar | `f2700f62-36e1-4bf4-903f-c1a50a8891b2` | Telstar 1963 | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `c3f3f5c3-2304-4daf-a003-92cfc934073f` | Telstar | `f2700f62-36e1-4bf4-903f-c1a50a8891b2` | Telstar 1963 | 34 | 17 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/23/schedule/Eredivisie-Scores-and-Fixtures |
| `10baf025-b2cc-44cf-9573-6a04cfcd4e70` | Tenerife | `8f1b5bd7-a122-40f9-a21e-9ae1d235ee17` | Tenerife | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `a198d22e-c628-436e-9f7f-18fcbe18a409` | Torino | `a49707dc-4a25-4580-9775-d9405a7ec5e7` | Torino FC | 38 | 16 | 16 | 0 | 40 | 1 | — | https://fbref.com/en/comps/11/2026-2027/schedule/2026-2027-Serie-A-M-Scores-and-Fixtures |
| `cb70e694-aac4-408a-b591-4673b65c050b` | Torino | `a49707dc-4a25-4580-9775-d9405a7ec5e7` | Torino FC | 0 | 0 | 0 | 0 | 0 | 2 | — | — |
| `7c073430-db56-461c-94f4-1133b7cc098c` | Tottenham Hotspur FC | `ed85fd9f-db1e-4406-b6dd-beb5452c9654` | Tottenham Hotspur | 48 | 48 | 0 | 0 | 0 | 2 | — | https://api.football-charts.com/api/v1/leagues/premier/results/?season=2025-2026<br>https://github.com/openfootball/champions-league/blob/master/2025-26/cl.txt |
| `84435cea-acf6-47af-82e6-8eab7f299676` | Toulouse | `bfffcb9e-90bc-4590-9bc8-2fe7d74d1bf4` | Toulouse FC | 34 | 14 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/13/2026-2027/schedule/2026-2027-Ligue-1-Scores-and-Fixtures |
| `a8279fa3-c48e-4c77-97d3-d1bb31a017be` | Toulouse | `bfffcb9e-90bc-4590-9bc8-2fe7d74d1bf4` | Toulouse FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `7ea21085-1b0c-4b00-a55a-64842dfcf340` | Trabzonspor | `290a80fe-3955-420a-b213-23d2b1d61007` | Trabzonspor | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/26/schedule/Super-Lig-Scores-and-Fixtures |
| `a4d00b3c-1e98-4c90-a031-f59acd9280e1` | Troyes | `3bd7260c-1ade-41d5-8fd9-1d3c86b9fb8b` | Troyes | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `4f36d9eb-b60a-4b40-9a74-8481045bfd26` | Twente | `8338ec01-39e8-4258-b0da-ef6b72ab8338` | FC Twente '65 | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/23/schedule/Eredivisie-Scores-and-Fixtures |
| `8eb4275e-f310-4f83-8b6d-dd6ca4574ae5` | Twente | `8338ec01-39e8-4258-b0da-ef6b72ab8338` | FC Twente '65 | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `8de2fe17-1b02-495a-9fff-ff1c5a8ae656` | US Boulogne | `770881e6-e174-450b-848c-fd5e5d26016a` | US Boulogne | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/60/schedule/Ligue-2-Scores-and-Fixtures |
| `c893acb7-f2d0-4a2a-90ae-747ef0d5adab` | USL Dunkerque | `3f15ea4d-1112-44a3-b9a6-1d45fd5fe6d4` | USL Dunkerque | 34 | 15 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/60/schedule/Ligue-2-Scores-and-Fixtures |
| `068e4d68-6e9e-4e40-94dc-bb1c55aabc1f` | Udinese | `caa9f67c-98e5-4cec-a747-3a3874fda97a` | Udinese Calcio | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `3a9a2a73-7abb-499c-9a03-ea7eab594a68` | Udinese | `caa9f67c-98e5-4cec-a747-3a3874fda97a` | Udinese Calcio | 38 | 16 | 16 | 0 | 40 | 1 | — | https://fbref.com/en/comps/11/2026-2027/schedule/2026-2027-Serie-A-M-Scores-and-Fixtures |
| `7d736dd7-c673-4f81-b415-405a43962259` | Union Berlin | `51a0ff64-3522-404d-8615-50d3386b10b5` | 1. FC Union Berlin | 0 | 0 | 0 | 0 | 0 | 2 | — | — |
| `a1662785-0f85-404b-852d-c33f4305151a` | Union Berlin | `51a0ff64-3522-404d-8615-50d3386b10b5` | 1. FC Union Berlin | 34 | 14 | 14 | 0 | 36 | 1 | — | https://fbref.com/en/comps/20/schedule/Bundesliga-Scores-and-Fixtures |
| `60bd95c9-3a71-4c7c-ba9a-ba2e42137d04` | Utrecht | `b3f11cdc-d79f-44ac-aebe-6f976ccfdff1` | FC Utrecht | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `873a1fc3-2055-4fe6-ae6e-b326a2519f35` | Utrecht | `b3f11cdc-d79f-44ac-aebe-6f976ccfdff1` | FC Utrecht | 34 | 17 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/23/schedule/Eredivisie-Scores-and-Fixtures |
| `a7bd2822-c506-45af-8a79-219a6dfbfa75` | Valencia | `fcf81504-523b-4a6f-9589-07393c1b3a87` | Valencia CF | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `de350c51-5696-4f7f-b95c-fa1969fa643c` | Valencia | `fcf81504-523b-4a6f-9589-07393c1b3a87` | Valencia CF | 38 | 17 | 17 | 0 | 40 | 1 | — | https://fbref.com/en/comps/12/2026-2027/schedule/2026-2027-La-Liga-Scores-and-Fixtures |
| `75717694-c6c4-4ca7-b8ff-05c2b9814c56` | Valencia CF | `fcf81504-523b-4a6f-9589-07393c1b3a87` | Valencia CF | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `18af4ec9-3b4e-43dc-9d0b-7cd30c656213` | Valladolid | `ca962ba8-24d3-47a8-875f-11214649d8db` | Valladolid | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `9df88282-1aeb-4838-806d-158d7c4549db` | Venezia | `b54e14be-74d6-4416-b3d0-e46c6fa48597` | Venezia FC | 38 | 16 | 16 | 0 | 40 | 1 | — | https://fbref.com/en/comps/11/2026-2027/schedule/2026-2027-Serie-A-M-Scores-and-Fixtures |
| `a17b09a1-f3e8-4c3e-9159-5c603c0e8648` | Venezia | `b54e14be-74d6-4416-b3d0-e46c6fa48597` | Venezia FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `58fb45d3-55fe-4167-9195-74a549cd6ee1` | VfB Stuttgart | `21d5da28-72b7-4571-933d-a1bd0d909fd2` | VfB Stuttgart | 0 | 0 | 0 | 0 | 0 | 2 | — | — |
| `f1bf268e-4c74-4313-90cd-e001e5a8ff5f` | VfL Bochum 1848 | `9a4d4298-b2fd-4b82-acaa-6a545170d976` | VfL Bochum | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `5d3add5f-f43f-4dfc-aedd-9031582d678e` | VfL Osnabrück | `c95c3b42-5b5f-47ab-aacd-a8aa7faab089` | Osnabrück | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `1bb022ea-daaf-415c-8b34-03f3d0359cc2` | Villarreal | `2c08dc95-f77d-43e4-89de-4e71291da00f` | Villarreal CF | 8 | 6 | 6 | 0 | 10 | 3 | — | https://www.uefa.com/uefachampionsleague/news/02a8-2174c9e9019d-f909a77bd77a-1000--2026-27-champions-league-all-the-league-phase-fixtures-a/ |
| `e41ab197-7859-4bc2-9e64-a3047a6d8666` | Villarreal | `2c08dc95-f77d-43e4-89de-4e71291da00f` | Villarreal CF | 38 | 17 | 17 | 0 | 40 | 1 | — | https://fbref.com/en/comps/12/2026-2027/schedule/2026-2027-La-Liga-Scores-and-Fixtures |
| `0f0cde6f-a659-4950-9382-362159a6e902` | Virtus Entella | `92c9ad92-3d43-41d0-8088-e9e00fc5b3c3` | Virtus Entella | 38 | 18 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/18/schedule/Serie-B-Scores-and-Fixtures |
| `26eeddd5-b0f7-4078-aafe-0c95c3cb60d7` | Watford | `55a4a56f-d613-4d00-89f8-2a8e4d5b67aa` | Watford FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `4ecb6933-48d4-4a4c-8d35-2d7626cda937` | Watford | `55a4a56f-d613-4d00-89f8-2a8e4d5b67aa` | Watford FC | 46 | 22 | 22 | 0 | 48 | 1 | — | https://fbref.com/en/comps/10/schedule/Championship-Scores-and-Fixtures |
| `1b0012a7-94d0-41e1-8ceb-e4acbae26ac6` | Werder Bremen | `b4f607b2-b091-499a-b029-6087b1c4880e` | SV Werder Bremen | 34 | 14 | 14 | 0 | 36 | 1 | — | https://fbref.com/en/comps/20/schedule/Bundesliga-Scores-and-Fixtures |
| `90c5ce29-4a6f-42a2-a8ef-a8942ed4a2da` | Werder Bremen | `b4f607b2-b091-499a-b029-6087b1c4880e` | SV Werder Bremen | 0 | 0 | 0 | 0 | 0 | 2 | — | — |
| `701c80d9-76cf-46ec-bdb1-d8fc480ed5e9` | West Bromwich Albion | `676068c8-c4e6-4ea9-887c-25840fbbed7e` | West Bromwich Albion FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `728f0164-78af-407c-b0bd-4c5524059844` | West Ham United | `9c181ef4-c8e8-4856-9e22-f91810645a4e` | West Ham United FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `4be44ff5-70d3-47bb-8cd6-7545c65161c9` | Willem II | `fc2fb3ce-f78b-41b1-bb2e-dd91803c64e4` | Willem II | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `6898619d-551d-4754-b52b-a7cb8772706c` | Wolfsburg | `b72d7e4a-6375-4d47-ae58-5a47d2127aff` | VfL Wolfsburg | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `a778ff31-bb0b-4916-96ad-f659a5ec7a21` | Wolfsburg | `b72d7e4a-6375-4d47-ae58-5a47d2127aff` | VfL Wolfsburg | 34 | 16 | 0 | 0 | 0 | 1 | — | https://fbref.com/en/comps/33/2026-2027/schedule/2026-2027-2-Bundesliga-Scores-and-Fixtures |
| `31a026a4-2736-4e95-948d-7960b5df3ee7` | Wolverhampton Wanderers | `963fc449-576a-42bd-b800-704cc9e1a35e` | Wolverhampton Wanderers FC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `a9a1aef2-ecc9-4426-9300-c4f7173e6eee` | Wrexham | `814131cf-71bb-44c1-a043-6b3f35ef023f` | Wrexham AFC | 0 | 0 | 0 | 0 | 0 | 1 | — | — |
| `d2b665a5-0be3-4306-bf6b-89b2a59ca01c` | Wrexham | `814131cf-71bb-44c1-a043-6b3f35ef023f` | Wrexham AFC | 46 | 22 | 22 | 0 | 48 | 1 | — | https://fbref.com/en/comps/10/schedule/Championship-Scores-and-Fixtures |

## Safety conclusion

1. The existing 412 mappings are already present in the database; this audit did not create them.
2. No additional team merges are recommended until the map's evidence/approval trail is repaired.
3. Do not delete old team rows: 230 still have fixture references and all 412 have membership references.
4. Before broader app use, expose canonical team IDs consistently in the prediction-facing team-statistics, player-statistics, tactical, standings and availability views, or ensure the application canonicalizes IDs itself.
