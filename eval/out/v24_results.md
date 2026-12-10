# v24: four camera ideas scored against v16 (pre-registered: eval/out/v24_prereg.md, A1 and A2 in v24_amendments.md)

Dev segmentation cache for every ride and suite run; v16 re-measured in the same session: 0 false-alarm frames, 0 wrong person
rows, far / near first alarm 428.3 / 445.4 m, first person label 428.3 / 438.7 m, suite 178 of 289 hazards alarmed,
329 s false alarm: reproduced. `evaluate.py` not read or run. `solution/` and the submission are unchanged.

## Verdict

**FAIL for the full candidate (R1, R5, S1, S2) and for every single idea except S3 (appearance), which passes but does
nothing measurable.** Ride numbers per variant (eval/out/v24_ride_table.txt, `eval/v24_ride_table.py`), suite for the full
variant only (eval/out/v24_results_full.md):

| variant | R1 false-alarm frames | R5 wrong person rows | far / near first alarm m | min coverage diff (0-400 m) | verdict |
|---|---|---|---|---|---|
| v16 | 0 | 0 | 428.3 / 445.4 | - | reference |
| S1 stability only | 0 | 0 | 423.3 / 437.0 | -0.176 (tripod 100-200 m: 1.00 -> 0.82) | FAIL (R4) |
| S2 stacking only (N=5) | 181 | 117 | 438.4 / 445.4 | 0 | FAIL (R1, R5) |
| S3 appearance only | 0 | 0 | 428.3 / 445.4 | 0 | PASS ride (suite not run) |
| S4 good segment only | 0 | 0 | 423.3 / 438.7 | -0.400 (tripod 100-200 m: 1.00 -> 0.60) | FAIL (R4) |
| full (all four) | 185 | 122 | 428.3 / 437.0 | 0 | FAIL (R1, R5, S1, S2) |
| post-hoc S2 N=3 / N=9 / EMA weights / theta+0.1 (0.5, 0.3) | 184 / 177 / 182 / 24 | 120 / 113 / 118 / 16 | 443.4 / 445.4; 428.3 / 445.4; 428.3 / 445.4; 428.3 / 445.4 | 0 | FAIL (R1, R5) |

Full variant, suite (83 packages): hazards alarmed 178 -> 167 of 289 (S1 fail, limit 176), false-alarm seconds 329 -> 532 (S2
fail, limit 339), mean person range 219.3 -> 216.5 m (pass), coverage 0-400 m 0.341 -> 0.355 (pass). Causality
(`eval/causality_check.py`, full variant, 4 cuts): PASSED (runs/causality_v24.txt; stacking uses past frames only).
The suite was run for the full variant only (the server's four cores were shared with another agent's runs and 83 packages
took about 1.5 h per variant): single-idea suite runs were started, stopped after 7-9 packages each and are NOT reported.

## What each idea did (ride; the two persons held out)

* **S1 shape stability.** Artifact score A (share of the last five frames in which no consistent silhouette is found at the
  earth-fixed predicted place): persons 0.17-0.19 (share of frames with A >= 0.5: 15 %), tripod 0.69 (78 %), other radar
  objects 0.20 (n = 16). The score separates the two persons from the tripod but the tripod is a real hazard; as a weight
  (1 - A / 2) it costs tripod coverage and the first alarm of both persons by 5-8 m. Not a usable camera cue as a down-weight on
  this ride. CPU 23.5 ms per frame (limit 8 ms for all four together).
* **S2 stacking (label masks).** Raises person coverage at 400-700 m for the far person 0.095 -> 0.128 (N=5) / 0.145 (N=3),
  tripod 200-400 m 0.31 -> 1.00, 400-700 m 0 -> 0.35, far person first alarm +10 m (N=5; +15 N=3): all below the +25 m
  that counts as a gain. Price: a static radar object (r2, 122 stack-assisted rows on the tripod and 106 on others) is
  alarmed for 181 frames as a person (a structure that fills the expected box in every frame). Raising theta to 0.5 / 0.3
  leaves 24 false-alarm frames and 16 wrong person rows (still fails). CPU 1.6 ms.
* **S3 appearance.** The external table has only 40 non-person blobs (RailGoerl24 is nearly empty track), so every ride blob
  scores about +1 nat after clipping (persons 0.95 / 0.99, tripod 0.93, other 1.0): it does not discriminate; the effect is
  at most 0.25 nat. CLIP was not added (the pre-registered rule needs an external AUC >= 0.80 measured first; not run for
  lack of non-person external blobs and of time). CPU 0.04 ms.
* **S4 good segment + EMA noise.** On the ride the good segment ends at a median 182 m while the mask band reaches
  428 m (band-width criterion too strict far out), so evidence beyond 218 m is halved; this lowered tripod coverage and
  both persons' first alarm by 5-7 m. CPU 26.8 ms (the 24-position profile of v22 is the cost). The idea of a per-place
  noise level stays unproven; the constants were not tuned after seeing this (post-hoc remedy: width tolerance growing with range).

## Far-range denoising on the GPU (eval/out/v24_far_stack.md, eval/far_stack_gpu.py)

Same model (Mask2Former Mapillary), the ride's persons as held-out positives (the crop is placed at the truth range, as a radar
track would), random clear-track ranges as negatives. Person-labelled in the expected box, share of queries:

| config | 200-400 m | 400-700 m | clear-track false person rate 200-400 / 400-700 m | first range seen near / far person |
|---|---|---|---|---|
| cached whole frame (v16) | 62 % | 10 % | 5 % / 2 % | 405 / 430 m |
| crop segmented natively (N=1, x1) | 22 % | 1 % | 2 % / 2 % | 283 / 337 m |
| crop x4 upsampled, no stacking (N=1) | **93 %** | 12 % | 9 % / 7 % | **438 / 475 m** |
| N=5 stacked, x4 | 34 % | 4 % | 8 % / 2 % | 433 / 462 m |
| N=9 stacked, x4 | 17 % | 3 % | 7 % / 1 % | 337 / 455 m |

Findings: (1) stacking by ground-plane geometry cuts the false BLOB rate on clear track to about a third (6-7 % -> 1-2 % at N=5-9,
the denoising works) but the person is lost too, because at 5-10 px height the frame-to-frame registration error (INS-pitch
horizon jitter 3.7 px sd) smears it; (2) running the segmenter on the x4 upsampled far crop WITHOUT stacking finds the persons
33 m / 45 m earlier (first range 438 / 475 vs 405 / 430 m) and at 200-400 m 93 % vs 62 %, with a higher false person rate
(9 % vs 5 %); this is a candidate for a follow-up (a second pass on radar-cued far windows, 4 ms of GPU per crop), NOT adopted and
not scored on the suite.
(3) Post-hoc image-registration refinement (A2, phase correlation per past crop): small gain (N=5 at 200-400 m 34 % -> 35 %, 400-700 m 4 % -> 6 %; N=3 44 % -> 49 %), still far below the unstacked x4 crop. Stacking therefore does not extend the person range here; the only far-range gain found is the single-frame x4 crop. Caveat: positives exist for every frame at the truth range, whether or not a radar track would exist (radar needs 3 reports), so far-band rates overstate a radar-cued run; the 0-100 m band is truncated by the 96 px crop.

## Domain alignment of the external frames (eval/out/v24_align_eval.md, A1.1)

Label-free statistics, 120 frames each (lower half): noise 2.97 external vs 1.48 ride, Laplacian variance 1971 vs 1433,
JPEG quantisation 9.25 vs 5.77 (the external is coarser, not recompressed), mean luminance 114 vs 87, sd 25 vs 36. Alignment:
Gaussian blur 0.4 px, per-frame gain/offset to the ride's mean and sd (eval/v24_align_apply.py), 3,614 frames re-segmented
(GPU, about 50 min, shared). Result: label shares barely move (rail 0.262 -> 0.267, background 0.945 -> 0.937); the clear-track
blob rate on external frames went DOWN (e.g. tier 13-16 px: 4.0 % -> 2.7 %; ride 9.5 %), person detection by pixel-size tier
unchanged within intervals (20-25 px 71 % -> 94 %, 16-20 px 68 % -> 63 %, 45+ px 91 % -> 91 %, n = 18-24 in the small tiers).
**The gap between ride and external clear-track blob rates is not an image-quality gap; it did not close.** It stays a
scene-content gap (poles, bridges, workers on the ride: blob study PR #187 Part A). No ride person was used to fit anything.

## Timing (CPU ms per frame added, in-code timers, ride dev cache; machine shared, so +-30 %)

stability 23.5, stacking 1.6, appearance 0.04, good segment + profile 26.8; total of the full variant about 52 ms. Pre-registered
limit M1 for the full variant: 8 ms: **fail** (stability and good segment). End-to-end on the T4 (M2) was not measured
(no live-segmenter run of v24; v20 remains the 204 ms reference). GPU use: about 2 GPU hours wall (far-stack study 40 min, refinement
runs 2 x 15-20 min, re-segmentation of 3,614 aligned frames 50 min, partly concurrent with each other and with another agent's jobs), of the 4 h cap.

## Deviations (all disclosed; items 7-12 from the independent code review)

* S1 was not applied to the camera-only person candidates (only to radar-cued objects).
* Suite scored for the full variant only; the single-idea suite runs were stopped (shared CPU).
* S4 with the v22 hard gate (a pre-registered extra variant) was not run; CLIP (S3) was not evaluated.
* Registration refinement for the crop stack (A2) is post-hoc; its first run had a bug (the reference crop was set after the past
  frames were processed, so no frame was refined; results identical to the unrefined run), fixed and rerun.
* The M2 live end-to-end timing run was not done.
* S3 uses 3 silhouette features (ln w/h, fill, ln height); the pre-registered top/bottom-third width ratio is missing; the non-person class is "any corridor blob with person_frac < 0.5" (n = 40), not the pole / vehicle class pairs.
* S2 acts only when hp < 60 px and needs >= 3 available frames within 1.5 s (not in the prereg); theta was set on hp < 16 px only, so there is no false-blob control at 16-60 px. The box is 1.15 hp high (-1.1 hp to +0.05 hp), not 1.1.
* S1 predicts the past foot row from the radar range, not from the blob's own row (biases A upward for far blobs); only the nearest-row candidate is tried.
* S4 judges the raw mask width against the expected width without the constant mask-edge offset (band_width.json), which is probably why the good reach collapses to 182 m; the S4 failure should be read with that (a width-tolerance remedy is post-hoc and untested). The EMA noise weight uses an upper bound, so it shrinks evidence a little even on clean frames.
* Alignment measurement asymmetry: external clear-track queries skip +-25 % of range around every annotated box, the ride probe skips +-30 m of the three hazards only (external side cleaner). Resampling by the focal ratio was not applied (per-pixel-size comparison needs none), noise was not added (external is the noisier), JPEG not recompressed.
* All V24_* switches default to 0: a run without them is v16 exactly (checked byte-identical); any v24 run must set them.
* A disk-full condition on the local C: drive (not caused by this work alone) occurred while finishing; the aligned segmentation copy was deleted after scoring (re-creatable from the server, ~/v24/rg_aligned_seg).
