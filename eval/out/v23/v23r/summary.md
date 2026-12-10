# Own evaluation: `runs\v23\v23r.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23/band_width.json b084755da59c8978, solution_v23/calibration.json a45c6a03ef87553f, solution_v23/camera.py 2ca819cead9bca3a, solution_v23/confidence.py 360b373a9d8fa4c1, solution_v23/cue_llr.json 17c4dfe9c4106958, solution_v23/horizon_drift.json 2b1eef588ec475a2, solution_v23/osm_infra.json b32e30c4cfd7ddfe, solution_v23/osm_map.py a9c3281acfcb82d6, solution_v23/params.py 18abb956474dcfdb, solution_v23/perception.py 073e6167cfb2b89c, solution_v23/pitch_row_model.json e55508f2ee5efa57, solution_v23/tracking.py 7905da0f335802b6, eval/own_eval.py ebe88a83386b2aa5, sustained_rule legacy (window start), results 93ec25bafd598254

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 0.933 | 1 | 0 | 0 | 109/109 | 72/72 | 144/144 | 141/179 | 61/274 |
| person_near | as_person | 437.0 | 438.7 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 23/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 0.943 | 1 | 0 | 0 | 91/91 | 73/73 | 146/146 | 143/179 | 147/289 |
| person_far | as_person | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | 39/39 | 85/85 | 132/132 | 201/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | 357.6 | 359.3 | 0.073 | 0 | 0 | 0 | 0/74 | 0/65 | 19/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.27 / 0.35 (141); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.71 / 0.91 (143); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.06 / 0.17 (201); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 25.2 s under false alarm (16.2 % of the ride).** Secondary: 8 episodes, 139 rows in 126 frames (16.2 % of frames); 3.09 / min, 95 % CI [1.33, 6.09] / min, [3.12, 14.25] / km. Person-class rows not on a person: 0.

- tw0@nothing: 31 frames, 4.6-16.6 s
- tw1@nothing: 2 frames, 23.4-28.6 s
- tw2@nothing: 11 frames, 71.2-79.0 s
- tw3@nothing: 1 frames, 80.0-80.0 s
- r2@turnout_2: 19 frames, 89.4-93.6 s
- tw4@nothing: 1 frames, 91.4-91.4 s
- r4@turnout_1: 61 frames, 106.2-118.2 s
- tw5@nothing: 13 frames, 113.4-118.4 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 452.1 | 453.8 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 32/179 | 0/274 |
| person_near | as_person | 437.0 | 438.7 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 23/179 | 0/274 |
| person_far | any_class | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| person_far | as_person | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| tripod | any_class | 483.0 | 356.1 | 0.348 | 2 | 0 | 0 | 0/39 | 67/85 | 44/132 | 3/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.35 / 0.54 (32)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.91 / 0.95 (17)
- tripod: 100-200: -0.01 / 0.05 (67); 200-400: +0.02 / 0.10 (44); 400-700: -0.13 / 0.13 (3)

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [0.0, 3.34] / km. Person-class rows not on a person: 0.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 431.9 | 420.2 | 0.983 | 1 | 0 | 0 | 109/109 | 72/72 | 144/144 | 14/179 | 0/274 |
| person_near | as_person | 431.9 | 420.2 | 0.983 | 1 | 0 | 0 | 109/109 | 72/72 | 144/144 | 14/179 | 0/274 |
| person_far | any_class | 402.7 | 404.2 | 0.987 | 1 | 0 | 0 | 91/91 | 73/73 | 142/146 | 2/179 | 0/289 |
| person_far | as_person | 402.7 | 404.2 | 0.987 | 1 | 0 | 0 | 91/91 | 73/73 | 142/146 | 2/179 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | 0/39 | 0/85 | 0/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.51 / 0.55 (14)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (142); 400-700: -0.75 / 0.75 (2)
- tripod: 

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [0.0, 3.34] / km. Person-class rows not on a person: 0.


Confidence AUC, hazard rows vs other rows: 0.939 (n = 1877 / 139).
