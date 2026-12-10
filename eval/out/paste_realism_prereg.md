# Paste realism: frozen pre-registration (issues #135, #115, #160)

Status: FROZEN 2026-12-10, before any realism metric, classifier score, segmentation of a paste, or stress-test run of the
new renderer was computed. The SHA-256 is in `eval/out/paste_realism_prereg.FROZEN.txt`. Later changes are dated
amendments appended in section 9, written before the scoring they affect; nothing above section 9 is edited.
`evaluate.py`, `solution/`, `results.csv` and the submission are not read or changed. Nothing here tunes a solution constant.

## 1. Question

Our synthetic person pastes (`eval/inject_synth.py paste`) are fully opaque, hard-edged, noise-free and blurred by one fixed
sigma, and they are cut from the ride's own sharp frames. Which opacity, blur, noise, edge, colour and ground-contact
settings make a pasted person statistically and functionally indistinguishable from a real person of the same pixel size,
and how optimistic were the old pastes?

## 2. Data

* **Real persons (fit and test):** RailGoerl24 (DZSF / TU Dresden, CC0), the prepared 1280x720 frames, its boxes and the
  Mask2Former Swin-L Vistas segmentation already on disk (`eval/external/railgoerl24`, same model as `tools/rails/segment_rails.py`).
* **Second real set (reference rates, unpaired):** the 11 prepared OSDaR23 ten-frame sequences (`eval/external/osdar23`, pixel
  scale of the ride camera), annotated 2D person boxes, not clipped, occlusion label "0-25 %". Re-segmented with the same model.
* **Not used:** the ride, except in section 5 (camera transfer) and the stress test (section 7). `evaluate.py` is not touched.

## 3. Subset (deterministic; code `eval/paste_realism_subset.py`, seed 20261210)

Real instance = a RailGoerl24 box with class person, not truncated, in a scenario whose tags do not contain `lying`, `crouching`,
`children`, `costume`, `train_moving`, with height/width >= 1.6, height >= 8 px, and no other annotated box touching the box
enlarged by 30 % (min 8 px). Tier = index of box height in `confidence.TIERS` = [0, 10, 13, 16, 20, 25, 30, 45] px.
For each real instance a **host** frame is searched in the same scenario: the frame closest in index in which no annotated box
touches the box enlarged by 50 % (min 12 px) and the ring between the box enlarged by 50 % and by 150 % differs from the real
frame by a mean absolute grey difference <= 5. No host: the instance is dropped.
Quota 40 instances per tier (fewer if not available), taken in sha1(stem + box index) order. Scenarios are split into FIT and
HOLD by sorting sha1(scenario name) and alternating (even rank FIT). HOLD is looked at once, at the end of section 6.
Cut-out pool: standing isolated persons (same rules) with height >= 110 px and >= 2.5x the target height, from a different
scenario of the same split than the target; the person mask is the Mask2Former person label inside the box (opened by 1 px).
Expected size: about 300 real instances and 300 paired pastes per method.

**Pairing.** Each paste is rendered into its host frame with its feet at the real instance's foot point (box bottom centre) and
its height equal to the real box height: same camera, scene, light, size and place; only the person and the compositing differ.
OSDaR23: reference rates only (no paired hosts).

## 4. Metrics and acceptance

All on HOLD, paired. The segmenter and the person-label set are `camera._person_lut` (ids 19-22) on `tools/rails/segment_rails.py`
output (GPU, fp16, native 1280x720); the pastes are JPEG-encoded at the host's own quantisation tables before segmenting.

* **F1 person-label rate** per tier: share of instances whose box has person-labelled pixels on >= 50 % of its rows.
* **F2 blob rate** per tier: share of instances with a person-label connected component (8-connected, as `FrameView._components`)
  of height >= 3 px whose box overlaps the instance box with IoU >= 0.3.
  Acceptance F: pooled over tiers |paste - real| <= 0.05 for F1 and for F2; and in each tier group {0-2, 3-4, 5-7} |paste - real| <= 0.12.
  (Groups with fewer than 15 instances are merged into the neighbouring group.)
* **S1 two-sample classifier**: crop = box enlarged by 25 %. (a) gradient-boosted trees (`HistGradientBoostingClassifier`, defaults)
  on 14 hand features (laplacian variance and mean gradient inside the box and in the surrounding ring and their ratios; noise
  MAD of the laplacian inside / ring; luminance mean and std inside minus ring; mean saturation inside minus ring; mean gradient
  in a 2 px band around the box border; JPEG blockiness inside; edge-width of the box's vertical luminance profile);
  (b) logistic regression on a 32x16 grey high-pass crop. Trained on FIT (real = 1, paste = 0, 5-fold grouped by scenario for the
  FIT numbers), AUC on HOLD. Acceptance S: AUC <= 0.60 for (a) and (b).
* **Reported, no threshold:** per-tier means of the features, effective opacity, the F1/F2 rates with Wilson 95 % intervals, the
  OSDaR23 real rates per tier, the same table for the OLD paste method (`inject_synth.paste`: opaque, area resize, sigma 0.6).

## 5. Settings search and camera transfer

New renderer `eval/paste_real.py`. Parameters and ranges (uniform): alpha feather sigma 0-1.2 px; opacity cap 0.75-1.0;
optical blur sigma0 0-1.4 px and range blur sr 0-2.0 px (total sigma = sqrt(sigma0^2 + (sr * 30 / h)^2), h = target height px);
horizontal motion blur length 0-1.5 px; noise gain 0-1.5 x the host's local noise sigma; local contrast/exposure match k 0-1
(blend of the cut-out's luminance mean and std toward the surrounding ring's); contact-shadow strength 0-0.35. Fixed: area resize of
premultiplied RGBA, background decontamination of the cut-out edge, host JPEG quantisation tables kept.
Search: 40 random settings (seed 20261210) on FIT, scored by the 5-fold grouped S1(a) AUC (lower is better); the best 3 are segmented
on FIT and the one with the lowest S1(a) AUC whose F1 and F2 pooled differences are <= 0.05 is taken (if none, the lowest
AUC + 2 x max pooled difference). The chosen setting is then scored on HOLD once, with the old method beside it.
**Camera transfer:** the settings come from RailGoerl24 (another camera, resized 2/3). The ride camera's blur is checked on the
ride's own real persons (person-label blobs of 20-100 px height on ride frames 650-776, the labelled `person_near`/`person_far`
tracks; in-sample for those two people, which is stated): median 10-90 % edge width of the luminance profile across the
person blob vs pastes of the same height in ride hosts. If the ratio (real / paste) is outside 0.8-1.25 the blur sigmas are
multiplied by that ratio (an amendment records it before the stress test).

## 6. Order of work

1 freeze this file; 2 write subset and renderer; 3 search on FIT; 4 GPU functional check of the top 3 on FIT; 5 choose; 6 score HOLD
(new, old); 7 camera transfer; 8 stress test (section 7).

## 7. Stress test (not a tuning set; nothing in `solution*/` changes)

Scenes with a person: A, B, D (person beside), E, F, G, I (child), J (child). Re-rendered with the chosen settings into new
packages (`paste_real` for person objects only; non-person objects, frames, radar, INS, labels as the existing scenes, same
placement, JPEG q90). Segmented on the GPU (cap 2 GPU hours in total for the work). v16 (`solution/`) and v20 (`solution_v20`
of PR #184) run through `eval/run_suite.py` and `eval/suite_table.py` definitions on the new packages and, for the like-for-like
comparison, on the old packages by the same server pipeline in the same session. Reported per version, old vs realistic:
first person-label range (`person_m`), first alarm range (`alarm_m`, confidence >= 0.3), coverage 0-100 / 100-200 / 200-400 m,
false-alarm seconds, hazards alarmed (n of N), and means over person objects. **Restatement trigger** (as #115 G6): if realistic
pastes cut the mean first person-label range of A/F/G by more than 25 %, the report's synthetic table is to be restated.
There is no pass/fail on the solution: the result is a measurement of the old pastes' optimism.

## 8. Outputs

`eval/paste_real.py`, `eval/paste_realism_subset.py`, `eval/paste_realism_run.py`, `eval/inject_synth_real.py`,
`eval/out/paste_realism_results.md` (+ json), `eval/out/paste_stress_results.md`, DECISIONS row. No images or data in the repo.

## 9. Amendments (dated, appended only)

(none yet)
