# Second vision model: shortlist, pre-registered comparison, ensemble design, GPU plan

Status: plan (2026-12-09). Nothing here changes the submitted v16 code or `results.csv`. `evaluate.py` was not read or
run. The only thing executed was one CPU anecdote (section 5), on a model that was already in the local HF cache.

Update 2026-12-09: the comparison was run and scored with the frozen protocol; no candidate passed. See
`eval/out/vision_compare_results.md`. The plan below is kept as written.

Baseline to beat (current single segmenter, Mask2Former Swin-L Mapillary Vistas, about 254 ms of 322 ms per frame on the T4):
- OSDaR23 person recall by box height (dev and held-out sequences pooled, any lateral position): 14-30 px 0.47 (n = 19),
  30-60 px 0.64-0.72 (n = 213), 60-120 px 0.82 (n = 95) (`eval/out/osdar23_summary.md`). Too few small boxes to test a
  +0.15 gain at 14-30 px; the comparison must use held-out sequences only and pool more data (audit HA3).
- RailGoerl24 person-pixel recall: 0-14 px 0.11, 14-30 px 0.58, 30-60 px 0.77, 60+ px 0.99. End-to-end "seen on the
  corridor as a person", by box height 14-30 / 30-60 / 60-120 / 120+ px: 0.28 / 0.44 / 0.67 / 0.75, and 0.32 for children (`eval/out/railgoerl24_summary.md`, `railgoerl24_e2e.md`).
- Known blind spots: unknown objects labelled Rail Track. On RailGoerl24 "Gegenstaende auf Gleis3", 0.91 of the box area is
  labelled Rail Track and 0.11 of objects are seen. The ride's tripod has the same problem. Small or far people, and
  night, fog and blur, are also weak. False person blobs: 0.32 per frame anywhere in the image (RailGoerl24).

Pixel height of a 1.7 m person on this camera (f = 4655 px): 100 m about 79 px, 200 m 40 px, 400 m 20 px, 700 m 11 px. The
range bands of the scoring therefore map to the box-height bins used below: 60-120, 30-60, 14-30 and below 14 px.

## 1. Shortlist

All latencies are for 1280x720, or the corridor crop described in section 3, on a Tesla T4 with fp16. A latency is quoted
only when a source states it. Otherwise it is marked *est.*, an estimate from model size that must be measured in step G1.

| # | model | role | licence | weights | T4 latency | classes useful for rail obstacles | known weaknesses |
|---|---|---|---|---|---|---|---|
| A | **RT-DETR-R18 / R50** (COCO), Apache-2.0 [1] | general detector: person, vehicles, animals | Apache-2.0 | HF `PekingU/rtdetr_r18vd`, `rtdetr_r50vd` (transformers >= 4.44) | R18 217 FPS, R50 108 FPS with TensorRT fp16 at 640 [1]. Plain PyTorch fp16 is about 15-30 ms (*est.*) | person, bicycle, car, motorcycle, bus, truck, train, dog, horse, sheep, cow, bird, suitcase, backpack | Input at 640 px loses far people. Crop the corridor at full resolution, or tile. No "unknown object" class. COCO has few people seen from a train cab, high-vis vests, lying people, or privacy-blurred heads (the ride's heads are blurred). |
| B | **OWLv2-base-patch16-ensemble**, Apache-2.0 [2] | open-vocabulary detector: name things such as debris, tripod, tree trunk, rock, cow, car | Apache-2.0 | HF `google/owlv2-base-patch16-ensemble` (0.2 B params) [2] | 960x960 ViT-B/16, about 3600 tokens. About 80-150 ms fp16 (*est.*), about 50-80 ms on a corridor crop (*est.*) | any text query. Also supports image-conditioned queries (a tripod example) | Scores are not calibrated across queries, so each query needs its own threshold, set on external data. Many false positives on texture ("rock" on ballast). Slow. Weak below about 20 px. |
| C | **YOLO-World-S/M v2.1**, GPL-3.0 [3] (or Grounding DINO-T, Apache-2.0, 48.4 zero-shot COCO AP [4]) | fast open-vocabulary detector | YOLO-World: GPL-3.0 (commercial licence on request) [3]. Grounding DINO: Apache-2.0 [4] | GitHub/HF checkpoints | YOLO-World: vocabulary is re-parameterised offline, so cost is about the same as a YOLO detector, about 10-20 ms (*est.*). Grounding DINO-T: about 150-250 ms (*est.*), too slow for live use. | fixed offline vocabulary, for example {person, child, car, truck, animal, dog, cow, tripod, box, rock, tree, debris} | LVIS zero-shot AP is only 18.5-26.8 [3], so rare nouns are unreliable. GPL affects the licence of a deliverable. Grounding DINO is offline-only (labelling or teacher). |
| D | **Second semantic segmenter**: OneFormer Swin-L or ConvNeXt-L (Mapillary or Cityscapes, MIT, `shi-labs/*`), or a **RailSem19-trained** model | rail band + person/thing masks with different errors | OneFormer: MIT. RailSem19 data: "usage/license terms apply" (research use) [5]. A community OneFormer-RailSem19 checkpoint exists, with no card, licence, labels or metrics [6]. BiSeNetV2 rail weights in `xmba15/rail_marking` [7]. | HF / GitHub | OneFormer Swin-L is about as slow as Mask2Former (about 250 ms, *est.*). BiSeNetV2 is about 10 ms (*est.*). SegFormer-B2/B5 is about 40-120 ms (*est.*). | Mapillary has 'Rail Track', 'On Rails', person, rider, vehicles and animals. Cityscapes has no trained rail class. RailSem19 has rail-raised and rail-track. | Mapillary-trained models share our training data, so their errors are strongly correlated (an unknown object becomes Rail Track again). A RailSem19 model segments rails well but has no person or obstacle classes. Use it for the band, not for obstacles. |
| E | **"Something on the rails" by geometry**: monocular depth (Depth-Anything-V2-Small, Apache-2.0, already cached) compared with the calibrated ground plane | class-agnostic anomaly cue: a standing object breaks the flat-plane disparity | Apache-2.0 (Small model) | HF `depth-anything/Depth-Anything-V2-Small-hf` (about 25 M params, local) | About 15-30 ms at 518 px fp16 (*est.*). Measured 2.4-3.4 s per frame on this laptop CPU. | anything with height: tripod, block, person, vehicle | Thin objects (tripod legs) almost vanish (section 5). The relative-depth fit breaks near the horizon, so it only works in the near-to-mid field (about 150 m or less). Cab pitch moves the plane, so it needs the per-frame horizon. |

Recommended pair: **A (RT-DETR-R50 on a full-resolution corridor crop) + E (depth/plane anomaly)** next to the current
Mask2Former.
(Note 2026-12-09: superseded by the results in `eval/out/vision_compare_results.md`; neither A nor E passed.)
- A covers the small, far people the segmenter misses, with errors largely independent of it: a different architecture,
  task and training set (COCO, not Vistas).
- E is the only candidate that answers "is something standing on the track" without a class, which is the tripod/block
  failure.
- B or C is a stretch option, tested only for the "named debris/animal" question. They are the cheapest way to name a
  car or a cow, but rare-class zero-shot performance is weak.
- D is the lowest priority: a second Vistas model repeats our errors, and a RailSem19 model needs licence clarity.

## 2. Pre-registered comparison protocol (frozen before any run; no tuning on the ride)

**Data roles**
- *Selection/fit* (thresholds, LLR tables, crop size): OSDaR23 dev sequences (1, 3, 7, 9, 15, 20) and RailGoerl24
  `NSZ10_*` plus half of the other scenario folders, split by scenario name hash (`md5(name) % 2 == 0`). The split is fixed
  now.
- *Held-out test*: OSDaR23 held-out sequences (13, 14, 16, 18, 19) and the other RailGoerl24 half. Each is run once, after
  everything is frozen.
- *Synthetic*: the existing scenes A-G (`eval/inject_synth*.py`, `eval/stress.py`), used for night/fog/blur and pasted
  unknown objects. These are a robustness check, not a fit set.
- *Our ride*: in-sample only. It is reported, never used to choose a model, threshold or weight. Its numbers are
  labelled "in-sample" in any write-up.

**Metrics** (each per model, and for the ensemble against the baseline above)
1. Person recall by box height, in bins below 14, 14-30, 30-60, 60-120 and 120+ px, with a 95 % Wilson interval. Recall
   counts a detection with IoU at least 0.3, or with the foot row within `row_tol` and the column inside the box, at a
   fixed score threshold.
2. Vehicle/animal recall: OSDaR23 car, road vehicle and animal cuboids projected to 2D, same bins.
3. Obstacle-on-corridor recall: RailGoerl24 "Gegenstaende auf Gleis*" boxes and the synthetic pasted objects. A hit is any
   cue above threshold on the box.
4. False detections on clear track: detections whose foot point lies in the ego corridor (|lateral| ≤ 2.5 m) on frames or
   ranges with no annotated object within 30 m. Reported per 100 frames and per range band. This is the false-alarm
   driver.
5. Rail-label leakage: the share of each obstacle box labelled Rail Track (segmenters, D) or kept as ground plane (E).
   Lower is better. The baseline has 0.68-0.91 on RailGoerl24 objects.
6. Latency: median and p95 on the T4 with fp16, both alone and running next to Mask2Former.
7. Correlation with the baseline: on the fit split, the 2x2 hit/miss table and the phi coefficient against Mask2Former's
   person/thing cue. This sets the discount in section 3.

**Pass marks** (all must hold on the held-out split)
- Person recall at 14-30 px at least 0.15 above the baseline (0.47/0.58 → 0.62/0.73), or obstacle recall (metric 3) at
  least 0.5 where the baseline has 0.11.
- False detections on clear track no more than the baseline + 0.5 per 100 frames, in each band below 400 m.
- Ensemble p95 latency of 220 ms or less on the T4. The live frame period is 200 ms. The current 322 ms is already over,
  so the plan must also shrink Mask2Former (section 3).
- No regression of more than 0.03 in any baseline cell of `osdar23_summary.md` / `railgoerl24_summary.md`.
- A candidate that fails is dropped. No re-tuning after the held-out run. Any later change is a new pre-registration.

**Plugging into the cue pipeline** (`solution/camera.py`)

The existing `RailView._components()` produces blob dicts
`{k, kind: 'thing'|'person', v (foot row), top, h, w, u, Z, lat, area, person_frac}`, and `cues(Z, assigned)` turns them
into `person`, `thing`, `gap`, `width_ratio`, `lateral`, `n_blobs` and `occluded`. A new model must output:
- *Detector (A/B/C)*: boxes → blob dicts with `kind='person'` and `person_frac = 1` for person classes, otherwise
  `kind='thing'`, plus a new field `src='det'` and `score`. The foot row is the box bottom. The same corridor/width filter
  applies. The new cue is `det_person = max score among assigned det person boxes` and `det_thing` likewise. These are
  binned (na/lo/hi) and enter `confidence.py` as a new axis.
- *Depth anomaly (E)*: a per-pixel residual map, then connected regions above threshold in the corridor, emitted as
  `kind='thing'`, `src='depth'` blobs. It can also feed the `gap` cue directly (rail band hidden).
- *Second segmenter (D)*: a label map in Vistas ids. It reuses `_components()` unchanged, or a rail mask only, as a
  second band follower.
- The LLR for every new cue is fitted on the external fit split, with H1 = annotated objects and H0 = clear-corridor
  samples. It is not fitted on ride frames 0-449. The current `cue_llr.json` came from those frames and synthetic pastes
  (`cue_llr_fit.md`), and is left as it is.

## 3. Ensemble / parallel design

**Combination.** Use joint cells, not a naive sum. The current confidence uses a joint table per range tier
(`cue_llr.json`, `none|thing|person × gap`). Extend it with the detector axis: `seg_cell × det ∈ {na, lo, hi}`. The LLR of
each joint cell is estimated on the fit split, so correlation is accounted for by construction. Shrink sparse cells toward
the additive model (20 pseudo-counts, as now). If cells are too sparse, use an additive form with a discount:
`LLR = LLR_seg + w · LLR_det`, `w = 1 − |phi|`. Here phi is the hit/miss correlation from metric 7, clipped to [0.3, 1].
Additional rules:
- *Confirm*: a camera-only object (no radar track) needs a person from both the segmenter and the detector, or from one of
  them for N consecutive frames, as now.
- *Veto*: none. Radar-led objects are never demoted by a model's silence, which matches the existing LATCH_HOLD_P rule.
- *Class*: the detector's class names a radar object ('person', 'vehicle', 'animal') only when its box fits the range
  gate. A depth or segmenter "thing" with no class stays 'obstacle'.

**Real-time budget** (live frame period 200 ms):
1. Crop to the corridor. Rows from `v_h − 40` to 720 (about 400 of 720 rows). Columns ±(2.5 m · f / Z_min) around the
   band, about 700-900 px wide at mid range. That is about 35-40 % of the pixels.
2. Mask2Former in fp16 on the crop: expected about 110-150 ms instead of 254 ms (*est.*; must be checked on the fit split
   against metric 5, because the model loses context when cropped).
3. RT-DETR-R50 on a 640-high strip around the horizon at full resolution (far field, where people are small), about 10 ms
   with TensorRT. Depth-Small at 518 px, about 20 ms.
4. Run them on separate CUDA streams, or batch the two transformer backbones. Preprocessing (resize, normalise) goes on
   the GPU. The target ensemble p95 is 220 ms or less.
5. Fallback: the detector runs every frame, and Mask2Former runs every second frame on the far band only, with the rail
   band carried from the previous frame using the INS odometer.

**Risks**
- Double counting: two models firing on the same shadow, pole or vest. The joint-cell fit or the phi discount is the
  guard. Report the false-detection rate of the ensemble on clear track separately.
- Detector boxes on privacy-blurred heads: the ride's heads are blurred and the external datasets' heads are not. This is
  a domain shift that recall on the ride will not show honestly.
- Depth anomaly at range: a relative-depth plane fit is unreliable beyond about 150 m and near the horizon. Gate it by
  range tier, and set its LLR to 0 where it has no data.
- Licence: YOLO-World and Ultralytics models are GPL/AGPL. RailSem19 data is research-only. Prefer Apache/MIT (RT-DETR,
  OWLv2, Depth-Anything-V2-Small, OneFormer).
- Every new artefact (weights, thresholds, LLR tables) must be listed in the report with its data and method.

## 4. GPU work plan (existing T4 server, g4dn class; about $0.5-0.6/h on-demand, check the current price)

| step | work | GPU time | wall time |
|---|---|---|---|
| G0 | Start the server, `pip install` (transformers is already in the venv), download RT-DETR-R18/R50, OWLv2-base, Depth-V2-Small (about 1.5 GB) | 0.2 h | 0.3 h |
| G1 | Latency microbenchmarks (alone and next to Mask2Former; fp16; crop vs full; TensorRT export for RT-DETR) | 0.5 h | 1 h |
| G2 | Run A, B, E (and C if the licence is acceptable) on OSDaR23 (all 11 sequences, about 110 frames) and RailGoerl24 (5993 frames at 1280x720). RT-DETR about 0.1 h, OWLv2 about 0.5 h, depth about 0.1 h. | 1 h | 1.5 h |
| G3 | Fit-split thresholds, joint LLR, phi (CPU, local) | – | 2 h |
| G4 | Held-out scoring, single run (CPU); synthetic scenes A-G through the new adapters (GPU re-segmentation about 0.3 h) | 0.3 h | 1 h |
| G5 | If any candidate passes: integrate into `solution_v17/`, run the full live injector on the T4, causality and timing checks (`eval/causality_check.py`) | 0.5 h | 2 h |
| total | | about 2.5 h GPU, about 3.5 h with idle | about 1 working day; **about $2-3** of instance time |

## 5. CPU anecdote (in-sample ride frames; qualitative only, not evidence)

`runs/q_vision/depth_trial.py` runs Depth-Anything-V2-Small (from the local cache, no download) on ride frames 300 (clear
track), 600, 660, 700 and 740. It fits disparity as linear in (v − v_h) on the cached Rail Track pixels and shows the
positive residual. Overlays are in `runs/q_vision/depth_*.jpg` and the crops in `crop_07*.png`.
- CPU time: 2.4-3.4 s per frame.
- Frame 300 (clear): the ego corridor stays flat. Fence posts and the embankment edge light up, but they are off the
  corridor.
- Frames 700/740: both people stand out clearly as constant-depth columns. In 740 the privacy-blur rectangles also
  appear as solid near objects.
- **The tripod barely registers.** Its mast is a faint thin line, and its legs are invisible at 518 px input. So depth
  alone does not fix the tripod at that range. It would need a full-resolution crop, or a larger model.
- Everywhere: a false band near the horizon, where the linear plane model fails. This confirms the need to gate by range.

RT-DETR, OWLv2 and YOLO-World were not run. Their weights are not cached, and downloading them needs the user's approval.
(Note 2026-12-09: superseded; OWLv2 was run (stopped at its time cap, 1292 of 1798 images) and Grounding DINO-T replaced YOLO-World (prereg :32), which was not run (audit FB1); see `eval/out/vision_compare_results.md`.)

## Sources
1. RT-DETR README (licence, T4 TensorRT FPS): https://github.com/lyuwenyu/RT-DETR
2. OWLv2 model card: https://huggingface.co/google/owlv2-base-patch16-ensemble
3. YOLO-World README (GPL-3.0, LVIS AP): https://github.com/AILab-CVC/YOLO-World
4. Grounding DINO README (Apache-2.0, COCO zero-shot AP): https://github.com/IDEA-Research/GroundingDINO
5. RailSem19 page: https://www.wilddash.cc/railsem19
6. Community OneFormer RailSem19 checkpoint (no card): https://huggingface.co/BhavanaMalla/oneformer_railsem19_100
7. BiSeNetV2 rail_marking: https://github.com/xmba15/rail_marking
8. Ultralytics licence (AGPL-3.0 / Enterprise): https://github.com/ultralytics/ultralytics

## Addendum (user suggestion, 2026-12-09): a vision-language model as an obstacle verifier [proposed, not run]

(Note 2026-12-09: superseded; the VLMs were run in the comparison and none passed, see `eval/out/vision_compare_results.md` section 4.)

Idea: ask a VLM a closed question about the track ahead, e.g. "Is there an object standing on or across the rails
inside the box? Answer yes or no", and use the model's probability of "yes" as one more camera cue.

- Where it fits: not on every frame. Only when a radar track exists (or a camera-only candidate), on a crop of the
  corridor around the expected foot row at that range, with the box drawn on the full frame so context is kept
  (the 'pointed' variant). At ~1-3 confirmed objects per frame this bounds the calls.
- What it adds: open-world recognition (car, animal, fallen tree, debris, tripod) where the segmenter says 'Rail
  Track'; and a natural "turnout / signal / bridge, not an obstacle" answer for known scenery.
- Risks: hallucination and prompt sensitivity (measure the yes-rate on clear track, the analogue of P(blob | clear));
  small far objects are a few pixels, below what VLMs resolve well; answers on consecutive frames are strongly
  correlated, so the same correlation discount applies; latency of a 2-7 B model on a T4 is likely hundreds of ms
  per crop (to be measured), so it is an asynchronous verifier that updates the object a frame or two later, not a
  per-frame cue. A hosted model (any cloud API) is not acceptable at run time on a locomotive and would send
  ride images off-site.
- Candidates to try (open weights, licences to check before use): small chat VLMs such as Qwen2.5-VL (3B / 7B),
  SmolVLM, moondream2, PaliGemma 2; Florence-2 for grounded detection prompts.
- Evaluation, pre-registered, no tuning on the ride: fixed prompt and threshold chosen on OSDaR23 dev + half of
  RailGoerl24; report on the held-out half: yes-rate on clear-track crops (false alarms), yes-rate on persons and
  objects by pixel height, rail-structure crops (turnouts, signals) answered "no"; then on the ride and synthetic
  scenes as in-sample / robustness only. Plug in as a log-likelihood cue with its own fitted table, never as a veto.
- Cost: about 1-2 GPU hours on top of the plan above, plus model download (needs the user's approval).
