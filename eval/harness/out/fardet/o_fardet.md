# o_fardet: four camera tests for 'is there an object on the rail at this range?', by range band

Quick evaluation (75 min cap). Branch night_b `exp/fardet`, scripts `eval/harness/fardet.py` (crops + scores, GPU) and `fardet_report.py` (tables,
figure); server folder `night_fardet`; scores `eval/harness/out/fardet/fardet.json`. evaluate.py not read or run. solution/, results.csv, REPORT.md
untouched. **Nothing was tuned on these crops**: prompts, query words, regions and class sets were written before any score was seen; no threshold is
used except "TPR at 5 % FPR", whose threshold is the 95th percentile of the plain empty-track crops in the same band.

## Setup
* **Crops** (one common crop per sample, the solution's far-crop geometry crop25.py: 96 source px, foot at (48, 70), x4 = 384 px; widened to
  4 m when nearer): foot row v = V_H + F_FOOT / z of the package's geometry, centre u = the rail centre at row v from the package's stored rail mask.
* **Positives**: labelled things at their range. Humans: HELD upright people (rg02a, rg37, rg15, rgs34) + lying people (LORO rg46, rg48; HELD rg43).
  Non-humans: box, branch (rg11), wheelchair, bicycle (rg12), lying bicycle (rg13), ladder (rg14), gate (rg57a), A (real pixels) and B (downscaled =
  farther) packages. **Negatives**: plain empty track (random range, nothing within max(15 m, 10 %), no switch echo within 30 m), empty switch echoes,
  ghost echoes (`~g` packages). Switch comparison: objects in a switch-zone picture or within 30 m of a switch echo vs empty switch echoes.
* **Held out**: LORO recordings use their own LORO k-NN store (night_multi rebuilds); HELD recordings are in no store; rg05a / rg60 / rgs29 (in the
  store) were left out. **The ride gave no crops** (its rail-mask / geometry path failed in the crop step and there was no time to fix it): the ride
  is NOT in these numbers.
* Time cap: 2,178 crops were cut (12 per package x kind x band); scored: every 2nd thing / echo crop and every 4th empty-track crop (by index) = 741.
* Methods: **dtxt** dino.txt ViT-L/14 (the solution's namer), 224 px, log-odds of {an object on the railway track, a person on the railway track, an obstacle on the rails} vs
  {an empty railway track, empty railway tracks and ballast, railway tracks with nothing on them}; **knn** DINOv3 ViT-S/16 on a 3 m square at 1/3 m patches, mean embedding of the patches from 0.33 m below to
  1.33 m above the foot x middle 1 m, k-NN (k 10) 'a thing' share of store18_v3 (LORO); **m2f** Mapillary Mask2Former (swin-L) on the 384 px crop,
  share of non-background pixels in 1.5 m above / 0.2 m below the foot, +-1 m; **owl** OWLv2 base (on disk, open-vocabulary detector), best box
  score for {a person, an object, an obstacle, a bicycle, a box, an animal} with its centre within +-1 m and 0-2 m above the foot; **hole** (5th, free) from the same Mapillary
  output: 1 - rail share in the 1 m above the foot / rail share in the 0.5 m below. RailSem19 hole layer and Grounding DINO / OWL-ViT v1 not used.

## Results: AUC / TPR at 5 % FPR (positives vs all negatives of the band; TPR threshold from the empty-track crops)

| group | method | 0-150 | 150-300 | 300-500 | 500-700 |
|---|---|---|---|---|---|
| humans | dino.txt prompts | 0.98 / 0.94 | 0.72 / 0.31 | 0.72 / 0.39 | 0.64 / 0.21 |
| humans | DINOv3 k-NN (LORO store) | 0.70 / 0.38 | 0.37 / 0.00 | 0.48 / 0.00 | 0.46 / 0.00 |
| humans | Mapillary thing px | 0.72 / 0.42 | 0.62 / 0.41 | 0.68 / 0.08 | 0.68 / 0.04 |
| humans | OWLv2 detector | 0.92 / 0.83 | 0.57 / 0.24 | 0.57 / 0.23 | 0.76 / 0.42 |
| humans | rail hole (Mapillary rail) | 0.77 / 0.40 | 0.78 / 0.02 | 0.61 / 0.00 | 0.66 / 0.00 |
| humans | *positives* | 5 things / 48 crops | 6 things / 51 crops | 7 things / 66 crops | 6 things / 48 crops |
| non-humans | dino.txt prompts | 0.68 / 0.26 | 0.44 / 0.04 | 0.38 / 0.03 | 0.32 / 0.00 |
| non-humans | DINOv3 k-NN (LORO store) | 0.73 / 0.30 | 0.66 / 0.00 | 0.65 / 0.00 | 0.38 / 0.00 |
| non-humans | Mapillary thing px | 0.71 / 0.33 | 0.53 / 0.00 | 0.52 / 0.00 | 0.68 / 0.00 |
| non-humans | OWLv2 detector | 0.77 / 0.35 | 0.48 / 0.07 | 0.39 / 0.00 | 0.52 / 0.00 |
| non-humans | rail hole (Mapillary rail) | 0.48 / 0.19 | 0.29 / 0.00 | 0.38 / 0.00 | 0.38 / 0.00 |
| non-humans | *positives* | 7 things / 54 crops | 7 things / 54 crops | 6 things / 30 crops | 1 things / 6 crops |
| all | *negatives (crops)* | 63 empty / 36 sw / 6 ghost | 63 empty / 30 sw / 12 ghost | 63 empty / 24 sw / 12 ghost | 63 empty / 12 sw / 0 ghost |


| switches: object at switch vs empty switch | method | 0-150 | 150-300 | 300-500 | 500-700 |
|---|---|---|---|---|---|
| switches | dino.txt prompts | 0.66 / 0.28 | 0.65 / 0.17 | 0.69 / 0.02 | 0.29 / 0.00 |
| switches | DINOv3 k-NN (LORO store) | 0.57 / 0.11 | 0.33 / 0.00 | 0.37 / 0.00 | 0.09 / 0.00 |
| switches | Mapillary thing px | 0.67 / 0.36 | 0.45 / 0.21 | 0.63 / 0.33 | 0.72 / 0.45 |
| switches | OWLv2 detector | 0.79 / 0.45 | 0.38 / 0.19 | 0.61 / 0.08 | 0.73 / 0.30 |
| switches | rail hole (Mapillary rail) | 0.49 / 0.06 | 0.42 / 0.12 | 0.58 / 0.22 | 0.77 / 0.45 |
| switches | *counts* | 7 th / 53 vs 4 echoes / 36 | 10 th / 58 vs 3 echoes / 30 | 8 th / 49 vs 3 echoes / 24 | 4 th / 20 vs 2 echoes / 12 |

| empty switch vs plain empty track (AUC; 0.5 = no false fire) | 0-150 | 150-300 | 300-500 | 500-700 |
|---|---|---|---|---|
| dino.txt prompts | 0.61 | 0.40 | 0.37 | 0.61 |
| DINOv3 k-NN (LORO store) | 0.76 | 0.75 | 0.66 | 0.79 |
| Mapillary thing px | 0.69 | 0.67 | 0.41 | 0.38 |
| OWLv2 detector | 0.62 | 0.73 | 0.31 | 0.29 |
| rail hole (Mapillary rail) | 0.52 | 0.45 | 0.36 | 0.44 |

## Latency (per crop, batch 1, GPU warm)

| method | ms per crop (batch 1, Tesla T4) |
|---|---|
| dino.txt prompts | 15.4 |
| DINOv3 k-NN (LORO store) | 12.0 |
| Mapillary thing px | 69.0 |
| OWLv2 detector | 344.8 |
| rail hole (Mapillary rail) | from the m2f labels (+0) |

## Verdict
* **Humans**: the dino.txt prompt test is the best single test inside 150 m (AUC 0.98, TPR 0.94 at 5 % FPR) and stays the best or near-best to 500 m
  (0.72 / 0.72), but it drops to TPR 0.2-0.4 beyond 150 m. OWLv2 is second inside 150 m (0.92) and best at 500-700 m (0.76), at 20x the cost.
* **Non-humans**: nothing is reliable beyond 150 m. Inside 150 m all four are 0.68-0.77 (OWLv2 0.77, k-NN 0.73); beyond, AUC 0.3-0.7 with TPR ~0 at
  5 % FPR. dino.txt's 'object' prompts are a human detector in practice (0.68 near, below 0.5 beyond).
* **Switches**: no method separates an object at a switch from an empty switch reliably; OWLv2 0.79 inside 150 m, Mapillary thing pixels and the
  hole test 0.6-0.8 beyond 300 m on 2-3 echoes only. The k-NN store fires on empty switches (empty switch vs plain track AUC 0.66-0.79) and ranks
  objects at a switch below empty switches beyond 150 m (0.09-0.37).
* Nearest-to-useful at range: Mapillary thing pixels (cheap, AUC 0.62-0.68 for humans to 700 m, 0.72 at switches beyond 500 m); OWLv2 is too slow
  for every echo (345 ms per crop on a T4) unless only on a few radar echoes.

## Caveats
Small: 4-7 things per band and group (non-humans 500-700 m: 1 thing, 6 crops), 2-4 switch echoes, crops of one track are strongly correlated (the
counts of things are the evidence, not crops). Thinned to 741 crops for time. Ride not included. The crop centre comes from a stored rail mask;
a wrong centre on curves / switches hurts every method alike. One crop per sample, no averaging over pictures (the solution averages along a track).
The knn region embedding is a square-crop stand-in for the strip region of dino18, so knn here is weaker than the strip detector + store in the
solution. B packages are downscaled real pictures (simulated distance). Designer has seen these recordings (o_multi caveat).

![fardet figure](o_fardet.png)

Figure: AUC vs range band per method for humans, non-humans and object-at-switch vs empty switch; example crops (yellow + = foot point) with every
method's score.
