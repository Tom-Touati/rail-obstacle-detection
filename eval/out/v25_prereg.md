# v25: aligned past frames + x4 far crop as a second camera pass. Frozen pre-registration

Status: FROZEN 2026-12-10 before any detection score of v25 (no crop has been segmented for v25 yet). SHA-256 in
`eval/out/v25_prereg.FROZEN.txt`. Later changes are dated amendments in `eval/out/v25_amendments.md`, written before the scoring
they affect. Post-hoc results are labelled post-hoc. `evaluate.py` is not read or run; `solution/`, `results.csv` and other
candidates are not changed.

## What was already known or looked at (disclosure)

* The x4 crop idea was noticed on the ride's two persons (v24 far-stack study: 93 % against 62 % at 200-400 m). The ride result
  for it is therefore NOT a clean held-out test. The tables of v24 were read in full.
* Step 1 (alignment error, no segmenter, label-free ride background, `eval/v25_align_error.py`,
  `eval/out/v25_align_error.txt`) was run before this file. 480 frame pairs, ages 1-8 frames, held-out features: v24 geometry
  median 2.12 px (p90 16 px, mostly the column: the mask centre extrapolated past the mask's reach), v24 with its phase
  correlation 1.64 px (accepted in 49 % of pairs), same correlation without the 2 px limit 0.41 px, ECC on the horizon strip 0.95
  px, KLT + RANSAC 0.08 px, KLT + ring NCC 0.20 px, KLT chained over consecutive pairs 0.17 px (0.15 px at ages 3-4). Contrast of
  thin structure kept after averaging 5 frames: 0.60 (v24) against 0.89 (KLT). Target (<= 0.3 px) met, so KLT + RANSAC on
  the part of the flow across the expansion direction, chained, is the alignment of v25 (cheapest: one registration per frame).
* A 1.7 m person is F_PX 1.7 / Z = 7913 / Z px tall: 40-20 px at 200-400 m and 20-11 px at 400-700 m (the "5-10 px" in the v24
  text is wrong by a factor of two).

## Sets (built by `eval/v25_sets.py`, seed 25; a query = one place in one frame with a pixel height hp)

Tiers: A hp 12 (about 660 m), B hp 17 (465 m), C hp 26 (300 m).

| part | DEV | CHECK |
|---|---|---|
| persons, real video | OSDaR23 sequence 14 | OSDaR23 sequences 13, 1, 15 |
| clear track, real video | OSDaR23 14, 16, 18, 7 (75) | OSDaR23 13, 19, 20, 9 (75) |
| clear track, ride (label-free) | first half of the odometer (75) | second half (75) |
| single frame only | RailGoerl24, even scenario index (75 persons, 75 clear) | odd index (75 + 75) |

* OSDaR23: 10 Hz, 1 s per sequence, so frames are taken with stride 2 (5 fps as the ride, up to N = 5). Persons upright, occlusion
  0-25 %, not clipped, box 26-100 px (only 9 of 241 boxes are under 25 px, so nearly every query is DOWNSCALED: the frames are shrunk
  by box height / hp). Sub-sampled to at most 150 per split. Persons repeat across frames and tiers (27 identities in DEV, 11 in
  CHECK at most), so intervals are optimistic and are given per query only for orientation.
* Each shrunken frame gets its own sub-pixel shift drawn from the ride's measured camera motion, 0.5 px blur, noise sd 1.5, JPEG 95 (the
  ride's quantisation), so frames have independent noise and sampling. The alignment used for stacking = the true one plus an error vector
  drawn from the measured ride error of the method (KLT chain; v24 geometry for the control). Ride clear-track queries use the real
  alignment on the real frames.
* The foot point given to the crop carries a placement error of sd 2.0 px (row) and 1.0 px (column), the same for all variants.
* RailGoerl24 is about 2 fps: only the whole-frame against single-crop comparison, at native size (persons 11-40 px, upright boxes h/w >
  1.5), clear places = foot points of persons of other frames of the same scenario with no box near.

## Measure

Primary hit: the solution's own rule on the crop labels: a connected person-labelled region with foot row within `row_tol(Z)`, height 0.25-2
of the expected, lateral offset <= 1.6 m. Secondary: person share >= 0.2 of the 0.8 hp x 1.15 hp box (v24's). Reported per tier
and pooled, for persons (hit rate, TPR) and clear track (false rate, FPR; external and ride separately).

## Iterations (at most 8, one change each, log in `eval/out/v25_iterations.md`)

I0 whole-frame reference (the shrunken frame tiled to 1280x704; the cached v16 segmentation for ride and RailGoerl24). I1 single x4 crop.
I2 mean image of N = 5 KLT-aligned frames. I3 late fusion: class scores of the 5 separately segmented x4 crops, aligned and averaged. I4
weights (exp(-(photometric residual / median residual)^2 / 2) times relative sharpness, frames under 0.5 of the best dropped) on the better
of I2 and I3. I5 N = 3 or the other sensible length. I6 to I8: one change each, decided by what is seen, logged before running.

**Selection rule.** A variant replaces the current best if on DEV (video persons, pooled tiers) TPR rises by >= 3 points with pooled
clear-track FPR not above the best's + 1 point, or TPR stays within 2 points and FPR falls by >= 30 % relative (and at least 3
queries); AND on CHECK the same quantity does not move the other way by more than 3 points (TPR) or 2 points (FPR). Starting best: I1. Stop after
8 iterations or two in a row without a replacement (I2 and I3 are always both run).

**Diagnosis, not used for selection** (smearing): DEV TPR of the I2 mean image with injected alignment error of sd 0, 0.3, 1, 2, 3.7 px and
with the measured v24 error. Smearing is *the cause* if TPR with the v24 error is >= 15 points below TPR with the KLT error; if the aligned stack still
loses >= 15 points to the single crop, smearing was not the (only) cause.

## Candidate `solution_v25/` (from `solution/` = v16; `V25_CROP`, `V25_STACK`, both default 0 = byte-identical output)

* Crop only where a radar track that is an object candidate (confirmed) has camera range 200-700 m; at most 4 nearest per frame. Only
  the current and past frames. Crop 96 x 96 source px around the expected foot point, x4.
* Person regions of the crop become extra blobs of the frame (source-pixel coordinates) unless the whole frame already has a person blob there.
  They pass the same exclusive assignment as the other blobs. They never start a camera-only object.
* Weight. The whole-frame cue table was not fitted on crops. A crop-only person blob gets llr = ln(p1 / p0) with p1 the Wilson 95 % LOWER bound of the DEV
  TPR and p0 the Wilson 95 % UPPER bound of the DEV clear-track FPR (external and ride pooled) of the chosen variant, per tier (hp < 14.5, 14.5-21, >= 21),
  never above the table's whole-frame 'person' value where that value exists (hp >= 16), never above 2.0 elsewhere, floor 0. Same kappa 0.15, same caps. It
  replaces the blob cell of that frame; the person / obstacle step is scaled by llr / 3. No blob in the crop changes nothing (the whole-frame evidence stands).

## Final test: once, for the single chosen variant (both switches as chosen)

Dev cache for the whole frame. v16 is re-measured in the same session. **PASS needs all:** ride false-alarm frames (conf >= 0.3) 0; wrong person rows 0;
first alarm far / near >= 428.3 / 445.4 m - 5 m; first person label far / near >= v16 - 5 m; tripod coverage 100-200 m 1.00, all other 0-400 m coverages
>= v16 - 0.02; suite hazards alarmed >= 178 of 289; suite false-alarm time <= 329 s + 1 s; `eval/causality_check.py` PASSED; switches off byte-identical to v16.
**Gain (reported, needed to recommend it):** first person label of the far person >= v16 + 25 m, or person coverage at 400-700 m >= v16 + 0.10, with PASS.
Added GPU and CPU ms per frame are reported (no limit is judged; the aim is <= 20 % over v16).
A bug found after the final run is an amendment; the verdict stays the first complete run.
