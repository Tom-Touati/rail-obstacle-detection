# N14: distance of persons only the camera sees. Plan, frozen before any variant was scored

Baseline v25 (`CameraOnly` in `solution_v25/confidence.py`): distance = median of the last 15 foot-row distances.

## Known before this plan (disclosure)
- Hour-2 check (median against 25th / 10th percentile, true horizon) in scenes B, A, G, F, J. So A and J are not fully fresh.
- v25 baseline on DEV with its own horizon: 50 % of 534 camera-only rows are outside the gate. 24 of these rows opened as images.
- **Scene fault found:** the pasting puts the feet on the rail-top plane (camera 2.271 m up, F = 10572), the solution expects feet on the
  ballast 9 cm lower (F = 10994, confirmed on the ride by radar within 1 m). Every pasted person is therefore 4 % too far for any
  solution: more than the 3 % gate. With the matching plane v25 has 21 % of rows outside, not 50 %. A low percentile would be
  rewarded for cancelling this fault. So all choices are made with `F_FOOT = 10572` in the scenes ("matched plane",
  `PERCEPTION_OVERRIDE`), and the scenes as they are get reported beside it. The solution keeps 10994.

## Data
- DEV: scenes B, F, G. CHECK (read once): J, A, E. Radar echoes of persons removed in all; v25 code unchanged otherwise.
- The pasted feet move with the INS pitch only (left-over 2.9 px sd). Real per-frame horizon jitter is 3.7 px, so every variant is also
  scored with extra horizon noise (sd 2.5 px, correlation 0.75 per frame, 10 fixed seeds). "DEV score" = mean of clean and noisy.
- Outside CHECK: RailGoerl24 fixed-camera recordings with clean geometry and a person standing still. No odometry and distances off
  by 20-40 %, so only the relative foot-row distance error against the labelled box is used, no absolute distance.
- Ride (all radar removed): report only, read after the choice, chooses nothing.

## Deciding number
Share of camera-only rows within max(5 m, 3 %) of **their own person** (by image position, not by nearest distance), and the median range
error, against v25. Also: number of rows inside (hiding rows must not win), changes of object id, 10-90 % range of the error.

## Iterations (at most 5)
1. Percentile 10 / 25 / 40 of the last 15.
2. One position fitted to all foot rows of the track so far (robust, in image rows, so near frames weigh more), window 15 / 40 / all.
3. Head and height: (a) assumed 1.7 m, (b) size change over travelled distance (height unknown); accuracy of each by distance, and
   whether adding it to 1-2 helps.
4. Painted-over feet: the person's own height learnt on the track replaces the foot when the marked area suddenly gets shorter.
5. Best combination and its reported uncertainty (does the 80 % range contain the truth in 70-90 %?).

## Pass rule
DEV: share outside at most half of v25's in the DEV score, rows inside not fewer than v25's, no person with 20+ rows worse by more than
10 points. CHECK: share outside lower than v25's over J + A + E, child J not worse, median error not larger than v25's by more than 1 m.
Simplest variant within 2 points of the best wins. Otherwise "no gain". Ties and small differences: the same persons give
neighbouring rows, so the count that matters is persons (DEV 8), not rows.
