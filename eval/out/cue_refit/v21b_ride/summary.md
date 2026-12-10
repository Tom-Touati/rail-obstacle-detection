# Own evaluation: `runs\v21_refit\v21b_ride.csv`

Solution files, scorer and rule (sha256, first 16 hex): wt_cue_refit/solution_v21b/band_width.json b084755da59c8978, wt_cue_refit/solution_v21b/calibration.json a45c6a03ef87553f, wt_cue_refit/solution_v21b/camera.py 46757d3d4d01b083, wt_cue_refit/solution_v21b/confidence.py 360b373a9d8fa4c1, wt_cue_refit/solution_v21b/cue_llr.json 059bff097a930f7f, wt_cue_refit/solution_v21b/horizon_drift.json 2b1eef588ec475a2, wt_cue_refit/solution_v21b/osm_infra.json b32e30c4cfd7ddfe, wt_cue_refit/solution_v21b/osm_map.py a9c3281acfcb82d6, wt_cue_refit/solution_v21b/params.py 739ee0009f2d7e4e, wt_cue_refit/solution_v21b/perception.py b770f561c94bb208, wt_cue_refit/solution_v21b/pitch_row_model.json e55508f2ee5efa57, wt_cue_refit/solution_v21b/tracking.py 7905da0f335802b6, eval/own_eval.py ebe88a83386b2aa5, sustained_rule legacy (window start), results 7a4122b4824e5df3

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 179/179 | 61/274 |
| person_near | as_person | 431.9 | 418.5 | 0.977 | 1 | 0 | 0 | 109/109 | 72/72 | 144/144 | 12/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 179/179 | 147/289 |
| person_far | as_person | 421.6 | 423.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 14/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | 39/39 | 85/85 | 132/132 | 201/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | 707.4 | 709.1 | 0.606 | 3 | 0 | 0 | 0/74 | 42/65 | 96/145 | 140/178 | 5/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.27 / 0.35 (179); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.67 / 0.91 (179); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.06 / 0.17 (201); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 56.6 s under false alarm (36.4 % of the ride).** Secondary: 2 episodes, 344 rows in 283 frames (36.4 % of frames); 0.77 / min, 95 % CI [0.09, 2.79] / min, [0.22, 6.53] / km. Person-class rows not on a person: 56.

- r2@turnout_2: 283 frames, 47.8-121.6 s
- r4@turnout_1: 61 frames, 106.2-118.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 722.9 | 724.6 | 0.886 | 3 | 0 | 0 | 109/109 | 72/72 | 144/144 | 120/179 | 14/274 |
| person_near | as_person | 431.9 | 418.5 | 0.977 | 1 | 0 | 0 | 109/109 | 72/72 | 144/144 | 12/179 | 0/274 |
| person_far | any_class | 744.4 | 746.1 | 0.835 | 1 | 0 | 0 | 91/91 | 73/73 | 146/146 | 94/179 | 27/289 |
| person_far | as_person | 421.6 | 423.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 14/179 | 0/289 |
| tripod | any_class | 1129.1 | 1130.3 | 0.49 | 3 | 0 | 0 | 39/39 | 85/85 | 47/132 | 64/201 | 116/321 |
| turnout_2 (non-hazard) | any_class | 614.9 | 259.9 | 0.143 | 2 | 0 | 0 | 0/74 | 18/65 | 39/145 | 2/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.27 / 0.35 (120); 700+: -0.27 / 0.28 (14)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.68 / 0.91 (94); 700+: -0.67 / 0.68 (27)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: +0.02 / 0.10 (47); 400-700: +0.13 / 0.18 (64); 700+: -0.03 / 0.16 (116)

**False alarms (conf>=0.3): 11.8 s under false alarm (7.6 % of the ride).** Secondary: 1 episodes, 59 rows in 59 frames (7.6 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 56.

- r2@turnout_2: 59 frames, 58.8-117.0 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 393.4 | 393.4 | 0.978 | 0 | 0 | 0 | 103/109 | 72/72 | 140/144 | 0/179 | 0/274 |
| person_near | as_person | 393.4 | 393.4 | 0.978 | 0 | 0 | 0 | 103/109 | 72/72 | 140/144 | 0/179 | 0/274 |
| person_far | any_class | 387.4 | 388.5 | 0.987 | 0 | 0 | 0 | 91/91 | 73/73 | 132/146 | 0/179 | 0/289 |
| person_far | as_person | 387.4 | 388.5 | 0.987 | 0 | 0 | 0 | 91/91 | 73/73 | 132/146 | 0/179 | 0/289 |
| tripod | any_class | 237.4 | 238.7 | 0.645 | 1 | 0 | 0 | 39/39 | 43/85 | 16/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (103); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (140)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (132)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (43); 200-400: +0.04 / 0.10 (16)

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [0.0, 3.34] / km. Person-class rows not on a person: 0.


Confidence AUC, hazard rows vs other rows: 0.887 (n = 1951 / 344).
