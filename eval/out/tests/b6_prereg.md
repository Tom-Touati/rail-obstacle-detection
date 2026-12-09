# B6 (#107) pre-registration: a person emerging from behind a mast

Pre-registered 2026-12-09, before any package was generated. Common protocol: `gpu_batch_common.md`.
Versions: v16 (submitted), v18, v19 defaults.

## Scenes (`eval/inject_synth4.py`, SCENES b6_*)

A drawn 0.3 m x 6 m mast stands 0.5 m in front of the person's position at lateral lat0. The person (far-person cut-out) is
absent while the antenna is farther than Z0 from it; at the first frame within Z0 it appears at lat0 (about half hidden by
the mast) and walks linearly to lat1 in 3.0 s, then stands there. Masts are not labelled (scenery, like the real masts).

| package | person 1 | person 2 |
|---|---|---|
| b6_a | s 520 m, Z0 150 m, lateral +2.0 -> +0.3 m | s 760 m, Z0 300 m, +2.0 -> +0.3 m |
| b6_b | s 520 m, Z0 300 m, -2.0 -> -0.3 m | s 760 m, Z0 150 m, -2.0 -> -0.3 m |

Radar (late start): no report before the person's lateral is within 1.0 m of the centre line (the radar is gated to the
track). Main variant `''`: the weak turnout-1 pattern **T4** (as the issue says; the real T4 is only measured below 109 m).
Secondary variant `__t2`: the turnout-2 pattern T2 (measured from 806 m) with the same late start. 2 GPU packages; 4 scored
packages x 3 versions = 12 runs.

## Pass mark

* **M1 (issue):** first alarm range >= **100 m** (braking distance at line speed, about 8.5 m/s, with margin) for each of
  the 4 emerging persons in the main (T4) variant. A version passes B6 if all 4 pass.
* Reported, not a mark: the same for the T2 variant; first row and first row >= 0.16; first labelled person; the time from
  appearance to the first radar report.
