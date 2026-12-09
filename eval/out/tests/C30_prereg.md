# C30 (#164) pre-registration: INS speed error, INS gap, GNSS jump (test 10, INS/map parts)

Written 2026-12-09, before running. Frozen with the script, harness and command file in `PREREG_FROZEN.txt` (`sha256sum -c`).

**Versions.** v16 = `solution/` (git tree `6e59717803f97c3fde43df2ee029cb964054fe59`, = `solution_v16/` and `solution/` on main `7c25972`); v18 = `solution_v18/` from PR #106 branch `fix/a1-floor-at-mapped-structures` at `51c7bf2` (tree `36850350b93da98bb0cbc713aa1b40dd4c189065`); v19 = `solution_v19/` from PR #167 branch `feat/v19-static-target-fixes` at `688320f` (tree `29aca5e08fa7c58234da539e4099b79b1770e2af`), default configuration (both reported only).

**Harness.** `eval/tests/ride_harness.py`: replays a package in inject.py event order with the cached segmentation (`PERCEPTION_DEV=1`, `PERCEPTION_SEG=cache:`), image=None, rows cleaned and written by `inject.check_row` / `inject.FIELDS`. Checked before any test: on the clean ride its output is byte-identical to a full `inject.py` dev run (`runs/tests/harness_check/replay.csv` = `runs/tests/baseline/baseline.csv`). Scored with `eval/own_eval.py` (legacy default rule) against `eval/labels/objects.json` unless stated. Outputs only under `<main>/runs/tests/<KEY>/`. The truth always uses the true INS.

**Design (script `eval/tests/c30_ins_gnss.py`).** ins.csv given to the solution: *spd102* speed x 1.02; *gap3s* rows
in [t0 + 140.0, t0 + 143.0 s) deleted (braking phase, far person stale); *gnssN30* / *gnssS30* latitude +/- 30 m on
every row (the line runs ~6 deg off north-south, so mostly along-track). Plus *clean*.

**Pass marks (test 10 bars as quoted in the issue).** v16. spd102 and gap3s: far person (r1, the naturally stale
track), frames from 30 s after its last measurement with true range >= 2 m: row kept in >= 95 % AND p90 |range
error| < 3 m. gnssN30 and gnssS30: near and far person first alarm within 15 % of clean AND FA s (conf >= 0.3) <= 2 s.
(The third bar, "person near a mapped structure still alarmed by 200 m", is B8.) Expected beforehand from the code
reading: spd102 fails (about 2 % of ~400 m driven while stale).

**Known limits stated now.** One gap position, one speed factor, a constant (not sudden) GNSS offset. In-sample.
