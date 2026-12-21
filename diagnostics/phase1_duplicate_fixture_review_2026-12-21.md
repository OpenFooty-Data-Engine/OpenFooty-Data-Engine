# Phase 1 — Duplicate fixture review manifest

**Database:** `openfooty`  
**Neon branch:** `rebuild-schema-dev` (`br-polished-block-biwg82yd`)  
**Audit date:** 2026-12-21  
**Status:** Read-only audit. No fixture rows were deleted or merged.

## Summary

- Duplicate groups after applying the existing team identity map: **42**
- Fixture rows in those groups: **86**
- Excess rows requiring reconciliation: **44**
- Competition-season: **Scottish Premiership 2025–26 only**
- All rows in the duplicate groups have the same home/away canonical teams and exact current kickoff.
- All fixture records have one accepted result row; no team-stat, player-stat or tactical rows were found in these records.
- The records generally have one schedule observation. The row with a source external ID is suggested as a survivor candidate, but that is not an approval to delete or merge the others.
- The provider round labels often differ substantially (e.g. "League match 30" vs "League match 213") even though the match and kickoff are identical. Migration 018 now prevents those provider-specific league round labels from creating new fixture identity conflicts.

## Required safety conditions

Before any physical deletion:
1. Confirm the survivor fixture ID and all losing fixture IDs.
2. Move or reconcile result, schedule, external-ID, evidence, canonical-key and ingestion references.
3. Preserve both original source observations and all evidence records.
4. Ensure exactly one accepted result remains for the survivor.
5. Confirm no app-facing or downstream foreign-key references are orphaned.
6. Obtain explicit approval for the exact fixture IDs to be removed.

### 1. Dundee FC vs Hibernian — 2025-08-03T14:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 1-2 / 1-2.
- Suggested survivor candidate (not approved): `3eb26d34-f7ec-46ef-b080-24380996bb0f` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `3eb26d34-f7ec-46ef-b080-24380996bb0f` | League match 169 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `540af5fa-765c-40ee-9061-b207fed3998e` | League match 4 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `3eb26d34-f7ec-46ef-b080-24380996bb0f`: [{"basis":"regulation","score":"1-2","status":"accepted","result_id":"6d0c9a89-3171-49cd-9f06-49c9d4e2fddf","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `540af5fa-765c-40ee-9061-b207fed3998e`: [{"basis":"regulation","score":"1-2","status":"accepted","result_id":"26a86c13-8195-425c-bd86-b13740683cde","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 2. Livingston vs Falkirk — 2025-08-09T14:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 3-1 / 3-1.
- Suggested survivor candidate (not approved): `230c4531-17e1-4f0e-86b8-e711d1e1b330` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `230c4531-17e1-4f0e-86b8-e711d1e1b330` | League match 8 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `e6d69c98-3ebd-43fe-a62e-14c5266c1d92` | League match 147 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `230c4531-17e1-4f0e-86b8-e711d1e1b330`: [{"basis":"regulation","score":"3-1","status":"accepted","result_id":"53f9f049-1e5f-49c7-a827-54a9c403c3f1","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `e6d69c98-3ebd-43fe-a62e-14c5266c1d92`: [{"basis":"regulation","score":"3-1","status":"accepted","result_id":"d1328520-d9b9-4cee-b1b5-bc858ad34699","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 3. Livingston vs Hearts — 2025-08-30T14:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 1-2 / 1-2.
- Suggested survivor candidate (not approved): `90b50c03-387e-4b8a-b095-5dd98ea7fe38` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `90b50c03-387e-4b8a-b095-5dd98ea7fe38` | League match 18 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `d1caf6e3-cc90-41a5-9d93-5ff6a94a5530` | League match 191 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `90b50c03-387e-4b8a-b095-5dd98ea7fe38`: [{"basis":"regulation","score":"1-2","status":"accepted","result_id":"fa7a470a-375d-40ef-8908-2ba6463d45b9","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `d1caf6e3-cc90-41a5-9d93-5ff6a94a5530`: [{"basis":"regulation","score":"1-2","status":"accepted","result_id":"a8bc4e8e-003c-4d1e-ad1b-2a4308d87f02","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 4. Aberdeen vs Livingston — 2025-09-13T14:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 0-0 / 0-0.
- Suggested survivor candidate (not approved): `27c38a39-7538-4499-b5a9-76acf64915b7` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `27c38a39-7538-4499-b5a9-76acf64915b7` | League match 23 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `e3c8c7aa-be63-4870-a7a5-59478dc97658` | League match 133 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `27c38a39-7538-4499-b5a9-76acf64915b7`: [{"basis":"regulation","score":"0-0","status":"accepted","result_id":"5355b478-dec1-4afa-a67d-dd6c59dadffe","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `e3c8c7aa-be63-4870-a7a5-59478dc97658`: [{"basis":"regulation","score":"0-0","status":"accepted","result_id":"bc0ef1c4-4ace-4dd7-b95b-2ff38b38a073","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 5. Dundee FC vs Livingston — 2025-09-20T14:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 3-2 / 3-2.
- Suggested survivor candidate (not approved): `ad534d70-a871-48d3-afbe-3fa93fac4a92` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `ad534d70-a871-48d3-afbe-3fa93fac4a92` | League match 214 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `ae7337aa-5633-4ca9-bf98-ef89bb1e0831` | League match 29 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `ad534d70-a871-48d3-afbe-3fa93fac4a92`: [{"basis":"regulation","score":"3-2","status":"accepted","result_id":"c24d0d46-34e4-47ea-8326-accae50fc476","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `ae7337aa-5633-4ca9-bf98-ef89bb1e0831`: [{"basis":"regulation","score":"3-2","status":"accepted","result_id":"609c0807-9d15-4fb0-82b3-2dcaa7db2df0","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 6. Celtic vs Hibernian — 2025-09-27T14:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 0-0 / 0-0.
- Suggested survivor candidate (not approved): `1704cea2-fa0f-41fd-960c-7a3afda7692e` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `1704cea2-fa0f-41fd-960c-7a3afda7692e` | League match 32 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `2c1323c4-0afd-42ef-ab31-7f192f2f4af4` | League match 164 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `1704cea2-fa0f-41fd-960c-7a3afda7692e`: [{"basis":"regulation","score":"0-0","status":"accepted","result_id":"a7b1c498-2cdd-4873-834d-17de451dbdf9","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `2c1323c4-0afd-42ef-ab31-7f192f2f4af4`: [{"basis":"regulation","score":"0-0","status":"accepted","result_id":"89b92368-dd0d-4b50-a472-fe20bda8af18","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 7. Hearts vs Falkirk — 2025-09-27T14:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 3-0 / 3-0.
- Suggested survivor candidate (not approved): `1b2e0381-8fec-432d-aa91-977bc5eb8853` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `1b2e0381-8fec-432d-aa91-977bc5eb8853` | League match 160 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `4a6ef4eb-4494-4085-a2ea-8dd6435d2f0a` | League match 223 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `1b2e0381-8fec-432d-aa91-977bc5eb8853`: [{"basis":"regulation","score":"3-0","status":"accepted","result_id":"e1e22de6-597a-4480-a5ef-7073d53b1dd8","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `4a6ef4eb-4494-4085-a2ea-8dd6435d2f0a`: [{"basis":"regulation","score":"3-0","status":"accepted","result_id":"3ad9168c-95b8-4c31-b16e-51ff6855b4e4","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 8. Falkirk vs Dundee FC — 2025-10-25T14:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 2-1 / 2-1.
- Suggested survivor candidate (not approved): `66e4a428-5c2d-449d-8134-fc645b2bddef` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `66e4a428-5c2d-449d-8134-fc645b2bddef` | League match 150 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `edf8c066-d51d-436f-b5a8-81fd15833e22` | League match 50 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `66e4a428-5c2d-449d-8134-fc645b2bddef`: [{"basis":"regulation","score":"2-1","status":"accepted","result_id":"4d1a821b-790f-4648-ba25-881f04e4110d","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `edf8c066-d51d-436f-b5a8-81fd15833e22`: [{"basis":"regulation","score":"2-1","status":"accepted","result_id":"88e959ae-71f2-471e-97fc-a0df3bf46d8f","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 9. Motherwell vs Dundee Utd — 2025-10-29T19:45:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 2-0 / 2-0.
- Suggested survivor candidate (not approved): `362ca2b7-7e98-4b84-ad88-1d67239da4f6` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `362ca2b7-7e98-4b84-ad88-1d67239da4f6` | League match 168 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `9ef39ae2-349a-476b-a4a4-354d565e0921` | League match 57 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `362ca2b7-7e98-4b84-ad88-1d67239da4f6`: [{"basis":"regulation","score":"2-0","status":"accepted","result_id":"26e5fb83-7607-4eb5-b2ef-2c5187509bdc","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `9ef39ae2-349a-476b-a4a4-354d565e0921`: [{"basis":"regulation","score":"2-0","status":"accepted","result_id":"254db7c3-44ad-4bd5-902d-dd17ae049e82","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 10. Falkirk vs Kilmarnock — 2025-11-01T15:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 3-1 / 3-1.
- Suggested survivor candidate (not approved): `4a00b7dd-a11e-408b-822b-6771f2c8ea11` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `4a00b7dd-a11e-408b-822b-6771f2c8ea11` | League match 62 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `5d80b0e0-aaee-4022-8939-2041289253ab` | League match 167 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `4a00b7dd-a11e-408b-822b-6771f2c8ea11`: [{"basis":"regulation","score":"3-1","status":"accepted","result_id":"a94e291e-0797-4bce-9a5d-0f0b3214775f","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `5d80b0e0-aaee-4022-8939-2041289253ab`: [{"basis":"regulation","score":"3-1","status":"accepted","result_id":"942cbef3-6b10-4acb-9860-0e76168b5a00","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 11. Hearts vs Dundee FC — 2025-11-01T15:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 4-0 / 4-0.
- Suggested survivor candidate (not approved): `115e20cc-8e65-4e5a-943c-692a8254139c` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `115e20cc-8e65-4e5a-943c-692a8254139c` | League match 183 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `857810af-129d-45c5-b2f9-b310b8de09e1` | League match 61 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `115e20cc-8e65-4e5a-943c-692a8254139c`: [{"basis":"regulation","score":"4-0","status":"accepted","result_id":"9b650929-bbf0-42af-b258-f335c6f263dc","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `857810af-129d-45c5-b2f9-b310b8de09e1`: [{"basis":"regulation","score":"4-0","status":"accepted","result_id":"dd2b6256-4557-4b8e-bc48-fe725f6b04aa","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 12. St. Mirren vs Dundee Utd — 2025-12-06T15:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 2-0 / 2-0.
- Suggested survivor candidate (not approved): `27958164-8a81-4be1-8947-2061be164558` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `27958164-8a81-4be1-8947-2061be164558` | League match 88 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `a5759eda-97b1-49d8-a4e8-9067e40f23aa` | League match 230 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `27958164-8a81-4be1-8947-2061be164558`: [{"basis":"regulation","score":"2-0","status":"accepted","result_id":"8c6b9975-5ea8-4215-979a-d09e022ddaab","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `a5759eda-97b1-49d8-a4e8-9067e40f23aa`: [{"basis":"regulation","score":"2-0","status":"accepted","result_id":"f3adc480-9dd7-4d23-9a4c-36948c1bfb8f","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 13. Rangers vs Hibernian — 2025-12-15T19:45:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 1-0 / 1-0.
- Suggested survivor candidate (not approved): `1e815185-58ec-45ec-a2f1-b4ddcb0963bd` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `1e815185-58ec-45ec-a2f1-b4ddcb0963bd` | League match 98 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `4782e0b8-ccea-4dac-8e96-84ac9f2a18d1` | League match 225 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `1e815185-58ec-45ec-a2f1-b4ddcb0963bd`: [{"basis":"regulation","score":"1-0","status":"accepted","result_id":"72d0a616-5b72-4ffe-b706-2e5b816c63b1","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `4782e0b8-ccea-4dac-8e96-84ac9f2a18d1`: [{"basis":"regulation","score":"1-0","status":"accepted","result_id":"3671860c-e67a-486d-ae3d-b46e3eef50b7","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 14. Hibernian vs Hearts — 2025-12-27T12:30:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 3-2 / 3-2.
- Suggested survivor candidate (not approved): `8d639d48-22d7-487c-8642-fedaeefc3815` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `8d639d48-22d7-487c-8642-fedaeefc3815` | League match 204 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `cf40e24f-d2ac-4c00-834e-52831671cd3a` | League match 106 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `8d639d48-22d7-487c-8642-fedaeefc3815`: [{"basis":"regulation","score":"3-2","status":"accepted","result_id":"c07c1f42-48b3-4bc6-bb51-6d40d25d485d","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `cf40e24f-d2ac-4c00-834e-52831671cd3a`: [{"basis":"regulation","score":"3-2","status":"accepted","result_id":"0321ce45-cf08-4da1-814c-edd3f5742e81","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 15. Motherwell vs Celtic — 2025-12-30T20:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 2-0 / 2-0.
- Suggested survivor candidate (not approved): `06ce8640-c9f0-4888-ba92-b739b2fe9186` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `06ce8640-c9f0-4888-ba92-b739b2fe9186` | League match 224 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `74e9b5ab-4bdf-4afd-9c55-6e3fe4121580` | League match 116 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `06ce8640-c9f0-4888-ba92-b739b2fe9186`: [{"basis":"regulation","score":"2-0","status":"accepted","result_id":"baa97bc9-3e5e-4670-a11c-203cc38abaee","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `74e9b5ab-4bdf-4afd-9c55-6e3fe4121580`: [{"basis":"regulation","score":"2-0","status":"accepted","result_id":"6265574a-051c-45c5-b9c7-17976e40f379","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 16. Livingston vs Kilmarnock — 2026-01-10T15:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 1-1 / 1-1.
- Suggested survivor candidate (not approved): `3658d1e7-9693-463f-b3d1-4b098646c05f` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `3658d1e7-9693-463f-b3d1-4b098646c05f` | League match 231 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `aa1fa9ef-e5dc-45f1-88e8-9738db890e2b` | League match 127 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `3658d1e7-9693-463f-b3d1-4b098646c05f`: [{"basis":"regulation","score":"1-1","status":"accepted","result_id":"5b463584-9219-4ed2-b11b-cd9c68b6e9ad","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `aa1fa9ef-e5dc-45f1-88e8-9738db890e2b`: [{"basis":"regulation","score":"1-1","status":"accepted","result_id":"ae1eae71-3c77-4fa5-91c0-69b79c3dc0dc","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 17. Hibernian vs Motherwell — 2026-01-10T15:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 1-1 / 1-1.
- Suggested survivor candidate (not approved): `7a2473b7-e3bf-4ff8-89e9-2e9cdb187ff7` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `7a2473b7-e3bf-4ff8-89e9-2e9cdb187ff7` | League match 124 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `b42525af-2f7b-4192-a77d-d85cc7b0bb2b` | League match 229 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `7a2473b7-e3bf-4ff8-89e9-2e9cdb187ff7`: [{"basis":"regulation","score":"1-1","status":"accepted","result_id":"0a63d47e-8259-4ec3-b920-23876032a65b","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `b42525af-2f7b-4192-a77d-d85cc7b0bb2b`: [{"basis":"regulation","score":"1-1","status":"accepted","result_id":"8cccb8a6-45eb-40ca-847d-8c015450df47","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 18. Hearts vs Celtic — 2026-01-25T15:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 2-2 / 2-2.
- Suggested survivor candidate (not approved): `4d5719d9-92c1-47e2-a495-d789dc2df69a` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `4d5719d9-92c1-47e2-a495-d789dc2df69a` | League match 53 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `5e08e894-030c-445b-95cd-67a306316dc9` | League match 136 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `4d5719d9-92c1-47e2-a495-d789dc2df69a`: [{"basis":"regulation","score":"2-2","status":"accepted","result_id":"df665cd4-b7b5-4e0f-a9d9-f921a7eea379","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `5e08e894-030c-445b-95cd-67a306316dc9`: [{"basis":"regulation","score":"2-2","status":"accepted","result_id":"9e93c6ae-4fa9-4dad-9c5c-d8e27788702b","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 19. St. Mirren vs Dundee FC — 2026-01-31T15:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 0-0 / 0-0.
- Suggested survivor candidate (not approved): `1962e839-821a-415b-ab93-22dfc2912cdf` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `1962e839-821a-415b-ab93-22dfc2912cdf` | League match 33 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `3065e46e-a04a-4f2b-8db3-b9da4e8f91c9` | League match 140 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `1962e839-821a-415b-ab93-22dfc2912cdf`: [{"basis":"regulation","score":"0-0","status":"accepted","result_id":"4741967f-4c3a-48ac-b7fc-d0100459db31","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `3065e46e-a04a-4f2b-8db3-b9da4e8f91c9`: [{"basis":"regulation","score":"0-0","status":"accepted","result_id":"557fbb71-c58f-4779-913b-4fbc5b58f6ce","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 20. Hibernian vs Rangers — 2026-02-01T14:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 0-0 / 0-0.
- Suggested survivor candidate (not approved): `683b6cf0-69fc-4dd2-9d0c-af959e96ef66` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `683b6cf0-69fc-4dd2-9d0c-af959e96ef66` | League match 59 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `8d300489-dfaf-45bd-a3a2-2c83d34efd09` | League match 142 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `683b6cf0-69fc-4dd2-9d0c-af959e96ef66`: [{"basis":"regulation","score":"0-0","status":"accepted","result_id":"fee2e220-3562-428f-8349-f83f924d81ec","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `8d300489-dfaf-45bd-a3a2-2c83d34efd09`: [{"basis":"regulation","score":"0-0","status":"accepted","result_id":"923a9fe3-4ac8-494a-9248-c553070bb5c9","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 21. Rangers vs Kilmarnock — 2026-02-04T19:45:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 5-1 / 5-1.
- Suggested survivor candidate (not approved): `28a243c7-a2a7-41b6-ae18-385e6cf784bc` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `28a243c7-a2a7-41b6-ae18-385e6cf784bc` | League match 55 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `a596d8c8-3b84-4ebe-8929-8cf846738112` | League match 146 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `28a243c7-a2a7-41b6-ae18-385e6cf784bc`: [{"basis":"regulation","score":"5-1","status":"accepted","result_id":"ad489333-b113-4961-85a0-f1e433f8e215","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `a596d8c8-3b84-4ebe-8929-8cf846738112`: [{"basis":"regulation","score":"5-1","status":"accepted","result_id":"ba4a3f75-b002-453a-8d3f-49be1cfc7020","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 22. Kilmarnock vs St. Mirren — 2026-02-11T19:45:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 4-3 / 4-3.
- Suggested survivor candidate (not approved): `a8ea8de9-6192-4731-abe8-d5b1713828af` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `a8ea8de9-6192-4731-abe8-d5b1713828af` | League match 151 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `ce40b185-6f4e-4347-ad4d-09521c3b0d23` | League match 39 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `a8ea8de9-6192-4731-abe8-d5b1713828af`: [{"basis":"regulation","score":"4-3","status":"accepted","result_id":"0aeacd7b-9544-4dbc-8b50-a44306ff35b6","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `ce40b185-6f4e-4347-ad4d-09521c3b0d23`: [{"basis":"regulation","score":"4-3","status":"accepted","result_id":"54728111-6a38-40fe-b58f-0c987c29d865","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 23. Dundee Utd vs Kilmarnock — 2026-02-21T15:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 1-1 / 1-1.
- Suggested survivor candidate (not approved): `0edb95ca-6b99-4262-a32e-408415f6e5a7` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `0edb95ca-6b99-4262-a32e-408415f6e5a7` | League match 159 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `ea216267-8d18-49f8-87b3-c7a2fca53bd5` | League match 35 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `0edb95ca-6b99-4262-a32e-408415f6e5a7`: [{"basis":"regulation","score":"1-1","status":"accepted","result_id":"4a4581a8-9e39-4637-9fc9-bd9d1ab24115","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `ea216267-8d18-49f8-87b3-c7a2fca53bd5`: [{"basis":"regulation","score":"1-1","status":"accepted","result_id":"4fbad83e-037c-4388-9610-3345ad63d227","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 24. St. Mirren vs Motherwell — 2026-02-21T19:30:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 0-5 / 0-5.
- Suggested survivor candidate (not approved): `76ced87c-e492-4ce1-ba8c-7fc1c72ffb66` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `76ced87c-e492-4ce1-ba8c-7fc1c72ffb66` | League match 7 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `bf31fe2f-64ad-4586-b749-4fa328a2fb78` | League match 162 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `76ced87c-e492-4ce1-ba8c-7fc1c72ffb66`: [{"basis":"regulation","score":"0-5","status":"accepted","result_id":"b86b0482-9db0-4ccc-8f2a-d44fa8acff74","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `bf31fe2f-64ad-4586-b749-4fa328a2fb78`: [{"basis":"regulation","score":"0-5","status":"accepted","result_id":"43bc7291-0b7f-4811-8514-19c835e70527","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 25. Hearts vs Aberdeen — 2026-02-28T15:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 1-0 / 1-0.
- Suggested survivor candidate (not approved): `5f6c90f9-8c05-49ec-87ba-11932528e2fa` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `5f6c90f9-8c05-49ec-87ba-11932528e2fa` | League match 170 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `636ef43e-cb94-4a78-b7c2-a8351f817e91` | League match 6 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `5f6c90f9-8c05-49ec-87ba-11932528e2fa`: [{"basis":"regulation","score":"1-0","status":"accepted","result_id":"c3c2538f-ab23-4976-96df-cfc16195d55c","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `636ef43e-cb94-4a78-b7c2-a8351f817e91`: [{"basis":"regulation","score":"1-0","status":"accepted","result_id":"885a4024-bf28-4c29-808a-44d1d62e191e","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 26. Dundee FC vs Motherwell — 2026-03-07T15:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 2-1 / 2-1.
- Suggested survivor candidate (not approved): `6d3313cd-7482-4522-be8d-1c5647241d11` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `6d3313cd-7482-4522-be8d-1c5647241d11` | League match 174 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `b99959f8-841e-4d0d-b798-34c10b730e30` | League match 26 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `6d3313cd-7482-4522-be8d-1c5647241d11`: [{"basis":"regulation","score":"2-1","status":"accepted","result_id":"be9f7bfc-87d9-4716-9ed7-4392370afdb0","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `b99959f8-841e-4d0d-b798-34c10b730e30`: [{"basis":"regulation","score":"2-1","status":"accepted","result_id":"29f0edc7-1e4f-49af-a6b8-02928f58cf0f","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 27. Rangers vs Aberdeen — 2026-03-21T17:45:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 4-1 / 4-1.
- Suggested survivor candidate (not approved): `12c09377-a38f-48eb-b22b-c0a4cac42194` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `12c09377-a38f-48eb-b22b-c0a4cac42194` | League match 185 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `81a4c845-a47c-464e-ae6e-4be82f38c12d` | League match 123 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `12c09377-a38f-48eb-b22b-c0a4cac42194`: [{"basis":"regulation","score":"4-1","status":"accepted","result_id":"200133ec-73f7-4f0b-91ce-a9b48739825c","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `81a4c845-a47c-464e-ae6e-4be82f38c12d`: [{"basis":"regulation","score":"4-1","status":"accepted","result_id":"b4e96280-3147-44ba-b66c-3a6703fe096e","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 28. Dundee Utd vs Celtic — 2026-03-22T12:30:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 2-0 / 2-0.
- Suggested survivor candidate (not approved): `66efad7e-0470-47a8-acf7-13179a0716b2` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `66efad7e-0470-47a8-acf7-13179a0716b2` | League match 99 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `8c6c1b75-b680-4fef-bbec-8c8c82acbbe8` | League match 186 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `66efad7e-0470-47a8-acf7-13179a0716b2`: [{"basis":"regulation","score":"2-0","status":"accepted","result_id":"298c81db-99a8-4bf1-8663-961c81601899","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `8c6c1b75-b680-4fef-bbec-8c8c82acbbe8`: [{"basis":"regulation","score":"2-0","status":"accepted","result_id":"3fa9c1df-e4dd-48a6-84af-5773e8ba7a43","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 29. Motherwell vs Falkirk — 2026-04-04T14:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 2-3 / 2-3.
- Suggested survivor candidate (not approved): `252fd785-dd8f-495a-916d-bae45a23bae6` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `252fd785-dd8f-495a-916d-bae45a23bae6` | League match 46 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `f819d08b-3602-4e6a-85c7-828e188a0ef6` | League match 189 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `252fd785-dd8f-495a-916d-bae45a23bae6`: [{"basis":"regulation","score":"2-3","status":"accepted","result_id":"c6e8d3fb-036a-41c3-b0ce-235ac8237c74","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `f819d08b-3602-4e6a-85c7-828e188a0ef6`: [{"basis":"regulation","score":"2-3","status":"accepted","result_id":"23374ddc-04da-4fb7-816f-a29a87aa56f0","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 30. St. Mirren vs Aberdeen — 2026-04-04T14:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 2-0 / 2-0.
- Suggested survivor candidate (not approved): `e4f3f9ba-60aa-44a9-9286-495338da900f` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `e4f3f9ba-60aa-44a9-9286-495338da900f` | League match 190 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `fd5e2e35-9348-480f-a409-0dc21eae3885` | League match 47 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `e4f3f9ba-60aa-44a9-9286-495338da900f`: [{"basis":"regulation","score":"2-0","status":"accepted","result_id":"1941a516-6c34-4e51-8c7d-c924793908d9","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `fd5e2e35-9348-480f-a409-0dc21eae3885`: [{"basis":"regulation","score":"2-0","status":"accepted","result_id":"dc9d83e4-d7dc-401f-9d82-b72d9602939e","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 31. Dundee FC vs Celtic — 2026-04-05T15:30:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 1-2 / 1-2.
- Suggested survivor candidate (not approved): `d97abb98-69d4-4295-be22-4a365c0704ca` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `d97abb98-69d4-4295-be22-4a365c0704ca` | League match 192 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `f8fb0877-e239-4043-9602-a8c40d12a334` | League match 49 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `d97abb98-69d4-4295-be22-4a365c0704ca`: [{"basis":"regulation","score":"1-2","status":"accepted","result_id":"20a0863b-5140-4272-98c3-0ed4003789c5","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `f8fb0877-e239-4043-9602-a8c40d12a334`: [{"basis":"regulation","score":"1-2","status":"accepted","result_id":"2954cbd1-b814-47d0-84e0-0b1e7a5ebb40","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 32. Celtic vs St. Mirren — 2026-04-11T14:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 1-0 / 1-0.
- Suggested survivor candidate (not approved): `3389693d-2594-465d-a92a-b4c172ed66e2` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `3389693d-2594-465d-a92a-b4c172ed66e2` | League match 195 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `7d00d502-f4bf-404e-81d6-3cc25f77c6e3` | League match 5 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `3389693d-2594-465d-a92a-b4c172ed66e2`: [{"basis":"regulation","score":"1-0","status":"accepted","result_id":"964d5cb1-0bf4-4811-a45b-69b3589bc145","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `7d00d502-f4bf-404e-81d6-3cc25f77c6e3`: [{"basis":"regulation","score":"1-0","status":"accepted","result_id":"22663ded-5ca2-4c58-a588-070614415d8a","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 33. Aberdeen vs Hibernian — 2026-04-11T14:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 2-0 / 2-0.
- Suggested survivor candidate (not approved): `195786ae-6641-41c6-abb7-a0de890f0aa3` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `195786ae-6641-41c6-abb7-a0de890f0aa3` | League match 193 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `2475c0fa-ba2f-41ba-bf4f-5ae9650acd9a` | League match 54 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `195786ae-6641-41c6-abb7-a0de890f0aa3`: [{"basis":"regulation","score":"2-0","status":"accepted","result_id":"1116f202-b52f-43ba-9b4a-b5bb50c7e81b","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `2475c0fa-ba2f-41ba-bf4f-5ae9650acd9a`: [{"basis":"regulation","score":"2-0","status":"accepted","result_id":"a68e910b-5c3b-48d9-acef-1b6c31f2f7e7","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 34. St. Mirren vs Livingston — 2026-04-25T14:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 0-2 / 0-2.
- Suggested survivor candidate (not approved): `53721de2-07e7-4581-950c-61211c950e0b` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `53721de2-07e7-4581-950c-61211c950e0b` | League match 101 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `adf0c323-101c-4f74-a48b-062e0657a6e8` | League match 199 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `53721de2-07e7-4581-950c-61211c950e0b`: [{"basis":"regulation","score":"0-2","status":"accepted","result_id":"47dee936-56d5-4260-b651-b4ebc9429dcd","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `adf0c323-101c-4f74-a48b-062e0657a6e8`: [{"basis":"regulation","score":"0-2","status":"accepted","result_id":"f5aac6dd-4843-43a3-ac3b-fd4f1249feb3","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 35. Dundee Utd vs Dundee FC — 2026-04-26T13:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 3-0 / 3-0.
- Suggested survivor candidate (not approved): `cf200dd0-efcf-43ab-b43b-fb73b275ea65` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `cf200dd0-efcf-43ab-b43b-fb73b275ea65` | League match 202 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `ddcbd149-54a4-4038-9982-4b371662be8d` | League match 118 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `cf200dd0-efcf-43ab-b43b-fb73b275ea65`: [{"basis":"regulation","score":"3-0","status":"accepted","result_id":"73db5554-4c18-484e-af83-f31b3a37a2c9","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `ddcbd149-54a4-4038-9982-4b371662be8d`: [{"basis":"regulation","score":"3-0","status":"accepted","result_id":"4e4f626e-a54c-40ef-9b7f-18211afe875b","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 36. Rangers vs Motherwell — 2026-04-26T14:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 2-3 / 2-3.
- Suggested survivor candidate (not approved): `314e0e16-c3f5-4f86-a2be-94a41c7f1f94` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `314e0e16-c3f5-4f86-a2be-94a41c7f1f94` | League match 203 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `b7604e6f-8d99-4e08-95d9-78bf7503ea41` | League match 109 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `314e0e16-c3f5-4f86-a2be-94a41c7f1f94`: [{"basis":"regulation","score":"2-3","status":"accepted","result_id":"a9ac8610-ea30-44b2-9e18-74be8849e2e4","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `b7604e6f-8d99-4e08-95d9-78bf7503ea41`: [{"basis":"regulation","score":"2-3","status":"accepted","result_id":"8dbfca0d-c588-4704-9e9a-7bc46f1c0ba6","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 37. Kilmarnock vs Dundee Utd — 2026-05-02T14:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 3-0 / 3-0.
- Suggested survivor candidate (not approved): `45b9d356-333f-417b-bbbe-5bc3c63d456b` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `45b9d356-333f-417b-bbbe-5bc3c63d456b` | League match 79 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `b6fb753e-5671-4900-8300-8880dcb02157` | League match 207 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `45b9d356-333f-417b-bbbe-5bc3c63d456b`: [{"basis":"regulation","score":"3-0","status":"accepted","result_id":"9bbd5f9d-73df-4cc8-8585-f3dff37103aa","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `b6fb753e-5671-4900-8300-8880dcb02157`: [{"basis":"regulation","score":"3-0","status":"accepted","result_id":"208d86b4-75f4-44ae-93ef-909b1d664b0a","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 38. Dundee FC vs St. Mirren — 2026-05-02T14:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 1-0 / 1-0.
- Suggested survivor candidate (not approved): `4a25be46-78b1-4579-8f32-35c72698d0d3` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `4a25be46-78b1-4579-8f32-35c72698d0d3` | League match 206 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `4e53084a-3d49-4ff7-bfbc-99765f59545f` | League match 77 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `4a25be46-78b1-4579-8f32-35c72698d0d3`: [{"basis":"regulation","score":"1-0","status":"accepted","result_id":"1c94529c-3c7e-4d4d-88fd-0662ab40fde4","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `4e53084a-3d49-4ff7-bfbc-99765f59545f`: [{"basis":"regulation","score":"1-0","status":"accepted","result_id":"be65378e-c500-4af8-a487-f33174237c2f","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 39. Hearts vs Rangers — 2026-05-04T16:30:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 2-1 / 2-1.
- Suggested survivor candidate (not approved): `41a1b4a6-0c5d-4b5f-ac06-23eb903fde34` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `41a1b4a6-0c5d-4b5f-ac06-23eb903fde34` | League match 104 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `53892f2a-335a-4ff0-b6ab-f0a691770cca` | League match 210 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `41a1b4a6-0c5d-4b5f-ac06-23eb903fde34`: [{"basis":"regulation","score":"2-1","status":"accepted","result_id":"870f6a1e-fe90-4dee-907c-0410556e658e","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `53892f2a-335a-4ff0-b6ab-f0a691770cca`: [{"basis":"regulation","score":"2-1","status":"accepted","result_id":"f67ea44e-d6f3-46cf-8237-2573269b8a6e","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 40. Falkirk vs Hibernian — 2026-05-09T14:00:00.000Z

- Fixture records: 3; duplicate excess: 2.
- Same accepted score payloads: 1-3 / 1-3 / 1-3.
- Suggested survivor candidate (not approved): `122d4916-2537-4e1d-9403-da9feee25b6e` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `122d4916-2537-4e1d-9403-da9feee25b6e` | League match 134 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `4e25ec6d-3d47-4263-92fc-21b344df510f` | League match 30 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |
| `8746118c-f177-4641-a135-e9946ce56cfb` | League match 213 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `122d4916-2537-4e1d-9403-da9feee25b6e`: [{"basis":"regulation","score":"1-3","status":"accepted","result_id":"a85f5f3d-87f3-4f52-8117-aa859984688b","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `4e25ec6d-3d47-4263-92fc-21b344df510f`: [{"basis":"regulation","score":"1-3","status":"accepted","result_id":"1421952b-f21a-4c61-ae1e-eb8cbed42a34","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `8746118c-f177-4641-a135-e9946ce56cfb`: [{"basis":"regulation","score":"1-3","status":"accepted","result_id":"0cf59350-a4c3-491d-8c8e-4199fa0d8435","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 41. Motherwell vs Hearts — 2026-05-09T19:00:00.000Z

- Fixture records: 2; duplicate excess: 1.
- Same accepted score payloads: 1-1 / 1-1.
- Suggested survivor candidate (not approved): `5e099b44-3a9c-422a-81e0-a50765cc071f` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `5e099b44-3a9c-422a-81e0-a50765cc071f` | League match 217 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `6a52d0ed-43f5-4e95-b4db-1ba99f73c3dd` | League match 78 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `5e099b44-3a9c-422a-81e0-a50765cc071f`: [{"basis":"regulation","score":"1-1","status":"accepted","result_id":"360c34c3-4f97-405a-8204-c7d4cb505e89","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `6a52d0ed-43f5-4e95-b4db-1ba99f73c3dd`: [{"basis":"regulation","score":"1-1","status":"accepted","result_id":"3143bd09-e170-40af-9ad7-a958a75dab38","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]

---

### 42. Falkirk vs Rangers — 2026-05-16T11:30:00.000Z

- Fixture records: 3; duplicate excess: 2.
- Same accepted score payloads: 2-5 / 2-5 / 2-5.
- Suggested survivor candidate (not approved): `94a3c18b-9fcc-45c2-b53a-47c9084d6b4b` (external IDs: 1).

| Fixture ID | Round label | Lifecycle | Result rows / accepted | Team stats | Player stats | Tactics | Schedule rows | External IDs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `94a3c18b-9fcc-45c2-b53a-47c9084d6b4b` | League match 228 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 1 |
| `abe5f390-24d9-4b92-8c4b-480eefc06614` | League match 198 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |
| `d999b692-ca1e-476a-a9c1-ba36438c98e7` | League match 42 | completed | 1/1 | 0/0 | 0/0 | 0 | 1 | 0 |

- `94a3c18b-9fcc-45c2-b53a-47c9084d6b4b`: [{"basis":"regulation","score":"2-5","status":"accepted","result_id":"eea3bdae-9d35-4823-abb7-98ad7db39e86","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `abe5f390-24d9-4b92-8c4b-480eefc06614`: [{"basis":"regulation","score":"2-5","status":"accepted","result_id":"f0680ac0-60aa-4d99-9498-bf61bad83c53","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]
- `d999b692-ca1e-476a-a9c1-ba36438c98e7`: [{"basis":"regulation","score":"2-5","status":"accepted","result_id":"73a1bf7e-4a32-42dd-9d8c-109bfcc1fee0","source_url":"https://api.football-charts.com/api/v1/leagues/scot-premier/results/?season=2025-2026"}]


## Decision

This manifest is a candidate reconciliation list, not permission to delete. No physical fixture deletion or canonical reassignment was performed in this phase.
