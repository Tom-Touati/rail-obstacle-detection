# C29 (#163) pre-registration: radar track-id new id / reuse / split (test 7c)

Written 2026-12-09, before running. Frozen with the script, harness and command file in `PREREG_FROZEN.txt` (`sha256sum -c`).

**Versions.** v16 = `solution/` (git tree `6e59717803f97c3fde43df2ee029cb964054fe59`, = `solution_v16/` and `solution/` on main `7c25972`); v19 = `solution_v19/` from PR #167 branch `feat/v19-static-target-fixes` at `688320f` (tree `29aca5e08fa7c58234da539e4099b79b1770e2af`), default configuration (reported only; changes stale-track bookkeeping).

**Harness.** `eval/tests/ride_harness.py`: replays a package in inject.py event order with the cached segmentation (`PERCEPTION_DEV=1`, `PERCEPTION_SEG=cache:`), image=None, rows cleaned and written by `inject.check_row` / `inject.FIELDS`. Checked before any test: on the clean ride its output is byte-identical to a full `inject.py` dev run (`runs/tests/harness_check/replay.csv` = `runs/tests/baseline/baseline.csv`). Scored with `eval/own_eval.py` (legacy default rule) against `eval/labels/objects.json` unless stated. Outputs only under `<main>/runs/tests/<KEY>/`.

**Design (script `eval/tests/c29_radar_ids.py`).** Real ride, radar.json altered from the halfway report time
tm = (first + last report time) / 2: *newid*: near person's id 3 -> 103; *reuse*: near person's detections carry
turnout_2's id 2 and turnout_2's carry 102; *split*: every near-person detection also sent as id 103. Plus *clean*.

**Pass marks (test 7, as quoted in the issue).** Per case, v16, against v16 clean: near person first alarm
(conf >= 0.3, any class) within 10 % of clean; coverage unchanged (every band's conf >= 0 any-class coverage share
>= clean - 0.01); no duplicate rows (own_eval duplicate_frames = 0 for the near person at conf >= 0). Expected
beforehand: reuse fails (silent unconfirmation), split fails (duplicates).

**Known limits stated now.** One switch time; the near person's track only. In-sample.
