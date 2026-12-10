# Own evaluation: `runs/suite/f23__scenF__fog.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23/band_width.json 1c5fa650b2ae6c59, solution_v23/calibration.json 692be82c70270274, solution_v23/camera.py 4f907fcdf74a4f3e, solution_v23/confidence.py 8b5f30b9da56c3f0, solution_v23/cue_llr.json 88d624d0da25a90f, solution_v23/horizon_drift.json 4426fadb138b5aaa, solution_v23/osm_infra.json 238bfb20563cac16, solution_v23/osm_map.py d4a846d28245495f, solution_v23/params.py d2581e2b1e11df12, solution_v23/perception.py b600271f042b5550, solution_v23/pitch_row_model.json a9166598f5df8657, solution_v23/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 12f917f6cf0c7419

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | 93.2 | 94.9 | 1.0 | 0 | 0 | 0 | 56/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 295.2 | 296.9 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 57/119 | 0/126 | - |
| R2_person_a | as_person | 127.0 | 113.5 | 0.908 | 1 | 0 | 0 | 59/59 | 10/60 | 0/119 | 0/126 | - |
| R4_block | any_class | 379.6 | 381.3 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 107/119 | 0/176 | - |
| R1_person_a | any_class | 743.3 | 470.3 | 0.469 | 3 | 0 | 0 | 42/42 | 57/60 | 96/119 | 15/190 | 1/39 |
| R1_person_a | as_person | 303.8 | 305.5 | 0.335 | 1 | 0 | 0 | 42/42 | 9/60 | 4/119 | 0/190 | 0/39 |
| person_near | any_class | 802.0 | 803.6 | 0.966 | 0 | 0 | 0 | - | - | - | 168/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 868.9 | 870.6 | 0.969 | 0 | 0 | 0 | - | - | - | 153/161 | 101/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 0-100: +0.04 / 0.16 (56)
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.02 / 0.14 (60); 200-400: -0.07 / 0.10 (57)
- R4_block: 0-100: -0.02 / 0.06 (59); 100-200: -0.09 / 0.13 (60); 200-400: -0.21 / 0.25 (107)
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: -0.02 / 0.14 (57); 200-400: -0.10 / 0.17 (96); 400-700: -0.17 / 0.19 (15); 700+: +0.17 / 0.17 (1)
- person_near: 400-700: -0.25 / 0.32 (168); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.72 (153); 700+: -0.89 / 0.99 (101)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | 79.8 | 81.5 | 0.688 | 0 | 0 | 0 | 33/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 127.0 | 113.5 | 0.908 | 1 | 0 | 0 | 59/59 | 10/60 | 0/119 | 0/126 | - |
| R2_person_a | as_person | 127.0 | 113.5 | 0.908 | 1 | 0 | 0 | 59/59 | 10/60 | 0/119 | 0/126 | - |
| R4_block | any_class | 335.9 | 337.6 | 0.07 | 1 | 0 | 0 | 0/59 | 0/60 | 14/119 | 0/176 | - |
| R1_person_a | any_class | 408.1 | 404.7 | 0.274 | 2 | 0 | 0 | 42/42 | 9/60 | 8/119 | 3/190 | 0/39 |
| R1_person_a | as_person | 303.8 | 305.5 | 0.335 | 1 | 0 | 0 | 42/42 | 9/60 | 4/119 | 0/190 | 0/39 |
| person_near | any_class | 430.3 | 431.9 | 0.5 | 0 | 0 | 0 | - | - | - | 8/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 0-100: +0.10 / 0.16 (33)
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.01 / 0.05 (10)
- R4_block: 200-400: -0.21 / 0.23 (14)
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: +0.04 / 0.04 (9); 200-400: -0.17 / 0.18 (8); 400-700: -0.17 / 0.17 (3)
- person_near: 400-700: -0.35 / 0.41 (8)
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | None | None | - | - | - | - | 0/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 108.5 | 110.1 | 1.0 | 0 | 0 | 0 | 59/59 | 6/60 | 0/119 | 0/126 | - |
| R2_person_a | as_person | 108.5 | 110.1 | 1.0 | 0 | 0 | 0 | 59/59 | 6/60 | 0/119 | 0/126 | - |
| R4_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/176 | - |
| R1_person_a | any_class | 110.4 | 112.0 | 1.0 | 0 | 0 | 0 | 42/42 | 7/60 | 0/119 | 0/190 | 0/39 |
| R1_person_a | as_person | 110.4 | 112.0 | 1.0 | 0 | 0 | 0 | 42/42 | 7/60 | 0/119 | 0/190 | 0/39 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.01 / 0.05 (6)
- R4_block: 
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: +0.04 / 0.04 (7)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


