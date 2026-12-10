# Own evaluation: `runs/suite/f23c__scenA__glare.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23c/band_width.json 1c5fa650b2ae6c59, solution_v23c/calibration.json 692be82c70270274, solution_v23c/camera.py b633831bdf1ae1fa, solution_v23c/confidence.py 8b5f30b9da56c3f0, solution_v23c/cue_llr.json 88d624d0da25a90f, solution_v23c/horizon_drift.json 4426fadb138b5aaa, solution_v23c/osm_infra.json 238bfb20563cac16, solution_v23c/osm_map.py d4a846d28245495f, solution_v23c/params.py 92aab1a5fd8069d6, solution_v23c/perception.py b600271f042b5550, solution_v23c/pitch_row_model.json a9166598f5df8657, solution_v23c/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results a74b608928650de9

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 576.4 | 576.4 | 0.837 | 1 | 0 | 0 | 60/60 | 59/59 | 119/119 | 70/130 | - |
| P1 | as_person | 308.4 | 308.4 | 0.962 | 1 | 0 | 0 | 60/60 | 59/59 | 58/119 | 0/130 | - |
| P2 | any_class | 786.7 | 787.9 | 0.747 | 3 | 0 | 0 | 11/11 | 16/59 | 81/119 | 173/179 | 49/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 676.4 | 676.4 | 0.859 | 1 | 0 | 0 | 59/59 | 60/60 | 118/118 | 130/190 | - |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | 488.8 | 490.4 | 1.0 | 0 | 0 | 0 | - | - | 28/28 | 53/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: +0.02 / 0.18 (119); 400-700: +0.07 / 0.18 (70)
- P2: 0-100: +0.04 / 0.04 (11); 100-200: +0.04 / 0.05 (16); 200-400: +0.04 / 0.05 (81); 400-700: -0.08 / 0.11 (173); 700+: -0.02 / 0.07 (49)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 78.0 s under false alarm (86.7 % of the ride).** Secondary: 2 episodes, 448 rows in 390 frames (86.7 % of frames); 1.34 / min, 95 % CI [0.0, 3.19] / min, [np.float64(0.0), np.float64(6.69)] / km. Person-class rows not on a person: 86.

- r13@phantom: 367 frames, 0.0-85.2 s
- r2@turnout_2: 81 frames, 73.8-89.8 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 308.4 | 308.4 | 0.962 | 1 | 0 | 0 | 60/60 | 59/59 | 58/119 | 0/130 | - |
| P1 | as_person | 308.4 | 308.4 | 0.962 | 1 | 0 | 0 | 60/60 | 59/59 | 58/119 | 0/130 | - |
| P2 | any_class | 456.1 | 457.8 | 0.193 | 0 | 0 | 0 | 0/11 | 0/59 | 9/119 | 34/179 | 0/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 344.5 | 346.2 | 0.605 | 0 | 0 | 0 | 0/59 | 38/60 | 86/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | 483.7 | 485.4 | 1.0 | 0 | 0 | 0 | - | - | 28/28 | 50/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.17 / 0.18 (58)
- P2: 200-400: +0.04 / 0.07 (9); 400-700: -0.05 / 0.07 (34)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 40.4 s under false alarm (44.9 % of the ride).** Secondary: 2 episodes, 202 rows in 202 frames (44.9 % of frames); 1.34 / min, 95 % CI [0.0, 3.19] / min, [np.float64(0.0), np.float64(6.69)] / km. Person-class rows not on a person: 86.

- r13@phantom: 124 frames, 44.4-69.0 s
- r2@turnout_2: 78 frames, 74.4-89.8 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 281.5 | 283.2 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 49/119 | 0/130 | - |
| P1 | as_person | 281.5 | 283.2 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 49/119 | 0/130 | - |
| P2 | any_class | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 334.4 | 334.4 | 0.221 | 1 | 0 | 0 | 0/59 | 0/60 | 44/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | 478.7 | 480.4 | 0.84 | 0 | 0 | 0 | - | - | 16/28 | 47/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.17 / 0.18 (49)
- P2: 
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 21.4 s under false alarm (23.8 % of the ride).** Secondary: 2 episodes, 107 rows in 107 frames (23.8 % of frames); 1.34 / min, 95 % CI [0.0, 3.19] / min, [np.float64(0.0), np.float64(6.69)] / km. Person-class rows not on a person: 44.

- r13@phantom: 44 frames, 45.6-58.2 s
- r2@turnout_2: 63 frames, 75.0-87.4 s

Confidence AUC, hazard rows vs other rows: 0.535 (n = 1605 / 448).
