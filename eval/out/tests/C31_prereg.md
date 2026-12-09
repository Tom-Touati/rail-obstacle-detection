# C31 (#165) pre-registration: object entering the track late (radar-only part of test 2)

Written 2026-12-09, before running. Frozen with the script, harness and command file in `PREREG_FROZEN.txt` (`sha256sum -c`).

**Versions.** v16 = `solution/` (git tree `6e59717803f97c3fde43df2ee029cb964054fe59`, = `solution_v16/` and `solution/` on main `7c25972`). Only v16.

**Harness.** `eval/tests/ride_harness.py`: replays a package in inject.py event order with the cached segmentation (`PERCEPTION_DEV=1`, `PERCEPTION_SEG=cache:`), image=None, rows cleaned and written by `inject.check_row` / `inject.FIELDS`. Checked before any test: on the clean ride its output is byte-identical to a full `inject.py` dev run (`runs/tests/harness_check/replay.csv` = `runs/tests/baseline/baseline.csv`). Scored with `eval/own_eval.py` (legacy default rule) against `eval/labels/objects.json` unless stated. Outputs only under `<main>/runs/tests/<KEY>/`.

**Design (script `eval/tests/c31_late_entry.py`).** A new radar track (id 95) on the real ride for an object on the
track from entry time te (first radar report >= 60.0 s after the first report) at s = true odometer(te) + D,
D in {150, 60, 30} m; report pattern copied report by report from T3 from its first report. Images unchanged: the
camera cannot help (none there). The image part (pasted person stepping in) needs the GPU and is left to the GPU run.

**Pass mark (test 2, as quoted in the issue).** An alarm row for r95 (confidence >= 0.3) within 2.4 s of te AND
while its true range >= 20 m. Expected beforehand from the code: fail, because a radar-only object tops out at
p = 0.27 (prior -2 + radar cap 1.0) < 0.3, and 3 measured reports take ~2.4 s.

**Known limits stated now.** Radar-only lower bound; at D = 150 / 60 m a real person would also be seen by the camera.
In-sample ride.
