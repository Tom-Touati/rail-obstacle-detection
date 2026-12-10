# Own evaluation: `runs/suite/f23__scenG__night.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23/band_width.json 1c5fa650b2ae6c59, solution_v23/calibration.json 692be82c70270274, solution_v23/camera.py 4f907fcdf74a4f3e, solution_v23/confidence.py 8b5f30b9da56c3f0, solution_v23/cue_llr.json 88d624d0da25a90f, solution_v23/horizon_drift.json 4426fadb138b5aaa, solution_v23/osm_infra.json 238bfb20563cac16, solution_v23/osm_map.py d4a846d28245495f, solution_v23/params.py d2581e2b1e11df12, solution_v23/perception.py b600271f042b5550, solution_v23/pitch_row_model.json a9166598f5df8657, solution_v23/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 90f94bddbcf62046

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 536.4 | 297.0 | 0.515 | 1 | 0 | 0 | 59/59 | 60/60 | 57/119 | 1/106 | - |
| G1_person | as_person | 113.7 | 115.4 | 0.309 | 0 | 0 | 0 | 12/59 | 9/60 | 0/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | 93.7 | 95.4 | 1.0 | 0 | 0 | 0 | 56/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 686.4 | 438.6 | 0.603 | 1 | 0 | 0 | 59/59 | 60/60 | 119/119 | 23/195 | - |
| G2_left+G2_right | as_person | 280.5 | 282.2 | 0.976 | 1 | 0 | 0 | 59/59 | 60/60 | 44/119 | 0/195 | - |
| G3_front | any_class | 796.4 | 525.1 | 0.513 | 3 | 0 | 0 | 8/11 | 39/59 | 109/119 | 74/179 | 1/82 |
| G3_front | as_person | 346.8 | 348.5 | 0.272 | 2 | 0 | 0 | 5/11 | 12/59 | 26/119 | 0/179 | 0/82 |
| G3_behind | any_class | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| G3_behind | as_person | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 870.6 | 872.3 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 102/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 925.3 | 927.0 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 134/321 |
| turnout_2 (non-hazard) | any_class | 399.6 | 401.3 | 0.143 | 0 | 0 | 0 | - | - | 4/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- G1_person: 0-100: -0.05 / 0.06 (59); 100-200: -0.02 / 0.06 (60); 200-400: -0.07 / 0.09 (57); 400-700: +0.10 / 0.10 (1)
- G1_drum: 
- G1_barrier: 0-100: +0.03 / 0.15 (56)
- G2_block: 
- G2_left+G2_right: 0-100: +0.01 / 0.09 (59); 100-200: +0.00 / 0.07 (60); 200-400: -0.09 / 0.17 (119); 400-700: -0.01 / 0.21 (23)
- G3_front: 0-100: -0.03 / 0.03 (8); 100-200: -0.03 / 0.03 (39); 200-400: -0.03 / 0.03 (109); 400-700: +0.02 / 0.19 (74); 700+: +0.16 / 0.16 (1)
- G3_behind: 
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.89 / 0.99 (102)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: +0.07 / 0.15 (134)

**False alarms (conf>=0): 0.8 s under false alarm (0.9 % of the ride).** Secondary: 1 episodes, 4 rows in 4 frames (0.9 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 0.

- r2@turnout_2: 4 frames, 84.4-85.0 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 290.3 | 292.0 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 54/119 | 0/106 | - |
| G1_person | as_person | 113.7 | 115.4 | 0.309 | 0 | 0 | 0 | 12/59 | 9/60 | 0/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | 80.2 | None | 0.021 | 0 | 0 | 0 | 1/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 413.4 | 415.1 | 0.862 | 1 | 0 | 0 | 59/59 | 60/60 | 85/119 | 8/195 | - |
| G2_left+G2_right | as_person | 280.5 | 282.2 | 0.976 | 1 | 0 | 0 | 59/59 | 60/60 | 44/119 | 0/195 | - |
| G3_front | any_class | 346.8 | 348.5 | 0.519 | 2 | 0 | 0 | 5/11 | 12/59 | 65/119 | 0/179 | 0/82 |
| G3_front | as_person | 346.8 | 348.5 | 0.272 | 2 | 0 | 0 | 5/11 | 12/59 | 26/119 | 0/179 | 0/82 |
| G3_behind | any_class | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| G3_behind | as_person | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- G1_person: 0-100: -0.05 / 0.06 (59); 100-200: -0.02 / 0.06 (60); 200-400: -0.08 / 0.09 (54)
- G1_drum: 
- G1_barrier: 0-100: +0.03 / 0.03 (1)
- G2_block: 
- G2_left+G2_right: 0-100: +0.01 / 0.09 (59); 100-200: +0.00 / 0.07 (60); 200-400: -0.10 / 0.17 (85); 400-700: -0.17 / 0.21 (8)
- G3_front: 0-100: -0.03 / 0.03 (5); 100-200: -0.03 / 0.03 (12); 200-400: -0.03 / 0.03 (65)
- G3_behind: 
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 280.2 | 281.9 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 48/119 | 0/106 | - |
| G1_person | as_person | 113.7 | 115.4 | 0.309 | 0 | 0 | 0 | 12/59 | 9/60 | 0/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 403.3 | 405.0 | 0.429 | 3 | 0 | 0 | 59/59 | 21/60 | 21/119 | 2/195 | - |
| G2_left+G2_right | as_person | 225.0 | 226.6 | 0.701 | 2 | 0 | 0 | 59/59 | 21/60 | 14/119 | 0/195 | - |
| G3_front | any_class | 301.4 | 230.7 | 0.221 | 2 | 0 | 0 | 2/11 | 6/59 | 21/119 | 0/179 | 0/82 |
| G3_front | as_person | 234.1 | 230.7 | 0.297 | 1 | 0 | 0 | 2/11 | 6/59 | 19/119 | 0/179 | 0/82 |
| G3_behind | any_class | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| G3_behind | as_person | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- G1_person: 0-100: -0.05 / 0.06 (59); 100-200: -0.02 / 0.06 (60); 200-400: -0.09 / 0.09 (48)
- G1_drum: 
- G1_barrier: 
- G2_block: 
- G2_left+G2_right: 0-100: +0.01 / 0.09 (59); 100-200: -0.02 / 0.02 (21); 200-400: -0.10 / 0.17 (21); 400-700: -0.17 / 0.17 (2)
- G3_front: 0-100: -0.03 / 0.03 (2); 100-200: -0.03 / 0.03 (6); 200-400: -0.03 / 0.03 (21)
- G3_behind: 
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


Confidence AUC, hazard rows vs other rows: 0.999 (n = 1488 / 4).
