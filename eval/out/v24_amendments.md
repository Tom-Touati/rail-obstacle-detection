# v24 amendments (dated, each before the scoring it affects)

## A1 2026-12-10: domain alignment of external data and far-range denoising (scope extension from the user; GPU cap 4 h in total)

Written before any v24 score and before any alignment table.

**A1.1 Domain alignment.** Make external frames (RailGoerl24; OSDaR23 where available) statistically comparable to the ride
before anything is fitted on them. Steps, all fitted on label-free image statistics, never on labelled persons:
(a) pixel scale: resample the frame by r = F_ride / F_ext = 4655 / f_ext (RailGoerl24 f = 912.87 px at 1280 x 720 from
`cue_refit_geometry.json`; so r = 5.1) in the far crop only (a full 5.1x frame is not needed: a person at range Z in the ride
and at Z' = Z f_ext / F_ride in the external camera have the same pixel size; the existing mosaic method of v21 resampled the
whole frame, the new one resamples crops and records the sharpness lost); (b) blur: estimate the ride's effective blur (edge
width of ballast/sleeper structure, gradient energy ratio at 2 scales) and the external one, then low-pass the sharper image
to the same level; (c) noise: estimate sigma by median absolute deviation of the high-pass residual in flat regions, add
Gaussian noise to the cleaner image to match; (d) compression: estimate the JPEG quality from quantisation tables (PIL) and
recompress to the ride's level; (e) exposure: match mean and standard deviation of luminance per frame class (sky excluded).
Alignment objective measures, before and after, on external vs ride clear track (ride = label-free, hazards +-30 m skipped):
segmenter rail / background label rate per image-row band, the clear-track blob rate per range tier (ride 0 of 6,133 =
0.0 %, RailGoerl24 0.5 % before alignment), and the person detection rate (person-labelled blob seen) by pixel-size tier for
external persons (no ride person is used to fit anything; the ride's two persons are only reported afterwards). Aim: the
clear-track gap closes; success criterion (informational, not a gate for v24): after alignment the external clear-track
blob rate per tier is within the 95 % interval of the ride's, and external person detection by pixel-size tier moves
towards the ride's single-frame curve. GPU re-segmentation of aligned frames: <= 1 GPU hour.

**A1.2 Far-range denoising (main emphasis).** S2 of the pre-registration is extended: (a) the offline GPU study
(`eval/far_stack_gpu.py`) of stacked image crops and stacked class-probability maps, N in {1, 3, 5, 9}, EMA and equal weights,
with and without x4 upsampling of the far crop, at the five range bands, on ride persons (held out) and external persons
(OSDaR23 sequences, synthetic scenes; RailGoerl24 has no sequence, so its aligned frames serve for the per-frame side only).
Measures: first-label range, person-label rate by pixel size, false blobs per 100 clear-track frames. N and the weights are
chosen on external data or label-free ride frames only; the ride persons are reported as held-out. (b) Timing cost per
component is reported. Causality: only past frames are stacked.

**A1.3 Data safety.** No links into the main folder; reads of the main data folders are copies or absolute read-only paths; no
deletes under eval/external, eval/synth, tools/rails, frames.

## A2 2026-12-10 (after the first far-stack table, before the refinement run): image-registration refinement of the crop stack

The first far-stack table (eval/out/v24_far_stack.md) showed that stacking by ground-plane geometry alone LOWERS the far person
rate (a person is 5-10 px tall at 400-700 m, the INS-pitch horizon jitter is 3.7 px sd, so the aligned frames are smeared).
Post-hoc, and labelled as such, a translation refinement is added: each past warped crop is shifted by the phase correlation
(OpenCV, Hanning window) against the current frame's crop when |shift| <= 2 source px and the correlation response > 0.05, then
averaged. Same queries, same N in {3, 5, 9}, scale 4. The pre-registered S2 of the scored candidate (label-mask stacking) is not
changed.
