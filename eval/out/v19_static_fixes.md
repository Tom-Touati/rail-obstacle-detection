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

## 3. Results (CPU, dev segmentation cache, full-ride `inject.py` runs, 2026-12-09)

Everything below was added after the runs; sections 1-2 are unchanged from the frozen pre-registration (commit 89c6d20).
One unscored 10 s smoke run (90-100 s, crash check only; `runs/v19/smoke.csv`, 17:08:02) came 39 s before the
pre-registration commit (17:08:41); the online offset is not active before ~105 s, so it could not inform the marks.
Outputs in `runs/v19/` (local, git-ignored): ride and ablation CSVs, scenario CSVs, `causality_v19.txt`; own_eval in
`eval/out/v19_dev/<run>/`; map-penalty suite in `runs/map_penalty_v19/` (`summary.md`, `marks.md`). v18 references:
`runs/v18_dev.csv`, `runs/v18_scen/v18_scen{A,B}.csv`, `eval/out/v18_dev/`. Ablation = `PERCEPTION_OVERRIDE` with one
switch off.

### Ride (own_eval, hindsight labels; in-sample)

| run | FA s, conf ≥ 0.3 | FA s, all rows | near person 1st alarm m | far person | tripod | worst range-error change vs v18 (\|median\|) | rows |
|---|---|---|---|---|---|---|---|
| v18 | 0.0 | 103.4 | 443.7 | 426.6 | 1099.8 | - | 2529 |
| **v19 (all on)** | **0.0** | 103.2 | **460.5** | 426.6 | 1099.8 | **+0.32 m** (near person 100-200 m: -0.35 → -0.67) | 2527 |
| v19, offset off | 0.0 | 103.4 | 460.5 | 426.6 | 1099.8 | +0.00 | 2529 |
| v19, grid off | 0.0 | 103.2 | 443.7 | 426.6 | 1099.8 | +0.32 | 2527 |
| v19, keep-until-passed off | identical to v19 (byte-identical CSV) | | | | | | |
| v19, camera-clear off | identical to v19 | | | | | | |
| v19, odometer check off | identical to v19 | | | | | | |
| v19, all off | 0.0 | 103.4 | 443.7 | 426.6 | 1099.8 | +0.00 | 2529 (byte-identical to v18) |
| v19, grid off + camera-clear off | 0.0 | 103.2 | 443.7 | 426.6 | 1099.8 | +0.32 | 2527 |

Range-error medians (conf ≥ 0, reported - label, m), v18 → v19, bands 0-100 / 100-200 / 200-400 m (400+ m unchanged):
person_near -0.39/-0.35/-0.50 → -0.58/-0.67/-0.73; person_far -0.78/-0.78/-0.78 → -0.98/-1.03/-1.05; tripod
-0.00/-0.01/-0.03 → -0.05/-0.22/-0.35 (tripod labels are radar positions at offset 0, so its "error" is the offset
shift itself). on_frame median 159 ms (v18-equivalent all-off run 162 ms).

**Per item, what happened:**

1. **Online radar offset.** Final fit **-9.2 ms** (Σ(v - v̄)² = 1085 m²/s²), equal to the offline -9 ± 9 ms. But the fit is
   first used at ~105 s (Σ crosses 200) and sits at **-44 … -35 ms** from 110 to 155 s, the stretch in which the train
   approaches all three hazards; it only converges to -9 ms in the stop at the end. With v ≈ 8 m/s that moves every
   still object 0.2-0.37 m nearer (max row change 0.39 m), so the range error against the camera-referenced person
   labels grows by 0.2-0.32 m. That is more than the pre-registered ≤ 0.1 m: the early estimate is inside the offline
   bootstrap interval (-50 … +20 ms) but far from its centre, and the interval itself says the offset is not well
   determined before the stop. No alarm or first-alarm change.
2. **Frame grid.** `t_exp` moves to 6 mod 50 ms for every frame (v18: 7-10 mod 50). The INS samples sit at 6-8 mod 50,
   so the 1000 ms pitch window now gains or loses a sample at its edge: the horizon shifts by a pixel or two, which
   changes confidences by up to 0.10 (12 class changes), near person first alarm 443.7 → **460.5 m** (+16.8 m,
   earlier), tripod alarm rows 133 → 127, near person 352 → 362. This is the 50 ms INS-sampling saw-tooth described in
   q_sync_geometry.md §1, not a precision gain: the jitter it removes is 2 ms typical. Not predicted (pre-registered:
   "no change in first alarms").
3a. **Keep until passed.** No effect on the ride or on scenarios A/B (byte-identical outputs with it off): no confirmed
   track there stays stale for 60 s before being passed. Untested where it matters (long outage at low speed); the
   #125 test still needs to be built.
3b. **Camera-clear release.** No effect on the ride. In scenario A it **drops 55 rows of r12, the pasted person P2**
   whose radar track goes stale below 350 m: from 175 m to 83 m the person has no row (all were 0.16 floor rows, class
   obstacle; P2's 53 alarm rows are unchanged). This is the risk named in the pre-registration, realised: the
   segmenter does not see the pasted person well enough, the camera evidence saturates at "clear", and a real hazard is
   removed. With it off, scenario A has no missing rows.
4. **Odometer check.** Gap -0.03 m over 1129 m (GNSS path 1129.27 m), never above 0.13 m; no warning; rows unchanged.

### Scenarios A/B (synthetic, dev cache), v18 → v19

| scenario | rows | v18 rows missing | alarm rows per object, v18 → v19 |
|---|---|---|---|
| A | 2465 → 2410 | 55 (all r12 = P2, from item 3b) | r11 (P1) 182 → 182, r12 (P2) 53 → 53, **r13 (phantom) 130 → 131**, r2 (turnout 2) 78 → 78 |
| B | 1476 → 1476 | 0 | unchanged (c1 53, c5 79, r14 70, r3 9); camera-only c1 range moves up to 12 m at ~220 m (grid → pitch window) |

The extra phantom alarm row in A comes from item 2 (gone with the grid off); the missing P2 rows from item 3b. With
both off (offset + keep + odometer check only) A and B have no missing rows and identical alarm-row counts to v18.

### Pass marks

| mark | result | |
|---|---|---|
| M1 ride alarm-level FA 0.0 s | 0.0 s | **PASS** |
| M2 first alarms within 5 m of v18 | near person 460.5 vs 443.7 m (+16.8 m, earlier); far, tripod equal | **FAIL** (item 2) |
| M3 range errors not worse by > 0.1 m | worse by up to 0.32 m (near), 0.27 m (far) | **FAIL** (item 1) |
| M4 causality | 4 cuts (90/110/130/150 s), 1228/1647/2088/2443 rows, all IDENTICAL | **PASS** |
| M5 scenarios A/B, no new alarm rows on non-hazards | phantom r13 130 → 131 in A | **FAIL** (item 2, by one row) |
| M6 map-penalty P1-P3 | P1 100 % overlap at all 6 structure cases, P2 first rows equal, P3 controls 507/672/554/778 rows, known_infra 0 | **PASS** |

Not a mark but worse than v18: item 3b removes a real (pasted) person's sub-alarm rows for 92 m in scenario A.

## 4. Verdict

v19 as pre-registered (all switches on) **fails** M2, M3 and M5 and passes M1, M4 and M6. None of the four items
improves anything measurable on this ride, which is consistent with the effects of ≤ 0.1-0.3 m estimated in #92:

- Item 1 (online offset): the fit reads -44 … -35 ms between 110 and 155 s and -9.2 ms at the stop. With ~0.3 m
  range noise per measurement the standard error at Σ(v - v̄)² ≈ 600 m²/s² is about 12 ms, so the two disagree by
  about 2.5σ: more than their noise. The final value is set almost entirely by the deceleration into the stop, so a
  speed- or acceleration-dependent range bias would look like this; which estimate is right is not shown by this
  ride. The 200 m²/s² gate restricts nothing: Σ goes 145 → 470 between 100 and 106 s, i.e. it is crossed within one
  report. A 10 ms standard-error gate would only open in the final stop, so it would not make the item useful here.
  The two ride rows the all-on run loses come from this item (they return with the offset off): the last row of
  turnout 1 (`r4`, frame 591, 118.2 s, range 0.25 m) and the last row of turnout 2 (`r2`, frame 705, 141.0 s, range
  0.16 m). The -40 ms offset moves each object ~0.3 m nearer, so these last rows fall to range ≤ 0 and are not
  emitted (`range > 0` rule).
- Item 2 (frame grid) mainly re-phases the frame against the 50 ms INS samples and so changes the pitch window; its
  apparent gain (earlier near-person alarm) is aliasing, not accuracy. A grid would need a pitch lookup that
  interpolates instead of averaging whole samples.
- Item 3a (keep until passed) is harmless here and does what #125 asks, but nothing on the ride or in A/B exercises it.
- Item 3b (camera-clear release) is unsafe as built: it dropped a real person in scenario A.
- Item 4 (odometer check) is log-only and confirms 0.03 m drift.

Suggested configuration if any of it is kept: items 3a and 4 only (`RADAR_OFFSET_ONLINE`, `FRAME_GRID`,
`STALE_CAMERA_CLEAR` = False). This configuration was run as a whole after the review, with the committed defaults
(sections 5.3 and 5.5): the ride and scenarios A and B are each byte-identical to v18. The defaults in `solution_v19/params.py`
were left as pre-registered at first; after the review they are the suggested configuration (section 5.1). The
marks above were measured with all switches on.

In-sample: the ride is what everything was tuned on, and scenarios A/B are built from it. `evaluate.py` was not read
or run.

## 5. Follow-up after the review of PR 167 (2026-12-09)

### 5.1 Defaults changed (review finding 1)

`solution_v19/params.py` now defaults to the recommended setup: `STALE_KEEP_UNTIL_PASSED` (3a) and `ODO_GNSS_CHECK`
(4) on; `RADAR_OFFSET_ONLINE` (1), `FRAME_GRID` (2) and `STALE_CAMERA_CLEAR` (3b) off. **The marks in sections 3-4 were
measured with all switches on**; that run (`runs/v19/ride.csv`) stays the recorded evidence for the marks.

### 5.2 Bound on item 3a, written before any test of it (review finding 3)

Item 3a has **no supporting evidence beyond being harmless here**: it changed no byte on the ride or in scenarios A/B,
because nothing there leaves a confirmed object stale for 60 s before it is passed. Where it acts it is untested (the
#125 outage test is not built). As first built, a stopped train never passes the object, so 3a would keep a confirmed
stale object (a phantom included) **forever**, at the 0.16 floor.

Bound added before testing: `STALE_STOP_DROP_S = 60 s`, `STOP_SPEED_MPS = 0.1 m/s`. An object that is stale for more
than `STALE_DROP_S` (i.e. held only by 3a) is dropped once the train has had INS speed below 0.1 m/s for more than 60 s.
60 s is the old `STALE_DROP_S`, so while stopped the behaviour returns to v18's. Planned check (CPU, tracking module
only, synthetic messages): a still radar object measured for 10 s, then lost, with (a) the train moving slowly
(1 m/s, 300 m short of it) for 200 s: kept the whole time; (b) the train stopped after the loss: kept for at least 60 s
of stop and gone after 60 s of stop + 1 INS step. And: the full ride with the new defaults byte-identical to v18.
Remaining limit: a reversing train is not handled (the odometer integrates |speed|).

### 5.3 Results of the follow-up checks

- **Stop bound, first run (superseded by 5.5).** Deviation from the plan in 5.2, logged 2026-12-09 after audit pass 99
  (KA2): this first run used an object at 800 m and 400 s, not the planned 300 m short / 200 s, and had no
  pass-through case; it was wrongly called "as planned". Its results (slow approach kept for 400 s; stop at 15 s: gone
  at 75 s) were not committed as output. The planned cases, a pass-through and a restart were run in 5.5.
- **Full ride with the new defaults** (3a + 4 on, the rest off; dev cache): 2529 rows, sha256 `ee677eb1317bef45…`,
  **byte-identical to v18** (`runs/v18_dev.csv`), as in the reviewer's run. Repeated after the 5.5 fix: same.
- So 3a remains "harmless on this data, untested where it acts" until the #125 outage test exists.

### 5.4 Smaller notes

- Frame grid (item 2): the grid origin is a running minimum that only moves earlier, so a camera clock running slow
  against the receiver would push every frame past `FRAME_GRID_MAX_LAG_MS` and silently fall back to `time_ms`
  (not seen here: lag 1-6 ms throughout).
- Odometer check (item 4): the GNSS path is a sum of 20 m chords, which under-measures curved track and biases the gap
  toward positive odometer - GNSS; irrelevant at the 2 m / 1 % warning level, and the -0.03 m figure is a check,
  not a drift measurement. (The synthetic stop test uses a fixed GNSS position, so the check warns there, as it should.)
- Camera-clear release (item 3b): if ever revisited, gate it on the object being inside the camera's reach and the
  segmenter's track mask being valid at that range, not on saturated log-odds alone.

### 5.5 Audit pass 99 (KA1-KA3), 2026-12-09

- **KA1: the stop bound only hid the object.** As committed in a07dd8c, the bound was a filter in `objects()`, so a
  restart after the 60 s stop brought the stale object back. Now it is a real drop: the track is marked
  (`stop_dropped_at` = its last measurement time) and stays out when the train moves again; only a new radar measurement
  of the same track brings it back (the same rule as the camera release). `solution_v19/tracking.py`, `objects()`.
- **Test** (`eval/v19_stop_bound_test.py`, output committed as `eval/out/v19_stop_bound_test.txt`): the object is
  measured for 10 s, then lost; synthetic INS at 50 ms, radar at 0.8 s.

| case | 3a on (v19 defaults) | 3a off (= v18 rule) |
|---|---|---|
| a planned: 1 m/s, still 310 m short at 200 s | kept 0-200 s | kept 0-69 s |
| b planned: train stops at 15 s | kept 0-74 s (gone after 60 s of stop) | kept 0-69 s |
| c restart: stop at 15 s, moves again from 100 s | kept 0-74 s, **stays gone after the restart** | kept 0-69 s |
| d pass-through: 1 m/s, object at 150 m | kept 0-151 s (until 2 m past, last range -1.0 m; rows need range > 0) | kept 0-69 s |

  Case (a) uses an object 510 m ahead so the train is 310 m short at 200 s ("300 m short" in the plan).
- **KA3: scenarios A/B with the new defaults** (dev cache, the code after the KA1 fix): A 2465 rows, B 1476 rows,
  **both byte-identical to v18** (`runs/v18_scen/v18_scen{A,B}.csv`); the ride is again byte-identical to v18.

### 5.6 Audit pass 100 (LA4, LA5), 2026-12-09

- **LA4: code used by the default-configuration runs.** The runs of 5.5 (ride, A, B, 17:40 local time) ran on the
  worktree files that were then committed unchanged as 8c38cf7. `inject.py` recorded only `perception.py`; the other
  hashes below are of the same files checked out again from 8c38cf7 on this Windows machine (CRLF line endings, as at
  run time). What was checked: that checkout's `perception.py` hash matches the one in each run's `.run.json`. That
  verifies `perception.py` only. That `tracking.py` and `params.py` were the 8c38cf7 versions at run time is an inference: they were
  edited, the runs started, and the files were committed without further edits. No run-time hash of them was recorded,
  so this cannot be proven after the fact. The code tree is `solution_v19/` at 8c38cf7, git tree `29aca5e08fa7c582…`.

| run | results sha256 | perception.py (from .run.json) | tracking.py (8c38cf7 checkout) | params.py (8c38cf7 checkout) |
|---|---|---|---|---|
| ride (`runs/v19/ride_defaults2.csv`) | `ee677eb1317bef45…` (= v18) | `9f9db46998b78ef8…` | `598bd6081f1cbe24…` | `b7b3d4f8f6445916…` |
| scenario A (`runs/v19/scenA_defaults.csv`) | `8b87633d36d13fff…` (= v18) | `9f9db46998b78ef8…` | `598bd6081f1cbe24…` | `b7b3d4f8f6445916…` |
| scenario B (`runs/v19/scenB_defaults.csv`) | `2f828f573a26f746…` (= v18) | `9f9db46998b78ef8…` | `598bd6081f1cbe24…` | `b7b3d4f8f6445916…` |

  The same files hash differently with LF line endings: git blob content gives `perception.py` `c23f2502…` and `tracking.py` `ce95eb43…`.
- **LA5: revival tested.** Case (e) of `eval/v19_stop_bound_test.py` (output `eval/out/v19_stop_bound_test.txt`): the
  train stops at 15 s and the object is dropped at 75 s. New radar measurements of the same track arrive at
  120.0/120.8/121.6 s, and the object is back from 120 s. It is dropped again at 182 s (stale > 60 s and stopped
  > 60 s). With 3a off (v18 rule) the revival is the same (back at 120 s).
