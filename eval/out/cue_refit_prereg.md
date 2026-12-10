# Cue table and κ refit on external data: frozen pre-registration (issues #70, #94 rows 70-73, #160)

Status: FROZEN 2026-12-10, before the new table exists and before any ride, synthetic or stress result of it has
been looked at. The SHA-256 of this file is in `eval/out/cue_refit_prereg.FROZEN.txt`. Any later change is a dated
amendment appended in section 9, written before the scoring it affects; nothing above section 9 is edited.
`evaluate.py` is not read or run. `solution/`, `results.csv` and the submission are not changed.

## 1. Question

Can the camera cue table (`cue_llr.json`: per-tier log-likelihood ratios of the blob / rail-gap / rail-width cells)
and the correlated-frame weight κ be fitted on **external** data only, so that the ride becomes held-out data, and
is the result at least as good as v16 on the ride, the synthetic scenes and the stress suite?

Today (v16, `eval/fit_cue_llr.py`): H0 = ride frames 0-449; H1 = near-person pastes, with the per-tier "blob seen"
rate recalibrated on the two labelled persons (in-sample); 20 pseudo-counts, MIN_COUNT 3, clip ±3 (hand-set; tiers
5-7 sit at the clip); κ = 0.15 is the lower clip of a fitted 0.013.

## 2. Data (fit data; nothing from the ride)

All segmentation is Mask2Former Swin-L Mapillary Vistas (`tools/rails/segment_rails.py`, same model, settings and
script as the solution's segmenter); all cues come from `solution/camera.py` `FrameView` unchanged, read the way the
run time reads them (`cues_as_runtime` of `eval/fit_cue_llr.py`: joint one-to-one blob assignment with the other
objects present, then the query's own blobs), and binned by `confidence.cue_cells` and the unchanged `TIERS`.

* **RailGoerl24** (DZSF / TU Dresden, CC0; DECISIONS #45). Only the 39 scenarios whose band-derived geometry is
  "clean" in `eval/external/railgoerl24/e2e.json` (camera height within 0.3 m of the median; the other 21 have a band
  merged with a second track or a switch, so no geometry). Geometry per scenario from that file (horizon, height,
  vanishing column) with f = 913 px (calibrated on NSZ10_* in #45), copied to `eval/out/cue_refit_geometry.json`.
  * native 1280x720 frames: every 2nd annotated frame (stride 30 video frames; already segmented, 3,614 frames);
  * **scale mosaics** (new GPU segmentation): to reach the small pixel sizes of the ride's far tiers, n x n mosaics
    (n = 2, 3, 4) of consecutive stride-30 frames of ONE scenario, each tile resized by 1/n (INTER_AREA), canvas
    1280x720 (n = 3: 1278 px wide, 2 px black). Each tile is read with its own geometry scaled by the tile size
    (vertical quantities by tile_h / 720, horizontal by tile_w / 1280). A person tile at 1/n has the pixel size of a
    person n times farther away; the scene context differs (tiles side by side). This is the "map by pixel size"
    choice; its limits are stated in the result.
  * the odd annotated frames (stride 15 offset 15; new GPU segmentation, native only) for κ (section 4).
* **OSDaR23** (DZSF / DB Netz; DECISIONS #43): the 11 prepared ten-frame sequences (`eval/external/osdar23/*`), already
  re-projected to the ride's pixel scale (f 4655 px, our vanishing point), with each sequence's ground constant
  (F = 4655 × 2.054) passed as a parameter, as in `osdar_eval.py`. Ten Hz, moving train, all objects annotated.
* **Not used:** RailSem19 (not on disk or on the server; its download needs a registration); the ride (frames 0-449
  included), so that the ride stays held-out. Ride frames are not used for H0.

## 3. Hypotheses and samples

* **H1 (object on the track):** every RailGoerl24 annotated person (not truncated) in a clean scenario whose foot
  row lies on the band the solution's `FrameView` follows, |lateral| <= 1.0 m from the band centre (the #45
  definition), queried at the foot-row range Z = F_foot / (v_foot - v_h) of that tile / frame. Other annotated
  persons within 2.5 m of the band are passed as the other objects of the joint assignment (as radar tracks would
  be). Persons only: the RailGoerl24 object scenarios have no usable geometry, OSDaR23 has 1 corridor person frame.
* **H0 (clear track):** per frame or tile, 6 query ranges with the 1.7 m person height hp log-uniform in 8-160 px
  (Z = F_px × 1.7 / hp), skipping a query if any annotated object of a hazard class (RailGoerl24: any annotated box;
  OSDaR23: person, crowd, vehicles, train, wagons, bicycle(s), motorcycle, animal(s), wheelchair, drag shoe, buffer
  stop) whose lateral offset is <= 2.5 m or unknown lies within |ln(Z_obj / Z)| < 0.25 of it. Persons beside the
  track, masts, signals and signs are kept (they are the clutter the table must learn). The annotated on-band
  objects are passed as the other objects of the assignment. RailGoerl24 annotation is "partial": the H0 person-blob
  rate per tier is reported for RailGoerl24 and OSDaR23 separately as a check.
* Groups for cross-validation: a RailGoerl24 scenario (all its scales) or an OSDaR23 sequence.

## 4. Fit method and candidate settings

Table (per tier, joint blob|gap cell and width bin, exactly the v16 formula without the per-tier realism
recalibration): llr = clip(log((k1 + a q) / (n1 + a)) - log((k0 + a q) / (n0 + a)), ±c), q the pooled cell share;
0 if the cell has fewer than m raw observations; width 'na' = 0. TIERS unchanged.

Shrinkage a, clip c and minimum count m are chosen by **grouped 5-fold cross-validated log-loss**:
* grid: a in {0.5, 2, 5, 10, 20, 50, 100, 200}; c in {1, 1.5, 2, 3, 4, 6}; m in {0, 3, 10, 30};
* folds: groups sorted by sha1(name) and dealt round robin into 5 folds;
* loss of a fold: for each tier with >= 5 held-out samples of both hypotheses, the balanced log-loss
  0.5 mean_H1 log(1 + e^-l) + 0.5 mean_H0 log(1 + e^l), l = joint + width llr of the sample (prior 0); mean over those
  tiers; CV loss = mean over folds;
* choice: smallest CV loss; ties within 0.001 go to larger a, then smaller c, then larger m (more conservative).
The final table is fitted on all fit data with the chosen (a, c, m).

κ (frame-to-frame correlation of the per-frame llr, final table), at the ride's frame period of 200 ms:
* ρ_H0: OSDaR23 sequences, 40 fixed earth places per sequence (hp log-uniform 8-160 px at the first frame), place
  range per frame Z_t = Z_0 - integrated `ins_speed`; pairs of frames 2 apart (0.2 s); H0 exclusions as above.
* ρ_H1: RailGoerl24 on-track persons (native frames) in consecutive annotated frames 15 video frames apart, the
  same person matched by box IoU >= 0.3 (one-to-one, unique best); converted to 200 ms with an AR(1) decay
  ρ(0.2 s) = ρ(15 frames)^(5/15), i.e. assuming 25 fps (the frame rate is not in the files; 25 fps is the
  conservative choice against 30 fps). ρ at 30 frames is reported to check the AR(1) assumption.
* ρ is the pooled Pearson correlation of the **residual** e = llr - mean(llr | hypothesis, tier) over all pairs
  (the deterministic tier-to-tier step of a place approaching is not counted as correlation); the raw-llr ρ (the v16
  definition) is reported too.
* κ = (1 - ρ*) / (1 + ρ*), ρ* = max(ρ_H0, ρ_H1) (the more correlated hypothesis decides how much one frame is worth);
  no clip. If one estimate has fewer than 30 pairs the other is used alone.

The fit script is `eval/fit_cue_llr_external.py`; its output is the candidate table and `eval/out/cue_refit_fit.md`.

## 5. Candidate

`solution_v21/` = `solution_v16/` with only `cue_llr.json` replaced (κ is stored in it). No code change unless the
new table cannot be loaded by the v16 code (then the smallest change, logged as an amendment).

## 6. Scoring (held-out: the ride, the synthetic scenes, the stress suite)

All runs use the dev segmentation cache of each package (`PERCEPTION_DEV=1 PERCEPTION_SEG=cache:...`), the same for
v16 and v21, and `eval/own_eval.py` against `eval/labels/objects.json` (ride) or the package labels (suite).
* Ride: v16 and v21 each run once on the CPU (`runs/v21_refit/`).
* Synthetic scenes A-J and the stress packages: the 83 packages of v16's final suite on the GPU server
  (`~/suite`, `eval/run_suite.py eval`); v16's existing summaries there are the baseline; v21 is run the same way.
* `eval/causality_check.py` on v21 (SOLUTION_DIR).

## 7. Pass / fail criteria (v21 against v16; "alarm" = confidence >= 0.3)

Ride (own_eval):
* **R1 alarm false-alarm frames** (frames with a >= 0.3 row on a non-hazard or on nothing): v21 <= v16 + 5.
* **R2 first-alarm range** (first sustained, any class, >= 0.3) of person_far and of person_near: each >= v16 - 25 m.
* **R3 first person-label range** (first sustained as class person, >= 0.3) of person_far and person_near: each
  >= v16 - 25 m.
* **R4 coverage** at >= 0.3, any class, of person_near, person_far and tripod in the bands 0-100, 100-200,
  200-400 m: each share >= v16 - 0.05. (400-700 and 700+ are reported, not judged.)
* **R5 wrong person rows** (person-class rows not on a person, any confidence): v21 <= v16.

Synthetic and stress (83 packages, `eval/suite_table.py` definitions):
* **S1** hazards alarmed (summed over packages): v21 >= v16 - 2.
* **S2** seconds under alarm false alarm (summed): v21 <= v16 + max(10 s, 10 % of v16).
* **S3** mean person m (mean over packages of the package mean): v21 >= v16 - 25 m.
* **S4** coverage 0-400 m (mean over packages): v21 >= v16 - 0.03.

Causality: **C1** `causality_check.py` prints PASSED.

**Verdict:** PASS if every criterion R1-R5, S1-S4 and C1 holds; otherwise FAIL, listing the failed ones. Either way
the result is reported in full (also the 400-700 / 700+ coverage, AUC, first-detection at any confidence), and
`solution/` stays v16: adoption is the owner's decision.

## 8. Budget and outputs

GPU under 4 h (segmentation of about 1,550 mosaics and about 3,600 odd frames ≈ 1 h at 0.63 s per frame, plus the
suite runs on the server's CPU). Outputs: `eval/fit_cue_llr_external.py`, `eval/external/cue_refit_prep.py`,
`eval/out/cue_refit_fit.md`, `eval/out/cue_refit_results.md`, `solution_v21/`, DECISIONS and magic-number rows.

## 9. Amendments (dated, appended only)

(none yet)
