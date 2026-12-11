# N23 results: a steadier causal horizon. FAIL on the frozen rule (2026-12-11)

Plan: `n23_plan.md` (frozen first, hash in `n23_plan.FROZEN.txt`), 5 iterations used. Nothing was chosen on persons, tripod, switches or
pasted scenes. `evaluate.py` not used. Truth: the same stretch of track bed found again in later frames (`eval/n23_truth.py`).

| part | row error SD, frames 0-449 | SD, 450-777 (decides) | against INS | fast part only*, 450-777 |
|---|---|---|---|---|
| A INS horizon of v25 | 1.69 | 3.97 | | 1.45 |
| B image rotation + slow INS (C: plus a fixed offset of -4.5 rows, same SD) | 1.46 | 4.03 | +2 % | 0.53 |
| D rail-mask width as slow reference (50 frames, 150 m) | 1.69 | 4.42 | +11 % | not run |
| E width read near and far | 2.01 | 5.06 | +27 % | not run |
| **S image rotation + slope ahead from the track bed itself** (replaces D / E) | 1.47 | **2.79** | **-29.7 %** (needed -30 %) | 0.54 |
| F offset from radar-body pairs | not run | | | N1 showed that early pairs are unsafe |

*Diagnostic added after the plan: error minus its own 5 s running median.

Drift: an added fault of 0.05 row per frame moves B by 2.5 and S by 5.5 rows after 300 frames (limit 1.5): **FAIL**. Spread of the 10 s medians within
60 s: INS 8.4, S 5.6 rows (pass). Both numbers decide, so N23 fails twice, the first time narrowly.

**What was learned**
1. The jumps of the INS horizon are real: the camera does pitch. At frames 621-623 the view moves 11 rows in 0.4 s; the INS horizon, a 1 s
   mean, shows 2. v25's fault is that it follows too little and too late, not that it jumps. Images cut the fast error from 1.45 to 0.53 rows.
2. The large error is the slope ahead, and it differs with distance (at times 10 rows between 50 and 170 m at the same moment).
3. The persons' feet (report-only) are 4.9 rows below v25's expected row at 85-285 m, as N1 found. The track bed measured afterwards leaves 0.9, so about
   4 of the 4.9 rows are the slope. The causal version S explains 3.1 of 4.5 rows at 85-150 m, but is 2 rows worse than v25 at
   150-285 m (7.1 against 5.1), so **nothing over the whole 85-285 m (5.2 rows left)**. It learns the slope too late. Width near + far: 11.4 rows left.
4. v25's horizon is 4.8 rows too low on the first part. Further on, that happens to cancel part of the slope. Correcting it alone makes the ride worse.

**Replay of v25 on the ride** (stored crop maps, no GPU, report-only; switch off = v25's stored CSV byte for byte)
| | switch 2 alarm frames (200-400 / 400-700 m) | all false-alarm frames | wrong person rows | alarm share 400-700 m, near / far person | first steady alarm, near / far |
|---|---|---|---|---|---|
| v25 | 11 / 7 | 18 | 35 | 40 / 27 % | 684 / 655 m |
| B without offset | 28 / 20 | 48 | 44 | 56 / 12 % | 684 / 652 m |
| B with offset (C) | 141 / 128 | 338 | 338 | 15 / 5 % | 679 / 259 m |
| S | 136 / 128 | 264 | 260 | 15 / 5 % | 679 / 329 m |
| bed measured afterwards (not causal; beyond 400 m the 400 m value) | **1** / 122 | 123 | 270 | 41 / 27 % | 679 / 469 m |

Last row: where the bed is known (below 400 m) a right horizon nearly removes the switch 2 alarms and keeps both persons at 100 %. Beyond 400 m the slope
is not measured, and there the body still goes to the switch. 151 of its wrong person rows are on the tripod.

**Nearest echo by foot row alone** (both bodies apart, 85-285 m, 228 bodies): INS 78 %, B with offset 43 %, S 68 %.

**Looked at** (by eye): 32 zoomed ride frames (440-685) and 8 rectified bed strips. The jolt at 623 is plain in the tree line and posts. At 508-620 the new line
passes above the feet (slope learned too late); from 630 on it is nearer to them than the INS line; below 100 m it is 1-9 rows too low.

**Limits.** One ride, one line, one long change of slope, in the check part. Both the truth and S match the bed by the same method, so they could share an error; the persons'
feet are the independent check (0.9 rows left). The truth search stops 14 rows from row 355, so the peak of the worst jolt is cut off. OSDaR23 excerpts are 0.9 s
long and cannot test this. Extra cost in the replay: S about 480 ms per frame, B about 95 ms (one CPU core, other jobs running): S is too slow as written.

**Use.** Do not adopt S or the offset. `solution_n23/horizon23.py`: `Horizon.update_frame(image, odometer, reference row, band centre)`, then
`Horizon.horizon_row(Z)` gives the horizon row of that frame for Z metres ahead. Switch `N23_HORIZON=1`, default off.
For v28 the useful part is the fast image rotation; its slow level must come from a better slope estimate at 150-700 m, which is still missing.

Scripts: `eval/n23_base.py`, `n23_band.py`, `n23_truth.py`, `n23_run.py`, `n23_table.py`, `n23_jitter.py`, `n23_people.py`, `n23_people2.py`, `n23_replay.py`, `n23_grid.py`.
