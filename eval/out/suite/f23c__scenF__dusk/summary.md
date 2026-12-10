# Own evaluation: `runs/suite/f23c__scenF__dusk.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23c/band_width.json 1c5fa650b2ae6c59, solution_v23c/calibration.json 692be82c70270274, solution_v23c/camera.py b633831bdf1ae1fa, solution_v23c/confidence.py 8b5f30b9da56c3f0, solution_v23c/cue_llr.json 88d624d0da25a90f, solution_v23c/horizon_drift.json 4426fadb138b5aaa, solution_v23c/osm_infra.json 238bfb20563cac16, solution_v23c/osm_map.py d4a846d28245495f, solution_v23c/params.py 92aab1a5fd8069d6, solution_v23c/perception.py b600271f042b5550, solution_v23c/pitch_row_model.json a9166598f5df8657, solution_v23c/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 1404ec869705de7d

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | 93.2 | 94.9 | 1.0 | 0 | 0 | 0 | 56/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 569.9 | 569.9 | 0.703 | 1 | 0 | 0 | 59/59 | 60/60 | 106/119 | 31/126 | - |
| R2_person_a | as_person | 323.8 | 325.5 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 74/119 | 0/126 | - |
| R4_block | any_class | 654.3 | 654.3 | 0.691 | 3 | 0 | 0 | 59/59 | 57/60 | 106/119 | 64/176 | - |
| R1_person_a | any_class | 743.3 | 743.3 | 0.751 | 1 | 0 | 0 | 42/42 | 60/60 | 119/119 | 86/190 | 31/39 |
| R1_person_a | as_person | 174.3 | 169.2 | 0.885 | 1 | 0 | 0 | 42/42 | 35/60 | 0/119 | 0/190 | 0/39 |
| person_near | any_class | 802.0 | 803.6 | 0.979 | 0 | 0 | 0 | - | - | - | 171/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | 429.9 | 431.6 | 0.5 | 0 | 0 | 0 | - | - | 5/28 | 18/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 0-100: +0.04 / 0.16 (56)
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.02 / 0.14 (60); 200-400: -0.09 / 0.17 (106); 400-700: +0.08 / 0.24 (31)
- R4_block: 0-100: -0.02 / 0.06 (59); 100-200: -0.09 / 0.13 (57); 200-400: -0.21 / 0.25 (106); 400-700: +0.01 / 0.41 (64)
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: -0.02 / 0.14 (60); 200-400: -0.15 / 0.17 (119); 400-700: +0.10 / 0.17 (86); 700+: +0.16 / 0.17 (31)
- person_near: 400-700: -0.25 / 0.32 (171); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 4.6 s under false alarm (5.1 % of the ride).** Secondary: 1 episodes, 23 rows in 23 frames (5.1 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 73.

- r2@turnout_2: 23 frames, 80.8-85.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | 93.2 | 94.9 | 1.0 | 0 | 0 | 0 | 56/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 370.9 | 357.5 | 0.973 | 1 | 0 | 0 | 59/59 | 60/60 | 96/119 | 0/126 | - |
| R2_person_a | as_person | 323.8 | 325.5 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 74/119 | 0/126 | - |
| R4_block | any_class | 416.6 | 418.3 | 0.468 | 1 | 0 | 0 | 0/59 | 9/60 | 97/119 | 10/176 | - |
| R1_person_a | any_class | 424.9 | 426.6 | 0.445 | 3 | 0 | 0 | 42/42 | 35/60 | 13/119 | 15/190 | 0/39 |
| R1_person_a | as_person | 174.3 | 169.2 | 0.885 | 1 | 0 | 0 | 42/42 | 35/60 | 0/119 | 0/190 | 0/39 |
| person_near | any_class | 426.9 | None | 0.071 | 0 | 0 | 0 | - | - | - | 1/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 0-100: +0.04 / 0.16 (56)
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.02 / 0.14 (60); 200-400: -0.09 / 0.17 (96)
- R4_block: 100-200: -0.13 / 0.13 (9); 200-400: -0.21 / 0.25 (97); 400-700: -0.20 / 0.21 (10)
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: +0.01 / 0.10 (35); 200-400: -0.16 / 0.20 (13); 400-700: -0.17 / 0.20 (15)
- person_near: 400-700: -0.35 / 0.35 (1)
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 73.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | 93.2 | 94.9 | 1.0 | 0 | 0 | 0 | 56/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 327.2 | 328.9 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 76/119 | 0/126 | - |
| R2_person_a | as_person | 323.8 | 325.5 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 74/119 | 0/126 | - |
| R4_block | any_class | 403.2 | 404.9 | 0.229 | 0 | 0 | 0 | 0/59 | 0/60 | 53/119 | 2/176 | - |
| R1_person_a | any_class | 145.7 | 147.3 | 1.0 | 0 | 0 | 0 | 42/42 | 28/60 | 0/119 | 0/190 | 0/39 |
| R1_person_a | as_person | 145.7 | 147.3 | 1.0 | 0 | 0 | 0 | 42/42 | 28/60 | 0/119 | 0/190 | 0/39 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 0-100: +0.04 / 0.16 (56)
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.02 / 0.14 (60); 200-400: -0.09 / 0.17 (76)
- R4_block: 200-400: -0.23 / 0.27 (53); 400-700: -0.01 / 0.01 (2)
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: +0.01 / 0.04 (28)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 54.


Confidence AUC, hazard rows vs other rows: 0.991 (n = 1898 / 23).
