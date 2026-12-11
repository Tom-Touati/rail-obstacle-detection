# v25: x4 far crop and aligned past frames, scored against v16

Protocol: `v25_prereg.md` (frozen) and `v25_amendments.md` (A1-A8). `evaluate.py` was not read or run. `solution/` and the submission are unchanged.

**FAIL: R1 (18 false-alarm frames on the ride, limit 0), R5 (35 wrong person rows, limit 0) and S2 (1151 s of false alarm in the suite, limit 330 s).** All other frozen criteria pass, and the gain condition is met (far person labelled at 657 m instead of 428 m).
Not for adoption as it is. It is the reference for later candidates because of the range gain.

## 0. Reference numbers (v25 = `V25_CROP=1 V25_STACK=1`, whole-frame dev cache, crops live on the T4)

| measure | v16 | v25 | frozen criterion | v25 |
|---|---|---|---|---|
| ride false-alarm frames (>= 0.3) | 0 | 18, all on turnout 2 | R1: 0 | **fail** |
| wrong person rows on the ride | 0 | 35 (tripod 20, turnout 2 15) | R5: 0 | **fail** |
| first steady alarm, near / far person | 445 / 428 m | 686 / 657 m | R2: v16 - 5 m | pass |
| first person label, near / far person | 439 / 428 m | 671 / 657 m | R3: v16 - 5 m | pass |
| coverage 0-400 m, near / far person | 1.00 / 1.00 | 1.00 / 1.00 | R4: v16 - 0.02 | pass |
| tripod coverage 0-100 / 100-200 / 200-400 m | 0 / 1.00 / 0.31 | 0 / 1.00 / 0.31 | R4: 1.00 at 100-200 m | pass |
| coverage 400-700 m, near / far person / tripod | 0.15 / 0.10 / 0 | 0.40 / 0.27 / 0.11 | gain: +0.10 | met |
| coverage 700+ m, near / far person | 0 / 0 | 0 / 0 | - | - |
| share of available distance, near person: first radar echo 815 m / eye 800 m | 55 / 56 % | 84 / 86 % | report only | |
| share of available distance, far person: first radar echo 960 m / eye 800 m | 45 / 54 % | 68 / 82 % | report only | |
| seconds late after the radar echo / the eye, near | 44 / 42 s | 15 / 14 s | report only | |
| seconds late after the radar echo / the eye, far | 63 / 44 s | 36 / 17 s | report only | |
| suite hazards alarmed | 178 of 289 | 198 of 289 | S1: >= 178 | pass |
| suite false-alarm time | 329 s | 1151 s | S2: <= v16 + 1 s | **fail** |
| suite mean first person range / coverage 0-400 m | 219 m / 0.34 | 506 m / 0.37 | report only | |
| causality check (4 cuts) | - | PASSED | C1 | pass |
| switches off = v16 byte for byte | - | yes | B0 | pass |
| time per frame, live on the idle T4, median / p95 | 290 / 294 ms | 401 / 476 ms | report only | |
| added by the crop pass, mean per frame (1.7 crops, at most 4) | - | 61 ms GPU + 23 ms CPU |  report only | |

"Eye" = the range where one reader, who knew where to look, could see the persons in an enlarged crop: hindsight.

**Where the false alarms come from.** Turnout 2 lies 51 m in front of the ride's near person. Beyond 400 m that is only a few image rows, inside the foot-row tolerance, so the crop at the turnout's range shows the real persons and the evidence is credited to the turnout. It carries 18 of 18 false-alarm frames on the ride and 4,111 of 6,090 in the suite
(464 in v16); the phantom radar track of scene A carries most of the rest (1,840 against 1,081). The crop finds people; it cannot tell at which radar range they stand. The review's point that the evidence threshold is too low (15 % of CHECK clear windows) adds to it.

**Caution on the suite gain.** The scenes are built on the first 450 ride frames, where the ride's own persons stand at the end of the track, inside the gate of far pasted objects (A5). Part of the longer person range and of the extra alarms can come from them. The ride itself is not a clean test either: the crop idea was noticed on these two persons.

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

The verdict and the reference numbers are in section 0; every criterion and all 83 packages are in `v25_final.md`, the causality output in `v25_causality.txt`.

## 5. Deviations and limits

See A1-A8. The main ones: two FAR tables were void or superseded and their CHECK halves had been seen; after that g, median, 9-frame super-resolution and 3-frame mean were not rerun; the colour cue was tested on the superseded set only; robust weights were not compared with equal weights (c uses robust weights); intervals treat dependent windows as independent;
the x4 crop idea came from the ride's two persons, so the ride is not a clean test of it; the evidence threshold does not transfer (15 % of CHECK clear windows instead of 5 %). From the independent review (A8): the person step has no forgetting beyond 565 m, so a person label can stick there; the far set has a smaller placement error than the ride; its halves hold only 15 and 5 different real people.
Timing: full ride, segmenter live, nothing else on the machine (`v25_timing.txt`). Both versions are slower than the 200 ms between frames. The live v25 rows equal the dev-cache rows byte for byte.
