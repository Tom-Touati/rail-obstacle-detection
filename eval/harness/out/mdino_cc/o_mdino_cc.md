# o_mdino_cc: connected components of the masked-DINOv3 error map -> a likelihood (summed error, area, range; LORO / HELD), + 3-picture accumulation

Quick step (45 min cap). night_b `exp/mdino`, `eval/harness/mdino_cc.py` (maps on GPU, components / fits / figure on CPU); results
`eval/harness/out/mdino_cc/`. evaluate.py not read or run; solution/, results.csv, REPORT.md untouched. Same 699 held-out samples as o_mdino.md.

## What was done
* **Map over the whole strip width (+-2.5 m)**: mdino2's fold models, ROI slid at lateral tiles columns 0-4 / 5-9 / 10-14 (the model was
  trained on the middle tile only; the side tiles are normalised per column by the fold's clear-track errors), 3 block sizes, combined
  normalised error.
* **Two fixed levels**: per (range bin, column) the 95th / 99th percentile of the combined error on clear-track training strips (q95, q99).
* **Components**: 8-connected patches above the level that touch the echo's foot rows (0.33 m below to 1.33 m above the foot); most prominent =
  largest summed excess. Features: area m^2 (a patch = (1/3 m x z_echo / z_row)^2, the physical size of an upright thing at the echo), height,
  width, peak, summed excess in patches (`prom`) and ground-area-weighted (`promm`, the default by reasoning: physical size), mean, fraction
  between the rails, number of components.
* **Fits**: positives = things, negatives = empty / empty switch / ghost. LORO recordings scored by a fit on the other LORO recordings; HELD by
  the fit on all LORO recordings. Main = logistic on (log1p area, log1p summed excess m^2-weighted, log range); secondary = the same + summed x
  log-range, 2 features (area + summed), summed error alone (m^2 and patches), all 9 features. The single-feature row uses the raw summed error
  (a threshold does not change AUC; TPR at 5 % FPR uses the empty-track 95th percentile as everywhere).
* **Accumulation**: the same maps in earlier pictures of the same package (causal), the echo's place carried by the odometer
  (z + odo_i - odo_i-k), per-picture 3-feature logit, **mean of logits** (no fitted parameter). Time cap: **every 2nd picture** - N=3 = pictures
  i, i-2, i-4; N=5 (i..i-4) was not computed (each previous-picture pass took 4-5 min on the T4).

## Results: AUC / TPR at 5 % FPR

Samples: 699 (mdino2 set minus recordings that are neither LORO nor HELD).

| group | method | 0-150 | 150-300 | 300-500 | 500-700 |
|---|---|---|---|---|---|
| humans | **q95: logistic area + summed error + log-range, 1 picture (main)** | 0.87 / 0.54 | 0.76 / 0.16 | 0.62 / 0.03 | 0.41 / 0.00 |
| humans | **q95: same, mean logit over 3 pictures** | 0.87 / 0.46 | 0.80 / 0.12 | 0.63 / 0.07 | 0.39 / 0.00 |
| humans | q95: 3 features + summed x log-range | 0.86 / 0.48 | 0.76 / 0.12 | 0.62 / 0.03 | 0.40 / 0.00 |
| humans | q95: logistic on area + summed error | 0.91 / 0.62 | 0.79 / 0.22 | 0.68 / 0.05 | 0.57 / 0.00 |
| humans | q95: summed excess error, m^2-weighted | 0.87 / 0.15 | 0.75 / 0.14 | 0.70 / 0.07 | 0.43 / 0.00 |
| humans | q95: summed excess error, patches | 0.85 / 0.42 | 0.81 / 0.20 | 0.71 / 0.15 | 0.43 / 0.00 |
| humans | q95: logistic on all 9 features | 0.89 / 0.62 | 0.79 / 0.24 | 0.68 / 0.00 | 0.49 / 0.00 |
| humans | q99: logistic 3 features, 1 picture | 0.93 / 0.88 | 0.76 / 0.06 | 0.58 / 0.13 | 0.37 / 0.00 |
| humans | q99: logistic on area + summed error | 0.94 / 0.92 | 0.78 / 0.10 | 0.69 / 0.16 | 0.63 / 0.00 |
| humans | q99: summed excess, m^2-weighted | 0.93 / 0.62 | 0.80 / 0.20 | 0.74 / 0.08 | 0.45 / 0.00 |
| humans | mdino2 top-2 score (before) | 0.93 / 0.81 | 0.76 / 0.36 | 0.66 / 0.26 | 0.34 / 0.00 |
| humans | dino.txt prompts | 0.97 / 0.94 | 0.72 / 0.32 | 0.73 / 0.41 | 0.66 / 0.15 |
| humans | DINOv3 k-NN (LORO store) | 0.71 / 0.33 | 0.39 / 0.00 | 0.47 / 0.00 | 0.46 / 0.00 |
| humans | Mapillary thing px | 0.72 / 0.42 | 0.62 / 0.42 | 0.69 / 0.54 | 0.71 / 0.04 |
| humans | OWLv2 detector | 0.91 / 0.81 | 0.57 / 0.24 | 0.58 / 0.25 | 0.78 / 0.43 |
| humans | rail hole (Mapillary rail) | 0.77 / 0.44 | 0.76 / 0.02 | 0.59 / 0.00 | 0.66 / 0.00 |
| humans | *positives* | 5 th / 48 | 6 th / 50 | 7 th / 61 | 6 th / 46 |
| non-humans | **q95: logistic area + summed error + log-range, 1 picture (main)** | 0.57 / 0.19 | 0.35 / 0.02 | 0.39 / 0.00 | 0.15 / 0.00 |
| non-humans | **q95: same, mean logit over 3 pictures** | 0.56 / 0.11 | 0.36 / 0.00 | 0.37 / 0.00 | 0.13 / 0.00 |
| non-humans | q95: 3 features + summed x log-range | 0.58 / 0.15 | 0.35 / 0.02 | 0.39 / 0.00 | 0.15 / 0.00 |
| non-humans | q95: logistic on area + summed error | 0.66 / 0.21 | 0.32 / 0.02 | 0.42 / 0.00 | 0.25 / 0.00 |
| non-humans | q95: summed excess error, m^2-weighted | 0.65 / 0.02 | 0.45 / 0.00 | 0.45 / 0.00 | 0.55 / 0.00 |
| non-humans | q95: summed excess error, patches | 0.62 / 0.11 | 0.40 / 0.00 | 0.44 / 0.00 | 0.55 / 0.00 |
| non-humans | q95: logistic on all 9 features | 0.68 / 0.09 | 0.34 / 0.00 | 0.36 / 0.00 | 0.48 / 0.00 |
| non-humans | q99: logistic 3 features, 1 picture | 0.63 / 0.34 | 0.43 / 0.00 | 0.47 / 0.00 | 0.18 / 0.00 |
| non-humans | q99: logistic on area + summed error | 0.70 / 0.34 | 0.37 / 0.00 | 0.42 / 0.00 | 0.35 / 0.00 |
| non-humans | q99: summed excess, m^2-weighted | 0.73 / 0.15 | 0.41 / 0.00 | 0.51 / 0.00 | 0.50 / 0.00 |
| non-humans | mdino2 top-2 score (before) | 0.75 / 0.42 | 0.43 / 0.02 | 0.38 / 0.00 | 0.33 / 0.00 |
| non-humans | dino.txt prompts | 0.67 / 0.23 | 0.45 / 0.04 | 0.39 / 0.03 | 0.33 / 0.00 |
| non-humans | DINOv3 k-NN (LORO store) | 0.74 / 0.30 | 0.66 / 0.00 | 0.66 / 0.00 | 0.38 / 0.00 |
| non-humans | Mapillary thing px | 0.71 / 0.30 | 0.53 / 0.02 | 0.55 / 0.07 | 0.72 / 0.00 |
| non-humans | OWLv2 detector | 0.76 / 0.34 | 0.46 / 0.08 | 0.38 / 0.00 | 0.54 / 0.00 |
| non-humans | rail hole (Mapillary rail) | 0.49 / 0.19 | 0.28 / 0.00 | 0.39 / 0.00 | 0.38 / 0.00 |
| non-humans | *positives* | 7 th / 53 | 7 th / 52 | 6 th / 29 | 1 th / 6 |
| switch | **q95: logistic area + summed error + log-range, 1 picture (main)** | 0.64 / 0.31 | 0.54 / 0.36 | 0.76 / 0.58 | 0.55 / 0.39 |
| switch | **q95: same, mean logit over 3 pictures** | 0.65 / 0.31 | 0.57 / 0.42 | 0.75 / 0.60 | 0.57 / 0.44 |
| switch | q95: 3 features + summed x log-range | 0.65 / 0.31 | 0.54 / 0.36 | 0.75 / 0.58 | 0.53 / 0.39 |
| switch | q95: logistic on area + summed error | 0.73 / 0.38 | 0.51 / 0.36 | 0.77 / 0.63 | 0.75 / 0.50 |
| switch | q95: summed excess error, m^2-weighted | 0.74 / 0.42 | 0.62 / 0.20 | 0.75 / 0.49 | 0.69 / 0.44 |
| switch | q95: summed excess error, patches | 0.75 / 0.23 | 0.60 / 0.27 | 0.77 / 0.56 | 0.69 / 0.56 |
| switch | q95: logistic on all 9 features | 0.76 / 0.35 | 0.46 / 0.22 | 0.62 / 0.28 | 0.75 / 0.61 |
| switch | q99: logistic 3 features, 1 picture | 0.70 / 0.44 | 0.58 / 0.27 | 0.66 / 0.49 | 0.45 / 0.28 |
| switch | q99: logistic on area + summed error | 0.76 / 0.63 | 0.51 / 0.27 | 0.71 / 0.58 | 0.76 / 0.50 |
| switch | q99: summed excess, m^2-weighted | 0.83 / 0.62 | 0.61 / 0.31 | 0.74 / 0.58 | 0.59 / 0.28 |
| switch | mdino2 top-2 score (before) | 0.82 / 0.52 | 0.58 / 0.18 | 0.71 / 0.35 | 0.66 / 0.22 |
| switch | dino.txt prompts | 0.65 / 0.29 | 0.65 / 0.16 | 0.68 / 0.02 | 0.28 / 0.00 |
| switch | DINOv3 k-NN (LORO store) | 0.58 / 0.12 | 0.34 / 0.00 | 0.36 / 0.00 | 0.08 / 0.00 |
| switch | Mapillary thing px | 0.69 / 0.35 | 0.46 / 0.20 | 0.60 / 0.28 | 0.72 / 0.44 |
| switch | OWLv2 detector | 0.76 / 0.44 | 0.38 / 0.18 | 0.58 / 0.09 | 0.73 / 0.33 |
| switch | rail hole (Mapillary rail) | 0.51 / 0.06 | 0.42 / 0.11 | 0.54 / 0.14 | 0.75 / 0.39 |
| switch | *positives* | 7 th / 52 | 10 th / 55 | 8 th / 43 | 4 th / 18 |

Logistic weights (standardised log1p features; the fit on all LORO recordings, used for HELD):

* l95 all 9: area +0.08, height -0.15, width -0.12, peak +0.63, prom +0.51, promm -0.14, mean -0.30, inrail +0.22, ncomp +0.01; best single feature: peak
* l99 all 9: area -0.24, height -0.61, width +0.51, peak +0.26, prom +0.54, promm +0.14, mean +0.17, inrail +0.05, ncomp -0.05; best single feature: peak

accumulation sets (picture offsets): {1: [0], 3: [0, 2, 4]}; offsets available: [2, 4]

Final 3-feature models (fit on all LORO recordings, single pictures; the one for the solution):

* l95 three: `{"features": ["log1p(area m^2)", "log1p(summed excess, m^2-weighted)", "log(range m)"], "mean": [1.1889, 1.247, 5.3867], "std": [1.4426, 1.5226, 0.7505], "coef_standardised": [-0.571, 0.944, -0.236], "intercept": -0.003, "thr_logit_at_5pct_fpr_empty": 0.926, "n_fit": 469, "n_pos": 217}`
* l95 four: `{"features": ["log1p(area m^2)", "log1p(summed excess, m^2-weighted)", "log(range m)", "log1p(summed) x log(range)"], "mean": [1.1889, 1.247, 5.3867, 6.6922], "std": [1.4426, 1.5226, 0.7505, 8.7461], "coef_standardised": [-0.499, 1.083, -0.219, -0.218], "intercept": -0.003, "thr_logit_at_5pct_fpr_empty": 0.883, "n_fit": 469, "n_pos": 217}`
* l99 three: `{"features": ["log1p(area m^2)", "log1p(summed excess, m^2-weighted)", "log(range m)"], "mean": [0.4673, 0.5371, 5.3867], "std": [0.9019, 0.9977, 0.7505], "coef_standardised": [-0.88, 1.325, -0.175], "intercept": 0.013, "thr_logit_at_5pct_fpr_empty": 1.075, "n_fit": 469, "n_pos": 217}`
* l99 four: `{"features": ["log1p(area m^2)", "log1p(summed excess, m^2-weighted)", "log(range m)", "log1p(summed) x log(range)"], "mean": [0.4673, 0.5371, 5.3867, 2.847], "std": [0.9019, 0.9977, 0.7505, 5.7078], "coef_standardised": [-0.823, 1.388, -0.171, -0.127], "intercept": 0.012, "thr_logit_at_5pct_fpr_empty": 1.038, "n_fit": 469, "n_pos": 217}`

Final 2-feature model (fit on all LORO recordings; the one for the solution):

* l95: `{"features": "log1p(area m^2), log1p(summed excess m^2-weighted)", "mean": [1.1889, 1.247], "std": [1.4426, 1.5226], "coef_standardised": [-0.692, 1.07], "thr_p_at_5pct_fpr_empty": 0.7361, "thr_summed_error_at_5pct_fpr_empty": 136.3394, "n_fit": 469, "n_pos": 217, "intercept": 0.001}`
* l99: `{"features": "log1p(area m^2), log1p(summed excess m^2-weighted)", "mean": [0.4673, 0.5371], "std": [0.9019, 0.9977], "coef_standardised": [-0.994, 1.456], "thr_p_at_5pct_fpr_empty": 0.7341, "thr_summed_error_at_5pct_fpr_empty": 18.7088, "n_fit": 469, "n_pos": 217, "intercept": 0.016}`

Single-feature choice per left-out recording (q95): rg02a:peak, rg11:peak, rg12:peak, rg13:peak, rg14:peak, rg15:peak, rg37:peak, rg43:peak, rg46:peak, rg47:peak, rg48:peak, rg54:peak, rg55:peak, rg57a:peak, rgs34:peak

Feature means (q95) by kind:

| kind | n | area | height | width | peak | prom | promm | mean | inrail | ncomp |
|---|---|---|---|---|---|---|---|---|---|---|
| human | 205 | 60.12 | 6.37 | 4.53 | 7.59 | 108.33 | 74.32 | 3.18 | 0.65 | 1.45 |
| nonhuman | 140 | 7.91 | 2.87 | 1.54 | 4.83 | 31.40 | 8.15 | 2.63 | 0.56 | 2.30 |
| empty | 230 | 67.44 | 5.22 | 3.76 | 3.62 | 47.82 | 84.06 | 1.89 | 0.39 | 1.37 |
| empty switch | 94 | 2.40 | 1.64 | 1.05 | 3.26 | 13.87 | 2.16 | 2.18 | 0.55 | 2.07 |
| ghost | 30 | 0.53 | 1.08 | 0.61 | 8.68 | 65.27 | 1.73 | 4.28 | 0.87 | 1.57 |

## Verdict
* **Component features do not beat the plain top-2 score.** Main 3-feature model: humans 0.87 / 0.76 / 0.62 / 0.41 vs top-2 0.93 / 0.76 / 0.66 /
  0.34; non-humans 0.57 / 0.35 / 0.39 / 0.15 (worse than top-2 0.75 near); switches 0.64 / 0.54 / 0.76 / 0.55 (top-2 0.82 / 0.58 / 0.71 / 0.66).
* **Log-range hurts** inside a band (2 features: humans 0.91 / 0.79 / 0.68 / 0.57, switch 0.73 / 0.51 / 0.77 / 0.75 > 3 features): range
  separates things from empty track over the whole set (the samples' ranges are not matched), not inside a band. The interaction adds nothing.
* **Summed error, m^2 vs patches**: about equal (humans 0.87 / 0.75 / 0.70 / 0.43 vs 0.85 / 0.81 / 0.71 / 0.43); q99 summed-m^2 is the best
  summed variant (humans 0.93 / 0.80 / 0.74 / 0.45, switch 0.83 / 0.61 / 0.74 / 0.59) - close to top-2, not better.
* **Weights** (all-LORO fit, standardised): summed error carries the weight (+0.94 q95, +1.33 q99), area is NEGATIVE (-0.57 / -0.88): empty track
  makes big, weak components (mean area 67 m^2 for empty vs 60 for humans, 8 for non-humans) - rail/ballast texture above the level merges into
  large blobs, and the component may extend down the track, so area measures clutter, not the object. In the 9-feature fit peak and summed
  patches carry it; peak is the best single feature in every fold.
* **Accumulation over 3 pictures (every 2nd)**: small gain for humans at 150-300 m (0.76 -> 0.80) and switches (0.54 -> 0.57, 0.55 -> 0.57); no
  change elsewhere. Single-picture errors of one place are correlated, so the mean logit adds little.
* **Reach unchanged**: about 300 m; beyond 500 m below chance for non-humans.
* **Model for the solution** (if any): the q95 or q99 3-feature JSON above (coefficients on standardised features, threshold = logit at 5 % FPR
  on LORO empty track); on these numbers the 2-feature q99 model or simply the top-2 score would be the better choice.

## Caveats
Small (5-7 things per group x band; 1 non-human beyond 500 m; 2-4 switch echoes). Side tiles of the map are outside the model's training
positions. Components are not limited to grow upward (they may run down the track); the level is per column from clear track only. Range
distributions of positives and negatives are not matched. N=5 not run; accumulation uses every 2nd picture.

![mdino_cc figure](o_mdino_cc.png)

Figure: AUC vs band (thick red = main 3-feature model; dashed = secondary rows and the earlier methods); examples (strip, map over the full width,
white = rails region columns 5-9, cyan = echo rows, green = the chosen component, its features and the main model's logit).
