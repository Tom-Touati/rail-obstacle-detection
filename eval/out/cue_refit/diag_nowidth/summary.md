# Own evaluation: `runs\v21_refit\diag_nowidth.csv`

Solution files, scorer and rule (sha256, first 16 hex): wt_cue_refit/solution_v21/band_width.json b084755da59c8978, wt_cue_refit/solution_v21/calibration.json a45c6a03ef87553f, wt_cue_refit/solution_v21/camera.py 46757d3d4d01b083, wt_cue_refit/solution_v21/confidence.py 360b373a9d8fa4c1, wt_cue_refit/solution_v21/cue_llr.json 400451a0f7ff5d4d, wt_cue_refit/solution_v21/horizon_drift.json 2b1eef588ec475a2, wt_cue_refit/solution_v21/osm_infra.json b32e30c4cfd7ddfe, wt_cue_refit/solution_v21/osm_map.py a9c3281acfcb82d6, wt_cue_refit/solution_v21/params.py 739ee0009f2d7e4e, wt_cue_refit/solution_v21/perception.py b770f561c94bb208, wt_cue_refit/solution_v21/pitch_row_model.json e55508f2ee5efa57, wt_cue_refit/solution_v21/tracking.py 7905da0f335802b6, eval/own_eval.py ebe88a83386b2aa5, sustained_rule legacy (window start), results f35676d29edb4c1b

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 179/179 | 61/274 |
| person_near | as_person | 437.0 | 438.7 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 23/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 179/179 | 147/289 |
| person_far | as_person | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | 39/39 | 85/85 | 132/132 | 201/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | 361.0 | 362.7 | 0.621 | 0 | 0 | 0 | 0/74 | 40/65 | 122/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.27 / 0.35 (179); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.67 / 0.91 (179); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.06 / 0.17 (201); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 32.4 s under false alarm (20.8 % of the ride).** Secondary: 2 episodes, 223 rows in 162 frames (20.8 % of frames); 0.77 / min, 95 % CI [0.09, 2.79] / min, [0.22, 6.53] / km. Person-class rows not on a person: 76.

- r2@turnout_2: 162 frames, 89.0-121.2 s
- r4@turnout_1: 61 frames, 106.2-118.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 460.5 | 462.2 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 37/179 | 0/274 |
| person_near | as_person | 437.0 | 438.7 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 23/179 | 0/274 |
| person_far | any_class | 450.1 | 451.8 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 31/179 | 0/289 |
| person_far | as_person | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| tripod | any_class | 354.4 | 356.1 | 0.757 | 1 | 0 | 0 | 39/39 | 85/85 | 47/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | 279.3 | 280.2 | 0.392 | 0 | 0 | 0 | 0/74 | 21/65 | 55/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.35 / 0.53 (37)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.91 / 0.95 (31)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: +0.02 / 0.10 (47)

**False alarms (conf>=0.3): 15.2 s under false alarm (9.8 % of the ride).** Secondary: 1 episodes, 76 rows in 76 frames (9.8 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 76.

- r2@turnout_2: 76 frames, 102.4-117.4 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 398.4 | 400.0 | 0.982 | 0 | 0 | 0 | 103/109 | 72/72 | 144/144 | 0/179 | 0/274 |
| person_near | as_person | 398.4 | 400.0 | 0.982 | 0 | 0 | 0 | 103/109 | 72/72 | 144/144 | 0/179 | 0/274 |
| person_far | any_class | 392.0 | 389.7 | 0.993 | 0 | 0 | 0 | 91/91 | 73/73 | 138/146 | 0/179 | 0/289 |
| person_far | as_person | 392.0 | 389.7 | 0.993 | 0 | 0 | 0 | 91/91 | 73/73 | 138/146 | 0/179 | 0/289 |
| tripod | any_class | 238.7 | 240.1 | 0.686 | 1 | 0 | 0 | 39/39 | 45/85 | 21/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | 248.3 | 249.8 | 0.077 | 1 | 0 | 0 | 0/74 | 1/65 | 12/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (103); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (138)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (45); 200-400: +0.04 / 0.10 (21)

**False alarms (conf>=0.5): 2.6 s under false alarm (1.7 % of the ride).** Secondary: 1 episodes, 13 rows in 13 frames (1.7 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 13.

- r2@turnout_2: 13 frames, 107.4-114.0 s

Confidence AUC, hazard rows vs other rows: 0.772 (n = 1951 / 223).
