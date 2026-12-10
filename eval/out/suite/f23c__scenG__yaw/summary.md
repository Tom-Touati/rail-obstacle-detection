# Own evaluation: `runs/suite/f23c__scenG__yaw.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23c/band_width.json 1c5fa650b2ae6c59, solution_v23c/calibration.json 692be82c70270274, solution_v23c/camera.py b633831bdf1ae1fa, solution_v23c/confidence.py 8b5f30b9da56c3f0, solution_v23c/cue_llr.json 88d624d0da25a90f, solution_v23c/horizon_drift.json 4426fadb138b5aaa, solution_v23c/osm_infra.json 238bfb20563cac16, solution_v23c/osm_map.py d4a846d28245495f, solution_v23c/params.py 92aab1a5fd8069d6, solution_v23c/perception.py b600271f042b5550, solution_v23c/pitch_row_model.json a9166598f5df8657, solution_v23c/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results b7e6f22567413d06

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 536.4 | 536.4 | 0.919 | 1 | 0 | 0 | 59/59 | 60/60 | 119/119 | 78/106 | - |
| G1_person | as_person | 165.8 | 167.5 | 0.97 | 0 | 0 | 0 | 59/59 | 37/60 | 0/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | 93.7 | 95.4 | 1.0 | 0 | 0 | 0 | 56/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 686.4 | 686.4 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 195/195 | - |
| G2_left+G2_right | as_person | 304.1 | 305.7 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 62/119 | 0/195 | - |
| G3_front | any_class | 796.4 | 796.4 | 1.0 | 0 | 0 | 0 | 11/11 | 59/59 | 119/119 | 179/179 | 82/82 |
| G3_front | as_person | 444.3 | 446.0 | 0.935 | 1 | 0 | 0 | 11/11 | 59/59 | 105/119 | 27/179 | 0/82 |
| G3_behind | any_class | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| G3_behind | as_person | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- G1_person: 0-100: -0.05 / 0.06 (59); 100-200: -0.02 / 0.06 (60); 200-400: -0.07 / 0.10 (119); 400-700: +0.02 / 0.20 (78)
- G1_drum: 
- G1_barrier: 0-100: +0.03 / 0.15 (56)
- G2_block: 
- G2_left+G2_right: 0-100: +0.01 / 0.09 (59); 100-200: +0.00 / 0.07 (60); 200-400: -0.09 / 0.17 (119); 400-700: +0.09 / 0.18 (195)
- G3_front: 0-100: -0.03 / 0.03 (11); 100-200: -0.03 / 0.03 (59); 200-400: -0.03 / 0.03 (119); 400-700: +0.05 / 0.16 (179); 700+: +0.09 / 0.16 (82)
- G3_behind: 
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 479.7 | 480.7 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 55/106 | - |
| G1_person | as_person | 165.8 | 167.5 | 0.97 | 0 | 0 | 0 | 59/59 | 37/60 | 0/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | 80.2 | None | 0.021 | 0 | 0 | 0 | 1/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 490.8 | 492.5 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 54/195 | - |
| G2_left+G2_right | as_person | 304.1 | 305.7 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 62/119 | 0/195 | - |
| G3_front | any_class | 476.3 | 478.0 | 1.0 | 0 | 0 | 0 | 11/11 | 59/59 | 119/119 | 46/179 | 0/82 |
| G3_front | as_person | 444.3 | 446.0 | 0.935 | 1 | 0 | 0 | 11/11 | 59/59 | 105/119 | 27/179 | 0/82 |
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

- G1_person: 0-100: -0.05 / 0.06 (59); 100-200: -0.02 / 0.06 (60); 200-400: -0.07 / 0.10 (119); 400-700: +0.02 / 0.21 (55)
- G1_drum: 
- G1_barrier: 0-100: +0.03 / 0.03 (1)
- G2_block: 
- G2_left+G2_right: 0-100: +0.01 / 0.09 (59); 100-200: +0.00 / 0.07 (60); 200-400: -0.09 / 0.17 (119); 400-700: +0.10 / 0.17 (54)
- G3_front: 0-100: -0.03 / 0.03 (11); 100-200: -0.03 / 0.03 (59); 200-400: -0.03 / 0.03 (119); 400-700: -0.16 / 0.20 (46)
- G3_behind: 
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 466.0 | 463.4 | 0.964 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 33/106 | - |
| G1_person | as_person | 165.8 | 167.5 | 0.97 | 0 | 0 | 0 | 59/59 | 37/60 | 0/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 482.4 | 484.1 | 0.934 | 1 | 0 | 0 | 59/59 | 60/60 | 100/119 | 49/195 | - |
| G2_left+G2_right | as_person | 304.1 | 305.7 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 62/119 | 0/195 | - |
| G3_front | any_class | 353.5 | 355.2 | 0.846 | 1 | 0 | 0 | 11/11 | 57/59 | 69/119 | 0/179 | 0/82 |
| G3_front | as_person | 353.5 | 355.2 | 0.846 | 1 | 0 | 0 | 11/11 | 57/59 | 69/119 | 0/179 | 0/82 |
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

- G1_person: 0-100: -0.05 / 0.06 (59); 100-200: -0.02 / 0.06 (60); 200-400: -0.07 / 0.10 (119); 400-700: +0.02 / 0.21 (33)
- G1_drum: 
- G1_barrier: 
- G2_block: 
- G2_left+G2_right: 0-100: +0.01 / 0.09 (59); 100-200: +0.00 / 0.07 (60); 200-400: -0.10 / 0.17 (100); 400-700: +0.02 / 0.17 (49)
- G3_front: 0-100: -0.03 / 0.03 (11); 100-200: -0.03 / 0.03 (57); 200-400: -0.03 / 0.03 (69)
- G3_behind: 
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


