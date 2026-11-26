---
license: cc-by-4.0
pretty_name: Football Charts — Match Results and Goal Timing
language:
  - en
tags:
  - football
  - soccer
  - sports
  - sports-analytics
  - tabular
  - goal-timing
task_categories:
  - tabular-regression
  - tabular-classification
  - time-series-forecasting
size_categories:
  - 10K<n<100K
source_datasets:
  - original
configs:
  - config_name: default
    data_files: football_charts_matches.csv
---

# Football Charts — Match Results and Goal Timing

Football Charts publishes results, fixtures, league tables and the minute of
every goal for 93 leagues in 42 countries, including the lower divisions and
women's competitions most sources skip. Free JSON API and MCP server; the
results and goal-timing dataset is CC BY 4.0 with a DOI
([10.5281/zenodo.22295583](https://doi.org/10.5281/zenodo.22295583)).

Most public football datasets cover the big five European leagues and stop at
the final score. This one reaches Serie C, 3. Liga, Segunda RFEF, the National
League, the Nordic and Baltic tiers, and four women's leagues, and it records
**the minute of every goal**.

No betting odds or derived market data are included here.

## Columns

One row per match.

| column | type | meaning |
|---|---|---|
| `league` | str | short league code, e.g. `premier`, `spain1` |
| `league_name` | str | league name |
| `country` | str | country |
| `season` | str | summer leagues `2025`, winter leagues `2025-2026` |
| `match_date` | date | UTC date of the kickoff, YYYY-MM-DD |
| `time` | time | kickoff time, UTC (HH:MM); blank when unknown |
| `kickoff_utc` | str | kickoff instant, ISO 8601 UTC, e.g. `2026-08-29T13:30:00Z` |
| `home_team` / `away_team` | str | stable within a league |
| `ht_result` | str | half-time score, `"H:A"` |
| `ft_result` | str | full-time score, `"H:A"` |
| `home_goals` / `away_goals` | int | full-time goals |
| `total_goals` | int | sum of the two |
| `result` | str | `H` home win, `D` draw, `A` away win |
| `first_goal_time` | int | minute of the first goal; blank if goalless or unrecorded |
| `all_goal_times` | str | comma-separated minutes of every goal, e.g. `"12,45,78"` |

## How goal minutes are recorded, and why it matters

Stoppage-time goals are stored as a continuing minute count, not in `45+2`
notation. A goal two minutes into first-half stoppage time appears as **minute
47**, not `45+2`.

That has a measurable consequence. Over matches carrying both a half-time score
and a complete list of goal minutes:

| method | share of goals scored in the first half |
|---|---|
| from the half-time scores (`ht_result`) | **44.4%** |
| from goal minutes at or before minute 45 | **41.6%** |

Measured on the 71,111 matches in this file that carry both a half-time score
and a complete goal-minute list, covering 207,504 goals.

Both are correct arithmetic on the same matches. The gap is entirely the
recording convention. `ht_result` is the authority on which half a goal fell
in; a minute cut at 45 is not. Anyone splitting halves on the minute column
will be wrong by roughly the size of the effect they are trying to measure.

## Contents

76,991 matches, 92 leagues, 42 countries: the three most recent completed
seasons of each league as of October 2026 (February 2023 to July 2026). Season labels differ by calendar
because some leagues run through the winter and some through the summer.

## Known limits

- 71,149 of 76,991 rows carry goal minutes. Treat the rest as missing, not as
  goalless.
- In 83 rows, 0.12% of those with timings, the count of goal minutes disagrees
  with the full-time score. Validate before analysing.
- No player-level data, no expected goals, no lineups, no tracking.
- Coverage and known defects are published at
  <https://www.football-charts.com/data/quality>.

## Version notes

- **2026.10**: kickoff times corrected to UTC and a `kickoff_utc` column added.
  In 2026.09 the `time` column held the source's local clock (Central European
  time) although this card called it UTC, and `match_date` was the Central
  European date. Scores, half-time scores and goal minutes are unchanged.

## Live API

The same data is available as a free JSON API and as an MCP server, so an
assistant can query it directly: <https://www.football-charts.com/developers>

## Citation

```bibtex
@dataset{devetak_football_charts,
  author    = {Devetak, Damir},
  title     = {Football Charts: Match Results and Goal Timing},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.22295583},
  url       = {https://www.football-charts.com/data}
}
```

## Licence

CC BY 4.0. Use, redistribute and adapt with attribution to football-charts.com.
