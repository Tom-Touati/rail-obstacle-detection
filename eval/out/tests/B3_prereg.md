# B3 (#100) pre-registration: how often the occluded ("cannot see") rule fires

Written 2026-12-09, before running. Frozen with the script, harness and command file in `PREREG_FROZEN.txt` (`sha256sum -c`).

**Versions.** v16 = `solution/` (git tree `6e59717803f97c3fde43df2ee029cb964054fe59`, = `solution_v16/` and `solution/` on main `7c25972`). Only v16 is run: `camera.py` (the rule) and `confidence.py` (its use) are identical in v18 and v19 (checked with git diff at the trees above).

**Harness.** `eval/tests/ride_harness.py`: replays a package in inject.py event order with the cached segmentation (`PERCEPTION_DEV=1`, `PERCEPTION_SEG=cache:`), image=None, rows cleaned and written by `inject.check_row` / `inject.FIELDS`. Checked before any test: on the clean ride its output is byte-identical to a full `inject.py` dev run (`runs/tests/harness_check/replay.csv` = `runs/tests/baseline/baseline.csv`). Scored with `eval/own_eval.py` (legacy default rule) against `eval/labels/objects.json` unless stated. Outputs only under `<main>/runs/tests/<KEY>/`.

**Data.** Clean ride (in-sample) and the existing synthetic scenes A-I (`eval/synth/scen*`, their cached segmentation;
synthetic objects pasted on the real ride, in-sample images).

**Measured (script `eval/tests/b3_occluded_rule.py`).**
1. On every radar object of the ride and scenes A-I: frames with a camera cue, frames with `cues['occluded']` True,
   and for each firing the nearest labelled object 0.5-80 m in front of it (report only).
2. Scene G3: G3_behind (s = 824 m) has no radar track in scene G, so the rule is never asked about it. A radar track
   (id 35) is added for it: a copy of G3_front's track 34 with every range +4.0 m. Firing share = r35 frames with
   occluded True / r35 frames with a cue.
   2b (report only): the rule queried directly at G3_behind's range in scene G without the added track.
3. Clear-track queries on the clean ride: every frame, Z in {40, 60, 80, 100, 150, 200, 300, 400, 500, 700} m, kept
   when the cue exists and no labelled ride object (5 labels) is between -2 m and Z + max(5, 0.03 Z) + 2 m ahead.
   Firing share of `view.occluded(Z)`.

**Pass marks (from the issue's proposal, confirmed now).** (2) share >= 0.50 on G3; (3) share < 0.01 on clear-track
queries. B3 passes only if both pass. Firing rates are reported either way.

**Known limits stated now.** The added r35 track copies the front person's noise exactly (perfectly correlated
radar); the exclusive blob assignment may give the front blob to r35, in which case the rule cannot fire by
construction (`occluded = (not blobs) and ...`). Ride and scenes are in-sample.
