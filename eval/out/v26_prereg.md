# v26 pre-registration, part A: geometry of the expected rail (frozen before any geometry-test number)

Written 2026-12-11. SHA-256 in `v26_prereg.FROZEN.txt`. Part B (blob rule, persistence, the three confidence terms, switches in `perception.py`,
DEV / CHECK frame sets for the blob stage, suite criteria) is frozen in a separate dated section **before any blob-stage number** is produced;
this file is not edited, later parts are appended as `v26_prereg_partB.md`. `evaluate.py` is not read or run; `solution/`, `solution_v16/`,
the submission and the branch `feat/v25-aligned-far-crop` are not changed. v26 is a separate module (`solution_v26/railaxis.py`); turnout
recognition and its penalty are off. v16 is the reference.

Why: the first look (runs/v26/v26_first_look_v0.png, no tuning) showed the fitted rail leaving a person outside it (ride 737) because a switch blade
on one side and a hidden rail on the other pull the centre; the far end bends the wrong way (680, 715). The user's definition asks for a centre
line that does not move when one edge is hidden or pulled out. I measure that directly, **on clear track with synthetic damage, never on the
ride's persons**: how many cm the fitted centre moves relative to the same frame's undamaged fit.

## Test frames (label-free: only clear single track)
* Ride, clear track (the pool the synthetic turnout study used, frames 60-340): DEV frames i = 101 + 12 k (k = 0..19), CHECK frames i = 107 + 12 k (k = 0..19).
* RailGoerl24 single-track frames: the `S`-labelled frames of the DEV / CHECK RG lists in `eval/labels/turnout_iter_sets.json` (26 / 20 frames), scenario geometry from `cue_refit_geometry.json`.

## Damage (applied to the rail mask of the frame; parameters drawn once per frame and kind, seeds 301 DEV / 302 CHECK, numpy default_rng)
* **P1 person hole**: a rectangle 0.5 m wide, 1.7 m tall (foot row from the foot calibration, rows foot-up-to-head) set to "not rail"; foot range Z log-uniform in [20, 80] m; lateral position uniform in [-0.7, +0.7] m from the undamaged centre.
* **P2 one edge hidden**: for Z in [Z0, Z0 + 30 m], Z0 uniform in [15, 60]: the left (or right, at random) 45 % of the expected band is set to "not rail".
* **P3 switch blade**: a 1:9 branch of the same band width is added from switch point Z0 uniform in [20, 100] m, side at random, over 80 m.
* **P4 the user's case**: a person hole as P1 but foot range [20, 60] m and lateral +0.4 m, together with a blade on the opposite side (left) from Z0 uniform in [10, 40] m.

## Measure
For every damaged frame, the lateral shift in cm of the fitted centre line at Z = 20, 40 and 80 m against the fit on the undamaged frame (same mode, same carried state).
Two modes: **single** (no state; ride and RG frames) and **carried** (ride only: state from the undamaged frames i-4 .. i-1, odometer from `ins.csv`).
Score S(mode) = mean over P1-P4 of the 90th percentile of |shift| over frames x ranges. Noise floor: the undamaged fit with the state of i-1 against the undamaged fit with the state of i-2 (carried mode).

## Iterations (one change each, cumulative, switches in `railaxis.CFG`; I0 = the first prototype)
F1 carry the model forward by the odometer (shift y0, heading by the curvature) and let one frame move it at most 0.10 m at 20 / 50 / 100 m (`prior_shift`; no effect in single mode).
F2 gauge pairs: a row whose run width is not 0.85-1.15 of one band votes with weight 0.2 and only if within 0.35 w of the carried line (`gauge_pairs`; needs a carried state).
F3 curvature bounded to 1/300 m^-1 and rows above the last well-seen row are not judged (`curv_limit`; no curved extrapolation).
**Accept** an iteration if S_DEV(carried) falls by >= 10 % (relative) and S_DEV(single) does not rise by more than 5 %; then run CHECK once: S_CHECK(carried) must not rise and S_CHECK(single) must not rise by more than 5 %. The undamaged repeat noise must not grow by more than 2 cm.
Constants are a priori (0.10 m per frame: 0.5 m of travel; 1/300: the tightest curve of the line; 0.85-1.15: gauge band tolerance), not tuned.
**Target (reported, not a gate for accepting an iteration):** carried-mode p90 <= 15 cm at 20 and 40 m and <= 40 cm at 80 m for every kind.
Limits: damaged frames are synthetic; real persons also move, and the ride's persons are never used here. The ride (clear track) is the same track as the later ride look.
