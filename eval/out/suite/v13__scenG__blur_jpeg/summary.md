# Own evaluation: `runs/suite/v13__scenG__blur_jpeg.csv`

Solution files (sha256, first 16 hex): solution/band_width.json b084755da59c8978, solution/calibration.json a45c6a03ef87553f, solution/camera.py 2291c18eaa7b09d4, solution/confidence.py 360b373a9d8fa4c1, solution/cue_llr.json 17c4dfe9c4106958, solution/osm_infra.json b32e30c4cfd7ddfe, solution/osm_map.py d4a846d28245495f, solution/params.py b2265949e88d0c57, solution/perception.py e9a0c3e3eacf4747, solution/pitch_row_model.json e55508f2ee5efa57, solution/tracking.py 7905da0f335802b6, results 03aca1ee1c67adcd

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 536.4 | 536.4 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 106/106 | - |
| G1_person | as_person | 181.0 | 182.7 | 0.769 | 1 | 0 | 0 | 34/59 | 49/60 | 0/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | 93.7 | 95.4 | 1.0 | 0 | 0 | 0 | 56/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 686.4 | 686.4 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 195/195 | - |
| G2_left+G2_right | as_person | 278.8 | 280.5 | 0.837 | 1 | 0 | 0 | 59/59 | 47/60 | 33/119 | 0/195 | - |
| G3_front | any_class | 796.4 | 796.4 | 1.0 | 0 | 0 | 0 | 11/11 | 59/59 | 119/119 | 179/179 | 82/82 |
| G3_front | as_person | 361.9 | 345.1 | 0.749 | 3 | 0 | 0 | 11/11 | 59/59 | 55/119 | 0/179 | 0/82 |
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

**False alarms (conf>=0): 52.2 s under false alarm (58.0 % of the ride).** Secondary: 1 episodes, 261 rows in 261 frames (58.0 % of frames); 0.67 / min, 95 % CI [np.float64(0.02), np.float64(3.72)] / min, [np.float64(0.04), np.float64(7.81)] / km. Person-class rows not on a person: 0.

- r2@turnout_2: 261 frames, 37.8-89.8 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 480.7 | 472.9 | 0.98 | 1 | 0 | 0 | 59/59 | 60/60 | 119/119 | 50/106 | - |
| G1_person | as_person | 181.0 | 182.7 | 0.769 | 1 | 0 | 0 | 34/59 | 49/60 | 0/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | 93.7 | 95.4 | 0.607 | 0 | 0 | 0 | 34/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 489.1 | 490.8 | 0.849 | 3 | 0 | 0 | 59/59 | 47/60 | 88/119 | 53/195 | - |
| G2_left+G2_right | as_person | 278.8 | 280.5 | 0.837 | 1 | 0 | 0 | 59/59 | 47/60 | 33/119 | 0/195 | - |
| G3_front | any_class | 452.7 | 454.4 | 0.855 | 3 | 0 | 0 | 11/11 | 59/59 | 96/119 | 23/179 | 0/82 |
| G3_front | as_person | 361.9 | 345.1 | 0.749 | 3 | 0 | 0 | 11/11 | 59/59 | 55/119 | 0/179 | 0/82 |
| G3_behind | any_class | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| G3_behind | as_person | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 491.4 | 493.1 | 1.0 | 0 | 0 | 0 | - | - | - | 5/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | 433.3 | 434.9 | 0.708 | 0 | 0 | 0 | - | - | 14/28 | 20/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- G1_person: 0-100: -0.05 / 0.06 (59); 100-200: -0.02 / 0.06 (60); 200-400: -0.07 / 0.10 (119); 400-700: +0.02 / 0.21 (50)
- G1_drum: 
- G1_barrier: 0-100: +0.09 / 0.15 (34)
- G2_block: 
- G2_left+G2_right: 0-100: +0.01 / 0.09 (59); 100-200: +0.04 / 0.07 (47); 200-400: -0.09 / 0.17 (88); 400-700: +0.10 / 0.17 (53)
- G3_front: 0-100: -0.03 / 0.03 (11); 100-200: -0.03 / 0.03 (59); 200-400: -0.03 / 0.03 (96); 400-700: -0.16 / 0.19 (23)
- G3_behind: 
- person_near: 
- person_far: 
- tripod: 400-700: -0.13 / 0.14 (5)

**False alarms (conf>=0.3): 6.8 s under false alarm (7.6 % of the ride).** Secondary: 1 episodes, 34 rows in 34 frames (7.6 % of frames); 0.67 / min, 95 % CI [np.float64(0.02), np.float64(3.72)] / min, [np.float64(0.04), np.float64(7.81)] / km. Person-class rows not on a person: 0.

- r2@turnout_2: 34 frames, 80.4-87.0 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 460.9 | 421.5 | 0.921 | 2 | 0 | 0 | 59/59 | 60/60 | 116/119 | 20/106 | - |
| G1_person | as_person | 181.0 | 182.7 | 0.769 | 1 | 0 | 0 | 34/59 | 49/60 | 0/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 460.5 | 462.2 | 0.562 | 3 | 0 | 0 | 59/59 | 43/60 | 17/119 | 35/195 | - |
| G2_left+G2_right | as_person | 272.1 | 273.8 | 0.698 | 2 | 0 | 0 | 59/59 | 43/60 | 11/119 | 0/195 | - |
| G3_front | any_class | 329.9 | 259.3 | 0.527 | 3 | 0 | 0 | 11/11 | 58/59 | 9/119 | 0/179 | 0/82 |
| G3_front | as_person | 289.6 | 259.3 | 0.621 | 2 | 0 | 0 | 11/11 | 58/59 | 8/119 | 0/179 | 0/82 |
| G3_behind | any_class | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| G3_behind | as_person | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | 426.5 | None | 0.045 | 0 | 0 | 0 | - | - | 0/28 | 2/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- G1_person: 0-100: -0.05 / 0.06 (59); 100-200: -0.02 / 0.06 (60); 200-400: -0.07 / 0.10 (116); 400-700: -0.18 / 0.21 (20)
- G1_drum: 
- G1_barrier: 
- G2_block: 
- G2_left+G2_right: 0-100: +0.01 / 0.09 (59); 100-200: +0.04 / 0.07 (43); 200-400: -0.10 / 0.17 (17); 400-700: -0.00 / 0.19 (35)
- G3_front: 0-100: -0.03 / 0.03 (11); 100-200: -0.03 / 0.03 (58); 200-400: -0.03 / 0.03 (9)
- G3_behind: 
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.4 s under false alarm (0.4 % of the ride).** Secondary: 1 episodes, 2 rows in 2 frames (0.4 % of frames); 0.67 / min, 95 % CI [np.float64(0.02), np.float64(3.72)] / min, [np.float64(0.04), np.float64(7.81)] / km. Person-class rows not on a person: 0.

- r2@turnout_2: 2 frames, 81.2-81.4 s

Confidence AUC, hazard rows vs other rows: 0.475 (n = 2250 / 261).
