# v26 pre-registration, amendment 1 (2026-12-11): the base and reference are v25, not v16

Dated before any detection scoring of v26 (only the geometry test of part A has been run; its results are in `eval/out/v26/geom_*.json`). Part A
(`v26_prereg.md`, frozen) is not edited. Source: the user's decision, relayed 2026-12-11: v25 (enlarged far crop, branch `feat/v25-aligned-far-crop`, `solution_v25`)
is the current leader and every improvement is judged against it.

1. **Base.** `solution_v26/` is rebuilt from `solution_v25/` (files copied from the read-only branch `feat/v25-aligned-far-crop`, commit as fetched on 2026-12-11; that branch is not edited),
   plus `railaxis.py` (my module). v26's rail-axis module sits behind switches; **all switches off = byte-identical to v25** (to be checked by a full ride CSV hash before any v26 scoring).
   The earlier copy of v16 is dropped from `solution_v26/`.
2. **Reference and "must not get worse".** v25 replaces v16. Part B will state the limits (ride false alarms, wrong person rows, first alarms, tripod coverage at 100-200 m, 83-package suite hazards alarmed and false-alarm seconds)
   **as read from v25's final numbers** (`~/v25/STATUS.md` and its scoring on the GPU server, not yet landed at the time of writing); I do not write numbers for them now. v16 is kept as one small reference column.
3. **Crop cache.** v25 uses GPU crops. v26 runs reuse v25's cached crop outputs (no recomputation, no GPU); if a cache for a package is missing I ask for it rather than recompute.
4. **Part A is unchanged in meaning.** The geometry test measures the fitted centre in cm on clear track with synthetic damage and does not depend on the base. Its outcome under the frozen rule: F1 (carry the model forward by the odometer, one frame moves it at most 0.10 m) accepted on DEV
   (carried-mode S 8.3 -> 3.4 cm; single unchanged) and on CHECK (10.1 -> 4.2 cm; single unchanged); F2 (gauge pairs) rejected on DEV (3.4 -> 3.1 cm, below the 10 % bar); F3 (curvature bound, no extrapolation) rejected on DEV (no change, 0 %). The user's case P4 (person hole + blade) carried-mode p90 is 9-11 cm at 20, 40 and 80 m (target <= 15 / 15 / 40 cm met); in single mode (the first frame, no state) it is 34-41 cm, which is why the state is carried from clear track.
5. Part B is still to be frozen before any blob-stage number.
