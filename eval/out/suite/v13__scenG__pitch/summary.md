# Own evaluation: `runs/suite/v13__scenG__pitch.csv`

Solution files (sha256, first 16 hex): solution/band_width.json b084755da59c8978, solution/calibration.json a45c6a03ef87553f, solution/camera.py 2291c18eaa7b09d4, solution/confidence.py 360b373a9d8fa4c1, solution/cue_llr.json 17c4dfe9c4106958, solution/osm_infra.json b32e30c4cfd7ddfe, solution/osm_map.py d4a846d28245495f, solution/params.py b2265949e88d0c57, solution/perception.py e9a0c3e3eacf4747, solution/pitch_row_model.json e55508f2ee5efa57, solution/tracking.py 7905da0f335802b6, results 031d756b08d75b4b

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 536.4 | 536.4 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 106/106 | - |
| G1_person | as_person | 248.3 | 249.9 | 0.736 | 2 | 0 | 0 | 25/59 | 60/60 | 24/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | 93.7 | 95.4 | 1.0 | 0 | 0 | 0 | 56/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 686.4 | 686.4 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 195/195 | - |
| G2_left+G2_right | as_person | 156.1 | 157.7 | 1.0 | 0 | 0 | 0 | 59/59 | 34/60 | 0/119 | 0/195 | - |
| G3_front | any_class | 796.4 | 796.4 | 1.0 | 0 | 0 | 0 | 11/11 | 59/59 | 119/119 | 179/179 | 82/82 |
| G3_front | as_person | 82.8 | None | 1.0 | 0 | 0 | 0 | 1/11 | 0/59 | 0/119 | 0/179 | 0/82 |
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

**False alarms (conf>=0): 52.2 s under false alarm (58.0 % of the ride).** Secondary: 5 episodes, 351 rows in 261 frames (58.0 % of frames); 3.34 / min, 95 % CI [np.float64(1.08), np.float64(7.8)] / min, [np.float64(2.28), np.float64(16.35)] / km. Person-class rows not on a person: 90.

- r2@turnout_2: 261 frames, 37.8-89.8 s
- c2@nothing: 6 frames, 46.6-47.6 s
- c6@nothing: 31 frames, 51.4-57.4 s
- c12@nothing: 10 frames, 77.6-79.4 s
- c13@nothing: 43 frames, 81.2-89.6 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 492.2 | 493.2 | 0.57 | 3 | 0 | 0 | 59/59 | 60/60 | 33/119 | 22/106 | - |
| G1_person | as_person | 248.3 | 249.9 | 0.736 | 2 | 0 | 0 | 25/59 | 60/60 | 24/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 362.9 | 356.2 | 0.676 | 2 | 0 | 0 | 59/59 | 34/60 | 53/119 | 0/195 | - |
| G2_left+G2_right | as_person | 156.1 | 157.7 | 1.0 | 0 | 0 | 0 | 59/59 | 34/60 | 0/119 | 0/195 | - |
| G3_front | any_class | 481.3 | 483.0 | 0.987 | 0 | 0 | 0 | 11/11 | 56/59 | 119/119 | 49/179 | 0/82 |
| G3_front | as_person | 82.8 | None | 1.0 | 0 | 0 | 0 | 1/11 | 0/59 | 0/119 | 0/179 | 0/82 |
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

- G1_person: 0-100: -0.05 / 0.06 (59); 100-200: -0.02 / 0.06 (60); 200-400: -0.09 / 0.10 (33); 400-700: +0.19 / 0.20 (22)
- G1_drum: 
- G1_barrier: 
- G2_block: 
- G2_left+G2_right: 0-100: +0.01 / 0.09 (59); 100-200: +0.06 / 0.07 (34); 200-400: -0.07 / 0.15 (53)
- G3_front: 0-100: -0.03 / 0.03 (11); 100-200: -0.03 / 0.03 (56); 200-400: -0.03 / 0.03 (119); 400-700: +0.01 / 0.19 (49)
- G3_behind: 
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 18.0 s under false alarm (20.0 % of the ride).** Secondary: 4 episodes, 90 rows in 90 frames (20.0 % of frames); 2.67 / min, 95 % CI [np.float64(0.73), np.float64(6.84)] / min, [np.float64(1.53), np.float64(14.35)] / km. Person-class rows not on a person: 90.

- c2@nothing: 6 frames, 46.6-47.6 s
- c6@nothing: 31 frames, 51.4-57.4 s
- c12@nothing: 10 frames, 77.6-79.4 s
- c13@nothing: 43 frames, 81.2-89.6 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 224.7 | 226.4 | 0.91 | 1 | 0 | 0 | 59/59 | 51/60 | 12/119 | 0/106 | - |
| G1_person | as_person | 224.7 | 226.4 | 0.657 | 2 | 0 | 0 | 25/59 | 51/60 | 12/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 299.0 | 300.7 | 0.534 | 1 | 0 | 0 | 59/59 | 31/60 | 5/119 | 0/195 | - |
| G2_left+G2_right | as_person | 151.0 | 152.7 | 1.0 | 0 | 0 | 0 | 59/59 | 31/60 | 0/119 | 0/195 | - |
| G3_front | any_class | 466.2 | 467.9 | 0.572 | 1 | 0 | 0 | 0/11 | 0/59 | 91/119 | 40/179 | 0/82 |
| G3_front | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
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

- G1_person: 0-100: -0.05 / 0.06 (59); 100-200: -0.02 / 0.03 (51); 200-400: -0.09 / 0.10 (12)
- G1_drum: 
- G1_barrier: 
- G2_block: 
- G2_left+G2_right: 0-100: +0.01 / 0.09 (59); 100-200: +0.06 / 0.07 (31); 200-400: -0.10 / 0.11 (5)
- G3_front: 200-400: -0.03 / 0.03 (91); 400-700: -0.16 / 0.20 (40)
- G3_behind: 
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 18.0 s under false alarm (20.0 % of the ride).** Secondary: 4 episodes, 90 rows in 90 frames (20.0 % of frames); 2.67 / min, 95 % CI [np.float64(0.73), np.float64(6.84)] / min, [np.float64(1.53), np.float64(14.35)] / km. Person-class rows not on a person: 90.

- c2@nothing: 6 frames, 46.6-47.6 s
- c6@nothing: 31 frames, 51.4-57.4 s
- c12@nothing: 10 frames, 77.6-79.4 s
- c13@nothing: 43 frames, 81.2-89.6 s

Confidence AUC, hazard rows vs other rows: 0.431 (n = 2250 / 351).
