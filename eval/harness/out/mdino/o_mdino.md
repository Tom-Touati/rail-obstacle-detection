# o_mdino: learned masked-DINOv3 reconstruction on the straightened track, vs the 5 fardet methods (same held-out samples, same bands)

Quick evaluation (60 min cap after the design changes). Branch night_b `exp/mdino`: `eval/harness/mdino.py` (strips, features, folds; also the
attentive-pooling variant), `mdino2.py` (the local-only ROI version reported here), `mdino_report.py` (tables, figure); server folder `night_mdino`.
evaluate.py not read or run; solution/, results.csv, REPORT.md untouched. Nothing was tuned on test samples: ROI, window, block sizes, steps and
the score were fixed in the code docstrings before any test score was seen; the only data-set choice made from data is the clear-track
normalisation (training folds' own strips).

## Method (local-only version, the user's design, run first)
* **Strip**: dino16/rect8 geometry (our track straight up, +-2.5 m, 48 px/m, rows log-spaced in range, locally isotropic; centre line from the
  frame's stored rail mask). DINOv3 ViT-S/16 frozen, unit patch tokens (26-30 rows x 15 columns of 1/3 m).
* **ROI** = between our rails: the 5 middle columns (+-0.67 m) x 4 patch rows. **Context** = fixed 2-patch ring around it (8 x 9 = 72 tokens, same
  at every query). Tokens: projected feature + sinusoidal embedding of log-range of the row and lateral metres; hidden patches -> learned mask
  token. 4-layer transformer (d 192). **Masking**: one rectangle inside the ROI, size drawn from 1 patch to 0.5 of the ROI (all h x w <= 10).
  Loss 1 - cosine on hidden patches.
* **Training**: windows that are entirely clear track (outside every labelled thing's footprint foot-WIDE .. range its top projects to +WIDE;
  switches count as clear), external x_ packages only, **3 folds grouped by recording** (rg05 / rg60 / rgs29 / rg11-14 / rg46 / rg48 / rg54 /
  rg55 / rg57); each LORO-recording sample is scored by the fold model that never saw its recording; the **HELD recordings (rg02a rg37 rg15 rgs34
  rg43 rg47) and the ride are in no training fold** (scored by the mean of the 3 models). 2500 steps x 256 windows, validation loss (clear track,
  5 % of training windows) 0.032-0.035 (1 - cos) in every fold (`out/mdino/m2_train_log.json`).
* **Test**: block sizes 1 patch, 2x3 (0.3 ROI), 2x5 (0.5 ROI), each slid over every ROI placement so every ROI patch is hidden at least once per
  size; per-patch error per size normalised per (range bin, column, size) by the fold's clear-track errors; combined = mean over the 3 sizes.
  **Echo score** = top-2 mean of the combined error over the ROI columns in the rows from 0.33 m below to 1.33 m above the foot.
* Samples: fardet's scored set (741); 699 have a strip (42 lost where the rail-mask centre line was not found); **all methods below are on the
  same 699**, so the fardet numbers differ slightly from o_fardet.md. Ride not included (as in fardet).

## Results: AUC / TPR at 5 % FPR (threshold = 95th pct of the band's empty-track crops; switches: of the empty switch echoes)

Samples with a strip: 699 of 741 (fardet scored set; all methods below on the SAME 699).

| group | method | 0-150 | 150-300 | 300-500 | 500-700 |
|---|---|---|---|---|---|
| humans | **masked ROI DINOv3, local only, combined (new)** | 0.93 / 0.81 | 0.76 / 0.36 | 0.66 / 0.26 | 0.34 / 0.00 |
| humans |   - hidden 1 patch only | 0.93 / 0.79 | 0.76 / 0.38 | 0.66 / 0.26 | 0.33 / 0.04 |
| humans |   - hidden 2x3 (0.3 ROI) only | 0.93 / 0.81 | 0.76 / 0.36 | 0.65 / 0.26 | 0.34 / 0.00 |
| humans |   - hidden 2x5 (0.5 ROI) only | 0.93 / 0.81 | 0.76 / 0.36 | 0.65 / 0.26 | 0.35 / 0.00 |
| humans | dino.txt prompts | 0.97 / 0.94 | 0.72 / 0.32 | 0.73 / 0.41 | 0.66 / 0.15 |
| humans | DINOv3 k-NN (LORO store) | 0.71 / 0.33 | 0.39 / 0.00 | 0.47 / 0.00 | 0.46 / 0.00 |
| humans | Mapillary thing px | 0.72 / 0.42 | 0.62 / 0.42 | 0.69 / 0.54 | 0.71 / 0.04 |
| humans | OWLv2 detector | 0.91 / 0.81 | 0.57 / 0.24 | 0.58 / 0.25 | 0.78 / 0.43 |
| humans | rail hole (Mapillary rail) | 0.77 / 0.44 | 0.76 / 0.02 | 0.59 / 0.00 | 0.66 / 0.00 |
| humans | *counts* | 5 things / 48 crops | 6 things / 50 crops | 7 things / 61 crops | 6 things / 46 crops |
| non-humans | **masked ROI DINOv3, local only, combined (new)** | 0.75 / 0.42 | 0.43 / 0.02 | 0.38 / 0.00 | 0.33 / 0.00 |
| non-humans |   - hidden 1 patch only | 0.74 / 0.40 | 0.42 / 0.02 | 0.38 / 0.00 | 0.32 / 0.00 |
| non-humans |   - hidden 2x3 (0.3 ROI) only | 0.75 / 0.43 | 0.43 / 0.02 | 0.38 / 0.00 | 0.32 / 0.00 |
| non-humans |   - hidden 2x5 (0.5 ROI) only | 0.75 / 0.45 | 0.43 / 0.02 | 0.38 / 0.00 | 0.33 / 0.00 |
| non-humans | dino.txt prompts | 0.67 / 0.23 | 0.45 / 0.04 | 0.39 / 0.03 | 0.33 / 0.00 |
| non-humans | DINOv3 k-NN (LORO store) | 0.74 / 0.30 | 0.66 / 0.00 | 0.66 / 0.00 | 0.38 / 0.00 |
| non-humans | Mapillary thing px | 0.71 / 0.30 | 0.53 / 0.02 | 0.55 / 0.07 | 0.72 / 0.00 |
| non-humans | OWLv2 detector | 0.76 / 0.34 | 0.46 / 0.08 | 0.38 / 0.00 | 0.54 / 0.00 |
| non-humans | rail hole (Mapillary rail) | 0.49 / 0.19 | 0.28 / 0.00 | 0.39 / 0.00 | 0.38 / 0.00 |
| non-humans | *counts* | 7 things / 53 crops | 7 things / 52 crops | 6 things / 29 crops | 1 things / 6 crops |
| switch | **masked ROI DINOv3, local only, combined (new)** | 0.82 / 0.52 | 0.58 / 0.18 | 0.71 / 0.35 | 0.66 / 0.22 |
| switch |   - hidden 1 patch only | 0.81 / 0.52 | 0.57 / 0.18 | 0.71 / 0.33 | 0.63 / 0.22 |
| switch |   - hidden 2x3 (0.3 ROI) only | 0.82 / 0.52 | 0.58 / 0.20 | 0.72 / 0.35 | 0.67 / 0.22 |
| switch |   - hidden 2x5 (0.5 ROI) only | 0.82 / 0.52 | 0.58 / 0.18 | 0.71 / 0.35 | 0.66 / 0.22 |
| switch | dino.txt prompts | 0.65 / 0.29 | 0.65 / 0.16 | 0.68 / 0.02 | 0.28 / 0.00 |
| switch | DINOv3 k-NN (LORO store) | 0.58 / 0.12 | 0.34 / 0.00 | 0.36 / 0.00 | 0.08 / 0.00 |
| switch | Mapillary thing px | 0.69 / 0.35 | 0.46 / 0.20 | 0.60 / 0.28 | 0.72 / 0.44 |
| switch | OWLv2 detector | 0.76 / 0.44 | 0.38 / 0.18 | 0.58 / 0.09 | 0.73 / 0.33 |
| switch | rail hole (Mapillary rail) | 0.51 / 0.06 | 0.42 / 0.11 | 0.54 / 0.14 | 0.75 / 0.39 |
| switch | *counts* | 7 th / 52 vs 4 echoes / 30 | 10 th / 55 vs 3 echoes / 30 | 8 th / 43 vs 3 echoes / 22 | 4 th / 18 vs 2 echoes / 12 |
| all | *negatives (crops)* | 57 empty / 30 sw / 6 ghost | 57 empty / 30 sw / 12 ghost | 57 empty / 22 sw / 12 ghost | 59 empty / 12 sw / 0 ghost |

| empty switch vs plain empty track (AUC; 0.5 = no false fire) | 0-150 | 150-300 | 300-500 | 500-700 |
|---|---|---|---|---|
| masked ROI DINOv3, local only, combined (new) | 0.55 | 0.54 | 0.45 | 0.31 |
|   - hidden 1 patch only | 0.56 | 0.53 | 0.45 | 0.34 |
|   - hidden 2x3 (0.3 ROI) only | 0.55 | 0.54 | 0.44 | 0.30 |
|   - hidden 2x5 (0.5 ROI) only | 0.55 | 0.54 | 0.44 | 0.29 |
| dino.txt prompts | 0.61 | 0.41 | 0.40 | 0.63 |
| DINOv3 k-NN (LORO store) | 0.73 | 0.75 | 0.64 | 0.80 |
| Mapillary thing px | 0.65 | 0.68 | 0.45 | 0.41 |
| OWLv2 detector | 0.63 | 0.73 | 0.34 | 0.30 |
| rail hole (Mapillary rail) | 0.50 | 0.43 | 0.36 | 0.45 |

## Latency (Tesla T4, batch 1 picture)
Strip remap + rail centre line + DINOv3 strip features: 48.5 ms; + reconstruction of every ROI patch at 3 sizes over all ROI placements (~750
windows of 72 tokens): **112 ms per picture** total (one fold model). The whole strip is scored at once, so every echo of a picture is free.
(fardet: dino.txt 15 ms, k-NN 12 ms, Mapillary 69 ms, OWLv2 345 ms, all per crop.)

## Verdict
* **Humans**: 0.93 / 0.81 inside 150 m (dino.txt 0.97 / 0.94 is better), best AUC at 150-300 m (0.76 / 0.36, tied with the hole test, above
  dino.txt 0.72 / 0.32), 0.66 at 300-500 m (dino.txt 0.73, Mapillary 0.69), **fails beyond 500 m (0.34, below chance)**.
* **Non-humans**: best inside 150 m (0.75 / 0.42 vs OWLv2 0.76 / 0.34, k-NN 0.74 / 0.30), **below chance beyond 150 m** (0.33-0.43).
* **Object at switch vs empty switch**: the best of the six inside 150 m (0.82 / 0.52 vs OWLv2 0.76 / 0.44) and at 300-500 m (0.71 / 0.35);
  0.58 at 150-300 m, 0.66 at 500-700 m. Its empty-switch false fire is the lowest of all (empty switch vs plain track AUC 0.55 / 0.54 / 0.45 /
  0.31): training with switches as normal track works.
* **Reach**: useful to ~300 m. At 8-20 px per metre (beyond ~230 m) a thing is 1-2 patches between the rails and one patch row spans ~14 % of the
  range, so the 4-row ROI covers 30-60 m of track; a person is one or two patches in a ROI of rails and ballast, and the error at that place is
  no larger than that of rail joints, signal posts beside the rail, or far-distance blur. Beyond 500 m the scores rank empty track above things.
* **Block size does not matter** (1 patch, 0.3, 0.5 ROI within +-0.02 AUC everywhere): the error is driven by what the patch is, not by how much
  of the ROI is hidden.

## Attentive-pooling variant (second row): not finished
`mdino.py` (one patch reconstructed from K=8 query-conditioned attentive pools over the whole strip + its 5x5 ring) trained fold 0 to step 1250
(validation 1 - cos 0.0385) and was stopped to give the GPU to the local-only version within the cap; no test scores.

## Caveats
Small: 5-7 things per band and group (non-humans 500-700 m: 1 thing, 6 crops), 2-4 switch echoes; crops of one track are strongly correlated
(things are the evidence, not crops). The strip centre comes from the frame's stored rail mask (as fardet's crop centre). The normalisation and
score are per picture; no averaging along the track over pictures (the solution's strip detector does that). The x_ packages are camera-
simulated external recordings (B = downscaled = farther); training groups by base recording (rg05a/rg05c in one group). No hyperparameter
search; a single run per fold (seed = fold).

![mdino figure](o_mdino.png)

Figure: AUC vs range band for humans, non-humans, object at switch vs empty switch (red = new, dashed = single block sizes); examples (person
rg02a 250 m, rg11 object 196 m, wheelchair at switch rg12 211 m, empty switch rg13 227 m, plain track rg57a 232 m): strip (yellow = echo
rows) and the combined normalised error of the 5 ROI columns over the whole strip (far at top; cyan = echo rows).
