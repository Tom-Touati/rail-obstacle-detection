# Turnout study, iteration amendment (v23c / v23d): DEV / CHECK / FINAL sets, one-change iterations, selection and timing rules

Written 2026-12-10 and hash-frozen (SHA-256 in `turnout_iter_amendment.FROZEN.txt`) **before any detector output on any DEV or CHECK
frame, before any iteration code exists, and before the labels of the new by-eye frames (section 2) are made.** The frozen
`turnout_prereg.md` and its verdict (FAIL: M1, R4, S1, SY4, TD2, TD3) are not edited and stay the verdict of v23. Everything below
produces *post-hoc candidates* (`solution_v23c`, `solution_v23d`, ...), reported next to v23 and v16, never in place of them.
`evaluate.py` is not read or run. `solution/`, `solution_v16/`, `results.csv` and the submission are not changed.
(An earlier attempt to write this file failed with "No space left on device" and left an empty file with the hash of an empty file;
that file was never committed and is replaced by this one.) Compute: the CPU server (8 cores), data copied from the GPU server's
`~/ext`, `~/suite` and `~/rail_explore` (same files the earlier runs used).

## 1. Why, and what is allowed to change

v23's own-track overlap works (SY1-SY3) but the turnout flag does not discriminate: 43 % of parallel-track and 9 % of single-track
frames flagged, precision 0.15, synthetic zone recall 0.20, and three side effects (S1 -6 hazards, R4 tripod, M1 +7 ms). Four small
changes are tried, **one per iteration, each on top of the last accepted state**, in this order. Each is a new constant whose default
reproduces the previous state exactly (to be checked before the iteration is run: byte-identical ride CSV with the constant at its default). Values are a priori
(geometry of a 1:9 branch and of v23's own constants), not fitted to any DEV, CHECK or held-out result.

| it | change | constant (a priori reason) |
|---|---|---|
| I1 | **zone hygiene**: contiguous excess is kept per side of the own band (left / right); the side of a turnout row is the side that holds more than half of its excess; a zone counts only if >= 80 % of its turnout rows have their excess on the same side (a branch leaves on one side; mask noise and station fans do not) | `ZONE_SIDE_FRAC = 0.8` |
| I2 | **narrow rows kept as v16**: a row where v16's follower run is narrower than `OT_W_MIN_RATIO` x w and whose centre lies inside the own band keeps v16's centre / width (no excess) instead of being dropped | none (uses v23's 0.6 / 0.25 / 3 px) |
| I3 | **wedge test**: a diverging branch has excess / w growing linearly with range from its switch point (slope 1 / (9 g) = 0.074 per m for 1:9, g 1.5 m); a parallel track has constant offset. A zone counts only if the least-squares slope of (excess / w) on ground range over its turnout rows is >= `WEDGE_SLOPE_MIN`, evaluated over rows whose range is within the zone | `WEDGE_SLOPE_MIN = 0.03` per m (0.4 x the 1:9 slope; a 1:15 switch has 0.044) |
| I4 | **minimum zone length in metres**: a zone counts only if Z_far - Z_near >= `ZONE_MIN_M` (8 rows span 1 m at 30 m and 20 m at 250 m; a 1:9 branch needs 6.7 m to reach 0.5 w) | `ZONE_MIN_M = 6.0` m |

Not changed: the width table, cue table, map penalty, explanation penalty, `TURNOUT_EXCESS`, `TURNOUT_MIN_ROWS`, the alarm level.
If an iteration is rejected the next one is built on the last accepted state (so v23d may be the accepted state after I2 and I4 only, etc.).
Names: the accepted state after the last iteration is `solution_v23c`; the intermediate accepted states are kept as `solution_v23c1`, `...c2`.

## 2. Sets

Nothing here is used for FINAL (section 4) except as stated. All labels are made or derived **before** any detector output on those frames.

* **DEV-ride / CHECK-ride** (in-sample for the ride, like HV): ride frames with index i % 6 == 3 (DEV) or i % 6 == 0 (CHECK), excluding the 40 HV
  frames. Label by a mechanical rule from the by-eye HV labels (`eval/labels/turnout_HV.json`): take the nearest HV frame below and above
  (one only at the ends); if both have the same label T or P the frame gets it, otherwise it is excluded (U). *Deviation from my last
  message*, which said "labelled from the README intervals": the README intervals (frames 0-8, 360-470, 560-700) are from a sweep every 8th frame and
  contradict the HV labels (HV: T at 418-478 and 518-737), so the HV labels are used.
* **DEV-RG / CHECK-RG** (RailGoerl24, `eval/external/railgoerl24/seg`, geometry `eval/out/cue_refit_geometry.json`): the 39 scenarios sorted by name; the
  two mixed ones (`Random_Fahrt`, `Random_Fahrt mit Zug_Umpositionierung`, HR labels not constant) are handled below; the other 37, by position in the
  sorted list: position % 3 == 0 is DEV, == 1 is CHECK, == 2 is untouched (never used before FINAL). Extra frames: the native frames at index
  `round(linspace(0, n - 1, 29))[k]` for k in {5, 11, 17, 23} (odd k, so never an HR frame); label = the scenario's HR label (all 8 HR labels
  agree: S or P). Mixed scenarios: k = 1, 3, ..., 27 (14 frames per scenario, none an HR frame); k <= 13 is DEV, k >= 15 is CHECK;
  these 28 frames are labelled **by eye** (T / P / S / U) from contact sheets, once, before any detector output, same definitions as the prereg.
  Stated limit: neighbouring frames of one scenario are near-duplicates and HR frames of DEV / CHECK scenarios are not independent of them; so for FINAL the
  held-out RailGoerl24 number is reported **also on the untouched scenarios only** (and the mixed scenarios' HR frames are marked as seen).
* **DEV-synth / CHECK-synth**: `eval/turnout_synth.py` with seed 101 / 202 (150 constructions each, same pool of clear-track ride frames 60-340 as seed 23,
  so the background frames overlap with FINAL's; the draws of switch point, side and person differ). Needs `--seed`, `--n` options (the script had them fixed;
  nothing else in it changes).
* **DEV-suite / CHECK-suite**: base packages (no stress variants) of the 83-package suite: DEV = `scenD`, `scenF`; CHECK = `scenC`, `scenE`, `scenG`. Run with
  the dev segmentation cache exactly as the suite runs (`eval/run_suite.py eval`), own_eval alarm >= 0.3.
  Other packages (`ride`, `scenA`, `scenB`, `scenH-J` and every stressed variant) are first used in FINAL.
* **FINAL** (once, section 4): the prereg's held-out sets HR (312), HO (20 usable), HV (in-sample), synthetic seed 23, the full ride, the 83-package suite, causality, timing.

## 3. Selection rule (iteration protocol)

For iteration k with candidate state X_k against the last accepted state X_(k-1) (X_0 = v23 as frozen):
1. Run both on DEV (ride, RG, synth, suite) and log the table in `eval/out/turnout_iterations.md` (every run, accepted or not).
2. **DEV test.** Let FP = flagged share of P and S frames, pooled over DEV-ride and DEV-RG, and R = recall on T frames pooled over DEV-ride and DEV-RG
   (T frames of the mixed scenarios included). Pass DEV if all hold: (a) R(X_k) >= R(X_(k-1)) - 0.10; (b) for I1, I3, I4: FP(X_k) <= 0.8 FP(X_(k-1)) or FP falls by >= 0.05 absolute;
   for I2 (which is about coverage, not flags): FP(X_k) <= FP(X_(k-1)); (c) DEV-suite hazards alarmed (scenD + scenF) >= that of X_(k-1) for I2, and >= X_(k-1) - 0 for all;
   (d) DEV-suite false-alarm seconds <= X_(k-1) + 5 s; (e) DEV-synth: SY2 and SY3 hold as in the prereg (person on the own track found >= 0.9 and >= v16; not-on-track persons counted false <= v16).
3. **CHECK test** (only if DEV passed, once per iteration): the same (a), (c), (d), (e) on CHECK-ride / CHECK-RG / CHECK-synth / CHECK-suite (scenC, scenE, scenG), and
   (b') FP(X_k) <= FP(X_(k-1)) on CHECK. If DEV passes and CHECK fails, the change is rejected. CHECK is never used to choose among variants of a change; there are no variants.
4. Accepted -> X_k becomes the base of iteration k+1. Rejected -> X_(k-1) stays.
5. No retuning of the four constants after seeing DEV or CHECK. A bug found in an iteration's code is fixed and the iteration is re-run once, both runs logged.
6. If nothing is accepted, v23 stands unchanged and FINAL is not run (the report says so).

## 4. FINAL (one run, after the last iteration)

Candidate = the last accepted state. Run, with v23 and v16 re-measured in the same session on the same machine:
the prereg's TD1-TD3, TD4 (reported), SY1-SY4 (seed 23), R1-R5 (full ride), S0-S4 (83 packages), C1, F1; plus TD on RailGoerl24 untouched scenarios only.
M1 timing: `eval/time_pair.py` with at least 10 interleaved candidate / v16 pairs on the 8-core server (2 pairs at once at most, so the machine is not saturated),
the median `on_frame` ms of each run, paired differences, **bootstrap 95 % CI of the median paired difference** (10,000 resamples, seed 1); M1 passes if the upper bound <= 5 ms;
the point estimate and the CI are both reported. Verdict wording: "PASS" only if every prereg mark holds; otherwise FAIL with the failed marks. Either way the
numbers of v23, v23c and v16 are all reported, post-hoc items marked.

## 5. What this can and cannot show (stated now)

HR + HO hold 16 T frames from three scenes and two sites; DEV / CHECK add the ride (in-sample for turnouts: v16 was tuned there) and 28 by-eye RailGoerl24 frames.
One labeller who also wrote the code. A pass on FINAL would mean "no worse than v16 on the checked sets and better at not flagging parallel tracks" on a thin T sample, not a
validated turnout detector. Servers' GPU is not used.
