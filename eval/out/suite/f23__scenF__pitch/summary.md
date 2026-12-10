# Own evaluation: `runs/suite/f23__scenF__pitch.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23/band_width.json 1c5fa650b2ae6c59, solution_v23/calibration.json 692be82c70270274, solution_v23/camera.py 4f907fcdf74a4f3e, solution_v23/confidence.py 8b5f30b9da56c3f0, solution_v23/cue_llr.json 88d624d0da25a90f, solution_v23/horizon_drift.json 4426fadb138b5aaa, solution_v23/osm_infra.json 238bfb20563cac16, solution_v23/osm_map.py d4a846d28245495f, solution_v23/params.py d2581e2b1e11df12, solution_v23/perception.py b600271f042b5550, solution_v23/pitch_row_model.json a9166598f5df8657, solution_v23/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results c1da4942d8960ce4

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | 93.2 | 94.9 | 1.0 | 0 | 0 | 0 | 56/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 569.9 | 569.9 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 126/126 | - |
| R2_person_a | as_person | 355.8 | 357.5 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 93/119 | 0/126 | - |
| R4_block | any_class | 654.3 | 654.3 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 176/176 | - |
| R1_person_a | any_class | 743.3 | 743.3 | 1.0 | 0 | 0 | 0 | 42/42 | 60/60 | 119/119 | 190/190 | 39/39 |
| R1_person_a | as_person | 194.4 | 196.1 | 1.0 | 0 | 0 | 0 | 42/42 | 57/60 | 0/119 | 0/190 | 0/39 |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | 431.9 | 433.6 | 0.824 | 0 | 0 | 0 | - | - | - | 14/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 0-100: +0.04 / 0.16 (56)
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.02 / 0.14 (60); 200-400: -0.10 / 0.17 (119); 400-700: +0.13 / 0.24 (126)
- R4_block: 0-100: -0.02 / 0.06 (59); 100-200: -0.09 / 0.13 (60); 200-400: -0.21 / 0.24 (119); 400-700: +0.26 / 0.41 (176)
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: -0.02 / 0.14 (60); 200-400: -0.15 / 0.17 (119); 400-700: +0.07 / 0.14 (190); 700+: +0.16 / 0.17 (39)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 67.


## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | None | None | - | - | - | - | 0/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 482.1 | 483.6 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 50/126 | - |
| R2_person_a | as_person | 355.8 | 357.5 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 93/119 | 0/126 | - |
| R4_block | any_class | 477.2 | 478.9 | 0.496 | 0 | 0 | 0 | 0/59 | 0/60 | 95/119 | 46/176 | - |
| R1_person_a | any_class | 485.5 | 487.1 | 0.551 | 2 | 0 | 0 | 42/42 | 58/60 | 5/119 | 45/190 | 0/39 |
| R1_person_a | as_person | 194.4 | 196.1 | 1.0 | 0 | 0 | 0 | 42/42 | 57/60 | 0/119 | 0/190 | 0/39 |
| person_near | any_class | 435.3 | 437.0 | 1.0 | 0 | 0 | 0 | - | - | - | 19/176 | 0/274 |
| person_near | as_person | 431.9 | 433.6 | 0.824 | 0 | 0 | 0 | - | - | - | 14/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.02 / 0.14 (60); 200-400: -0.10 / 0.17 (119); 400-700: +0.02 / 0.20 (50)
- R4_block: 200-400: -0.21 / 0.25 (95); 400-700: -0.01 / 0.21 (46)
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: -0.02 / 0.14 (58); 200-400: -0.17 / 0.20 (5); 400-700: +0.01 / 0.17 (45)
- person_near: 400-700: -0.35 / 0.55 (19)
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 67.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | None | None | - | - | - | - | 0/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 477.7 | 479.2 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 47/126 | - |
| R2_person_a | as_person | 355.8 | 357.5 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 93/119 | 0/126 | - |
| R4_block | any_class | 461.9 | 463.8 | 0.375 | 0 | 0 | 0 | 0/59 | 0/60 | 66/119 | 37/176 | - |
| R1_person_a | any_class | 192.8 | 194.4 | 1.0 | 0 | 0 | 0 | 42/42 | 56/60 | 0/119 | 0/190 | 0/39 |
| R1_person_a | as_person | 192.8 | 194.4 | 1.0 | 0 | 0 | 0 | 42/42 | 56/60 | 0/119 | 0/190 | 0/39 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.02 / 0.14 (60); 200-400: -0.10 / 0.17 (119); 400-700: +0.02 / 0.20 (47)
- R4_block: 200-400: -0.23 / 0.26 (66); 400-700: -0.02 / 0.21 (37)
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: -0.02 / 0.14 (56)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 67.


