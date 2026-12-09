# CPU pilot: RT-DETR, OWLv2 and a small VLM against the segmenter's behaviour (PILOT, small n)

Status: pilot, 2026-12-09. Nothing here changes `solution/`, `results.csv`, `REPORT.md` or `DECISIONS.md`.
`evaluate.py` was not read or run. Everything lives in `runs/q_vision_pilot/` (separate venv, separate HF cache).
Purpose: decide which candidates from `q_vision_models.md` deserve the full pre-registered GPU comparison. It is
NOT that comparison: no fit/held-out split is used, the samples are tiny, and the ride part is in-sample with
hindsight labels.

## 1. Pre-registration (written before any model was run)

### 1.1 Models (in order of preference; next smallest only if one fails to load without remote code)
- General detector: `PekingU/rtdetr_r50vd_coco_o365` (fallback `PekingU/rtdetr_r50vd`, then `PekingU/rtdetr_r18vd`).
  Score threshold **0.3**.
- Open-vocabulary detector: `google/owlv2-base-patch16-ensemble`. Queries (fixed): "a photo of a person",
  "a photo of a car", "a photo of a tripod", "a photo of a box", "a photo of debris on railway track",
  "a photo of an animal". Score threshold **0.1** for every query.
- VLM: `HuggingFaceTB/SmolVLM-500M-Instruct` (fallback `HuggingFaceTB/SmolVLM-256M-Instruct`). No image splitting
  (one 512-px view of the crop). Two closed questions, each asked separately, greedy, read from the first-token
  logits:
  - Q1 (primary, the verifier question): "Is there an object standing on or across the railway track inside the red
    box? Answer yes or no."
  - Q2 (secondary): "Is there a person inside the red box? Answer yes or no."
  P(yes) = sum of softmax mass of the yes-token variants / (yes + no variants) over the tokens "Yes", "yes", " Yes",
  " yes", "No", "no", " No", " no" (those that exist in the tokenizer). Threshold **0.5**.
- Reference (no new model run): the cached Mask2Former labels (`tools/rails/seg_m2f/labels`, `eval/external/*/seg/labels`).
  `seg_person` = person-class pixels (Vistas ids 19-22) on >= 30 % of the probe box rows. Also reported: share of the
  probe box labelled Rail Track (id 12). This is a proxy for the segmenter's person cue, not the solution's full cue
  chain (no gap/width/lateral cues, no radar).
- Only weights from the official orgs, safetensors, no `trust_remote_code`. CPU, fp32, default torch thread count.

### 1.2 Probe box and crop (same for all models)
- Every sample is a **probe**: an image, a range Z and a box 2.0 m wide x 2.0 m tall standing on the track centre at Z
  (bottom edge at the ground row of Z, width and height f*2/Z px). Hazard probes put Z at the labelled object's range;
  clear/turnout probes at the stated range. The probe is the hypothesis "something at this range on the track", as a
  radar track would pose it.
- Ride: foot row v = 355.3 + 10994/Z (static horizon, no per-frame pitch: jitter about +-4 px is not modelled), f = 4655,
  Z = s_label_m - odometer(time_ms - 175 ms) (hindsight labels `eval/labels/objects.json`; antenna/camera offset
  ignored). Column = ego band centre at that row from the cached rail mask (`tools/rails/seg_m2f/rail`, band followed
  up from the bottom as in `eval/external/railgoerl_e2e.py::band`), linearly extrapolated from the top 30 band rows
  when the band ends below the row.
- RailGoerl24: per-scenario geometry from `eval/external/railgoerl24/e2e.json` (f = 912.9 px, v_h, h), Z = f(h+0.09)/(v - v_h)
  for an annotated box's foot row; column = band centre from its cached rail mask.
- OSDaR23: the object's annotated X (range) and the annotated ego-track centre projected with the sequence's
  K/T (`osdar_eval.project_ref`); f = 4655.
- Crop: square, side S = clip(round(4 x probe height), 160, 720) px, centred on the probe box centre and shifted to
  stay inside the image. Detectors see the plain crop; the VLM sees the crop with the probe box drawn in red
  (line width max(2, round(S/160)) px).

### 1.3 What counts
- Detector hit on a probe: a detection with score >= threshold whose foot point (bottom centre, in full-image
  coordinates) lies within the probe's columns widened by 25 % of its width on each side, and whose foot row lies in
  [bottom - 0.35 H, bottom + 0.25 H] (H = probe height). Counted twice: **person** (RT-DETR class "person"; OWLv2 query
  "a photo of a person") and **any** (any class/query).
- VLM: yes if P(yes) >= 0.5, per question.
- Per set: hit/yes rate with a 95 % Wilson interval, n; hazards also split by object pixel height (1.7 m person
  height for ride persons, 1.5 m for the tripod, annotated box height for external sets) in bins <14, 14-30, 30-60,
  60-120, 120+ px. Non-hazard sets (clear, turnouts): false hit/yes rate. CPU seconds per probe (median, p90) per model.
- Contamination flag (ride): a probe is "contaminated" if another labelled hazard lies on the track inside the
  probe box's see-through depth, i.e. at range in [0.8 Z, Z*h/(h-2)] (h = 2.27 m) and below 700 m. Turnout and tripod
  results are reported for all probes and for uncontaminated probes. (A 2 m box at Z covers the track up to ~8 Z, so a
  VLM asked about "the box" can be right to say yes because of a farther person; detectors are protected by the
  foot-row rule.)

### 1.4 Sets (fixed by rule from labels only, before any model output)
Ride (IN-SAMPLE, hindsight labels; 8 probes each, evenly spaced in time over the frames where the condition holds,
indices `round(linspace(0, n-1, 8))`):
- R-near: person_near at Z in [35, 450] m. R-far: person_far, same. R-tripod: tripod, same.
- R-turnout2: turnout_2 at Z in [35, 450] m. R-turnout1 (added to have a turnout probe further from the persons):
  turnout_1, same.
- R-clear: frames where every labelled object (persons, tripod, turnouts) is > 700 m ahead or behind the camera;
  probe ranges cycle 50, 100, 200, 400 m.
External (held out from the pilot's point of view; no threshold is set on them either):
- G-person: RailGoerl24 untruncated person boxes >= 14 px tall whose foot is within 1.0 m of the band centre (the
  e2e "on-track" rule) in scenarios with geometry; sorted by (stem, box index); 10 per height bin 14-30, 30-60, 60+ px,
  evenly spaced within the bin.
- G-object: RailGoerl24 "Gegenstaende auf Gleis*" untruncated non-person boxes (annotated as "bicycle" in this
  dataset) with foot within 1.0 m of the band centre, sorted by (stem, box index), 16 evenly spaced (all if fewer).
- G-clear: RailGoerl24 frames with geometry and a band, 20 evenly spaced over the sorted stems; probe Z cycles 20, 40,
  80 m; a probe is skipped (next frame taken) if its box intersects any annotated box or leaves the band. RailGoerl24
  annotation is partial, so an unannotated person can sit in a "clear" probe.
- O-hazard: OSDaR23 annotated person/animal/road_vehicle/buffer_stop/drag_shoe objects within 3.0 m of the ego track
  centre and in the image (16 found: 6 frames of a person 1.6-2.7 m off-centre at about 62 m in seq. 1, 10 frames of
  a squirrel at 31-36 m in seq. 20). Probe centred on the object's lateral position (it is off-centre).
- O-clear: OSDaR23 seq. 19 (vegetation curve, no annotated objects; ego track known to 59 m) at Z = 30 and 50 m,
  seq. 16 (under bridge; catenary poles and signals beside the track) at Z = 50 and 100 m; 40 probes.

### 1.5 Decision rule for the recommendation (fixed now)
- A model goes into the full GPU comparison if, on the external sets, it hits more G-person 14-30 px probes than
  `seg_person` OR hits G-object/O-hazard probes where `seg_person` cannot, AND its false rate on G-clear + O-clear + R-clear
  is <= 0.2.
- The VLM verifier idea "survives first contact" if Q1 yes-rate on hazards (G-object + G-person + R-near/far/tripod)
  exceeds its yes-rate on clear probes (G-clear + O-clear + R-clear) by >= 0.3, and the clear yes-rate is <= 0.2.
- n is small: none of this is evidence for the report, only a triage.

## 2. Dated notes added after the probe list was built, before any scoring (2026-12-09)
- (QA2) All 16 ride turnout probes (R-turnout2 and R-turnout1) are contaminated under rule 1.3: a labelled hazard
  (person/tripod) lies on the track inside each probe box's see-through depth. The "uncontaminated" turnout split
  promised in 1.3 therefore has n = 0. Turnouts are reported as contaminated only. For the detectors the foot-row rule
  still separates the turnout from the farther persons; for the VLM a turnout "yes" cannot be read as a false alarm.
  R-tripod: 5 of 8 probes are uncontaminated (the 5 nearest); R-near/R-far probes all contain the other person and/or
  the tripod, which is right for "is something there" but means the two person sets are not independent.
- (QA1) The pre-registration and `runs/q_vision_pilot/probes.json` are hashed in `runs/q_vision_pilot/PREREG_FROZEN.txt`
  (written after this note, before any full model run). Before the freeze, one smoke test ran RT-DETR on the first 3
  probes only to check loading (only detection counts were printed; nothing was scored or looked at as images).
- Environment as installed: Python 3.12 venv (the global 3.8 cannot take transformers >= 4.50), torch 2.15.0+cpu,
  transformers 5.27.0, no torchvision (RT-DETR uses the PIL image processor fallback). Results follow below; §1 is
  left unchanged.
