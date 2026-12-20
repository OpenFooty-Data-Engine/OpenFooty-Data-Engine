# ANDE submission ANDE-ES-LALIGA-2026-27-MD1

## Source

- Upstream: <https://raw.githubusercontent.com/openfootball/espana/master/2026-27/1-liga.txt>
- Local reference: `data/reference/openfootball_espana_2026-27_1-liga.txt`
- Licence: CC0 1.0 Universal
- Retrieved: 2026-11-24
- Scope: LaLiga 2026/27, Matchday 1, six completed fixtures

The evidence bundle quotes the exact source line for each fixture. No value was
inferred from a date, a country, or a competition default.

## Filled values

| Fixture | Date | Home | Away | Kickoff (local) | FT | HT | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `openfootball:fixture:3ea4079a1f3e791c0723` | 2026-08-15 | Deportivo Alavés | Getafe CF | 19:30 | 3-0 | 0-0 | EV-3EA4079A |
| `openfootball:fixture:c872ab9c23b510ccc570` | 2026-08-15 | Sevilla FC | Rayo Vallecano de Madrid | 21:30 | 2-1 | 0-1 | EV-C872AB9C |
| `openfootball:fixture:c3d9063999c7dceeeb53` | 2026-08-16 | Real Racing Club de Santander | Villarreal CF | 17:00 | 2-2 | 2-2 | EV-C3D90639 |
| `openfootball:fixture:a4a84cff0b5400bab284` | 2026-08-16 | RCD Espanyol de Barcelona | Levante UD | 19:00 | 3-0 | 2-0 | EV-A4A84CFF |
| `openfootball:fixture:de4eceee1e860a71897e` | 2026-08-17 | RC Deportivo La Coruña | Elche CF | 21:00 | 1-1 | 1-0 | EV-DE4ECEEE |
| `openfootball:fixture:b28fec382779df5a6b55` | 2026-08-19 | Club Atlético de Madrid | Málaga CF | 21:00 | 2-0 | 0-0 | EV-B28FEC38 |

## Evidence

| Evidence | Exact source line |
| --- | --- |
| EV-3EA4079A | `19:30  Deportivo Alavés        v Getafe CF                3-0 (0-0)` |
| EV-C872AB9C | `21:30  Sevilla FC              v Rayo Vallecano de Madrid  2-1 (0-1)` |
| EV-C3D90639 | `17:00  Real Racing Club de Santander v Villarreal CF            2-2 (2-2)` |
| EV-A4A84CFF | `19:00  RCD Espanyol de Barcelona v Levante UD               3-0 (2-0)` |
| EV-DE4ECEEE | `21:00  RC Deportivo La Coruña  v Elche CF                 1-1 (1-0)` |
| EV-B28FEC38 | `21:00  Club Atlético de Madrid v Málaga CF                2-0 (0-0)` |

## Explicitly unknown

Each fixture has two requested fields the source does not publish:

| Field | Rows | Why it stays blank |
| --- | --- | --- |
| `fixtures.venue` | 6 | The source lists fixtures and scores, not stadiums. |
| `fixtures.kickoff_timezone` | 6 | The source gives a local clock but no timezone. The engine refuses to assume one. |

These 12 rows were returned blank and counted as `unresolved`. They were not
converted to zero, an empty string value, or a guessed timezone.

## Import result

```json
{
  "candidate_rows": 30,
  "canonical_touched": false,
  "fingerprint": "8070a7622ead1d9f4854e777a3e0f8f1beb02e7f6f05ee6deb73ccd534b9976e",
  "outcomes": {
    "ACCEPT": 30
  },
  "status": "IMPORTED",
  "unresolved": 12
}
```

- 30 factual values accepted into `completion_candidates.csv`.
- 12 unknown values left unresolved.
- `canonical_touched: false`; no canonical fixture or result row was written.

## Files

- `queue.json` — the engine request built from the committed source.
- `export/ANDE-ES-LALIGA-2026-27-MD1.zip` — the empty template package.
- `returned/ANDE-ES-LALIGA-2026-27-MD1.zip` — the filled package returned to the engine.
- `package/` — the extracted filled CSVs, manifest, README, evidence bundle and submission manifest.
- `completion_candidates.csv` — the staged candidates produced by the import.
- `import_report.json` — the import ledger entry.
