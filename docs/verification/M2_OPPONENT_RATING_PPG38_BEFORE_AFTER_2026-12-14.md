# M2 opponent rating: points per game over 38 matches (before/after)

Fixed synthetic historical set: ten team matches, each opponent with ten prior completed matches (oldest five losses, latest five wins). Values are 0-1 points rates unless stated.

| Opponent | Old (10-match 60/40) | New rate (PPG/3) | PPG | ppg_x100 | Used | Coverage |
|---|---|---|---|---|---|---|
| O9 | 0.600 | 0.500 | 1.500 | 50.0 | 10 | limited |
| O8 | 0.600 | 0.500 | 1.500 | 50.0 | 10 | limited |
| O7 | 0.600 | 0.500 | 1.500 | 50.0 | 10 | limited |
| O6 | 0.600 | 0.500 | 1.500 | 50.0 | 10 | limited |
| O5 | 0.600 | 0.500 | 1.500 | 50.0 | 10 | limited |
| O4 | 0.600 | 0.500 | 1.500 | 50.0 | 10 | limited |
| O3 | 0.600 | 0.500 | 1.500 | 50.0 | 10 | limited |
| O2 | 0.600 | 0.500 | 1.500 | 50.0 | 10 | limited |
| O1 | 0.600 | 0.500 | 1.500 | 50.0 | 10 | limited |
| O0 | 0.600 | 0.500 | 1.500 | 50.0 | 10 | limited |

Team weighted strength of schedule: old **0.600**, new **0.500**.

The change is the intended D12 effect: the opponent rating is now the simple mean points per game over up to 38 prior matches, so a 5W/5L window scores 0.5 rather than the recency-weighted 0.6. Opponents with fewer than ten prior matches are unrated and never proxied.
