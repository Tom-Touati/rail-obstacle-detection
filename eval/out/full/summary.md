# Own evaluation: `runs\full.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v24/appearance_llr.json 46d94f270306c5e2, solution_v24/aug24.py 1fa6221c6303a296, solution_v24/band_width.json b084755da59c8978, solution_v24/blob_gate.json b54612d58493f528, solution_v24/calibration.json a45c6a03ef87553f, solution_v24/camera.py 756fc0e42978bffa, solution_v24/confidence.py 61d5da9ef689a93f, solution_v24/cue_llr.json 17c4dfe9c4106958, solution_v24/goodseg.py d2987b7da0c735bd, solution_v24/horizon_drift.json 2b1eef588ec475a2, solution_v24/osm_infra.json b32e30c4cfd7ddfe, solution_v24/osm_map.py a9c3281acfcb82d6, solution_v24/params.py 739ee0009f2d7e4e, solution_v24/perception.py 6e6b4a4e08dd9c18, solution_v24/pitch_row_model.json e55508f2ee5efa57, solution_v24/railprofile.py 0b4b3557d73a0302, solution_v24/stack_theta.json 8cd883590d8e7739, solution_v24/tracking.py 7905da0f335802b6, eval/own_eval.py ebe88a83386b2aa5, sustained_rule legacy (window start), results b184c7e8a9c96f3b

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
| turnout_2 (non-hazard) | any_class | 345.9 | 347.5 | 0.79 | 0 | 0 | 0 | 21/74 | 65/65 | 113/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.27 / 0.35 (179); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.67 / 0.91 (179); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.06 / 0.17 (201); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 39.8 s under false alarm (25.6 % of the ride).** Secondary: 2 episodes, 260 rows in 199 frames (25.6 % of frames); 0.77 / min, 95 % CI [0.09, 2.79] / min, [0.22, 6.53] / km. Person-class rows not on a person: 122.

- r2@turnout_2: 199 frames, 90.8-130.4 s
- r4@turnout_1: 61 frames, 106.2-118.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 435.3 | 437.0 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 22/179 | 0/274 |
| person_near | as_person | 435.3 | 437.0 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 22/179 | 0/274 |
| person_far | any_class | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| person_far | as_person | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| tripod | any_class | 1120.2 | 1121.5 | 0.487 | 2 | 0 | 0 | 39/39 | 85/85 | 132/132 | 69/201 | 20/321 |
| turnout_2 (non-hazard) | any_class | 339.3 | 340.9 | 0.746 | 0 | 0 | 0 | 11/74 | 65/65 | 109/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.51 / 0.55 (22)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.91 / 0.95 (17)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: -0.13 / 0.17 (69); 700+: -0.13 / 0.13 (20)

**False alarms (conf>=0.3): 37.0 s under false alarm (23.8 % of the ride).** Secondary: 1 episodes, 185 rows in 185 frames (23.8 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 122.

- r2@turnout_2: 185 frames, 91.6-128.4 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 393.4 | 395.0 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 141/144 | 0/179 | 0/274 |
| person_near | as_person | 393.4 | 395.0 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 141/144 | 0/179 | 0/274 |
| person_far | any_class | 415.0 | 416.6 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 10/179 | 0/289 |
| person_far | as_person | 415.0 | 416.6 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 10/179 | 0/289 |
| tripod | any_class | 466.6 | 468.2 | 0.704 | 3 | 0 | 0 | 39/39 | 79/85 | 73/132 | 33/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | 330.0 | 331.5 | 0.653 | 1 | 0 | 0 | 0/74 | 65/65 | 93/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (141)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.91 / 0.94 (10)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (79); 200-400: -0.03 / 0.10 (73); 400-700: -0.13 / 0.14 (33)

**False alarms (conf>=0.5): 31.6 s under false alarm (20.3 % of the ride).** Secondary: 1 episodes, 158 rows in 158 frames (20.3 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 116.

- r2@turnout_2: 158 frames, 92.8-126.2 s

Confidence AUC, hazard rows vs other rows: 0.487 (n = 1951 / 260).
