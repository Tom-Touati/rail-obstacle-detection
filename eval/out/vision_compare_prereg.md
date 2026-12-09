# Vision-model comparison: frozen pre-registration (GPU run on the T4)

Status: FROZEN 2026-12-09, before any GPU output exists. The SHA-256 of this file, the manifests and every script
are in `eval/vision_compare/PREREG_FROZEN.txt`. Any later change is a dated deviation, added in section 11 at the
end of this file and never edited in place. Nothing here changes `solution/`, `results.csv`, `REPORT.md` or
`DECISIONS.md`. `evaluate.py` was not read or run. The plan this follows is `eval/out/q_vision_models.md`, with the
lessons of the CPU pilot (`eval/out/q_vision_pilot.md`, `runs/q_vision_pilot/tables.md`) applied before the freeze
(section 10).

## 1. Question

Does any second vision model, alone or OR-combined with the current segmenter (Mask2Former Swin-L, Mapillary Vistas,
cached labels), find more small people or more obstacles on the ego corridor without more false detections on
clear track? It must also fit the 200 ms frame period when paired with Mask2Former on the corridor crop.

## 2. Candidates (exact ids and revisions; native transformers classes, `trust_remote_code=False`)

| key | role (plan) | HF id | revision (commit) | licence | precision |
|---|---|---|---|---|---|
| rtdetr | A detector | `PekingU/rtdetr_r50vd_coco_o365` | 457857cec8ac28ddede40ecee9eed2beca321af8 | Apache-2.0 | fp16, fp32 fallback |
| rtdetr18 | A, latency comparison | `PekingU/rtdetr_r18vd` | ac77a11ff0170a41b771c03264987f8ce2b0d753 | Apache-2.0 | fp16 |
| owlv2 | B open vocabulary | `google/owlv2-base-patch16-ensemble` | cfd3195ba4ea9592eec887ded089f4c08eff231d | Apache-2.0 | fp16 |
| gdino | C open vocabulary | `IDEA-Research/grounding-dino-tiny` | a2bb814dd30d776dcf7e30523b00659f4f141c71 | Apache-2.0 | fp16, fp32 fallback |
| oneformer | D second segmenter | `shi-labs/oneformer_coco_swin_large` (semantic task, COCO panoptic: person, things, "railroad") | 3a263017ca5c75adbea145f25f81b118243d4394 | MIT | fp16, fp32 fallback |
| depth | E depth vs ground plane | `depth-anything/Depth-Anything-V2-Small-hf` | 5426e4f0f36572d16453bbda7a8389317b1bef99 | Apache-2.0 | fp16 |
| vlm_smol | VLM verifier | `HuggingFaceTB/SmolVLM-500M-Instruct` | 753c1752602b5e739af7a7fa6947a635051897a3 | Apache-2.0 | fp16, bf16 fallback |
| vlm_qwen25 | VLM verifier, 3B | `Qwen/Qwen2.5-VL-3B-Instruct` | 66285546d2b821cf421d4f5eb2576359d3770cd3 | **Qwen Research (non-commercial)**: evaluation only | fp16, bf16 fallback |
| vlm_qwen2 | VLM verifier, deployable licence (only if time remains) | `Qwen/Qwen2-VL-2B-Instruct` | 1860c46f12b7449d0f5b426a7474ab715342bc65 | Apache-2.0 | fp16, bf16 fallback |
| m2f | baseline (latency only; accuracy from the cached labels) | `facebook/mask2former-swin-large-mapillary-vistas-semantic` | 4772b6bf101d91f2534c106dc524d906aeb3c68a | (as used now) | fp16 |

Changes from the shortlist, decided before the freeze:
- C: Grounding DINO-T replaces YOLO-World. YOLO-World is GPL and not a native transformers model.
- D: no OneFormer Mapillary checkpoint exists on the Hub (checked on the HF API). The RailSem19 community checkpoint
  has no licence or card, so it is excluded. OneFormer COCO Swin-L is used instead. COCO data has a "railroad" class
  and is a different training set from Vistas, so its errors are less correlated with the baseline's.
- VLM: the 3B model is Qwen2.5-VL-3B, as the coordinator asked. Its licence allows research and evaluation only, so a
  pass by it would require Qwen2-VL-2B (Apache) to be confirmed before any deployment.

Packages (server venv `~/vision_compare/.venv`): torch 2.6.0 + torchvision 0.21.0 (cu124), transformers 4.57.6,
tokenizers 0.22.1, huggingface-hub 0.35.3, safetensors 0.6.2, accelerate 1.10.1, pillow 11.3.0, numpy 2.2.6,
scipy 1.15.3, num2words 0.5.14. `pip freeze` is saved with the outputs.

Inputs and prompts (in `eval/vision_compare/server/run_models.py`):
- RT-DETR: the full 1280x720 frame, run twice: at the processor default (640x640) and at 1280x736 ("hi"). Raw floor
  score 0.05.
- Open vocabulary (OWLv2 as "a photo of a X"; Grounding DINO as one dot-separated text, box and text threshold 0.1):
  X ∈ {person, child, car, truck, bus, bicycle, animal, dog, box, suitcase, tripod, rock, tree trunk, debris}.
  OWLv2 boxes are rescaled to the padded square (1280x1280).
- OneFormer: semantic task, label map at full resolution.
- Depth: relative inverse depth, resized to 960x540 and stored as 16-bit PNG with its min and max.
- VLM: a square crop, tight around the probe box (side 1.3 × the longer box side, at least 64 px). The box is drawn in
  red. No image splitting for SmolVLM. Qwen is fixed to 448x448 pixels. Two separate closed questions, scored from
  the first-token logits: P(yes) = yes-token mass / (yes + no mass), over "Yes/yes/ Yes/ yes" and "No/no/ No/ no".
  - Q1: "Is there an object standing on or across the railway track inside the red box? Answer yes or no."
  - Q2: "Is there a person inside the red box? Answer yes or no."

## 3. Data and splits (rule-based, `eval/vision_compare/build_manifest.py`; counts as built)

| set | rule | role | images |
|---|---|---|---|
| OSDaR23 dev | sequences 1, 3, 7, 9, 15, 20 (all 10 frames each) | **fit** | 61 |
| OSDaR23 held-out | sequences 13, 14, 16, 18, 19 | **test** | 50 (30 after the pilot exclusion) |
| RailGoerl24 fit half | `NSZ10_*`, plus scenarios with `md5(name) % 2 == 0` | **fit** | 676 |
| RailGoerl24 test half | the other scenarios | **test** | 666 (651 after the per-image pilot exclusion) |
| ride | every 4th frame | **in-sample only**, reported, never used to choose | 195 |
| synthetic scenes C-G | every 15th frame of `eval/synth/scen{C..G}` | **robustness only**, run last if the budget allows, not scored for pass/fail | 150 |

- RailGoerl24 frames: in each scenario folder, ceil(n/6) frames, evenly spaced over the sorted stems. The four
  "Gegenstaende auf Gleis*" (objects on track) scenarios contribute every frame, because at 1/6 the test obstacle set
  had n = 8.
- The obstacle scenarios split as follows: "Gegenstaende auf Gleis3" (65 boxes, where the baseline is weak) falls in
  fit, and "Gegenstaende auf Gleis2" (82 boxes) in test. The test obstacle set is therefore a single scenario. Its CI
  is a frame bootstrap and is weak evidence.
- The OSDaR23 held-out sequences contain no hazard on the ego corridor, so OSDaR23 adds no test obstacles.
- **Pilot exclusion (audits TA5, UA4).** 35 test images (OSDaR23 20, RailGoerl24 15) carried a CPU-pilot probe whose
  results were already seen (`runs/q_vision_pilot/probes.json`).
  - They are flagged `pilot_seen`, and the **primary** test report excludes them, per image.
  - The pilot also saw frames from most test *scenarios*, including the only test obstacle scenario,
    "Gegenstaende auf Gleis2" (8 of the pilot's 16 object probes).
  - Two **secondary** reports are therefore required:
    - `score.py --exclude-pilot-scenes`: every test image of a pilot-touched scenario or sequence is dropped. What
      is left: RailGoerl24 180 frames (persons 14-30 px n = 69), OSDaR23 sequences 13, 14 and 18 (30 frames).
      **Test obstacles left: n = 0.** The obstacle question therefore cannot be answered on data the pilot never
      saw.
    - `score.py --include-pilot`: nothing is excluded.
  - Consequence: a pass that rests on P2 (obstacles) alone is reported as **PROVISIONAL**, never as PASS (section
    7).
  - Pilot-seen fit images stay in fit, because fitting on seen data is allowed.
- Probes (`probes.json`): boxes 5.0 m wide (the ±2.5 m corridor) × 2.0 m tall, standing at range Z on the corridor
  centre. The corridor comes from the cached Mask2Former rail band (RailGoerl24, ride) or from the annotated ego track
  (OSDaR23). Probe types:
  - Hazard probes: untruncated GT persons ≥ 14 px tall with |lat| ≤ 2.5 m, at most 30 per height bin per
    dataset×split. Also non-person objects (at most 60).
  - Clear probes: Z ∈ {30, 40, 60, 100, 150} m. No hazard box may intersect the probe, and no hazard may lie within
    ±30 m of range. At most 120 per dataset×split.
  - Structure probes: OSDaR23 switch, signal, signal pole or catenary pole within 6 m of the track, with the object's
    own box. At most 60 per split.
  - Ride: the pilot's rules, at most 12 per object, with a contamination flag.
- Built probe counts (880 in all): RailGoerl24 hazard 176 fit / 172 test, clear 120 / 120. OSDaR23 hazard 15 fit /
  0 test, clear 54 / 55, structure 60 / 60. Ride 36 hazard + 12 clear.
- Person boxes per height bin (untruncated, any lateral position):

| dataset/split | <14 | 14-30 | 30-60 | 60-120 | 120+ |
|---|---|---|---|---|---|
| RailGoerl24 fit | 40 | 385 | 876 | 252 | 211 |
| RailGoerl24 test | 64 | 254 | 358 | 191 | 137 |
| OSDaR23 fit | 0 | 0 | 7 | 23 | 10 |
| OSDaR23 test | 0 | 19 | 210 | 79 | 1 |

  (Counts before the pilot exclusion. `score.py` prints the n actually used in every cell.)

## 4. Compute and disk budget

- Server: Tesla T4 (15 GB), 98 GB free after cleanup (coordinator, 2026-12-09).
- **GPU time: at most 2.5 h of wall time for this run, install and downloads included** (`BUDGET_S=9000`, hard stop
  via `timeout`, and every stage also checks a deadline before each item). That leaves at least 1.5 h of the ~4 GPU h
  budget for fix tests. Expected use is about 1.3 h.
- Per-stage caps, in priority order (a stage is cut at its cap, and later stages first when the budget runs out):

| stage | rtdetr | rtdetr18 | depth | owlv2 | vlm_smol | vlm_qwen25 | oneformer | gdino | vlm_qwen2 |
|---|---|---|---|---|---|---|---|---|---|
| cap | 10 min | 7 min | 8 min | 12 min | 10 min | 25 min | 30 min | 20 min | 15 min |

- 1798 images and 880 probes in all; the package tar is 547 MB.
- Images are processed in a fixed hash order with external images first, so a cut stage still covers fit and test
  evenly. Any truncation is recorded in `<stage>.meta.json` and reported.
- **Disk: `~/vision_compare` is capped at 40 GB.** At least 30 GB must stay free. A model whose download would break
  either limit is skipped and logged. Expected: venv about 6 GB, models about 17 GB, package 0.5 GB, outputs about
  1 GB.

## 5. Metrics (computed by `eval/vision_compare/score.py` only)

Common rules:
- Detections or blobs shorter than 8 px are ignored everywhere.
- Detector groups: `person` = {person, child}. `objq` = every non-person label (the open-vocabulary object queries are
  reported apart from the person query; pilot lesson 2). `any` = all labels.
- Segmenter cues: `person` = person-class pixels (Vistas 19-22; COCO "person"). `any`/thing = non-background pixels
  (Vistas: not in `solution/camera.py` BACKGROUND; COCO: thing ids 0-79).

1. **Person recall by box height** (<14, 14-30, 30-60, 60-120, 120+ px; any lateral position; untruncated). Shown per
   dataset and split, as a rate with its 95 % Wilson interval and n.
   - Detector hit: a person-group detection at or above threshold with IoU ≥ 0.3 to the GT box, or with its foot row
     within max(3 px, 0.25 H) of the GT foot row and its foot column inside the GT box.
   - Segmenter hit: person pixels on at least 50 % of the box rows. This is the rule of `osdar23_summary.md` and
     `railgoerl24_summary.md`.
2. **Vehicle/animal recall** (OSDaR23 road_vehicle, bicycle, animal 2D boxes), with the class-agnostic `any` and
   `objq` cues and the same bins.
3. **Obstacle-on-corridor recall**: non-person GT objects with |lat| ≤ 2.5 m (RailGoerl24 objects; OSDaR23 hazards).
   - Detectors: `any` and `objq` matches. Segmenters: thing pixels on at least 50 % of the rows. Depth: the standing
     fraction (below) at or above τ_E, for Z ≤ 150 m only. VLMs: through the hazard probes.
   - **RailGoerl24 "objects on the track" are annotated as bicycles, which is a COCO class.** A detector hit on them
     shows that it finds bicycles, not that it finds unknown objects. Evidence about unknown objects can only come
     from class-agnostic cues (segmenter thing, depth, VLM Q1) and from the synthetic scenes (robustness only). The
     report must say this next to any detector P2 result.
4. **False detections on the clear corridor, per 100 frames, by range band** (0-100, 100-200, 200-400, 400+ m).
   - A detection counts if its foot point (bottom centre) lies in the corridor (|lateral| ≤ 2.5 m at the foot row).
   - It is false if it matches no annotated hazard box (IoU ≥ 0.1, or foot inside the box widened by 25 %) and no
     annotated hazard lies within ±30 m of its range.
   - Boxes are deduplicated per cue and group (NMS, IoU 0.5). Segmenter blobs are 8-connected components.
   - Depth and the VLMs are scored on the clear probes instead, as a false-hit or false-yes rate.
   - RailGoerl24 annotation is partial. An unannotated person counts as a false detection for every model alike.
5. **Rail-label leakage**: the mean share of each obstacle box and person box labelled rail (Vistas 12; COCO
   "railroad"). For depth, the share kept as ground plane (1 − standing fraction).
6. **Probe rates**:
   - hazard probes (persons by height bin, objects): hit or yes rate;
   - clear probes: false rate;
   - structure probes (turnout, signal, pole): rate answered "no" / not hit.

   These are reported for every cue, including the detectors (a foot inside the probe and within -0.35 H / +0.25 H of
   its bottom) and the baseline.
7. **Latency on the T4**, from 40 ride frames (the first 5 dropped), timed with `cuda.synchronize`. Measured:
   - the model alone, median and p95;
   - Mask2Former full frame (704x1280) and on the corridor crop (rows 315-720 × 896 central columns, 416x896);
   - the corridor-crop Mask2Former and the candidate run back to back ("pair" p95).

   VLMs: seconds per probe and question.
8. **Correlation with the baseline** (fit split, person boxes): the 2×2 hit/miss table and phi, against the Mask2Former
   person cue.

Depth standing fraction (model E):
- Fit disparity d = a·v + b by least squares, trimmed twice at 3 MAD, on the baseline's Rail Track pixels in corridor
  rows with Z ≤ 150 m. At least 200 pixels and a > 0 are needed, otherwise the cue is "n/a".
- Per pixel, q = (d − (a·v + b)) / (a·(v_foot − v)). For a box, the standing fraction is the share of pixels in rows
  y0 … y1 − 0.2 h with q ≥ 0.5.

## 6. Threshold rules (fit split only; frozen; applied unchanged to test)

- Detectors, per cue and group: the lowest score on the grid {0.05, 0.10, …, 0.95} whose false-detection rate on the
  fit corridor is at most the baseline's rate + 0.5 per 100 frames, in each band below 400 m. The baseline is the
  Mask2Former person blobs for `person`, and the thing blobs for `any`/`objq`. If no grid value qualifies, the cue has
  no threshold and fails.
- Depth τ_E and each VLM question: the lowest grid value with a false rate of at most 0.05 on the fit clear probes.
  For the VLMs this answers the pilot's clustering of P(yes) near 0.5.
- Segmenters: argmax labels, no threshold.
- No threshold, prompt, crop rule or query list is changed after seeing test outputs.

## 7. Pass marks (held-out test, primary report without pilot-seen images; absolute numbers)

The baseline values below are the cached Mask2Former on the frozen test sample (computed by the dry run, section 9).

Frame models (detectors, OneFormer, depth). The candidate is OR-combined with the baseline ("ens"). A candidate
**passes** if (P1 or P2) and P3 and P4 hold:
- **P1, small persons**: RailGoerl24 test persons 14-30 px. Ens recall ≥ baseline + 0.15, *and* the lower 95 % bound
  of the paired cluster bootstrap of (ens − base) is above 0 (clusters = scenarios, 2000 resamples, seed 0), *and*
  n ≥ 30. Baseline (primary test sample): **0.66 (Wilson 0.60-0.72, n = 249)** → pass needs ens ≥ **0.81**. In the
  scenario-excluded secondary report the baseline is 0.62 (n = 69), so the same rule needs ens ≥ 0.77.
- **P2, obstacles**: test obstacles on the corridor. Ens recall ≥ 0.50, *and* ≥ baseline + 0.15, *and* the lower
  bootstrap bound (frame clusters; a single scenario) is above 0, *and* n ≥ 30. Baseline (Gleis2, primary sample):
  **0.68 (Wilson 0.53-0.80, n = 44)** → pass needs ens ≥ **0.83**. For detectors this means "finds bicycles" (section
  5.3). The scene was seen by the pilot, so a P2-only pass is **PROVISIONAL**.
  - In the scenario-excluded report, n = 0 and P2 is not assessable.
  - With n = 44 from one scene, the obstacle evidence is weak in any case: one scene, one object type, correlated
    frames.
- **P3, false detections**: ens false detections (baseline blobs plus candidate boxes not overlapping one at
  IoU ≥ 0.3) ≤ the baseline's + 0.5 per 100 frames, in each band below 400 m, for every group with a threshold.
  Test baseline per 100 frames, person / thing, 0-100 m band: **10.59 / 54.41**; 100-200 and 200-400 m: **0.00 /
  0.00**. The fit baseline is 8.56 / 39.81 (0-100 m) and 0.00 / 0.82 (100-200 m).
  - So beyond 100 m a candidate may add at most 0.5 false detections per 100 frames.
  - In the external data the corridor rarely reaches past 100 m (RailGoerl24 f = 913 px; OSDaR23 ego reach about
    100 m). P3 is therefore decided mostly in the 0-100 m band. The ride's longer ranges are in-sample only.
  - For depth: false rate on the clear probes ≤ 0.05, with the Wilson upper bound ≤ 0.10.
- **P4, latency**: pair p95 (Mask2Former corridor crop + candidate) ≤ 220 ms on the T4.

VLM verifier (Q1 at its fit threshold). It **passes** if all four hold:
- V1: the false-yes rate on clear probes is ≤ 0.05, with the Wilson upper bound ≤ 0.10;
- V2: structures are answered "no" at a rate ≥ 0.90;
- V3: the yes rate on test hazard probes is ≥ 0.60;
- V4: the median latency per probe and question is ≤ 300 ms. The verifier is asynchronous, so it is not held to the
  200 ms frame period.

Small bins and honesty rules:
- Any cell with n < 30 is reported with its Wilson CI and marked "[small n]". No gain is claimed there.
- In particular, OSDaR23 14-30 px has n = 19 in test (19 in all of OSDaR23), so it is not assessable. P1 rests on
  RailGoerl24.
- "No regression > 0.03 in any baseline cell" (plan): in an OR design, recall cannot fall, so the regression check
  applies to false detections (P3).
- Ride and synthetic numbers never decide a pass.
- Verdicts: PASS needs (P1 or P2) and P3 and P4. If P1 fails and only P2 holds, the verdict is PROVISIONAL. Anything
  else is FAIL.
- A candidate that fails is dropped. There is no re-tuning after the test is scored. A pass leads to a separate,
  newly pre-registered integration test (the fix-test budget), not straight into `solution/`.

## 8. Procedure

1. Local: `build_manifest.py`, `package.py` (done), then the hashes in `PREREG_FROZEN.txt`.
2. Server: `run_all.sh`, unattended, within budget.
3. Local: `score.py` on the outputs. The primary run writes `eval/vision_compare/results/score.md` and `.json`. Then
   the secondary reports, `--exclude-pilot-scenes` (into `results/exclude_pilot_scenes/`) and `--include-pilot`
   (into `results/include_pilot/`).
4. Write-up: a new note, `eval/out/vision_compare_results.md`. Every deviation is listed there.

## 9. Dry run (fake outputs, 2026-12-09)

`fake_outputs.py` wrote random outputs in the server formats, and `score.py --dry-run` ran end to end
(`eval/vision_compare/results_dryrun/score.md`, plus the two secondary variants). The candidate numbers in it are
random. Only the baseline (cached-label) values are real; they are copied into section 7.

Local CPU smoke test of the server driver (`VC_DEVICE=cpu`, depth stage, 5 images, latency block with Mask2Former):
it ran. The other stages were not run locally, because their weights are not in the local cache and local disk is
short. A load failure on the server is isolated to its stage and logged.

Pass-mark sanity check on the dry run: a detector built from jittered GT boxes passes P1/P2 and fails P3/P4 on its
random false boxes and latency, as it should.

## 10. Pilot lessons applied before the freeze (coordinator message, 2026-12-09)

1. RT-DETR-R50 is kept, and R18 is added for latency.
2. OWLv2's object queries fired on bare track in the pilot: person and object queries are reported separately
   (`objq`).
3. SmolVLM answered about the whole crop and had P(yes) near 0.5:
   - the crop is now tight around the box;
   - the threshold is fitted on fit clear probes;
   - Qwen2.5-VL-3B runs next to SmolVLM.
4. The pilot's sampling rules are reused (probe box on the corridor, contamination flag on the ride), with larger
   held-out sets. Bicycles are a COCO class (section 5.3).
5. The package is kept small (tar of about 0.45 GB; images as-is, no crops).
6. Audit TA5: pilot-seen test images are excluded from the primary report (section 3).
7. Audit UA4: a secondary report excludes whole pilot-touched scenarios, and P2-only passes are PROVISIONAL (sections
   3 and 7).
8. Audit UA3: placeholders were filled from the dry-run baseline before hashing.

## 11. Deviations after the freeze

(none yet)
