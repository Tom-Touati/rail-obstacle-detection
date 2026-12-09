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

## 3. Setup as run
- venv `runs/q_vision_pilot/.venv` (Python 3.12.x from the user's install; global Python 3.8 untouched), torch 2.15.0+cpu,
  transformers 5.27.0, scipy (needed by the OWLv2 PIL processor; OWLv2's first attempt failed on the missing scipy,
  was rerun after the VLM with no other change), no torchvision. `pip --no-cache-dir`. HF cache in
  `runs/q_vision_pilot/hf` (1.7 GB); venv about 1.2 GB; C: free after the pilot 5.6 GB. Delete both folders to undo.
- Models loaded as first choice, safetensors, no remote code: `PekingU/rtdetr_r50vd_coco_o365`,
  `google/owlv2-base-patch16-ensemble`, `HuggingFaceTB/SmolVLM-500M-Instruct` (fp32, no image splitting, about 130 input
  tokens). VLM yes/no tokens carried >= 0.99 of the first-token probability mass on every probe.
- CPU: this laptop, 4 torch threads, fp32, one crop per call, sequential runs (no contention except the scoring
  script at the very end). 170 probes. Raw outputs `out_*.json`, per-probe table `per_probe.csv`, tables `tables.md`,
  examples `examples/*.jpg` (first 2 probes of each set by list order; left tile RT-DETR boxes >= 0.3, right tile OWLv2
  boxes >= 0.1 and the VLM P(yes); the red box is the probe). The whole-file hash in `PREREG_FROZEN.txt` changes by design as results are appended;
  section 1 (lines 1-93, LF line endings; a CRLF checkout gives a different value) is unchanged (sha256 149108e3..., recorded post hoc by audit TA2 and in `runs/q_vision_pilot/PREREG_FROZEN.txt`, a local file not in the repository;
  the value is also in reviews/eval_audit.md, pass 77).

## 4. Results (PILOT: n = 5-40 per cell; ride rows are in-sample with hindsight labels; external rows are not a
## fit/held-out split, just untouched data)

### Per set (hit or yes count / n, 95 % Wilson interval)

| set | n | seg person | RT-DETR person | RT-DETR any | OWLv2 person | OWLv2 any | VLM Q1 object | VLM Q2 person |
|---|---|---|---|---|---|---|---|---|
| R-near | 8 | 7/8 (0.53-0.98) | 7/8 (0.53-0.98) | 7/8 (0.53-0.98) | 7/8 (0.53-0.98) | 7/8 (0.53-0.98) | 5/8 (0.31-0.86) | 5/8 (0.31-0.86) |
| R-far | 8 | 6/8 (0.41-0.93) | 5/8 (0.31-0.86) | 5/8 (0.31-0.86) | 5/8 (0.31-0.86) | 5/8 (0.31-0.86) | 6/8 (0.41-0.93) | 5/8 (0.31-0.86) |
| R-tripod | 8 | 5/8 (0.31-0.86) | 1/8 (0.02-0.47) | 1/8 (0.02-0.47) | 0/8 (0.00-0.32) | 1/8 (0.02-0.47) | 7/8 (0.53-0.98) | 4/8 (0.22-0.78) |
| R-tripod uncontaminated | 5 | 4/5 (0.38-0.96) | 0/5 (0.00-0.43) | 0/5 (0.00-0.43) | 0/5 (0.00-0.43) | 1/5 (0.04-0.62) | 5/5 (0.57-1.00) | 3/5 (0.23-0.88) |
| R-turnout2 | 8 | 5/8 (0.31-0.86) | 4/8 (0.22-0.78) | 4/8 (0.22-0.78) | 4/8 (0.22-0.78) | 5/8 (0.31-0.86) | 5/8 (0.31-0.86) | 6/8 (0.41-0.93) |
| R-turnout2 uncontaminated | 0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| R-turnout1 | 8 | 0/8 (0.00-0.32) | 0/8 (0.00-0.32) | 0/8 (0.00-0.32) | 0/8 (0.00-0.32) | 4/8 (0.22-0.78) | 3/8 (0.14-0.69) | 1/8 (0.02-0.47) |
| R-turnout1 uncontaminated | 0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| R-clear | 8 | 0/8 (0.00-0.32) | 0/8 (0.00-0.32) | 0/8 (0.00-0.32) | 0/8 (0.00-0.32) | 0/8 (0.00-0.32) | 0/8 (0.00-0.32) | 0/8 (0.00-0.32) |
| G-person | 30 | 19/30 (0.46-0.78) | 29/30 (0.83-0.99) | 29/30 (0.83-0.99) | 27/30 (0.74-0.97) | 29/30 (0.83-0.99) | 23/30 (0.59-0.88) | 21/30 (0.52-0.83) |
| G-object | 16 | 0/16 (0.00-0.19) | 0/16 (0.00-0.19) | 7/16 (0.23-0.67) | 0/16 (0.00-0.19) | 2/16 (0.03-0.36) | 8/16 (0.28-0.72) | 2/16 (0.03-0.36) |
| G-clear | 20 | 0/20 (0.00-0.16) | 0/20 (0.00-0.16) | 1/20 (0.01-0.24) | 0/20 (0.00-0.16) | 4/20 (0.08-0.42) | 8/20 (0.22-0.61) | 5/20 (0.11-0.47) |
| O-hazard | 16 | 6/16 (0.18-0.61) | 6/16 (0.18-0.61) | 7/16 (0.23-0.67) | 6/16 (0.18-0.61) | 8/16 (0.28-0.72) | 6/16 (0.18-0.61) | 6/16 (0.18-0.61) |
| O-clear | 40 | 0/40 (0.00-0.09) | 0/40 (0.00-0.09) | 7/40 (0.09-0.32) | 0/40 (0.00-0.09) | 17/40 (0.29-0.58) | 8/40 (0.10-0.35) | 0/40 (0.00-0.09) |

### Hazard probes by object pixel height (all hazard sets pooled; ride is in-sample)

| source | px | n | seg person | RT-DETR person | RT-DETR any | OWLv2 person | OWLv2 any | VLM Q1 object | VLM Q2 person |
|---|---|---|---|---|---|---|---|---|---|
| ride persons | 14-30 | 7 | 4/7 (0.25-0.84) | 3/7 (0.16-0.75) | 3/7 (0.16-0.75) | 3/7 (0.16-0.75) | 3/7 (0.16-0.75) | 2/7 (0.08-0.64) | 2/7 (0.08-0.64) |
| ride persons | 30-60 | 4 | 4/4 (0.51-1.00) | 4/4 (0.51-1.00) | 4/4 (0.51-1.00) | 4/4 (0.51-1.00) | 4/4 (0.51-1.00) | 4/4 (0.51-1.00) | 4/4 (0.51-1.00) |
| ride persons | 60-120 | 2 | 2/2 (0.34-1.00) | 2/2 (0.34-1.00) | 2/2 (0.34-1.00) | 2/2 (0.34-1.00) | 2/2 (0.34-1.00) | 2/2 (0.34-1.00) | 2/2 (0.34-1.00) |
| ride persons | 120- | 3 | 3/3 (0.44-1.00) | 3/3 (0.44-1.00) | 3/3 (0.44-1.00) | 3/3 (0.44-1.00) | 3/3 (0.44-1.00) | 3/3 (0.44-1.00) | 2/3 (0.21-0.94) |
| ride tripod | 14-30 | 4 | 2/4 (0.15-0.85) | 1/4 (0.05-0.70) | 1/4 (0.05-0.70) | 0/4 (0.00-0.49) | 0/4 (0.00-0.49) | 3/4 (0.30-0.95) | 2/4 (0.15-0.85) |
| ride tripod | 30-60 | 2 | 2/2 (0.34-1.00) | 0/2 (0.00-0.66) | 0/2 (0.00-0.66) | 0/2 (0.00-0.66) | 0/2 (0.00-0.66) | 2/2 (0.34-1.00) | 0/2 (0.00-0.66) |
| ride tripod | 60-120 | 2 | 1/2 (0.09-0.91) | 0/2 (0.00-0.66) | 0/2 (0.00-0.66) | 0/2 (0.00-0.66) | 1/2 (0.09-0.91) | 2/2 (0.34-1.00) | 2/2 (0.34-1.00) |
| RailGoerl24 persons | 14-30 | 10 | 3/10 (0.11-0.60) | 9/10 (0.60-0.98) | 9/10 (0.60-0.98) | 7/10 (0.40-0.89) | 9/10 (0.60-0.98) | 7/10 (0.40-0.89) | 7/10 (0.40-0.89) |
| RailGoerl24 persons | 30-60 | 10 | 6/10 (0.31-0.83) | 10/10 (0.72-1.00) | 10/10 (0.72-1.00) | 10/10 (0.72-1.00) | 10/10 (0.72-1.00) | 9/10 (0.60-0.98) | 8/10 (0.49-0.94) |
| RailGoerl24 persons | 60-120 | 1 | 1/1 (0.21-1.00) | 1/1 (0.21-1.00) | 1/1 (0.21-1.00) | 1/1 (0.21-1.00) | 1/1 (0.21-1.00) | 1/1 (0.21-1.00) | 1/1 (0.21-1.00) |
| RailGoerl24 persons | 120- | 9 | 9/9 (0.70-1.00) | 9/9 (0.70-1.00) | 9/9 (0.70-1.00) | 9/9 (0.70-1.00) | 9/9 (0.70-1.00) | 6/9 (0.35-0.88) | 5/9 (0.27-0.81) |
| RailGoerl24 objects | 14-30 | 5 | 0/5 (0.00-0.43) | 0/5 (0.00-0.43) | 0/5 (0.00-0.43) | 0/5 (0.00-0.43) | 0/5 (0.00-0.43) | 1/5 (0.04-0.62) | 0/5 (0.00-0.43) |
| RailGoerl24 objects | 30-60 | 8 | 0/8 (0.00-0.32) | 0/8 (0.00-0.32) | 4/8 (0.22-0.78) | 0/8 (0.00-0.32) | 0/8 (0.00-0.32) | 4/8 (0.22-0.78) | 2/8 (0.07-0.59) |
| RailGoerl24 objects | 60-120 | 1 | 0/1 (0.00-0.79) | 0/1 (0.00-0.79) | 1/1 (0.21-1.00) | 0/1 (0.00-0.79) | 0/1 (0.00-0.79) | 1/1 (0.21-1.00) | 0/1 (0.00-0.79) |
| RailGoerl24 objects | 120- | 2 | 0/2 (0.00-0.66) | 0/2 (0.00-0.66) | 2/2 (0.34-1.00) | 0/2 (0.00-0.66) | 2/2 (0.34-1.00) | 2/2 (0.34-1.00) | 0/2 (0.00-0.66) |
| OSDaR23 hazards | 30-60 | 10 | 0/10 (0.00-0.28) | 0/10 (0.00-0.28) | 1/10 (0.02-0.40) | 0/10 (0.00-0.28) | 2/10 (0.06-0.51) | 0/10 (0.00-0.28) | 0/10 (0.00-0.28) |
| OSDaR23 hazards | 120- | 6 | 6/6 (0.61-1.00) | 6/6 (0.61-1.00) | 6/6 (0.61-1.00) | 6/6 (0.61-1.00) | 6/6 (0.61-1.00) | 6/6 (0.61-1.00) | 6/6 (0.61-1.00) |

### Pooled (decision rule 1.5)

- seg person: hazards 37/70 (0.41-0.64); clear 0/68 (0.00-0.05)
- RT-DETR person: hazards 42/70 (0.48-0.71); clear 0/68 (0.00-0.05)
- RT-DETR any: hazards 49/70 (0.58-0.79); clear 8/68 (0.06-0.22)
- OWLv2 person: hazards 39/70 (0.44-0.67); clear 0/68 (0.00-0.05)
- OWLv2 any: hazards 44/70 (0.51-0.73); clear 21/68 (0.21-0.43)
- VLM Q1 object: hazards 49/70 (0.58-0.79); clear 16/68 (0.15-0.35)
- VLM Q2 person: hazards 37/70 (0.41-0.64); clear 5/68 (0.03-0.16)

### CPU seconds per probe (this laptop, fp32, crop input)

- rtdetr: median 1.22 s, p90 1.39 s (first call 1.21 s excluded), n = 170; meta {"model": "PekingU/rtdetr_r50vd_coco_o365", "torch": "2.15.0+cpu", "transformers": "5.27.0", "threads": 4, "n": 170, "wall_s": 217.9}
- owlv2: median 11.60 s, p90 16.65 s (first call 6.87 s excluded), n = 170; meta {"model": "google/owlv2-base-patch16-ensemble", "torch": "2.15.0+cpu", "transformers": "5.27.0", "threads": 4, "n": 170, "wall_s": 2093.0}
- vlm: median 2.58 s, p90 3.03 s (first call 6.68 s excluded), n = 170; meta {"model": "HuggingFaceTB/SmolVLM-500M-Instruct", "torch": "2.15.0+cpu", "transformers": "5.27.0", "threads": 4, "n": 170, "wall_s": 1247.9}

VLM time is per question (two questions per probe). T4 fp16 times were not measured; they will be far lower
(an order of magnitude or more is typical) and must be measured in step G1 of `q_vision_models.md`.

### Post-hoc observations (not pre-registered; read as anecdotes)
- What fired. RT-DETR "any" on clear probes: OSDaR23 4 x car + 4 x train (seq. 16 under the bridge), RailGoerl24 1 x
  train. Its G-object hits are all class "bicycle", and the RailGoerl24 "objects on track" ARE bicycles (seen in the
  examples), a COCO class. So the 7/16 is not evidence that RT-DETR finds unknown objects. OWLv2 "any" false hits are
  almost all the "debris on railway track" query (17/17 on O-clear, 4/4 on R-turnout1). That query fires on bare track.
  The "tripod" query hit 1 of the 8 ride tripod probes.
- VLM P(yes) is poorly separated around 0.5. Clear-track probes in OSDaR23 seq. 16 sit at 0.33-0.59. Hazard vs clear AUC is
  0.81 for Q1 and 0.86 for Q2 (persons only). Both are post-hoc, threshold-free numbers.
- 10 of the 20 G-clear crops contain an annotated person or object outside the probe box but inside the crop
  (example `G-clear_02_00001680_0.jpg`: a person below the box, VLM Q1 0.79). Q1 said yes on 5 of those 10 and on 3 of
  the 10 clean ones, so the VLM partly answers about the crop rather than the box.
- Ride turnouts: under the frozen foot-row rule the detectors' R-turnout2 "hits" are the real persons 51 m behind the
  turnout (foot row within the window at long range), not the turnout. On R-turnout1 (210 m before the persons) RT-DETR
  and OWLv2-person give 0/8. VLM Q1 says yes on 3/8 (Z 100-190 m, with the persons 20-25 px tall in the crop), so a
  "turnout = no" answer is not established.
- OSDaR23 squirrel (10 probes, ~35 m, really a few px): no model finds it. The 44-54 px "height" is the annotated
  cuboid's projected box, so the bin is misleading.

## 5. Verdict (pilot; triage only, not evidence for the report)

Decision rule 1.5 as frozen:
- **RT-DETR-R50 (person class): passes.** RailGoerl24 on-track persons at 14-30 px: 9/10 vs `seg_person` 3/10.
  30-60 px: 10/10 vs 6/10. Zero false person hits on 68 clear probes (95 % upper bound 0.05). RT-DETR "any" also passes
  the rule (clear 8/68 = 0.12), but only through COCO classes. Ride: no better than the segmenter (persons 14-30 px 3/7
  vs 4/7), and it misses the tripod (0/5 uncontaminated).
- **OWLv2 (person query): passes the rule but adds nothing over RT-DETR**: 7/10 at 14-30 px, 0/68 clear, at about
  10x the CPU time. **OWLv2 open-vocabulary ("any"): fails** (clear 21/68 = 0.31, driven by "debris"). It also gives
  no gain on objects (G-object 2/16, ride tripod 1/8).
- **VLM verifier (SmolVLM-500M, Q1): fails narrowly.** Hazard yes-rate 49/70 = 0.70 against clear 16/68 = 0.24. The
  gap (0.46) passes; the clear rate is over the 0.2 cap. Where it is interesting: it said yes on
  the bicycles (8/16, RT-DETR any class 7/16) and on the uncontaminated ride tripod (5/5; the segmenter proxy 4/5), where
  both detectors are blind on the tripod (audit TA1). But it also says yes on
  turnout probes and on crops with something elsewhere in view, and it is worst on small far persons (ride 14-30 px:
  2/7). Q2 (person) has a lower clear rate (5/68) but no better person recall than RT-DETR.
- Caveats: n is tiny (Wilson intervals are mostly 0.3-0.5 wide). The `seg_person` reference is a pixel proxy, not the
  solution's full cue chain, and it is by construction blind to non-person objects. Probe rows on the ride use a
  static horizon. The ride is in-sample with hindsight labels. RailGoerl24's 14-30 px bin is a different lens
  (f 913 px, near range), not the ride's far field.

**Recommendation for the full GPU comparison:**
1. **RT-DETR-R50 goes in** as the main second model. It is the clear win on small external persons, has no person
   false alarms here, and is fast. Also test R18 there for latency.
2. **OWLv2 is dropped** from the per-frame path: it repeats RT-DETR's person result at 10x cost, and its open-vocabulary
   queries false-alarm on bare track. At most, keep it as an offline labelling aid.
3. **The VLM verifier survives only as a conditional, re-pre-registered experiment.** It does not pass as asked. If tried
   again it needs: (a) a tighter crop limited to the probe (the context crop leaks), (b) a threshold and prompt chosen on
   the external fit split, not 0.5, and (c) a larger model (2-3 B) on the GPU, because 500M is weak below about 30 px.
   Its unique value is unknown objects (bicycles, tripod), which is exactly the gap the depth/plane cue (E) also targets.
   So compare the two on the RailGoerl24 objects and the synthetic pastes before spending on both.
