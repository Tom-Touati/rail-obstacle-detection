# External refit of the camera cue table and κ: summary (issues #70, #94 rows 70-73, #160)

Written 2026-12-10. Protocol frozen before the new table existed: `eval/out/cue_refit_prereg.md` (SHA-256 in
`eval/out/cue_refit_prereg.FROZEN.txt`), amendments A1-A3 in `eval/out/cue_refit_amendments.md`. `evaluate.py`
was not read or run. `solution/`, `results.csv` and the submission are unchanged.

## What was done

* **Fit data, all external.** H1: 6,029 real persons standing on the followed track band in 39 RailGoerl24 scenarios.
  To reach the small pixel sizes of the ride's far tiers, the same frames were also segmented as 2×2, 3×3 and 4×4
  mosaics (a tile at 1/n looks like a person n times farther away). H0: 81,098 clear-track queries in the same
  frames / tiles and in 11 OSDaR23 sequences (OSDaR23 already re-projected to the ride's pixel scale). Same segmenter
  (Mask2Former Swin-L Vistas) and the unchanged cue code of `solution/camera.py`. GPU: 46 min of segmentation
  (1,586 mosaics, 3,597 extra frames); the suite ran on the server's CPU (v16 rerun reproduced its earlier 83
  summaries exactly).
* **Table.** v16 formula without the in-sample recalibration; shrinkage 100 pseudo-counts, clip ±4, minimum count 10,
  chosen by grouped 5-fold cross-validated log-loss (`eval/out/cue_refit_fit.md`).
* **κ = 0.088** (v16: 0.15, itself the clip of a fitted 0.013), from the frame-to-frame (200 ms) correlation of the
  per-frame evidence: 0.62 under H0 (OSDaR23, moving train), 0.84 under H1 (RailGoerl24, from 0.5 s spacing).
* **Candidates.** `solution_v21/` = v16 + the pre-registered table. An independent code review then found a bug in
  the fit (the solution's fixed 40-pixel sky cut wraps around in small mosaic tiles); the corrected fit is
  `solution_v21b/` (amendment A3). It was made after v21's ride result was seen, so it is reported as post-hoc.
  The two tables differ little (κ 0.0884 vs 0.0878).

## Result (held-out: the ride, 10 synthetic scenes, 72 stress packages)

Pre-registered verdict for v21: **FAIL** on R1 (ride alarm false alarms 0 → 61 frames), R5 (wrong person rows
0 → 57) and S2 (suite false-alarm time 329 → 920 s). v21b fails the same way: 59 frames, 56 rows, 916 s (`eval/out/cue_refit_results_v21b.md`).
Everything else passed: both persons alarmed much earlier (far 428 → 748 m, near 445 → 725 m), person labels within
20 m of v16, coverage unchanged at 0-400 m and much higher at 400-700 m, suite hazards alarmed 178 → 215 of 289,
suite coverage 0.34 → 0.52, causality passed. Full tables: `eval/out/cue_refit_results.md`.

## Why it fails

The real-person side transfers well: on RailGoerl24 a real person of 20-25 px is seen 33 % of the time, the same as
the ride's two persons (v16 had to be recalibrated to that by hand). The clear-track side does not: on the RailGoerl24
test site and the OSDaR23 S-Bahn clips an empty spot shows a blob only 0.2-2 % of the time, while on this ride it is
10-26 % in the busy second half (#70). So the table believes a blob almost never appears without an object and gives
it +3.8 to +4 (the clip) from 20 px up. Turnout 2 on the ride, and the phantom and turnouts of scenario A, then line up with masts or
people and are alarmed. The rail-gap and rail-width cells also differ between the sites: at 25-45 px an empty spot shows a
small hole in the rail band ("lo") 60-75 % of the time on RailGoerl24 against 8-39 % on the ride's frames 0-449
(`eval/out/cue_llr_fit.md`), so the "no hole" cell turns from negative to slightly positive evidence; these cells
carry site habits rather than object evidence. Tiers 0-2 (a person
under 16 px, beyond ~500 m on the ride) carry no information even with real data (person and clear track give the
same blob rate).

## What follows

* Do not adopt v21 / v21b. The submission stays v16.
* Keep the external H1 rates (they agree with the ride and remove the in-sample recalibration) and κ ≈ 0.09.
* H0 needs cluttered external scenery: RailSem19 (registration required), more OSDaR23 station sequences, or a
  P(blob | empty track) measured per scene type, then the same pre-registered test.
* Post-hoc ride diagnostics (not candidates): removing the width cells, or also forcing "no blob" cells to <= 0,
  still leaves 76 / 37 alarm false-alarm frames (`eval/out/cue_refit/diag_*`); the person cells drive the turnout
  false alarm.
