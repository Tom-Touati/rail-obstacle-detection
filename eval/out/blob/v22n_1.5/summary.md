# Own evaluation: `runs\v22n_1.5.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v22/band_width.json b084755da59c8978, solution_v22/blob_gate.json b54612d58493f528, solution_v22/calibration.json a45c6a03ef87553f, solution_v22/camera.py 46757d3d4d01b083, solution_v22/confidence.py 5e60988035fff769, solution_v22/cue_llr.json 17c4dfe9c4106958, solution_v22/horizon_drift.json 2b1eef588ec475a2, solution_v22/osm_infra.json b32e30c4cfd7ddfe, solution_v22/osm_map.py a9c3281acfcb82d6, solution_v22/params.py 739ee0009f2d7e4e, solution_v22/perception.py 3b714b586fef4718, solution_v22/pitch_row_model.json e55508f2ee5efa57, solution_v22/railprofile.py 100114e1559a82da, solution_v22/tracking.py 7905da0f335802b6, eval/own_eval.py ebe88a83386b2aa5, sustained_rule legacy (window start), results 608270501665464f

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 179/179 | 61/274 |
| person_near | as_person | 435.3 | 437.0 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 22/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 179/179 | 147/289 |
| person_far | as_person | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | 39/39 | 85/85 | 132/132 | 201/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | 359.3 | 361.0 | 0.288 | 1 | 0 | 0 | 0/74 | 0/65 | 75/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.27 / 0.35 (179); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.67 / 0.91 (179); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.06 / 0.17 (201); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 23.4 s under false alarm (15.0 % of the ride).** Secondary: 2 episodes, 136 rows in 117 frames (15.0 % of frames); 0.77 / min, 95 % CI [0.09, 2.79] / min, [0.22, 6.53] / km. Person-class rows not on a person: 2.

- r2@turnout_2: 75 frames, 89.2-109.8 s
- r4@turnout_1: 61 frames, 106.2-118.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 435.3 | 437.0 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 22/179 | 0/274 |
| person_near | as_person | 435.3 | 437.0 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 22/179 | 0/274 |
| person_far | any_class | 450.1 | 451.8 | 0.979 | 1 | 0 | 0 | 91/91 | 73/73 | 146/146 | 24/179 | 0/289 |
| person_far | as_person | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| tripod | any_class | 1129.1 | 1130.3 | 0.144 | 2 | 0 | 0 | 0/39 | 6/85 | 57/132 | 0/201 | 40/321 |
| turnout_2 (non-hazard) | any_class | 339.3 | None | 0.008 | 0 | 0 | 0 | 0/74 | 0/65 | 2/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 70.3 | 72.0 | 0.93 | 0 | 0 | 0 | 40/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.51 / 0.55 (22)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.91 / 0.95 (24)
- tripod: 100-200: +0.06 / 0.08 (6); 200-400: +0.02 / 0.10 (57); 700+: -0.08 / 0.13 (40)

**False alarms (conf>=0.3): 8.4 s under false alarm (5.4 % of the ride).** Secondary: 2 episodes, 42 rows in 42 frames (5.4 % of frames); 0.77 / min, 95 % CI [0.09, 2.79] / min, [0.22, 6.53] / km. Person-class rows not on a person: 2.

- r2@turnout_2: 2 frames, 91.6-91.8 s
- r4@turnout_1: 40 frames, 109.8-118.2 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 388.5 | 390.1 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 138/144 | 0/179 | 0/274 |
| person_near | as_person | 388.5 | 390.1 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 138/144 | 0/179 | 0/274 |
| person_far | any_class | 388.5 | 389.7 | 0.983 | 1 | 0 | 0 | 91/91 | 73/73 | 132/146 | 0/179 | 0/289 |
| person_far | as_person | 388.5 | 389.7 | 0.983 | 1 | 0 | 0 | 91/91 | 73/73 | 132/146 | 0/179 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | 0/39 | 0/85 | 0/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.47 / 0.56 (138)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (132)
- tripod: 

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [0.0, 3.34] / km. Person-class rows not on a person: 0.


Confidence AUC, hazard rows vs other rows: 0.648 (n = 1951 / 136).
