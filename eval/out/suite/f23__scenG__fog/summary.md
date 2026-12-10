# Own evaluation: `runs/suite/f23__scenG__fog.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23/band_width.json 1c5fa650b2ae6c59, solution_v23/calibration.json 692be82c70270274, solution_v23/camera.py 4f907fcdf74a4f3e, solution_v23/confidence.py 8b5f30b9da56c3f0, solution_v23/cue_llr.json 88d624d0da25a90f, solution_v23/horizon_drift.json 4426fadb138b5aaa, solution_v23/osm_infra.json 238bfb20563cac16, solution_v23/osm_map.py d4a846d28245495f, solution_v23/params.py d2581e2b1e11df12, solution_v23/perception.py b600271f042b5550, solution_v23/pitch_row_model.json a9166598f5df8657, solution_v23/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 7b70fa7ca7d116b7

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 292.0 | 293.7 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 55/119 | 0/106 | - |
| G1_person | as_person | 115.4 | None | 0.043 | 0 | 0 | 0 | 0/59 | 3/60 | 0/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | 93.7 | 95.4 | 1.0 | 0 | 0 | 0 | 56/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 457.1 | 458.8 | 0.938 | 2 | 0 | 0 | 59/59 | 43/60 | 119/119 | 34/195 | - |
| G2_left+G2_right | as_person | 270.4 | 110.6 | 0.46 | 2 | 0 | 0 | 59/59 | 12/60 | 3/119 | 0/195 | - |
| G3_front | any_class | 525.1 | 526.8 | 0.962 | 1 | 0 | 0 | 11/11 | 49/59 | 119/119 | 75/179 | 0/82 |
| G3_front | as_person | 289.6 | 291.3 | 0.653 | 1 | 0 | 0 | 11/11 | 16/59 | 54/119 | 0/179 | 0/82 |
| G3_behind | any_class | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| G3_behind | as_person | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 872.3 | 874.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 103/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1086.7 | 1088.3 | 0.85 | 3 | 0 | 0 | - | - | - | 129/129 | 176/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- G1_person: 0-100: -0.05 / 0.06 (59); 100-200: -0.02 / 0.06 (60); 200-400: -0.07 / 0.09 (55)
- G1_drum: 
- G1_barrier: 0-100: +0.03 / 0.15 (56)
- G2_block: 
- G2_left+G2_right: 0-100: +0.01 / 0.09 (59); 100-200: -0.00 / 0.07 (43); 200-400: -0.09 / 0.17 (119); 400-700: -0.00 / 0.19 (34)
- G3_front: 0-100: -0.03 / 0.03 (11); 100-200: -0.03 / 0.03 (49); 200-400: -0.03 / 0.03 (119); 400-700: +0.03 / 0.18 (75)
- G3_behind: 
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.89 / 0.99 (103)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (176)

**False alarms (conf>=0): 0.4 s under false alarm (0.4 % of the ride).** Secondary: 1 episodes, 2 rows in 2 frames (0.4 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 2.

- c2@nothing: 2 frames, 72.8-73.0 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 265.1 | 266.8 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 39/119 | 0/106 | - |
| G1_person | as_person | 115.4 | None | 0.043 | 0 | 0 | 0 | 0/59 | 3/60 | 0/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 435.3 | 437.0 | 0.664 | 2 | 0 | 0 | 59/59 | 21/60 | 71/119 | 21/195 | - |
| G2_left+G2_right | as_person | 270.4 | 110.6 | 0.46 | 2 | 0 | 0 | 59/59 | 12/60 | 3/119 | 0/195 | - |
| G3_front | any_class | 291.3 | 292.9 | 0.664 | 1 | 0 | 0 | 11/11 | 17/59 | 55/119 | 0/179 | 0/82 |
| G3_front | as_person | 289.6 | 291.3 | 0.653 | 1 | 0 | 0 | 11/11 | 16/59 | 54/119 | 0/179 | 0/82 |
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

- G1_person: 0-100: -0.05 / 0.06 (59); 100-200: -0.02 / 0.06 (60); 200-400: -0.09 / 0.10 (39)
- G1_drum: 
- G1_barrier: 
- G2_block: 
- G2_left+G2_right: 0-100: +0.01 / 0.09 (59); 100-200: -0.02 / 0.06 (21); 200-400: -0.10 / 0.17 (71); 400-700: -0.01 / 0.21 (21)
- G3_front: 0-100: -0.03 / 0.03 (11); 100-200: -0.03 / 0.03 (17); 200-400: -0.03 / 0.03 (55)
- G3_behind: 
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 0.4 s under false alarm (0.4 % of the ride).** Secondary: 1 episodes, 2 rows in 2 frames (0.4 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 2.

- c2@nothing: 2 frames, 72.8-73.0 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 258.4 | 255.0 | 0.942 | 0 | 0 | 0 | 59/59 | 60/60 | 26/119 | 0/106 | - |
| G1_person | as_person | 115.4 | None | 0.043 | 0 | 0 | 0 | 0/59 | 3/60 | 0/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 428.6 | 420.1 | 0.361 | 3 | 0 | 0 | 59/59 | 6/60 | 13/119 | 14/195 | - |
| G2_left+G2_right | as_person | 191.4 | 107.3 | 0.57 | 1 | 0 | 0 | 59/59 | 6/60 | 0/119 | 0/195 | - |
| G3_front | any_class | 276.1 | 277.8 | 0.552 | 1 | 0 | 0 | 11/11 | 7/59 | 46/119 | 0/179 | 0/82 |
| G3_front | as_person | 276.1 | 277.8 | 0.552 | 1 | 0 | 0 | 11/11 | 7/59 | 46/119 | 0/179 | 0/82 |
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

- G1_person: 0-100: -0.05 / 0.06 (59); 100-200: -0.02 / 0.06 (60); 200-400: -0.09 / 0.10 (26)
- G1_drum: 
- G1_barrier: 
- G2_block: 
- G2_left+G2_right: 0-100: +0.01 / 0.09 (59); 100-200: +0.04 / 0.04 (6); 200-400: -0.17 / 0.21 (13); 400-700: -0.17 / 0.21 (14)
- G3_front: 0-100: -0.03 / 0.03 (11); 100-200: -0.03 / 0.03 (7); 200-400: -0.03 / 0.03 (46)
- G3_behind: 
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.4 s under false alarm (0.4 % of the ride).** Secondary: 1 episodes, 2 rows in 2 frames (0.4 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 2.

- c2@nothing: 2 frames, 72.8-73.0 s

Confidence AUC, hazard rows vs other rows: 0.174 (n = 1545 / 2).
