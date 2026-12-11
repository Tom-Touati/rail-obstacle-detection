# N30 results: slope ahead from the rail band, covered rows left out. FAIL, two of three frozen marks (2026-12-11)

Plan frozen first (`n30_plan.md`, hash in `n30_plan.FROZEN.txt`). One version, one run, nothing tuned. Frames 450-777 were looked at before (N23, hour 7), so all of this is indicative.

| mark | limit | N30 | INS (v25) | |
|---|---|---|---|---|
| 1. bed row error SD, 100-400 m, frames 450-777 | 2.98 | **1.62** (-59 %) | 3.97 | pass |
| 2. the same on frames 0-449 | 1.69 | **2.06** (+22 %) | 1.69 | FAIL |
| 3. change of the horizon by pasted bodies, scenes A, B, G (median / 95 %) | 1.0 / 3.0 rows | **3.5 / 6.8** (A 1.0 / 5.0, B 2.9 / 6.4, G 4.1 / 7.1) | 0 | FAIL |

Correction to the judging, not to the version: my first judging run matched the scenes to the ride 25 frames off (3.8 / 7.4 rows). Table: the right frames. Both fail.

**Ride persons (report-only), 85-285 m, 228 bodies:** feet 4.2 rows too HIGH (INS 4.9 too low, bed measured afterwards 1.0 too low); nearest echo right 85 % (78 %, 96 %).

**Replay on the ride (report-only, stored crop maps; both switches off = v25's CSV byte for byte)**
| | switch 2 alarm frames 200-400 / 400-700 m | wrong person rows | share alarmed 200-400 m, near / far person | 400-700 m, near / far | first steady alarm, near / far |
|---|---|---|---|---|---|
| v25 | 11 / 7 | 35 | 100 / 100 % | 40 / 27 % | 684 / 655 m |
| v25 + N9 | 1 / 4 | 46 | 100 / 100 % | 40 / 30 % | 684 / 677 m |
| v25 + N30 | 2 / 37 | 203 | **13** / 100 % | 46 / 35 % | 684 / 657 m |
| v25 + N9 + N30 | 0 / 24 | 231 | **10** / 64 % | 35 / 39 % | 681 / 655 m |

N30 loses the nearer person for most of 200-400 m: the expected line is now too low, so the bodies fit the farther echoes better (209 of the 231 wrong rows
call the tripod a person). **N9 alone is better than N9 + N30.**

**Seen by eye** (20 zoomed frames with the rows marked, `eval/n30_grid.py`)
- The rule for covered rows does mark the rows at the bodies. But the bodies stand at the far end of the visible band, so nothing is left behind them and the curve just runs on from the last rows before them.
- The rule for widened rows throws away many good rows near the train (rails of the neighbouring track come within 2.5 band widths), and still keeps some rows where switch blades widen the band (frames 570, 615, 623).
- In the scenes the change is largest at and up to 120 m behind the first body (scene G: +3.7 and +5.1 rows, median).

**Conclusion.** Stop here as agreed. Keep v25's horizon; the slope ahead is a known limit. The band sees the slope on clear track, but not where a body stands, and that is where it is needed.
Code: `solution_n30/slope30.py`, `BandSlope.horizon_row(Z)`, switch `N30_SLOPE=1`, default off; `N9_SIZE=1` switches N9 on.
Scripts: `eval/n30_run.py`, `n30_feet.py`, `n30_replay.py`, `n30_grid.py`.
