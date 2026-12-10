# v24: four camera ideas (shape stability, far-range stacking, known-object appearance, EMA good rail segment). Frozen pre-registration

Status: FROZEN 2026-12-10, before `solution_v24/` exists and before any v24 number, any stack / stability / appearance
statistic and any new constant has been computed. SHA-256 in `eval/out/v24_prereg.FROZEN.txt`. Later changes are dated
amendments in `eval/out/v24_amendments.md`, each written before the scoring it affects; nothing here is edited. Post-hoc
results are labelled post-hoc. `evaluate.py` is not read or run. `solution/`, `results.csv` and the submission are not
changed. `solution_v23` (turnout-aware rail-mask overlap, another agent) is not touched; v24's rail-segment code is a
separate module (`solution_v24/goodseg.py`) so the two can be combined later. Issues #70, #145, #156, #160. Follows PR #185
(no detector passes alone), #186, #187 (blobs grow as 1/Z; 54-68 % of blobs last one frame; mast 3.0 m, w/h 0.23; person
1.6 m, w/h 0.41).

Candidate `solution_v24/` = `solution_v16/` + `railprofile.py` / `blob_gate.json` of v22 (used only for the noise statistic,
NOT for the v22 hard gate, which failed) + modules below. Every idea has an environment switch
(`V24_STAB`, `V24_STACK`, `V24_APP`, `V24_GOOD` = 0/1) so the ablation runs the same code. Full = all four on.
Base for every comparison: `solution_v16` re-measured in the same session on the same dev cache.

Disclosure of what I looked at before freezing: code of v16/v22 (camera.py, confidence.py, perception.py, railprofile.py), the
v22 pre-registration and scorer (`eval/blob_study_score.py`), file counts of the data folders. No v24 result, no stack or
stability statistic, no v16 number beyond what is quoted in the task (0 / 0 / 428.3 / 445.4 / 328.8 / 178 of 289).

## 1. Components and what every constant is set on

Common: all use only past frames (ring buffer of the last 9 frames' blobs, masks, odometer at exposure `odo_exp`). Positions
are predicted for a STATIC ground object (radar tracks are static objects): range change d = odo_exp(t) - odo_exp(j); range
Z_j = Z + d; foot row v_j = v_h + F_FOOT / Z_j; height h_j = h Z / Z_j (scale h Z = const); lateral offset constant, so
column u_j = centre_j(v_j) + lat F_PX / Z_j (centre_j = followed rail-band centre of frame j at that row, which absorbs yaw
and roll; pitch enters through the per-frame v_h of the INS pitch model).

**S1 (idea 1) Shape stability / artifact score** (`stability.py`). For a blob assigned to a radar object (and for the
camera-only person candidates) and each of up to K = 5 previous frames within 2 s: find the past blob of the same kind whose
foot row is within `row_tol(Z_j)` of v_j. Residuals: foot row / tol, ln height ratio (observed / predicted), lateral error
(m), ln aspect (w/h) change, area ratio, IoU of the two aligned silhouettes (the past mask warped by scale and shift onto the
current box on a 24 x 24 grid). A past frame is *consistent* if matched with |ln height ratio| <= 0.3, lateral error <= 0.6
m + 0.25 m per 100 m of range and IoU >= 0.25 (reason: persons are 0.5 m wide, a one-pixel segmentation edge is 1.1 m at
1000 m, so the tolerance must grow with range). Artifact score A = 1 - consistent / available (available >= 2 required, else
A is undefined and nothing changes). Use: camera blob evidence of the frame is multiplied by w_S = 1 - 0.5 A (so A = 1 halves
a blob's evidence, never flips it). The constants K, 0.3, 0.6, 0.25, IoU 0.25, 0.5 are a priori (reasons above), not tuned.
Reported: A distribution for ride persons / tripod / clear-track blobs (label-free class: blobs on random clear track), and
for external clear-track and persons where a sequence exists (OSDaR23 and synthetic scenes; RailGoerl24 has stride-30
frames, no sequence).

**S2 (idea 2) Motion-compensated stacking** (`stacking.py`). For a radar-cued query (range Z_cam, window = box at the foot
point (u0, v0), height hp = F_PX 1.7 / Z, width 0.8 hp x height 1.1 hp) and N frames (current + N-1 past): the box is warped
into every frame by the prediction above; the fill fraction of the thing mask and of the person mask is read (integral
image) in each; the stacked fill is the weighted mean over frames, weights EMA w_j = exp(-j dt / tau_w) (default equal, N =
5; EMA variant tau_w = 1.0 s reported as a variant). Stack-assisted blob: if the current frame has NO blob for the object
and stacked thing fill >= theta_t (person fill >= theta_p) then the cell is looked up as 'thing' ('person'). theta_t and
theta_p are chosen to make the stacked false-blob rate on label-free ride clear-track queries (random radar-free queries, 40
per frame as in the v22 study, seeded 24, skipping +-30 m of the three labelled hazards, same skip rule as v22) not greater
than the single-frame blob rate at hp < 16 px; the search grid {0.2, 0.3, 0.4, 0.5}, smallest value that holds. N in
{3, 5, 9} compared; N = 5 is the pre-registered primary. External persons enter through (a) RailGoerl24 single frames only
for the per-frame blob-seen share by pixel size (no stack possible), (b) OSDaR23 10-frame sequences and the synthetic scenes
for stacked vs single. Also reported (study, not part of the scored candidate): class-probability stacking and **image-crop
stacking with upsampling** on the GPU (`eval/far_stack_gpu.py`): N-frame motion-compensated mean of the crop around the
expected person position, x4 bilinear upsampling, Mask2Former on the crop; compare the person-label rate in the expected box,
per-frame vs stacked N in {1, 3, 5, 9}, at 0-100 / 100-200 / 200-400 / 400-700 / 700+ m (ride persons held-out) and
false-blob rate on clear track crops. The probability maps of the segmenter are NOT in the dev cache (labels and rail score
only): the scored candidate stacks the label masks; probability stacking is the GPU study.

**S3 (idea 3) Known-object appearance as a support cue** (`appearance.py`). Silhouette features of the assigned blob (its
mask crop at the position found in the current frame): ln aspect (w/h), fill ratio (area / box), top-third to bottom-third
width ratio, height in m (from the foot range; only if the foot row is valid). Evidence term per class pair (person vs
pole/mast-like vs vehicle-like vs other) as a log-likelihood ratio of two Gaussians fitted on EXTERNAL data only
(RailGoerl24 boxes-labelled persons vs components labelled pole/sign/structure ids 32-50; segmentation = Mask2Former, the same
as the ride) -> `appearance_llr.json`. Pixel-size gate: used only when the blob is >= 24 px high (silhouette resolved); below
it the term is 0. The term is clipped to +-1 nat and enters (a) `person_lo` (class step, scaled by 0.5) and (b) the frame's
camera evidence as +0.25 x term when a blob is assigned (a SUPPORT, never a candidate source: no radar-free row is created
by it). CLIP zero-shot (OpenCLIP ViT-B/32, `laion2b_s34b_b79k`, from the open_clip release; every model recorded in the
report: what, source, version, use) on the same crop is a second feature evaluated offline only; it is added to the scored
candidate only if its AUC (person vs non-person external blobs, hp >= 24 px) is >= 0.80 and its added time <= 15 ms per
called crop; the decision is made on external data alone. Pre-registered expectation: little gain, as in PR #185.

**S4 (idea 4) Good rail segment and EMA statistics** (`goodseg.py`). Per frame, per bin of 24 log-spaced pixel sizes
(`railprofile.HP_K`): band valid fraction, rail-mask confidence (mean rail score at the band centre), width ratio to the
expected width. EMA mean and variance over time (alpha = 1 - exp(-dt / 3 s), the v22 tau). Good segment = contiguous run
from the nearest bin whose EMA valid fraction >= 0.9, EMA confidence >= 128 / 255 and EMA width ratio in [0.8, 1.25], ending
at the first bin that fails twice in a row; `reach_good` is the range at its end. Use: (a) blob and gap evidence for a query
beyond `reach_good` (+ 20 % margin) is multiplied by 0.5 (extrapolated region, the radar carries it); (b) the EMA
(`railprofile.RailProfile`: v22 module reused, with its fixed 24 positions and 3 s time constant; changed: the hard gate is
removed, the noise level pi^ only down-weights: w_N = 1 / (1 + 5 max(0, pi^_thing(k) - pi0_thing(k))), floor 0.5), (c) the
noise level is reported per place. Constants 0.9, 128, [0.8, 1.25], 0.5, 5 a priori; tau 3 s from v22. No fit to labelled
positions.

**Combination:** the per-frame joint llr (blob / gap cell) is multiplied by w = w_S * w_G * w_N (floor 0.35), the width
cell is untouched; stack-assisted cell lookup (S2) happens before the weights; the appearance term (S3) is added after.

## 2. Data and what is held out

Ride dev cache (`PERCEPTION_DEV=1 PERCEPTION_SEG=cache:tools/rails/seg_m2f`). The ride's two persons stay held out: no
constant above is set on them. Constants are a priori or set on external data or label-free ride frames. Ride labels
(`eval/labels/objects.json`) are used for scoring only (and to skip +-30 m around hazards in label-free clear-track queries,
as in v21 / v22). External: RailGoerl24 (local `eval/external/railgoerl24`, 5,993 frames, segmentation present), OSDaR23 (4 of
11 sequences on the server `~/ext`; local folder empty), synthetic scenes and the stress suite (server `~/suite`).

## 3. Ablation plan

Variants: v16 (reference); S1 only; S2 only; S3 only; S4 only; full (S1+S2+S3+S4). Pre-registered extra variants
(reported, not judged): N = 3 / 9; EMA stack weights; S2 with theta + 0.1; S4 with the v22 hard gate. Each variant is run on
the ride, the 83-package suite (server) and causality; timing per idea = (median on_frame of variant) - (median v16) on
the same machine, CPU, dev cache, and the GPU end-to-end figure of the full variant on the T4 server with the live
segmenter (v20's 204 ms median is the comparison).

## 4. Pass criteria (every variant is judged; v16 re-measured the same session; must reproduce 0 / 0 / 428.3 / 445.4 / 328.8)

* **R1** ride alarm false-alarm frames <= 0. **R2** person_far / person_near first alarm each >= v16 - 25 m (v16 428.3 / 445.4).
* **R3** first person label (>= 0.3) of both persons each >= v16 - 25 m. **R4** coverage >= 0.3 of person_near, person_far,
  tripod in 0-100, 100-200, 200-400 m each >= v16 - 0.05. **R5** wrong person rows <= 0.
* **S1s** suite hazards alarmed >= v16 - 2 (v16 178 of 289). **S2s** suite false-alarm seconds <= v16 + 10 (v16 328.8).
  **S3s** suite mean person range >= v16 - 25 (219.3). **S4s** coverage 0-400 >= v16 - 0.03 (0.341).
* **C1** `eval/causality_check.py` PASSED (SOLUTION_DIR = solution_v24; the stacking uses past frames only).
* **M1** CPU added per frame <= 8 ms for the full variant (sum of ideas; each idea reported); **M2** end-to-end median
  <= 200 ms per frame on the T4 server with live segmentation (v20: 204 ms; M2 is judged only if the live run is made).
* **X1 (the point of idea 2)** far range gain, reported per person: first person label range and first alarm of the stacked
  variant minus per-frame (same code, S2 off); a *gain* is >= +25 m with R1 and R5 still 0. A gain is not required for PASS
  of the variant; no gain is reported as no gain.
* **Verdict per variant:** PASS only if R1-R5, S1s-S4s, C1, M1 all hold. FAIL otherwise, with the failed ids. A component that
  fails alone may be reported as useful in combination ONLY for the combination listed above (the full variant), which is
  pre-registered here.

## 5. Order of work

1. This file + `v24_amendments.md` (A1 domain alignment and far denoising) frozen with SHA-256.
2. Code committed (modules, no scoring), constants of S2 (theta) and S3 (Gaussians) computed from label-free / external data
   and committed as artefacts (`stack_theta.json`, `appearance_llr.json`) BEFORE the first ride score of v24.
3. Ride, suite, causality, timing. A bug found after a result is a dated amendment; the verdict stays the first complete run.
4. DECISIONS.md and `eval/out/magic_numbers.md` for every constant; PR; independent review; comments on #70, #145, #156, #160.
