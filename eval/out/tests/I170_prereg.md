# I170 (#170) pre-registration: known-answer tests for the scene builders and our own scoring

Written 2026-12-09, before the test suite is built. Frozen in `PREREG_FROZEN.txt`. The suite code itself is built
after this file; its final hashes are added to the freeze file before the scored run (stated plainly: the tests are
developed and debugged against the current code, as the issue intends; only the final run below is scored).

**Versions.** v16 = `solution/` (tree `6e59717803f97c3fde43df2ee029cb964054fe59`, = `solution_v16/` = main). Eval
scripts as on branch `docs/public-repo-fixes` at `3481dae`.

**What is built (plain Python, no new dependency), in `tests/`:**
- Scene builders: `eval/radar_faults.py` clutter tracks stay still (range + odometer: sd <= 1.5 m, the solution's
  stillness limit, and no drift); `eval/moving_radar_check.py` copied track (v = 0) reports from the ride's first
  radar report and stays still.
- `eval/own_eval.py` on hand-made results/labels/frames: first detection, first sustained (legacy and
  `--fixed-sustained`), the max(5 m, 3 %) gate, duplicates, ID switches, gaps > 1 s.
- `eval/vision_compare/posthoc_no_latency.py`: P1 ok, P2 and P3 failed must list P2 (and P3) as failed.
- Solution: the 30 s debugging window of CLAUDE.md through `inject.py` with the dev segmentation cache gives rows
  identical to a stored v16 reference (made now from the current code), and a run cut at the window's middle gives
  the same rows up to the cut (causality).

**Mutations (historical bugs, rewritten by hand from the audit descriptions; git history has one squashed commit
for most files):**
- M1 (#56, D49 audit V1): moving-object copy only while the real track T3 exists (from 45.6 s).
- M2 (#57, D49 audit V2): clutter tracks close at a fixed 6.7 m/s instead of the INS odometer.
- M3 (#64, D51 audit AI1): first sustained range at the window start, also under `--fixed-sustained`.
- M4 (audit pass 95 GA2): posthoc verdict lists only P3 when P1 or P2 holds (code before commit b58abb3).

**Pass marks (from the issue).** (a) all tests pass on the current code; (b) each of M1-M4, put back one at a time,
makes at least one test fail (4 of 4); (c) the whole set (all tests, without the mutation runs) runs on this laptop
CPU in under 5 minutes, measured by wall clock of `python tests/run_all.py`.

**Known limits stated now.** Tests check what we thought of. The reference test fails on every intended change of
the solution and must be updated on purpose. Mutations are reconstructions, not the original code (except M4).
The ride data (frames, INS, radar, segmentation cache) is git-ignored; the suite needs the main folder's data.
