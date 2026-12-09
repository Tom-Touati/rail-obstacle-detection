# B9 (#113) pre-registration: radar outage while the camera is degraded (night)

Written 2026-12-09, before running. Frozen with the script, harness and command file in `PREREG_FROZEN.txt` (`sha256sum -c`).

**Versions.** v16 = `solution/` (git tree `6e59717803f97c3fde43df2ee029cb964054fe59`, = `solution_v16/` and `solution/` on main `7c25972`); v19 = `solution_v19/` from PR #167 branch `feat/v19-static-target-fixes` at `688320f` (tree `29aca5e08fa7c58234da539e4099b79b1770e2af`), default configuration (v19 keeps stale still objects until passed; relevant here).

**Harness.** `eval/tests/ride_harness.py`: replays a package in inject.py event order with the cached segmentation (`PERCEPTION_DEV=1`, `PERCEPTION_SEG=cache:`), image=None, rows cleaned and written by `inject.check_row` / `inject.FIELDS`. Checked before any test: on the clean ride its output is byte-identical to a full `inject.py` dev run (`runs/tests/harness_check/replay.csv` = `runs/tests/baseline/baseline.csv`). Scored with `eval/own_eval.py` (legacy default rule) against `eval/labels/objects.json` unless stated. Outputs only under `<main>/runs/tests/<KEY>/`.

**Design (script `eval/tests/b9_both_blind.py`).** Images: clean ride segmentation or the existing night stress
package's segmentation (`runs/pk/ride__night/seg`, same frames.csv/ins.csv/radar.json as the ride). Radar: unchanged,
or a whole-sensor outage (owner's distinction on the issue: the sensor fails, not one track): every report in
[t0 + 106.0 s, t0 + 146.0 s) has no detections; the far person's track 1 is already shadowed (last measured ~105.4 s),
the near person and tripod go stale during the outage. Cases {clean, night} x {radar ok, outage} x {v16, v19}.

**Pass mark (issue, fixed now).** v16, night + outage, far person (r1): over the frames from 30 s after its last
measurement with true range >= 2 m, its row is kept in >= 95 % of frames AND the 90th percentile of |range error| is
< 3 m (error = row range - (label s - true odometer)). Same numbers reported, no mark, for the other cases, for v19,
and for the near person and tripod (their window starts 30 s after their last measurement before the outage end and
runs to the ride end, so it also contains post-outage frames).

**Known limits stated now.** Night is synthetic (darkened ride). The far person is already stale for 55 s in the
clean ride, so the outage adds little for it; the outage mainly tests the near person and tripod. In-sample.
