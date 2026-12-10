# Own evaluation: `runs/suite/f23c__scenF__night.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23c/band_width.json 1c5fa650b2ae6c59, solution_v23c/calibration.json 692be82c70270274, solution_v23c/camera.py b633831bdf1ae1fa, solution_v23c/confidence.py 8b5f30b9da56c3f0, solution_v23c/cue_llr.json 88d624d0da25a90f, solution_v23c/horizon_drift.json 4426fadb138b5aaa, solution_v23c/osm_infra.json 238bfb20563cac16, solution_v23c/osm_map.py d4a846d28245495f, solution_v23c/params.py 92aab1a5fd8069d6, solution_v23c/perception.py b600271f042b5550, solution_v23c/pitch_row_model.json a9166598f5df8657, solution_v23c/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results afa459ab85029956

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | 93.2 | 94.9 | 1.0 | 0 | 0 | 0 | 56/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 364.2 | 365.9 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 98/119 | 0/126 | - |
| R2_person_a | as_person | 236.3 | 238.0 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 22/119 | 0/126 | - |
| R4_block | any_class | 448.6 | 450.3 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 29/176 | - |
| R1_person_a | any_class | 537.6 | 539.3 | 1.0 | 0 | 0 | 0 | 42/42 | 60/60 | 119/119 | 82/190 | 0/39 |
| R1_person_a | as_person | 310.5 | 122.1 | 0.339 | 1 | 0 | 0 | 42/42 | 13/60 | 2/119 | 0/190 | 0/39 |
| person_near | any_class | 802.0 | 803.6 | 0.992 | 0 | 0 | 0 | - | - | - | 174/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 937.9 | 939.6 | 0.993 | 0 | 0 | 0 | - | - | - | 159/161 | 142/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 992.6 | 994.3 | 0.997 | 0 | 0 | 0 | - | - | - | 128/129 | 174/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 0-100: +0.04 / 0.16 (56)
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.02 / 0.14 (60); 200-400: -0.09 / 0.17 (98)
- R4_block: 0-100: -0.02 / 0.06 (59); 100-200: -0.09 / 0.13 (60); 200-400: -0.21 / 0.24 (119); 400-700: -0.20 / 0.22 (29)
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: -0.02 / 0.14 (60); 200-400: -0.15 / 0.17 (119); 400-700: +0.10 / 0.17 (82)
- person_near: 400-700: -0.26 / 0.34 (174); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.74 (159); 700+: -0.92 / 1.02 (142)
- tripod: 400-700: +0.13 / 0.18 (128); 700+: -0.10 / 0.15 (174)

**False alarms (conf>=0): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | 93.2 | 94.9 | 1.0 | 0 | 0 | 0 | 56/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 236.3 | 238.0 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 22/119 | 0/126 | - |
| R2_person_a | as_person | 236.3 | 238.0 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 22/119 | 0/126 | - |
| R4_block | any_class | 357.7 | 359.4 | 0.108 | 1 | 0 | 0 | 0/59 | 0/60 | 23/119 | 0/176 | - |
| R1_person_a | any_class | 411.4 | 413.1 | 0.307 | 3 | 0 | 0 | 42/42 | 13/60 | 8/119 | 7/190 | 0/39 |
| R1_person_a | as_person | 310.5 | 122.1 | 0.339 | 1 | 0 | 0 | 42/42 | 13/60 | 2/119 | 0/190 | 0/39 |
| person_near | any_class | 431.9 | 433.6 | 0.412 | 0 | 0 | 0 | - | - | - | 7/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 0-100: +0.04 / 0.16 (56)
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.02 / 0.14 (60); 200-400: -0.07 / 0.09 (22)
- R4_block: 200-400: -0.23 / 0.24 (23)
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: +0.04 / 0.04 (13); 200-400: -0.17 / 0.20 (8); 400-700: -0.17 / 0.17 (7)
- person_near: 400-700: -0.35 / 0.35 (7)
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | 91.5 | 93.2 | 0.891 | 0 | 0 | 0 | 49/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 233.0 | 227.9 | 0.986 | 0 | 0 | 0 | 59/59 | 60/60 | 18/119 | 0/126 | - |
| R2_person_a | as_person | 233.0 | 227.9 | 0.986 | 0 | 0 | 0 | 59/59 | 60/60 | 18/119 | 0/126 | - |
| R4_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/176 | - |
| R1_person_a | any_class | 113.7 | 115.4 | 1.0 | 0 | 0 | 0 | 42/42 | 9/60 | 0/119 | 0/190 | 0/39 |
| R1_person_a | as_person | 113.7 | 115.4 | 1.0 | 0 | 0 | 0 | 42/42 | 9/60 | 0/119 | 0/190 | 0/39 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 0-100: +0.04 / 0.16 (49)
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.02 / 0.14 (60); 200-400: -0.07 / 0.09 (18)
- R4_block: 
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: +0.04 / 0.04 (9)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


