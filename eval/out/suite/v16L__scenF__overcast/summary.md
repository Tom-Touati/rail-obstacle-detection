# Own evaluation: `runs/suite/v16__scenF__overcast.csv`

Solution files (sha256, first 16 hex): solution/band_width.json b084755da59c8978, solution/calibration.json a45c6a03ef87553f, solution/camera.py 2291c18eaa7b09d4, solution/confidence.py 360b373a9d8fa4c1, solution/cue_llr.json 17c4dfe9c4106958, solution/osm_infra.json b32e30c4cfd7ddfe, solution/osm_map.py d4a846d28245495f, solution/params.py b2265949e88d0c57, solution/perception.py e9a0c3e3eacf4747, solution/pitch_row_model.json e55508f2ee5efa57, solution/tracking.py 7905da0f335802b6, results 94382fe5f15ee7d7

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | 93.2 | 94.9 | 1.0 | 0 | 0 | 0 | 56/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 569.9 | 569.9 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 126/126 | - |
| R2_person_a | as_person | 354.1 | 355.8 | 0.953 | 1 | 0 | 0 | 59/59 | 60/60 | 82/119 | 0/126 | - |
| R4_block | any_class | 654.3 | 654.3 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 176/176 | - |
| R1_person_a | any_class | 743.3 | 743.3 | 1.0 | 0 | 0 | 0 | 42/42 | 60/60 | 119/119 | 190/190 | 39/39 |
| R1_person_a | as_person | 194.4 | 196.1 | 1.0 | 0 | 0 | 0 | 42/42 | 57/60 | 0/119 | 0/190 | 0/39 |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | 413.1 | 414.7 | 0.472 | 0 | 0 | 0 | - | - | 9/28 | 8/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 0-100: +0.04 / 0.16 (56)
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.02 / 0.14 (60); 200-400: -0.10 / 0.17 (119); 400-700: +0.13 / 0.24 (126)
- R4_block: 0-100: -0.02 / 0.06 (59); 100-200: -0.09 / 0.13 (60); 200-400: -0.21 / 0.24 (119); 400-700: +0.26 / 0.41 (176)
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: -0.02 / 0.14 (60); 200-400: -0.15 / 0.17 (119); 400-700: +0.07 / 0.14 (190); 700+: +0.16 / 0.17 (39)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 3.4 s under false alarm (3.8 % of the ride).** Secondary: 1 episodes, 17 rows in 17 frames (3.8 % of frames); 0.67 / min, 95 % CI [np.float64(0.02), np.float64(3.72)] / min, [np.float64(0.04), np.float64(7.81)] / km. Person-class rows not on a person: 96.

- r2@turnout_2: 17 frames, 82.8-86.0 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | 93.2 | 94.9 | 1.0 | 0 | 0 | 0 | 56/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 401.1 | 402.9 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 1/126 | - |
| R2_person_a | as_person | 354.1 | 355.8 | 0.953 | 1 | 0 | 0 | 59/59 | 60/60 | 82/119 | 0/126 | - |
| R4_block | any_class | 468.8 | 470.5 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 41/176 | - |
| R1_person_a | any_class | 347.5 | 349.2 | 0.874 | 1 | 0 | 0 | 42/42 | 58/60 | 66/119 | 0/190 | 0/39 |
| R1_person_a | as_person | 194.4 | 196.1 | 1.0 | 0 | 0 | 0 | 42/42 | 57/60 | 0/119 | 0/190 | 0/39 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 0-100: +0.04 / 0.16 (56)
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.02 / 0.14 (60); 200-400: -0.10 / 0.17 (119); 400-700: -0.17 / 0.17 (1)
- R4_block: 0-100: -0.02 / 0.06 (59); 100-200: -0.09 / 0.13 (60); 200-400: -0.21 / 0.24 (119); 400-700: -0.01 / 0.21 (41)
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: -0.02 / 0.14 (58); 200-400: -0.15 / 0.17 (66)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, np.float64(2.46)] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 96.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | 93.2 | 94.9 | 1.0 | 0 | 0 | 0 | 56/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 391.1 | 392.8 | 0.991 | 0 | 0 | 0 | 59/59 | 60/60 | 112/119 | 0/126 | - |
| R2_person_a | as_person | 354.1 | 355.8 | 0.953 | 1 | 0 | 0 | 59/59 | 60/60 | 82/119 | 0/126 | - |
| R4_block | any_class | 450.3 | 452.0 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 30/176 | - |
| R1_person_a | any_class | 329.0 | 194.4 | 0.564 | 1 | 0 | 0 | 42/42 | 56/60 | 3/119 | 0/190 | 0/39 |
| R1_person_a | as_person | 192.8 | 194.4 | 1.0 | 0 | 0 | 0 | 42/42 | 56/60 | 0/119 | 0/190 | 0/39 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 0-100: +0.04 / 0.16 (56)
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.02 / 0.14 (60); 200-400: -0.10 / 0.17 (112)
- R4_block: 0-100: -0.02 / 0.06 (59); 100-200: -0.09 / 0.13 (60); 200-400: -0.21 / 0.24 (119); 400-700: -0.11 / 0.22 (30)
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: -0.02 / 0.14 (56); 200-400: -0.17 / 0.17 (3)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, np.float64(2.46)] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 96.


Confidence AUC, hazard rows vs other rows: 0.853 (n = 2251 / 17).
