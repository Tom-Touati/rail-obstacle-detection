Columns (4, 10); blob step (threshold + components + features, pure Python, one echo) median 1.0 ms on the CPU server. Samples: 699 (mdino2 set minus recordings that are neither LORO nor HELD).

| group | method | 0-150 | 150-300 | 300-500 | 500-700 |
|---|---|---|---|---|---|
| humans | q99: summed excess, m^2-weighted | 0.95 / 0.67 | 0.81 / 0.20 | 0.76 / 0.21 | 0.48 / 0.00 |
| humans | q99: logistic on area + summed error | 0.95 / 0.92 | 0.80 / 0.08 | 0.69 / 0.20 | 0.58 / 0.00 |
| humans | q99: logistic 3 features, 1 picture | 0.94 / 0.90 | 0.78 / 0.08 | 0.59 / 0.20 | 0.33 / 0.00 |
| humans | q99: 3 features, mean logit over pictures i, i-2, i-4 | 0.94 / 0.90 | 0.82 / 0.32 | 0.60 / 0.15 | 0.29 / 0.02 |
| humans | mdino2 top-2 score (before) | 0.93 / 0.81 | 0.76 / 0.36 | 0.66 / 0.26 | 0.34 / 0.00 |
| humans | dino.txt prompts | 0.97 / 0.94 | 0.72 / 0.32 | 0.73 / 0.41 | 0.66 / 0.15 |
| humans | DINOv3 k-NN (LORO store) | 0.71 / 0.33 | 0.39 / 0.00 | 0.47 / 0.00 | 0.46 / 0.00 |
| humans | Mapillary thing px | 0.72 / 0.42 | 0.62 / 0.42 | 0.69 / 0.54 | 0.71 / 0.04 |
| humans | OWLv2 detector | 0.91 / 0.81 | 0.57 / 0.24 | 0.58 / 0.25 | 0.78 / 0.43 |
| humans | rail hole (Mapillary rail) | 0.77 / 0.44 | 0.76 / 0.02 | 0.59 / 0.00 | 0.66 / 0.00 |
| humans | *positives* | 5 th / 48 | 6 th / 50 | 7 th / 61 | 6 th / 46 |
| non-humans | q99: summed excess, m^2-weighted | 0.75 / 0.15 | 0.40 / 0.00 | 0.47 / 0.00 | 0.54 / 0.00 |
| non-humans | q99: logistic on area + summed error | 0.70 / 0.38 | 0.36 / 0.00 | 0.47 / 0.00 | 0.26 / 0.00 |
| non-humans | q99: logistic 3 features, 1 picture | 0.63 / 0.30 | 0.42 / 0.00 | 0.53 / 0.00 | 0.16 / 0.00 |
| non-humans | q99: 3 features, mean logit over pictures i, i-2, i-4 | 0.61 / 0.32 | 0.43 / 0.00 | 0.51 / 0.00 | 0.15 / 0.00 |
| non-humans | mdino2 top-2 score (before) | 0.75 / 0.42 | 0.43 / 0.02 | 0.38 / 0.00 | 0.33 / 0.00 |
| non-humans | dino.txt prompts | 0.67 / 0.23 | 0.45 / 0.04 | 0.39 / 0.03 | 0.33 / 0.00 |
| non-humans | DINOv3 k-NN (LORO store) | 0.74 / 0.30 | 0.66 / 0.00 | 0.66 / 0.00 | 0.38 / 0.00 |
| non-humans | Mapillary thing px | 0.71 / 0.30 | 0.53 / 0.02 | 0.55 / 0.07 | 0.72 / 0.00 |
| non-humans | OWLv2 detector | 0.76 / 0.34 | 0.46 / 0.08 | 0.38 / 0.00 | 0.54 / 0.00 |
| non-humans | rail hole (Mapillary rail) | 0.49 / 0.19 | 0.28 / 0.00 | 0.39 / 0.00 | 0.38 / 0.00 |
| non-humans | *positives* | 7 th / 53 | 7 th / 52 | 6 th / 29 | 1 th / 6 |
| switch | q99: summed excess, m^2-weighted | 0.83 / 0.62 | 0.58 / 0.27 | 0.75 / 0.56 | 0.72 / 0.44 |
| switch | q99: logistic on area + summed error | 0.76 / 0.62 | 0.52 / 0.25 | 0.73 / 0.60 | 0.64 / 0.50 |
| switch | q99: logistic 3 features, 1 picture | 0.70 / 0.48 | 0.59 / 0.27 | 0.69 / 0.49 | 0.29 / 0.28 |
| switch | q99: 3 features, mean logit over pictures i, i-2, i-4 | 0.66 / 0.37 | 0.62 / 0.31 | 0.74 / 0.63 | 0.33 / 0.33 |
| switch | mdino2 top-2 score (before) | 0.82 / 0.52 | 0.58 / 0.18 | 0.71 / 0.35 | 0.66 / 0.22 |
| switch | dino.txt prompts | 0.65 / 0.29 | 0.65 / 0.16 | 0.68 / 0.02 | 0.28 / 0.00 |
| switch | DINOv3 k-NN (LORO store) | 0.58 / 0.12 | 0.34 / 0.00 | 0.36 / 0.00 | 0.08 / 0.00 |
| switch | Mapillary thing px | 0.69 / 0.35 | 0.46 / 0.20 | 0.60 / 0.28 | 0.72 / 0.44 |
| switch | OWLv2 detector | 0.76 / 0.44 | 0.38 / 0.18 | 0.58 / 0.09 | 0.73 / 0.33 |
| switch | rail hole (Mapillary rail) | 0.51 / 0.06 | 0.42 / 0.11 | 0.54 / 0.14 | 0.75 / 0.39 |
| switch | *positives* | 7 th / 52 | 10 th / 55 | 8 th / 43 | 4 th / 18 |

Logistic weights (standardised log1p features; the fit on all LORO recordings, used for HELD):

* l95 all 9: area +0.07, height -0.60, width +0.41, peak +0.68, prom +0.52, promm -0.20, mean -0.24, inrail +0.21, ncomp -0.06; best single feature: peak
* l99 all 9: area +0.05, height -0.93, width +0.44, peak +0.25, prom +0.73, promm +0.11, mean +0.23, inrail -0.16, ncomp +0.14; best single feature: mean

accumulation sets (picture offsets): {1: [0], 3: [0, 2, 4]}; offsets available: [2, 4]

Final 3-feature models (fit on all LORO recordings, single pictures; the one for the solution):

* l95 three: `{"features": ["log1p(area m^2)", "log1p(summed excess, m^2-weighted)", "log(range m)"], "mean": [0.9163, 1.0383, 5.3867], "std": [1.179, 1.3482, 0.7505], "coef_standardised": [-0.276, 0.776, -0.224], "intercept": 0.0, "thr_logit_at_5pct_fpr_empty": 1.197, "n_fit": 469, "n_pos": 217}`
* l95 four: `{"features": ["log1p(area m^2)", "log1p(summed excess, m^2-weighted)", "log(range m)", "log1p(summed) x log(range)"], "mean": [0.9163, 1.0383, 5.3867, 5.5334], "std": [1.179, 1.3482, 0.7505, 7.6346], "coef_standardised": [-0.167, 0.979, -0.201, -0.319], "intercept": 0.0, "thr_logit_at_5pct_fpr_empty": 1.092, "n_fit": 469, "n_pos": 217}`
* l99 three: `{"features": ["log1p(area m^2)", "log1p(summed excess, m^2-weighted)", "log(range m)"], "mean": [0.3573, 0.4602, 5.3867], "std": [0.7095, 0.8914, 0.7505], "coef_standardised": [-0.607, 1.19, -0.16], "intercept": 0.024, "thr_logit_at_5pct_fpr_empty": 1.215, "n_fit": 469, "n_pos": 217}`
* l99 four: `{"features": ["log1p(area m^2)", "log1p(summed excess, m^2-weighted)", "log(range m)", "log1p(summed) x log(range)"], "mean": [0.3573, 0.4602, 5.3867, 2.4227], "std": [0.7095, 0.8914, 0.7505, 5.0601], "coef_standardised": [-0.498, 1.352, -0.152, -0.286], "intercept": 0.022, "thr_logit_at_5pct_fpr_empty": 1.159, "n_fit": 469, "n_pos": 217}`

Final 2-feature model (fit on all LORO recordings; the one for the solution):

* l95: `{"features": "log1p(area m^2), log1p(summed excess m^2-weighted)", "mean": [0.9163, 1.0383], "std": [1.179, 1.3482], "coef_standardised": [-0.436, 0.951], "thr_p_at_5pct_fpr_empty": 0.8067, "thr_summed_error_at_5pct_fpr_empty": 85.5643, "n_fit": 469, "n_pos": 217, "intercept": 0.006}`
* l99: `{"features": "log1p(area m^2), log1p(summed excess m^2-weighted)", "mean": [0.3573, 0.4602], "std": [0.7095, 0.8914], "coef_standardised": [-0.746, 1.352], "thr_p_at_5pct_fpr_empty": 0.7875, "thr_summed_error_at_5pct_fpr_empty": 6.2596, "n_fit": 469, "n_pos": 217, "intercept": 0.028}`

Single-feature choice per left-out recording (q95): rg02a:peak, rg11:peak, rg12:peak, rg13:peak, rg14:peak, rg15:peak, rg37:peak, rg43:peak, rg46:peak, rg47:peak, rg48:peak, rg54:peak, rg55:peak, rg57a:peak, rgs34:peak

Feature means (q95) by kind:

| kind | n | area | height | width | peak | prom | promm | mean | inrail | ncomp |
|---|---|---|---|---|---|---|---|---|---|---|
| human | 205 | 47.96 | 5.88 | 3.53 | 7.56 | 100.06 | 60.69 | 3.25 | 0.73 | 0.95 |
| nonhuman | 140 | 2.10 | 1.77 | 0.98 | 4.63 | 26.35 | 2.86 | 2.67 | 0.71 | 1.68 |
| empty | 230 | 36.57 | 3.72 | 2.21 | 3.22 | 39.54 | 48.72 | 1.78 | 0.48 | 0.97 |
| empty switch | 94 | 1.11 | 1.26 | 0.68 | 2.96 | 10.22 | 1.32 | 1.98 | 0.63 | 1.44 |
| ghost | 30 | 0.50 | 1.06 | 0.60 | 8.68 | 60.16 | 1.66 | 4.36 | 0.91 | 1.10 |
