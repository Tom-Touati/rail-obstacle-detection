# v25: x4 far crop and aligned past frames, scored against v16

Protocol: `v25_prereg.md` (frozen) and `v25_amendments.md` (A1-A8). `evaluate.py` was not read or run. `solution/` and the submission are unchanged.

@@VERDICT@@

## 1. Was smearing the cause of v24's loss?

Partly. v24's placement of past frames was poor, but fixing it does not make averaging better than one frame.

Alignment error on label-free ride background (480 frame pairs, 1-8 frames apart, held-out corners), in source px:

| method | median | 90th percentile |
|---|---|---|
| v24 geometry (row from INS pitch, column from the rail mask) | 2.12 | 16.0 |
| v24 + its phase correlation (2 px limit; accepted in 49 % of pairs) | 1.64 | 16.0 |
| same correlation without the limit | 0.41 | 0.92 |
| ECC on the horizon strip | 0.95 | 3.17 |
| corner tracking + RANSAC, then correlation on a ring at the object | 0.20 | 0.58 |
| corner tracking + RANSAC, direct | **0.08** | 0.23 |
| the same, chained over consecutive frames (used: one registration per frame) | **0.17** | 0.48 |

* The four suspicions: (1) confirmed, and the column is the bigger problem: the mask centre is extrapolated past the mask's reach, which gives the 16 px tail. The row error is only 1.3 px. (2) confirmed: half the corrections were refused. (3) only partly: the whole-crop correlation
  gives 0.41 px once the limit is gone. (4) true of the code, but with good alignment equal and robust weights were not compared separately. Signs and pixel-centre conventions of the v24 code are correct.
* Thin structure keeps 0.89 of its contrast after averaging 5 aligned frames, 0.60 with the v24 geometry.
* Dose test (aligned mean of 5 plus extra shifts, mean detection beyond 250 m, DEV / CHECK): 0 px 85 / 81 %, 1 px 83 / 83, 2 px 71 / 81, 3.7 px 52 / 75, v24 geometry 81 / 81. By the pre-registered 15-point rule, smearing with the v24 error is **not** the cause on this set (4 and 0 points).
  The set has small v24 errors (median 1.2-1.4 px), because it lies on the first 342 m of the ride; on the ride's own persons, where the v24 error has its tail, the v24 mean finds 23 of 30 windows up to 450 m and the aligned mean 30 of 30 (report only).

## 2. Far objects: what several frames give once aligned

Detection of persons at 5 % false alarms on clear windows (60 persons and 150 clear windows per half; 12 persons per bin):

| method | DEV mean > 250 m | CHECK mean > 250 m | CHECK 450-600 m | CHECK 600-800 m | 50 % range DEV / CHECK | GPU ms | CPU ms |
|---|---|---|---|---|---|---|---|
| a whole frame, one frame | 62 | 44 | 17 | 8 | 541 / 426 m | 250 | - |
| b x4 crop, one frame | 88 | 79 | 83 | 42 | 783 / 686 m | 32 | 1 |
| c aligned mean of 5 | 85 | 81 | 83 | 50 | 736 / 730 m | 32 | 18 |
| d super-resolution, 5 frames | 85 | 81 | 83 | 50 | 807 / 730 m | 32 | 96 |
| e mean of 3 aligned probability maps (chosen) | 90 | 81 | 83 | 50 | 872 / 730 m | 32 | 1 |
| e the same, 5 frames | 92 | 81 | 83 | 50 | 847 / 730 m | 32 | 1 |
| f evidence summed over 10 aligned crops | 88 | 81 | 83 | 50 | 799 / 730 m | 32 | 1 |

(ms per crop on the T4; registration of a new frame adds about 20 ms CPU per frame. Full table with intervals, `v25_far_table.md`. 50 % ranges above 800 m are extrapolated.)

* **The x4 crop is the gain; the extra frames are not.** Each multi-frame method is within 1-2 of 48 persons of the single crop in each half.
* Real persons in video only: whole frame 10 of 20 beyond 250 m in each half, one crop 19 of 20, aligned methods 19-20 of 20. These are few different people (15 in DEV, 5 in CHECK), they stand in groups (a neighbour in the gate can be credited), and the whole-frame method is handicapped there by the tiled test image.
* Physical limit: at 13-18 px (450-600 m) 83-92 % are found, at 10-13 px (600-800 m) about half, with or without stacking. Pasted persons at 10-13 px: 1-3 of 7.
* Non-person objects are not found reliably by any method (DEV up to 33 %, CHECK up to 17 % beyond 250 m, 3 per bin).
* At a strict score (mean person probability >= 0.2) stacking adds nothing either.

Old against new numbers (mean beyond 250 m, DEV / CHECK). The second table was measured on ride windows in which the ride's own persons, 800-1140 m ahead, stood inside the gate (A5):

| method | second table (superseded) | third table (valid) |
|---|---|---|
| a | 48 / 42 | 62 / 44 |
| b | 88 / 83 | 88 / 79 |
| c, 5 frames | 83 / 92 | 85 / 81 |
| e, 9 frames | 90 / 94 | 90 / 81 |
| f, 10 frames | 90 / 94 | 88 / 81 |

So the apparent multi-frame gain on CHECK (+11 points) was the ride's own persons. The winner under the frozen rule changed from f to e with 3 frames.

## 3. A correction to v24

v24 reported false persons on 9 % / 7 % of "clear track" queries at 200-400 / 400-700 m for the x4 crop. Split by what stands in the tested image box: 0 of 409 where no ride person nearer than 800 m is in it, 72 of 488 where one is. They were real people. The same holds for its whole-frame figure (0 of 409 and 31 of 488).

## 4. Final test (once), generated by `eval/v25_final_score.py`: `v25_final.md`

@@FINAL@@

## 5. Deviations and limits

See A1-A8. The main ones: two FAR tables were void or superseded and their CHECK halves had been seen; after that g, median, 9-frame super-resolution and 3-frame mean were not rerun; the colour cue was tested on the superseded set only; robust weights were not compared with equal weights (c uses robust weights); intervals treat dependent windows as independent;
the x4 crop idea came from the ride's two persons, so the ride is not a clean test of it; the evidence threshold does not transfer (15 % of CHECK clear windows instead of 5 %).
