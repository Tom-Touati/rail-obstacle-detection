# Rail-track segmentation vs the train's own path

Offline study: how far ahead does a pretrained segmentation model find the train's own track?

## Method

1. **Model.** `facebook/mask2former-swin-large-mapillary-vistas-semantic`, pretrained on street scenes, not fine-tuned. Its "Rail Track" class (id 12) is used, scored per pixel. All 778 frames were run at native 1280×720 on a Tesla T4 in fp16, at 0.41 s per frame (`segment_rails.py`).
2. **Reference ("the actual rail").** For each frame, the GNSS/INS positions the train passes through *later* are projected into the image with a pinhole model: east/north/altitude relative to the current position, rotated by the current heading. This gives the centreline of the train's own track at each along-track distance s. It is hindsight data, used offline only.
3. **Camera mounting fit.** Fitted only on rows that show 30–100 m ahead: the mask's left and right edges are matched to the projected centreline ± a fitted half-width, using robust least squares.
   - First result, with the nominal camera (f 4253 px, h 2.4 m): yaw −0.67° (camera turned left), pitch −0.35° (looking slightly up), lateral offset −0.10 m, half-width 0.91 m. The median edge residual is 2.8 px over 4,348 rows.
   - Roll is fixed at 0. It is near-degenerate with yaw and lateral offset on a straight track: fitting it gave the same residual and ran to its ±5° limit.
   - Adding the INS pitch and roll changes did not help (2.84 px vs 2.78 px).
4. **Scoring.** Beyond 100 m, a reference point counts as found if the nearest mask run in its image row is centred within 1 m (laterally) of the reference.

## Results (calibrated camera: f·h = 10572 px·m ± 1.5 %, from `tools/calib/calibration.json`)

`python tools/rails/rail_eval.py --seg tools/rails/seg_m2f --fit-every 5 --ins-attitude off --calib tools/calib/calibration.json`

- **Camera mounting fit (30–100 m band only).** f = 4655 px, h = 2.271 m and roll = 1.01° come from the calibration (roll sign converted to this script's convention, so −1.01 here).
- **Fitted on top of that:** yaw −0.63°, pitch −0.36° relative to gravity-level, lateral offset −0.06 m, band half-width 0.86 m. The median edge residual is 2.9 px over 4,400 rows.
- **Consistency check.** The calibration gives pitch +0.06° relative to the rail plane. The 0.42° between the two pitches matches the ~0.8 % rise of the track ahead (0.47°).

| distance band | found | lateral error, median | p90 \|error\| |
|---|---|---|---|
| 30–100 m (fit band) | 100 % | +0.01 m | 0.15 m |
| 100–200 m | 100 % | +0.03 m | 0.26 m |
| 200–400 m | 93.6 % | +0.07 m | 0.34 m |
| 400–700 m | 13.6 % | +0.09 m | 0.47 m |
| 700–1200 m | 0 % | — | — |

- **Continuous reach** over the 323 frames that have more than 600 m of path ahead: p10 375 m, median 415 m, p90 504 m.
- **With the nominal camera** (f·h = 10207, 3.5 % low; kept in `seg_m2f/eval_nominal/`): 90.5 % found at 200–400 m, 11.4 % at 400–700 m, reach median 410 m. Calibration moves the distance axis by a few percent and does not change the picture.
- Where there is a mask, it is on the right track: with a 2 m tolerance instead of 1 m, the numbers barely change. Late in the ride the train stops, so the reference path itself gets short. Frames 600+ are capped by that, not by the model.

## Why it stops where it does (see `seg_m2f/eval/far_crops.png`)

- **Vertical compression.** A ground point's row below the horizon is f·h/R, so one image row covers about R²/(f·h) metres along the track. That is about 6 m at 250 m, 25 m at 500 m and 100 m at 1 km. Beyond about 400 m the whole track is squeezed into about 15 rows near the horizon. That limits any image-based method there, not just this model.
- **The bridge.** In the early frames the mask stops at the bridge, at the edge of that compressed zone.
- **Obstacles.** In frames 400–550, the mask stops at the two people standing on the track: they hide the rails. The 200–400 m misses come from there. A mask that stops short where the INS path continues is a usable obstacle cue.

## Caveats

- **The distance axis depends on f·h.** This fit cannot determine it (for ground points f and distance scale together), so it is taken from `tools/calib/` (1.5 %, 1 sd).
- **The per-frame horizon moves.** It shifts with cab pitch and track profile, sd 3.7 px per the calibration. That is about 3.5 % of range at 100 m and about 10 % at 300 m. The INS path reference already contains the track profile; cab pitch jitter is not modelled here.
- **The reference is the GNSS antenna's path.** Lateral antenna offset is absorbed into the fitted lateral offset. Antenna noise (σ ≈ 5 cm) is small compared with these errors.
- **Same ride for fit and score.** The fit uses only the 30–100 m rows and the score uses 100 m and beyond, but both come from this one ride.
