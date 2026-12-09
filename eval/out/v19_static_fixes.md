# v19: static-target fixes from issue #92 (A13, C2 and related)

Candidate only. The submission stays v16 (`solution/` = `solution_v16/`, `results.csv` unchanged). `evaluate.py` was
not read or run.

Owner instruction (issue #92, 2026-12-09 14:54 UTC): "implement all but the moving object fix. lets focus on static
targets." The plan posted on #92 at 15:01 lists: (1) radar clock offset fitted causally online, (2) frame exposure time
from the 200 ms grid, (3) lost-object hold (C2, #125), (4) odometer-drift check, (5) camera-mount drift: no change
(v16 already tracks it, DECISIONS #41). Left out: the moving-object fix (C1, #123).

## 1. What changed

`solution_v19/` = `solution_v18/` + four items, each behind a switch in `params.py` (all causal: only messages received
so far are used).

| # | switch (params.py) | change | files |
|---|---|---|---|
| 1 | `RADAR_OFFSET_ONLINE` | After every radar report, least-squares fit of the radar clock offset over the still tracks so far: within each track `s0 - mean = -(v - v_mean) d`, pooled; `d = -Σ(s0 - s̄)(v - v̄) / Σ(v - v̄)²` (q_sync_geometry.md §1, proposal 1). Measurements with range ≤ 3 m or > 2 m from the track median are left out; tracks must be still (sd ≤ 1.5 m). Used only once Σ(v - v̄)² ≥ 200 m²/s² (ride total 1088); clamped to ±200 ms. Applied linearised: `s = s0 + v(t_meas)·d` (the speed is stored at the measurement). | tracking.py |
| 2 | `FRAME_GRID` | Exposure time `t_exp = t0 + 200 k - 175 ms`, t0 = running minimum of `time_ms - 200 k` (q_sync_geometry.md §1, proposal 2). A frame > 100 ms behind the grid uses its own `time_ms`. Affects `z_cam` (blob association) and the INS pitch lookup only, not `range_m`. | perception.py |
| 3a | `STALE_KEEP_UNTIL_PASSED` | A confirmed still object whose radar track has gone stale is no longer forgotten after `STALE_DROP_S` = 60 s; it is kept (at the 0.16 floor at least, as before) until the train is 2 m past it (`DROP_BEHIND_M`). Unconfirmed tracks keep the 60 s limit. (#125 proposal) | tracking.py |
| 3b | `STALE_CAMERA_CLEAR` | A stale object is released once the camera's accumulated evidence at its range is ≤ -3.9 log-odds (the clamp is -4: clear track seen over many frames). A new radar measurement of the same track brings it back. (#125 proposal: "until the camera positively confirms clear track at that range") | perception.py, tracking.py |
| 4 | `ODO_GNSS_CHECK` | Log-only: GNSS path length (WGS84 local frame, sampled every 20 m of odometer) vs the INS odometer; the gap goes into the per-frame debug record and one stderr warning is printed if |gap| > max(2 m, 1 % of distance). No effect on rows. | tracking.py, perception.py |

With every switch off, v19's code paths equal v18's (offset 0 → `s0` unchanged; grid off → `time_ms - 175`;
stale rules off → the 60 s limit; check off → nothing computed).

Not done, from the plan: "grow the range uncertainty with time since the last radar update". For a still object the
range is `s_obj - odometer`, and the only growing term is odometer drift (0.03 m over 1129 m on this ride), which item 4
now monitors; the existing `STALE_DECAY_PER_S` already lowers the radar evidence while stale. Nothing uses a range sd
downstream, so adding one would not change any output.

## 2. Pre-registration (written before any scored run; frozen, sha256 in the commit message)

### Expected effect of each item (before running)

1. Fitted offset ends near the offline estimate -9 ms (inside -50 … +20 ms). Object positions move by v·d ≈ 0.03-0.1 m;
   range errors change by < 0.1 m; no change in first-alarm ranges.
2. `t_exp` moves by -2 ms typically (median receive lag above the grid minimum), up to -39 ms on the latest frame;
   `z_cam` moves ≤ 0.3 m. Expect a few confidence values to change in the third decimal, no change in first alarms.
3a. On the ride: only an object stale for more than 60 s before being passed is affected; expected none or very few
   rows added, all at the 0.16 floor unless the camera supports them. Possible small rise of all-rows false-alarm time.
3b. May remove rows of stale objects the camera sees as clear track (phantoms, or the far person if the segmenter
   loses it); this is the item most likely to change the ride's numbers. A real object lost by both sensors would be
   dropped: that is the risk this item takes, and the ablation shows its effect.
4. No change in rows. Logged gap |gap| < 0.5 m over the ride, no warning.

### Pass marks (all must hold; v18 numbers from `eval/out/v18_a1_floor.md` and `runs/v18_dev.csv`)

- M1: ride alarm-level false alarms (own_eval, conf ≥ 0.3) stay 0.0 s.
- M2: near person, far person and tripod first-alarm ranges within 5 m of v18 (443.7 / 426.6 / 1099.8 m).
- M3: range errors (own_eval range-error table) not worse than v18 by more than 0.1 m in any cell.
- M4: causality check passes (`SOLUTION_DIR=solution_v19 python eval/causality_check.py`, all cuts IDENTICAL).
- M5: scenarios A/B: no new alarm rows (conf ≥ 0.3) on non-hazards: for every object id that is not a pasted person
  (truth objects) or a ride person/tripod, v19's alarm-row count ≤ v18's.
- M6: map-penalty suite P1-P3 pass (`eval/map_penalty_test.py --solution-dir solution_v19 --tag v19`).

Ablation (report only, no mark): the ride with each of 1, 2, 3a, 3b, 4 switched off one at a time
(`PERCEPTION_OVERRIDE`), same own_eval measures.

In-sample caveat: the ride is the data everything was tuned on, and scenarios A/B are built from it; passing the
marks shows the change does no harm here, not that it helps elsewhere.

## 3. Results

(added after the runs)
