# Own evaluation: `runs/suite/v13__scenG__rain.csv`

Solution files (sha256, first 16 hex): solution/band_width.json b084755da59c8978, solution/calibration.json a45c6a03ef87553f, solution/camera.py 2291c18eaa7b09d4, solution/confidence.py 360b373a9d8fa4c1, solution/cue_llr.json 17c4dfe9c4106958, solution/osm_infra.json b32e30c4cfd7ddfe, solution/osm_map.py d4a846d28245495f, solution/params.py b2265949e88d0c57, solution/perception.py e9a0c3e3eacf4747, solution/pitch_row_model.json e55508f2ee5efa57, solution/tracking.py 7905da0f335802b6, results 7e86cf67df0e192e

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 536.4 | 536.4 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 106/106 | - |
| G1_person | as_person | 229.8 | 184.3 | 0.38 | 1 | 0 | 0 | 1/59 | 49/60 | 2/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | 93.7 | 95.4 | 1.0 | 0 | 0 | 0 | 56/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 686.4 | 686.4 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 195/195 | - |
| G2_left+G2_right | as_person | 339.4 | 341.1 | 0.673 | 2 | 0 | 0 | 59/59 | 26/60 | 51/119 | 0/195 | - |
| G3_front | any_class | 796.4 | 796.4 | 1.0 | 0 | 0 | 0 | 11/11 | 59/59 | 119/119 | 179/179 | 82/82 |
| G3_front | as_person | 451.1 | 452.7 | 0.614 | 3 | 0 | 0 | 5/11 | 59/59 | 50/119 | 21/179 | 0/82 |
| G3_behind | any_class | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| G3_behind | as_person | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | 791.5 | 793.2 | 1.0 | 0 | 0 | 0 | - | - | 28/28 | 178/178 | 55/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- G1_person: 0-100: -0.05 / 0.06 (59); 100-200: -0.02 / 0.06 (60); 200-400: -0.07 / 0.10 (119); 400-700: +0.09 / 0.20 (106)
- G1_drum: 
- G1_barrier: 0-100: +0.03 / 0.15 (56)
- G2_block: 
- G2_left+G2_right: 0-100: +0.01 / 0.09 (59); 100-200: +0.00 / 0.07 (60); 200-400: -0.09 / 0.17 (119); 400-700: +0.09 / 0.18 (195)
- G3_front: 0-100: -0.03 / 0.03 (11); 100-200: -0.03 / 0.03 (59); 200-400: -0.03 / 0.03 (119); 400-700: +0.05 / 0.16 (179); 700+: +0.09 / 0.16 (82)
- G3_behind: 
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 52.2 s under false alarm (58.0 % of the ride).** Secondary: 1 episodes, 261 rows in 261 frames (58.0 % of frames); 0.67 / min, 95 % CI [np.float64(0.02), np.float64(3.72)] / min, [np.float64(0.04), np.float64(7.81)] / km. Person-class rows not on a person: 21.

- r2@turnout_2: 261 frames, 37.8-89.8 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 418.1 | 419.9 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 11/106 | - |
| G1_person | as_person | 229.8 | 184.3 | 0.38 | 1 | 0 | 0 | 1/59 | 49/60 | 2/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 489.1 | 490.8 | 0.79 | 1 | 0 | 0 | 59/59 | 26/60 | 92/119 | 53/195 | - |
| G2_left+G2_right | as_person | 339.4 | 341.1 | 0.673 | 2 | 0 | 0 | 59/59 | 26/60 | 51/119 | 0/195 | - |
| G3_front | any_class | 488.1 | 489.8 | 0.839 | 3 | 0 | 0 | 5/11 | 59/59 | 103/119 | 36/179 | 0/82 |
| G3_front | as_person | 451.1 | 452.7 | 0.614 | 3 | 0 | 0 | 5/11 | 59/59 | 50/119 | 21/179 | 0/82 |
| G3_behind | any_class | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| G3_behind | as_person | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | 483.7 | 485.4 | 0.808 | 0 | 0 | 0 | - | - | 13/28 | 50/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- G1_person: 0-100: -0.05 / 0.06 (59); 100-200: -0.02 / 0.06 (60); 200-400: -0.07 / 0.10 (119); 400-700: -0.21 / 0.21 (11)
- G1_drum: 
- G1_barrier: 
- G2_block: 
- G2_left+G2_right: 0-100: +0.01 / 0.09 (59); 100-200: +0.06 / 0.07 (26); 200-400: -0.07 / 0.17 (92); 400-700: +0.10 / 0.17 (53)
- G3_front: 0-100: -0.03 / 0.03 (5); 100-200: -0.03 / 0.03 (59); 200-400: -0.03 / 0.03 (103); 400-700: -0.16 / 0.20 (36)
- G3_behind: 
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 12.6 s under false alarm (14.0 % of the ride).** Secondary: 1 episodes, 63 rows in 63 frames (14.0 % of frames); 0.67 / min, 95 % CI [np.float64(0.02), np.float64(3.72)] / min, [np.float64(0.04), np.float64(7.81)] / km. Person-class rows not on a person: 21.

- r2@turnout_2: 63 frames, 74.4-86.8 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 366.1 | 366.1 | 0.995 | 0 | 0 | 0 | 59/59 | 60/60 | 98/119 | 0/106 | - |
| G1_person | as_person | 229.8 | 184.3 | 0.38 | 1 | 0 | 0 | 1/59 | 49/60 | 2/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 484.1 | 485.7 | 0.719 | 2 | 0 | 0 | 59/59 | 24/60 | 74/119 | 50/195 | - |
| G2_left+G2_right | as_person | 339.4 | 341.1 | 0.599 | 2 | 0 | 0 | 59/59 | 24/60 | 38/119 | 0/195 | - |
| G3_front | any_class | 351.8 | 351.8 | 0.758 | 1 | 0 | 0 | 1/11 | 56/59 | 65/119 | 0/179 | 0/82 |
| G3_front | as_person | 351.8 | 276.1 | 0.634 | 1 | 0 | 0 | 1/11 | 56/59 | 45/119 | 0/179 | 0/82 |
| G3_behind | any_class | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| G3_behind | as_person | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | 466.9 | 468.6 | 0.309 | 1 | 0 | 0 | - | - | 0/28 | 21/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- G1_person: 0-100: -0.05 / 0.06 (59); 100-200: -0.02 / 0.06 (60); 200-400: -0.07 / 0.10 (98)
- G1_drum: 
- G1_barrier: 
- G2_block: 
- G2_left+G2_right: 0-100: +0.01 / 0.09 (59); 100-200: +0.06 / 0.07 (24); 200-400: -0.07 / 0.17 (74); 400-700: +0.02 / 0.17 (50)
- G3_front: 0-100: -0.03 / 0.03 (1); 100-200: -0.03 / 0.03 (56); 200-400: -0.03 / 0.03 (65)
- G3_behind: 
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 4.2 s under false alarm (4.7 % of the ride).** Secondary: 1 episodes, 21 rows in 21 frames (4.7 % of frames); 0.67 / min, 95 % CI [np.float64(0.02), np.float64(3.72)] / min, [np.float64(0.04), np.float64(7.81)] / km. Person-class rows not on a person: 15.

- r2@turnout_2: 21 frames, 76.4-82.2 s

Confidence AUC, hazard rows vs other rows: 0.381 (n = 2250 / 261).
