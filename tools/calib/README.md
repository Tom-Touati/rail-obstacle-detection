# Forward camera calibration (`tools/calib/`)

Offline calibration of the forward camera for this ride. It uses only `frames/` + `frames.csv`, `ins.csv` and
`radar.json`, and never reads `evaluate.py`. Calibration is a property of the installation, so the whole ride is
used with hindsight. The result is `calibration.json`. Every number there has an sd, the method that produced it,
and the data it came from.

## Result

| quantity | value | sd | how |
|---|---|---|---|
| **F = f·h** (rail-top plane) | **10572 px·m** | 159 (1.5 %) | ground-feature motion between frames + INS odometer travel |
| F, ballast between the rails | 10994 px·m | 167 | same fit; the four-foot ballast is 0.09 ± 0.03 m below the rail tops |
| h (camera above rail tops) | 2.271 m | 0.025 | image spacing of the two rails (independent of f) |
| f | 4655 px | 87 | F / h (nominal 18.5 mm / 4.35 µm = 4253 px is about 9 % low) |
| rail vanishing point (u_vp, v_h) | (670.3, 355.3) px | per-frame sd 3.7 px each | intersection of the rail-head edge lines |
| yaw | −0.37° | 0.25° | + = optical axis right of the track; the track VP is 30 px right of the image centre |
| pitch | +0.06° | 0.25° | + = looking above the rail-plane direction |
| roll (relative to the rail plane) | +1.0° | 0.3° | + = clockwise seen from behind (right side down); from the left/right rail F balance |
| cx, cy | 640, 360 | 20 px | assumed image centre: not observable on this ride |

Projection of a rail-top point at depth Z (from the camera) and lateral offset X (+ right):
undo the roll by rotating image points about (u_vp, v_h) by −roll (formula in `calibration.json`).
Then `v − v_h = F / Z` and `u − u_vp = f·X / Z`.
Yaw and pitch are given only for reference. Projection uses (u_vp, v_h) directly, so it does not depend on cx, cy.

**Range from an image row:** `Z = F / (v' − v_h)` with v' the de-rolled row. Use F = 10572 for points on the rail
tops and about 10990 for a foot point on the ballast between the rails. Using the rail-top F for ballast points makes
ranges about 4 % short. Ranges are from the camera; the camera→GNSS-antenna offset is unknown here.

## Method

Run from the package folder, in this order (matching takes about 12 min on CPU; the rest takes seconds to a minute):

```
python tools/calib/match_ground.py     # SIFT matches, frames i -> i+k (k=1..3), speed > 6 m/s  -> out/matches.npz
python tools/calib/rail_lines.py       # rail-head edge lines per frame                        -> out/rail_lines.csv
python tools/calib/fit_fh.py           # first single-plane F fit, per-pair shifts             -> out/fh_fit.json
python tools/calib/robustness.py 1.0   # joint-fit sensitivity to settings/subsets             -> out/robustness.json
python tools/calib/vertical_tilt.py    # tilt of vertical structures (gravity roll check)      -> out/vertical_tilt.json
python tools/calib/far_vp.py           # near vs far rail vanishing point                      -> out/far_vp.json
python tools/calib/summarize.py        # roll scan + final joint fit + INS check               -> calibration.json, out/fh_profile.png
python tools/calib/overlay.py          # distance ticks + projected rails on frames            -> overlays/
```

Dependencies: numpy, opencv-python-headless (SIFT, LSD), matplotlib; it reuses `tools/dashboard/build_data.load_ins()`.

1. **Travel between frames.** The odometer is integrated INS `speed_mps`. Frames are every 5th of a 25 fps camera
   (mean interval 200.005 ms). Receive-time jitter is a few ms, so each exposure interval is the receive interval
   rounded to a multiple of 40 ms. Travel d is the integral of speed over that interval. Typical d is 1.7 m per
   frame at 8.4 m/s.
2. **Rail lines → h and vanishing point** (`rail_lines.py`). The track is straight for the whole ride (INS heading
   186.2° ± 0.1°). The sun is on the right, so each rail casts its shadow to the left, and the left edge of each
   rail head is a sharp dark→bright step on both rails. (The bright→dark step left of the right rail is a shadow
   edge. An early version used it and got h ≈ 2.45 m with large scatter.) Per frame, both edges are fitted as
   straight lines over rows 470–712 by grid search on the summed signed horizontal gradient. The spacing is
   (s_R − s_L)(v − v_h) = W (v − v_h)/h with W = 1.435 + 0.072 m (gauge + 60E1 head width), so h follows without f.
   716 of 778 frames pass the edge-score and turnout filter. Their median is h = 2.271 m (IQR 2.257–2.285).
3. **F from ground motion** (`match_ground.py`, `fit_fh_joint.py`). SIFT on rows ≥ 380 uses the ratio test (0.75),
   a mutual check, and requires downward motion. Ballast here mostly covers the sleepers, so the texture is
   random and aliasing on the 0.6 m sleeper pitch is not a problem. The data is 1.38 M matches in 1815 pairs. A point
   on a surface at depth h_s below the camera has v − v_h = f·h_s/Z and moves to a/(1 − a·d/F_s). The fit is
   `v2 = v_h + dy_p + a/(1 − a d/F_c)`:
   - one vertical shift dy_p per pair (cab pitch jitter, sd 2.4 px), shared by all matches in that pair;
   - one F_c per lateral class: bins of r = (u − u_vp)/(v − v_h), plus the two rail-head strips found in step 2;
   - alternating robust updates (truncated squared residual, 2 px), with a 20 s block bootstrap for the sd.

   **Why joint:** the track bed is not one plane (see `out/fh_profile.png`). A single-F fit over all bed matches
   gives 10757, and fitting the rail strips with shifts estimated from other surfaces gave 10780–10960. The
   per-pair shift trades off against F when the surfaces are mixed. The joint fit removes that.
4. **Roll** (`summarize.py`). Rolling the camera puts the two rails at different depths below it, so F_left − F_right
   is linear in roll. Scanning the de-roll angle gives −124 px·m per degree, zero at +1.01°. The fitted F of both
   rails together barely moves with roll (10547–10594 for roll −1.5° to +2°).

## Checks

- **Surface profile** (`out/fh_profile.png`, `out/fh_profile.csv`). F across the track has its two minima, the highest
  surfaces, exactly at the rail-head strips that `rail_lines.py` found independently. The four-foot ballast sits
  about 0.09 m lower and the shoulders are lower or higher in places. This both confirms the method and shows which
  plane F refers to.
- **Left/right and subsets** (`out/robustness.json`, at roll 1°). Rails: 10582 / 10578. Clip 1 px / 4 px: +0.2 / +0.1 %.
  Rows ≥ 60 px below the horizon only: +0.05 %. Gaps k = 1/2/3: +0.4 / −0.3 / −0.5 %. First/second half of the
  ride: +0.3 % each. Horizon moved ±3 px: ∓1.0 %.
- **Far field.** Using only matches less than 150 px below the horizon (Z > 70 m) gives +2.8 %. The far rails
  (rows 395–470, `far_vp.py`) put the vanishing point only 0.4 px lower than the near rails at the median. Per frame
  it moves ±3 px with the track profile and cab pitch. Half of the far-field offset is carried in the F sd as a
  systematic.
- **Travel scale.** Odometer 1121.59 m against GNSS path 1121.47 m over the moving part. All 5 radar tracks
  (static targets on the track) shrink against the odometer with slope −0.9998 to −1.0004, rms 0.3 m.
- **Independent check on f.** Frame-to-frame image shifts follow INS pitch changes (next section) with OLS gain
  86–91 px/deg for 2–3 frame gaps. f = 4655 predicts 81 px/deg and the nominal 4253 predicts 74. This supports
  the larger f, though INS noise makes it a weak check.
- **Roll against gravity** (`vertical_tilt.py`). 11.7 k near-vertical LSD segments (fence posts, poles) lean
  top-left by 1.50° ± 0.04°, the same in both image halves. The camera is therefore rolled about 1.5° clockwise
  relative to gravity and about 1.0° relative to the rails, which suggests ~0.5° of track cant. INS roll reads a
  near-constant 1.7°.
- **Overlays** (`overlays/frameNNNN.jpg` plus 2× far-field crops `_far.jpg`). They show distance ticks at
  30–1000 m and the projected rail-head centre lines. The projected rails sit on the real rails from the image
  bottom to the vanishing point in all six frames (60, 200, 330, 420, 520, 640).

## INS pitch and roll in the image

- **INS pitch changes are visible.** The per-pair vertical image shift correlates with the INS pitch change over
  the same interval: r = 0.60 / 0.71 / 0.80 for 1 / 2 / 3 frame gaps.
- **Sign.** INS pitch increasing (nose up) moves image content down (v increases), as expected for a camera fixed
  to the body.
- **Lag.** The best lag is 150–200 ms: a frame matches the INS sample 150–200 ms before its `time_ms`. This is
  consistent with frame time being receive time.
- **Absolute angles are not usable.** Absolute INS pitch (~0.6°) and roll (~1.7°) are nearly constant and are not
  the camera-to-track angles. The rail horizon also moves with the track profile ahead, which the INS cannot see.

## Comparison with the earlier rail-mask fit

The earlier fit (f nominal, h = 2.4, roll fixed at 0) gave yaw −0.67°, pitch −0.36°, lateral −0.10 m.

- **Yaw:** this calibration gives −0.37°. Both say the camera is turned left of the track, but that fit's yaw
  traded off against its lateral offset and its wrong f·h.
- **Pitch:** that fit's pitch is the angle that best placed the 30–100 m band with F = 4253 × 2.4 = 10207, which is
  3.5 % below 10572. Here the horizon row is measured directly (355.3), so pitch is +0.06° ± 0.25°, and the
  ± comes from the unknown principal point.
- **Roll:** that fit fixed roll at 0, but roll is +1.0° and should be included.

## Still uncertain

- **Long-range accuracy is limited by the per-frame horizon, not by F.** The rail vanishing point moves 3.7 px
  (sd) from frame to frame. At Z = 100 m (106 px below the horizon) that is 3.5 % in range, and at 300 m about 10 %.
  A per-frame horizon from the rails, or INS pitch changes at a 150–200 ms lag, is worth more than refining F.
  F itself is 1.5 % (1 sd), dominated by the far-field offset.
- **Which surface.** F refers to the rail-top plane. Feet on the ballast need about +4 % (the four-foot F). The
  depth of the cess outside the track varies.
- **f and h separately.** Their ratio rests on W = 1.507 m and on the edge identification: rounded head corners,
  60E1 against 54E1 (70 mm). That gives about 1 %. Downstream range only needs F.
- **Principal point.** cx and cy are assumed to be the image centre, and there is no distortion model. Rows 25–370
  px below the horizon agree to within 0.7 % in the single-plane fit (`out/fh_fit.json`, `by_row_band`), so radial
  distortion is small near the track.
- **Offsets.** Camera→GNSS antenna and camera→radar offsets are not measured here; they show up as a constant range
  bias.

## Files

- Scripts: `match_ground.py`, `rail_lines.py`, `fit_fh.py` (first single-plane fit and per-pair shifts),
  `fit_fh_joint.py` (the F estimate; also run with a roll argument), `robustness.py`, `vertical_tilt.py`,
  `far_vp.py`, `summarize.py`, `overlay.py`.
- `out/`: intermediate results. All are regenerable; `matches.npz` is 15 MB.
- `calibration.json`, `overlays/`.
