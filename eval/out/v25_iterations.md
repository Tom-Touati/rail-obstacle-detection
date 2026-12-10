# v25 iteration log (rule: eval/out/v25_amendments.md A1; mean person detection beyond 250 m at 5 % false alarms on clear windows)

| # | change | DEV | CHECK | decision | minutes (wall) |
|---|---|---|---|---|---|
| void | first FAR table (clear windows contained real persons; f had degenerate bins) | - | - | void, A3 | 22 |
| 0 | second FAR table: a whole frame / b x4 crop / c5 aligned mean / d5 super-resolution / e9 averaged maps / f10 track-before-detect / g d5+f | 48 / 88 / 83 / 90 / 90 / 90 / 92 | 42 / 83 / 92 / 83 / 94 / 94 / 94 | **f10** (A1 rule, A4) | 26 |
| 1 | colour cue added to f10 (A4); alone | 90; 62 | 94; 83 | rejected (no gain); numbers on the second, superseded set | 8 |
