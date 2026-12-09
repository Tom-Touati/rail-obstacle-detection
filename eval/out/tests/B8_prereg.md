# B8 (#111) pre-registration: person at a mapped structure

Written 2026-12-09, before running. Frozen with the script, harness and command file in `PREREG_FROZEN.txt` (`sha256sum -c`).

**Versions.** v16 = `solution/` (git tree `6e59717803f97c3fde43df2ee029cb964054fe59`, = `solution_v16/` and `solution/` on main `7c25972`); v18 = `solution_v18/` from PR #106 branch `fix/a1-floor-at-mapped-structures` at `51c7bf2` (tree `36850350b93da98bb0cbc713aa1b40dd4c189065`).

**Harness.** `eval/tests/ride_harness.py`: replays a package in inject.py event order with the cached segmentation (`PERCEPTION_DEV=1`, `PERCEPTION_SEG=cache:`), image=None, rows cleaned and written by `inject.check_row` / `inject.FIELDS`. Checked before any test: on the clean ride its output is byte-identical to a full `inject.py` dev run (`runs/tests/harness_check/replay.csv` = `runs/tests/baseline/baseline.csv`). Scored with `eval/own_eval.py` (legacy default rule) against `eval/labels/objects.json` unless stated. Outputs only under `<main>/runs/tests/<KEY>/`. Scenario A is scored against `eval/synth/scenA/labels.json`.

**Design (script `eval/tests/b8_occluded_at_structure.py`).** Scenario A unchanged (P1 at 600 m, fully visible,
track 11; P2 at 820 m, only its top 40 % visible, track 12 stale below 350 m). Moving a pasted person would need the
GPU, so instead a fictitious bridge is added to a copy of the solution's `osm_infra.json` 3.0 m beyond the person
(603 m or 823 m; within the 5 m of the issue), at the INS position where the true odometer equals that s (the
'fakemap' method of `runs/map_penalty/run.py`). Cases: control (no change), bridge@P1, bridge@P2; v16 and v18.

**Pass marks (from the issue / production test 10).** The person next to the bridge is alarmed by 200 m ahead:
own_eval first alarm (confidence >= 0.3, any class, within max(5 m, 3 %)) >= 200 m. Primary: P1 (the issue's
recipe), v16. Also marked: P2 (the hidden person, the issue's title), and both on v18 (the A1 fix the issue asks to
repeat with).

**Known limits stated now.** Moving the map instead of the person is equivalent for the map rule (it only compares
along-track positions) but the scene has no real structure in the image. In-sample ride images with pasted persons.
