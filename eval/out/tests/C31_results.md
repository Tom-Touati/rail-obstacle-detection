# C31 (#165) results: object entering the track late (radar part of test 2: added radar track, no image change)

Pre-registration: `C31_prereg.md` (frozen in `PREREG_FROZEN.txt` before the run). Run 2026-12-09, CPU, v16, cached
segmentation, harness `eval/tests/ride_harness.py`. Numbers: `<main>/runs/tests/C31/c31_numbers.json`, `c31_report.md`.

## Setup
Added radar track r95 (pattern of the near-person track T3 from its first report) for a still object on the track
from te = 60.5 s after the first radar report, at D = 150 / 60 / 30 m ahead (train ~8.4 m/s). Images unchanged.

## Numbers

| D m | first row (s after te / true range m / conf) | first alarm (>= 0.3) | max conf of r95 | mark |
|---|---|---|---|---|
| 150 | 1.62 s / 136.4 m / 0.16 | never | 0.16 | **FAIL** |
| 60 | 1.62 s / 46.4 m / 0.16 | never | 0.16 | **FAIL** |
| 30 | 1.62 s / 16.4 m / 0.16 | never | 0.16 | **FAIL** |

## Verdict
**FAIL** on all three entry ranges, as expected beforehand. The radar confirms the new object quickly (a row after
3 measured reports, 1.6 s, well inside the 2.4 s budget), but it never reaches the alarm level. At D = 30 m the first
row comes when the object is already 16 m ahead, below the 20 m bar, even if it had alarmed.

**Why (corrected 2026-12-09, audit pass 102 NA1).** The first version of this file said the object was radar-only
and sat at the floor because radar evidence alone tops out below 0.3. That was wrong about the mechanism. The test
is not radar-only in the solution's eyes: every one of the r95 rows has sources `radar+camera` (82 of 82 at
D = 150 m), because the camera computes a cue for the object's ground point. Radar alone would give p = 0.27 (prior
-2 + radar cap 1.0), as the pre-registration predicted. At D = 150 and 60 m the spot is in the camera's view and the
camera, seeing empty track there (nothing was pasted), adds negative evidence; the confidence falls to the 0.16 floor
(`RADAR_FLOOR_P`), where it stays. **At D = 30 m the spot is mostly not in view** (corrected 2026-12-09, audit pass
109 UA1): the feet are below the image bottom in 6 of the 7 frames with a camera cue, and every row is inside the
blind zone; the camera's negative evidence there comes from the visible rail beyond the spot (see the review section
below). Either way it is below 0.3, so the verdict is unchanged. This is the same "camera sees nothing, so
the score goes down" effect described in #166; with a real person in view the camera would push the other way,
which is what the GPU image part of test 2 will show.

## In-sample vs held-out
In-sample ride; synthetic radar track (pattern copied from a real track).

## Limits
- Lower bound without an image of the object. For D = 150 / 60 m a real person would also be in the camera's view and could raise the
  confidence; that image part (a pasted person stepping in) needs the GPU and is left to the GPU run.
- One entry time, one speed (8.4 m/s), one noise pattern (T3's first reports were measured back to back).

## Raw outputs scored (sha256, `<main>/runs/tests/C31/`)
```
7f57887623c5e3a7f9d34877937c9bb8f5270fd6114d9d78828910515ffd8643 *v16_D150.csv
efe911c27f369b91cff39e0c6f081b5a6ad6f4306f237931fecf19dd6feef3d3 *v16_D30.csv
64833691ce9d4be1fc07101099f2d4b7055cf7299fb3bededfbda29a80f40908 *v16_D60.csv
236548d3fdba008c829da9f1bdcb2526db4b8af79368656061fa625bded4b7fc *c31_numbers.json
```

## Review of PR #174 (2026-12-09, finding 5)
- "Radar-only" wording removed from this file: the object had a radar track only, but the solution's camera looked at
  its spot, so the rows are radar+camera. The frozen `C31_prereg.md` and `eval/tests/c31_late_entry.py` keep their
  original wording (they are hashed).
- **D = 30 m: every row is inside the camera's blind zone.** The 10 rows for r95 have ranges 16.2 m down to 1.2 m,
  all closer than the image bottom (~29 m), so the camera cannot see the object when it is reported. A replay with
  debug output (`<main>/runs/tests/C31/review_debug/`, not a scored run) shows why it still sits at 0.16
  (corrected 2026-12-09, audit pass 107 SA1; the first version said "the camera saw empty track there, -1.2"):
  while the track was being confirmed (29.7-19.6 m, before any row) the camera term was computed in 7 frames, but
  the object's foot point was **outside the image in 6 of them** (foot row 734.8-882.4 > 720; inside only at
  29.7 m, row 714.1). The cue is still computed while the foot row is less than half a person height below the
  image, and in each of those frames it read the rail band above the foot point as unbroken (no body hiding it,
  joint cue -2.05). So the camera kept pulling the score down to a camera log-odds of **-1.96** at 19.6 m, mostly
  about a spot it could not see. After that (foot row too far below the image) no camera evidence is added and the
  term decays slowly (-1.85 at confirmation, -1.40 at the last row, 1.2 m ahead; corrected after audit pass 108 TA3). Radar log-odds reach 1.0, so p stays below the
  0.16 floor and the floor is reported. At D = 150 m the camera term saturates at -4.0 while the object is in view.
