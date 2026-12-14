Columns (5, 9); blob step (threshold + components + features, pure Python, one echo) median 0.56 ms on the CPU server. Samples: 699 (mdino2 set minus recordings that are neither LORO nor HELD).

| group | method | 0-150 | 150-300 | 300-500 | 500-700 |
|---|---|---|---|---|---|
| humans | q99: summed excess, m^2-weighted | 0.96 / 0.71 | 0.81 / 0.20 | 0.75 / 0.21 | 0.46 / 0.00 |
| humans | q99: logistic on area + summed error | 0.96 / 0.92 | 0.79 / 0.08 | 0.69 / 0.20 | 0.55 / 0.00 |
| humans | q99: logistic 3 features, 1 picture | 0.94 / 0.92 | 0.78 / 0.08 | 0.58 / 0.20 | 0.30 / 0.00 |
| humans | q99: 3 features, mean logit over pictures i, i-2, i-4 | 0.94 / 0.92 | 0.82 / 0.32 | 0.59 / 0.16 | 0.26 / 0.02 |
| humans | mdino2 top-2 score (before) | 0.93 / 0.81 | 0.76 / 0.36 | 0.66 / 0.26 | 0.34 / 0.00 |
| humans | dino.txt prompts | 0.97 / 0.94 | 0.72 / 0.32 | 0.73 / 0.41 | 0.66 / 0.15 |
| humans | DINOv3 k-NN (LORO store) | 0.71 / 0.33 | 0.39 / 0.00 | 0.47 / 0.00 | 0.46 / 0.00 |
| humans | Mapillary thing px | 0.72 / 0.42 | 0.62 / 0.42 | 0.69 / 0.54 | 0.71 / 0.04 |
| humans | OWLv2 detector | 0.91 / 0.81 | 0.57 / 0.24 | 0.58 / 0.25 | 0.78 / 0.43 |
| humans | rail hole (Mapillary rail) | 0.77 / 0.44 | 0.76 / 0.02 | 0.59 / 0.00 | 0.66 / 0.00 |
| humans | *positives* | 5 th / 48 | 6 th / 50 | 7 th / 61 | 6 th / 46 |
| non-humans | q99: summed excess, m^2-weighted | 0.77 / 0.17 | 0.39 / 0.00 | 0.43 / 0.00 | 0.48 / 0.00 |
| non-humans | q99: logistic on area + summed error | 0.72 / 0.38 | 0.31 / 0.00 | 0.33 / 0.00 | 0.20 / 0.00 |
| non-humans | q99: logistic 3 features, 1 picture | 0.63 / 0.30 | 0.38 / 0.00 | 0.44 / 0.00 | 0.16 / 0.00 |
| non-humans | q99: 3 features, mean logit over pictures i, i-2, i-4 | 0.62 / 0.32 | 0.41 / 0.00 | 0.42 / 0.00 | 0.15 / 0.00 |
| non-humans | mdino2 top-2 score (before) | 0.75 / 0.42 | 0.43 / 0.02 | 0.38 / 0.00 | 0.33 / 0.00 |
| non-humans | dino.txt prompts | 0.67 / 0.23 | 0.45 / 0.04 | 0.39 / 0.03 | 0.33 / 0.00 |
| non-humans | DINOv3 k-NN (LORO store) | 0.74 / 0.30 | 0.66 / 0.00 | 0.66 / 0.00 | 0.38 / 0.00 |
| non-humans | Mapillary thing px | 0.71 / 0.30 | 0.53 / 0.02 | 0.55 / 0.07 | 0.72 / 0.00 |
| non-humans | OWLv2 detector | 0.76 / 0.34 | 0.46 / 0.08 | 0.38 / 0.00 | 0.54 / 0.00 |
| non-humans | rail hole (Mapillary rail) | 0.49 / 0.19 | 0.28 / 0.00 | 0.39 / 0.00 | 0.38 / 0.00 |
| non-humans | *positives* | 7 th / 53 | 7 th / 52 | 6 th / 29 | 1 th / 6 |
| switch | q99: summed excess, m^2-weighted | 0.84 / 0.62 | 0.57 / 0.27 | 0.74 / 0.56 | 0.67 / 0.33 |
| switch | q99: logistic on area + summed error | 0.78 / 0.63 | 0.52 / 0.25 | 0.71 / 0.58 | 0.53 / 0.33 |
| switch | q99: logistic 3 features, 1 picture | 0.71 / 0.56 | 0.60 / 0.27 | 0.69 / 0.44 | 0.17 / 0.11 |
| switch | q99: 3 features, mean logit over pictures i, i-2, i-4 | 0.66 / 0.35 | 0.62 / 0.31 | 0.73 / 0.58 | 0.23 / 0.22 |
| switch | mdino2 top-2 score (before) | 0.82 / 0.52 | 0.58 / 0.18 | 0.71 / 0.35 | 0.66 / 0.22 |
| switch | dino.txt prompts | 0.65 / 0.29 | 0.65 / 0.16 | 0.68 / 0.02 | 0.28 / 0.00 |
| switch | DINOv3 k-NN (LORO store) | 0.58 / 0.12 | 0.34 / 0.00 | 0.36 / 0.00 | 0.08 / 0.00 |
| switch | Mapillary thing px | 0.69 / 0.35 | 0.46 / 0.20 | 0.60 / 0.28 | 0.72 / 0.44 |
| switch | OWLv2 detector | 0.76 / 0.44 | 0.38 / 0.18 | 0.58 / 0.09 | 0.73 / 0.33 |
| switch | rail hole (Mapillary rail) | 0.51 / 0.06 | 0.42 / 0.11 | 0.54 / 0.14 | 0.75 / 0.39 |
| switch | *positives* | 7 th / 52 | 10 th / 55 | 8 th / 43 | 4 th / 18 |

Logistic weights (standardised log1p features; the fit on all LORO recordings, used for HELD):

* l95 all 9: area +0.13, height -0.59, width +0.75, peak +0.76, prom +0.33, promm -0.46, mean +0.26, inrail -0.49, ncomp +0.09; best single feature: peak
* l99 all 9: area +0.03, height -0.78, width +0.45, peak +0.46, prom +0.52, promm +0.06, mean +0.37, inrail -0.66, ncomp +0.35; best single feature: peak

accumulation sets (picture offsets): {1: [0], 3: [0, 2, 4]}; offsets available: [2, 4]

Final 3-feature models (fit on all LORO recordings, single pictures; the one for the solution):

* l95 three: `{"features": ["log1p(area m^2)", "log1p(summed excess, m^2-weighted)", "log(range m)"], "mean": [0.7968, 0.932, 5.3867], "std": [1.0781, 1.2692, 0.7505], "coef_standardised": [-0.192, 0.723, -0.222], "intercept": 0.003, "thr_logit_at_5pct_fpr_empty": 1.138, "n_fit": 469, "n_pos": 217}`
* l95 four: `{"features": ["log1p(area m^2)", "log1p(summed excess, m^2-weighted)", "log(range m)", "log1p(summed) x log(range)"], "mean": [0.7968, 0.932, 5.3867, 4.962], "std": [1.0781, 1.2692, 0.7505, 7.1966], "coef_standardised": [-0.016, 1.134, -0.181, -0.601], "intercept": 0.003, "thr_logit_at_5pct_fpr_empty": 0.996, "n_fit": 469, "n_pos": 217}`
* l99 three: `{"features": ["log1p(area m^2)", "log1p(summed excess, m^2-weighted)", "log(range m)"], "mean": [0.3107, 0.4232, 5.3867], "std": [0.6502, 0.8626, 0.7505], "coef_standardised": [-0.522, 1.07, -0.165], "intercept": 0.02, "thr_logit_at_5pct_fpr_empty": 1.149, "n_fit": 469, "n_pos": 217}`
* l99 four: `{"features": ["log1p(area m^2)", "log1p(summed excess, m^2-weighted)", "log(range m)", "log1p(summed) x log(range)"], "mean": [0.3107, 0.4232, 5.3867, 2.2236], "std": [0.6502, 0.8626, 0.7505, 4.8916], "coef_standardised": [-0.322, 1.411, -0.151, -0.564], "intercept": 0.017, "thr_logit_at_5pct_fpr_empty": 1.061, "n_fit": 469, "n_pos": 217}`

Final 2-feature model (fit on all LORO recordings; the one for the solution):

* l95: `{"features": "log1p(area m^2), log1p(summed excess m^2-weighted)", "mean": [0.7968, 0.932], "std": [1.0781, 1.2692], "coef_standardised": [-0.345, 0.894], "thr_p_at_5pct_fpr_empty": 0.8052, "thr_summed_error_at_5pct_fpr_empty": 56.9691, "n_fit": 469, "n_pos": 217, "intercept": 0.01}`
* l99: `{"features": "log1p(area m^2), log1p(summed excess m^2-weighted)", "mean": [0.3107, 0.4232], "std": [0.6502, 0.8626], "coef_standardised": [-0.668, 1.239], "thr_p_at_5pct_fpr_empty": 0.7705, "thr_summed_error_at_5pct_fpr_empty": 5.9036, "n_fit": 469, "n_pos": 217, "intercept": 0.025}`

Single-feature choice per left-out recording (q95): rg02a:peak, rg11:peak, rg12:peak, rg13:peak, rg14:peak, rg15:peak, rg37:peak, rg43:peak, rg46:peak, rg47:peak, rg48:peak, rg54:peak, rg55:peak, rg57a:peak, rgs34:peak

Feature means (q95) by kind:

| kind | n | area | height | width | peak | prom | promm | mean | inrail | ncomp |
|---|---|---|---|---|---|---|---|---|---|---|
| human | 205 | 40.21 | 5.73 | 3.17 | 7.51 | 90.50 | 52.36 | 3.33 | 0.81 | 0.89 |
| nonhuman | 140 | 1.42 | 1.38 | 0.84 | 4.50 | 23.51 | 2.21 | 2.72 | 0.84 | 1.51 |
| empty | 230 | 30.10 | 3.33 | 1.97 | 3.05 | 34.48 | 40.70 | 1.72 | 0.57 | 0.78 |
| empty switch | 94 | 0.91 | 1.14 | 0.63 | 2.92 | 9.09 | 1.15 | 1.97 | 0.71 | 1.19 |
| ghost | 30 | 0.46 | 1.05 | 0.57 | 8.68 | 52.56 | 1.54 | 4.49 | 1.00 | 1.10 |
