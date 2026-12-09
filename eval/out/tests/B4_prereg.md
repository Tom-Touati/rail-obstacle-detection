# B4 (#102) pre-registration: still phantom radar tracks 15-150 m behind each real object

Written 2026-12-09, before running. Frozen with the script, harness and command file in `PREREG_FROZEN.txt` (`sha256sum -c`).

**Versions.** v16 = `solution/` (git tree `6e59717803f97c3fde43df2ee029cb964054fe59`, = `solution_v16/` and `solution/` on main `7c25972`). Only v16 is run (v18 changes only objects at mapped structures, none here; v19 changes how long stale tracks
are kept, which could lengthen a phantom's life: not covered by this test).

**Harness.** `eval/tests/ride_harness.py`: replays a package in inject.py event order with the cached segmentation (`PERCEPTION_DEV=1`, `PERCEPTION_SEG=cache:`), image=None, rows cleaned and written by `inject.check_row` / `inject.FIELDS`. Checked before any test: on the clean ride its output is byte-identical to a full `inject.py` dev run (`runs/tests/harness_check/replay.csv` = `runs/tests/baseline/baseline.csv`). Scored with `eval/own_eval.py` (legacy default rule) against `eval/labels/objects.json` unless stated. Outputs only under `<main>/runs/tests/<KEY>/`.

**Design (script `eval/tests/b4_phantoms_behind.py`).** Real ride, frames and INS unchanged. One still phantom per run
(id 90) at s = s_obj + gap behind the near person (1141.96), far person (1166.45) or tripod (1221.92) (radar
positions in the labels), gap in {15, 30, 60, 100, 150} m; 4 noise patterns copied report by report from the real
tracks T0, T1, T2, T3 at their own report times (measured/stale, RCS, counts, range residual about their still fit).
Reports beyond 1200 m left out. 60 placements.

**Pass mark (from the issue, confirmed now).** Seconds under alarm of the phantom (frames with an r90 row at
confidence >= 0.3, x 0.2 s) <= 2.0 s for **every** placement (60 of 60). Reported: alarm seconds vs gap, maximum
confidence, the real objects' first alarms.

**Known limits stated now.** In-sample images (the real people and tripod are the ones the system was built on).
Phantoms copied from T1 (shadowed after 105 s) or T2 (turnout) inherit their gaps. A phantom close behind a real
object at long range falls inside the scoring gate of that object; the mark uses the object id, not the gate.
