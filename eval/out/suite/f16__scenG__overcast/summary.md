# Own evaluation: `runs/suite/f16__scenG__overcast.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v16/band_width.json 1c5fa650b2ae6c59, solution_v16/calibration.json 692be82c70270274, solution_v16/camera.py 77de7b293aa4c642, solution_v16/confidence.py 8b5f30b9da56c3f0, solution_v16/cue_llr.json 88d624d0da25a90f, solution_v16/horizon_drift.json 4426fadb138b5aaa, solution_v16/osm_infra.json 238bfb20563cac16, solution_v16/osm_map.py d4a846d28245495f, solution_v16/params.py dc7d5c7b811219b0, solution_v16/perception.py 2a6e42b2997f7cc9, solution_v16/pitch_row_model.json a9166598f5df8657, solution_v16/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results d2a1ad3356c18563

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 536.4 | 536.4 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 106/106 | - |
| G1_person | as_person | 132.2 | 132.2 | 0.443 | 1 | 0 | 0 | 16/59 | 19/60 | 0/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | 93.7 | 95.4 | 1.0 | 0 | 0 | 0 | 56/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 686.4 | 686.4 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 195/195 | - |
| G2_left+G2_right | as_person | 344.4 | 346.1 | 0.732 | 1 | 0 | 0 | 59/59 | 31/60 | 60/119 | 0/195 | - |
| G3_front | any_class | 796.4 | 796.4 | 1.0 | 0 | 0 | 0 | 11/11 | 59/59 | 119/119 | 179/179 | 82/82 |
| G3_front | as_person | 274.5 | 276.1 | 1.0 | 0 | 0 | 0 | 11/11 | 59/59 | 45/119 | 0/179 | 0/82 |
| G3_behind | any_class | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| G3_behind | as_person | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | 443.4 | 443.4 | 0.852 | 0 | 0 | 0 | - | - | 22/28 | 24/178 | 0/244 |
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

**False alarms (conf>=0): 9.2 s under false alarm (10.2 % of the ride).** Secondary: 1 episodes, 46 rows in 46 frames (10.2 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 0.

- r2@turnout_2: 46 frames, 79.2-88.6 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 414.8 | 391.3 | 0.915 | 2 | 0 | 0 | 59/59 | 60/60 | 106/119 | 1/106 | - |
| G1_person | as_person | 132.2 | 132.2 | 0.443 | 1 | 0 | 0 | 16/59 | 19/60 | 0/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 489.1 | 490.8 | 0.818 | 1 | 0 | 0 | 59/59 | 31/60 | 95/119 | 53/195 | - |
| G2_left+G2_right | as_person | 344.4 | 346.1 | 0.732 | 1 | 0 | 0 | 59/59 | 31/60 | 60/119 | 0/195 | - |
| G3_front | any_class | 340.0 | 292.9 | 0.851 | 2 | 0 | 0 | 11/11 | 59/59 | 61/119 | 0/179 | 0/82 |
| G3_front | as_person | 274.5 | 276.1 | 1.0 | 0 | 0 | 0 | 11/11 | 59/59 | 45/119 | 0/179 | 0/82 |
| G3_behind | any_class | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| G3_behind | as_person | None | None | - | - | - | - | 0/8 | 0/60 | 0/119 | 0/178 | 0/85 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | 416.4 | 418.1 | 0.421 | 0 | 0 | 0 | - | - | 6/28 | 10/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- G1_person: 0-100: -0.05 / 0.06 (59); 100-200: -0.02 / 0.06 (60); 200-400: -0.07 / 0.10 (106); 400-700: -0.20 / 0.20 (1)
- G1_drum: 
- G1_barrier: 
- G2_block: 
- G2_left+G2_right: 0-100: +0.01 / 0.09 (59); 100-200: +0.06 / 0.07 (31); 200-400: -0.07 / 0.17 (95); 400-700: +0.10 / 0.17 (53)
- G3_front: 0-100: -0.03 / 0.03 (11); 100-200: -0.03 / 0.03 (59); 200-400: -0.03 / 0.03 (61)
- G3_behind: 
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 3.2 s under false alarm (3.6 % of the ride).** Secondary: 1 episodes, 16 rows in 16 frames (3.6 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 0.

- r2@turnout_2: 16 frames, 82.4-85.4 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1_person | any_class | 366.1 | 367.6 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 99/119 | 0/106 | - |
| G1_person | as_person | 132.2 | 132.2 | 0.443 | 1 | 0 | 0 | 16/59 | 19/60 | 0/119 | 0/106 | - |
| G1_drum | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/109 | - |
| G1_barrier | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/113 | - |
| G2_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| G2_left+G2_right | any_class | 467.2 | 468.9 | 0.766 | 1 | 0 | 0 | 59/59 | 26/60 | 88/119 | 40/195 | - |
| G2_left+G2_right | as_person | 344.4 | 346.1 | 0.673 | 1 | 0 | 0 | 59/59 | 26/60 | 53/119 | 0/195 | - |
| G3_front | any_class | 274.5 | 276.1 | 1.0 | 0 | 0 | 0 | 11/11 | 59/59 | 45/119 | 0/179 | 0/82 |
| G3_front | as_person | 274.5 | 276.1 | 1.0 | 0 | 0 | 0 | 11/11 | 59/59 | 45/119 | 0/179 | 0/82 |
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

- G1_person: 0-100: -0.05 / 0.06 (59); 100-200: -0.02 / 0.06 (60); 200-400: -0.07 / 0.10 (99)
- G1_drum: 
- G1_barrier: 
- G2_block: 
- G2_left+G2_right: 0-100: +0.01 / 0.09 (59); 100-200: +0.06 / 0.07 (26); 200-400: -0.07 / 0.17 (88); 400-700: +0.00 / 0.17 (40)
- G3_front: 0-100: -0.03 / 0.03 (11); 100-200: -0.03 / 0.03 (59); 200-400: -0.03 / 0.03 (45)
- G3_behind: 
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


Confidence AUC, hazard rows vs other rows: 0.569 (n = 2250 / 46).
