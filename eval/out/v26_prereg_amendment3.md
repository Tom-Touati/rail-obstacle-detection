# v26 amendment 3 (2026-12-11): geometry again: carried curvature map (A2), slow realistic curves, fresh CHECK frames

Written and hash-frozen before any number of the new model A2 or of the new tests is computed. Earlier files are not edited.

## Why
1. The user's look at `v26_third_look_anchor.png`: the far part of the expected rail bends left in ride frames 630-715 and in scene H although the track
   is straight there. The second (far) curvature of A1 followed noise at the end of the mask.
2. The setting used for that picture (A1 with MAX_DK 1/60000 per frame) was chosen post hoc, and the carried bend test was invalid (a sudden bend against a per-frame limit).
   A1's CHECK frames have been seen. A1-posthoc is therefore only a comparison here.

## Model A2 (`solution_v26/railblob.py`)
* Anchor as in amendment 2 (x0, heading fixed). The curvature is kept as a function of position **along the track** (cells of 5 m on the odometer), so what was
  seen far away is carried into the near field when the train gets there; unseen cells take the nearest seen value.
* Per frame: near correction d0 (uniform change of curvature), limited to RATE x metres travelled (first frame: free), penalty W_DK = 30 points per 1/500 m^-1 towards the carried value;
  INS curvature as a second, half-weight penalty.
* Second curvature d1 beyond a break at 40, 70 or 100 m: **only with clear support**: the score of the rows beyond the break must rise by at least GAIN points (100 x share of rows) over keeping the near curvature. Otherwise d1 = 0. Accepted d1 enters the map with gain 0.3 per frame.
* Uncertainty: all curvature changes whose score is within 3 points of the chosen one give a lateral spread at each range; the judged band is shrunk by it, and rows where less than half of the band is left are not judged (no blob there). No fixed 110 m limit; hard cap 200 m.

## Tests
* **D, slow damage (replaces part A's carried mode):** ride clear frames; the damage P1-P4 of part A is fixed on the ground and stays in the mask for the last 25 frames while the train drives towards it. Measure: |centre damaged run - centre undamaged run| at the last frame at 20 / 40 / 80 m. Range of the damage is drawn at the last frame.
* **C, slow curve (replaces the invalid bend test):** ride clear frames, train speed as driven. Synthetic curve at a fixed place on the ground: straight, then a 60 m transition to 1/R (R in {300, 500, 800, 1500} m, left and right), then constant. The train starts 110 m before the curve and drives 150 m. The mask rows are shifted by the true lateral position seen from the (turning) train.
  INS curvature = true curvature under the train over the last 2 s + noise sd 1/20000. Measure: |centre - true centre| at 20 / 40 / 80 m over all frames (with 80 m ahead inside the mask).
* **N, natural single frames** (RailGoerl24 `S` frames, OSDaR23 vegetation curve), no history: |centre - mask centre| on rows whose width is 0.85-1.15 of one band, at 15-30, 30-50, 50-80 m.
* Baseline in the same runs: A1 with the post-hoc setting.

Sets: **DEV** = ride frames i = 101 + 12 k (D), start frames 60 and 110 (C), N: `S` frames of the DEV list of `turnout_iter_sets.json`.
**CHECK (fresh)** = ride i = 104 + 12 k with seed 303 (D), start frames 85 and 135 with R in {400, 600, 1000, 2000} (C), N: `S` frames of the 12 scenarios never used so far ("untouched") and OSDaR23 sequence 19 (curve).
Limit: all ride frames are one straight track, 3 frames from frames used earlier; the curve shapes, damage draws and the N frames are new.

## Choice and marks
* DEV grid, once: RATE in {1/100000, 1/40000, 1/20000} per metre x GAIN in {5, 10, 20}. Lowest J = mean over 20 / 40 / 80 m of p90(D) + p90(C, all R) wins.
* Straight-track mark (the user's complaint): in the undamaged runs of D, the centre at 100 and 150 m stays within 0.25 / 0.6 m (p95) of the straight line. Reported for A1 too.
* CHECK once with the chosen setting. **Pass:** D p90 <= 15 / 15 / 40 cm; C p90 <= 15 / 15 / 40 cm for R >= 500 m; straight-track mark; N p90 not worse than A1's + 2 cm in any band. If a mark fails, it is reported as failed and the model is used only if it is better than A1-posthoc on D, C and the straight mark.
* Ride frames 630-775 and their persons: looked at only, after the choice.
