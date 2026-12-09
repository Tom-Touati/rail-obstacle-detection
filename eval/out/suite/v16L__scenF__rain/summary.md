# Own evaluation: `runs/suite/v16__scenF__rain.csv`

Solution files (sha256, first 16 hex): solution/band_width.json b084755da59c8978, solution/calibration.json a45c6a03ef87553f, solution/camera.py 2291c18eaa7b09d4, solution/confidence.py 360b373a9d8fa4c1, solution/cue_llr.json 17c4dfe9c4106958, solution/osm_infra.json b32e30c4cfd7ddfe, solution/osm_map.py d4a846d28245495f, solution/params.py b2265949e88d0c57, solution/perception.py e9a0c3e3eacf4747, solution/pitch_row_model.json e55508f2ee5efa57, solution/tracking.py 7905da0f335802b6, results 14511ebedc490ce4

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | 93.2 | 94.9 | 1.0 | 0 | 0 | 0 | 56/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 569.9 | 569.9 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 126/126 | - |
| R2_person_a | as_person | 322.1 | 268.3 | 0.839 | 1 | 0 | 0 | 59/59 | 59/60 | 43/119 | 0/126 | - |
| R4_block | any_class | 654.3 | 654.3 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 176/176 | - |
| R1_person_a | any_class | 743.3 | 743.3 | 1.0 | 0 | 0 | 0 | 42/42 | 60/60 | 119/119 | 190/190 | 39/39 |
| R1_person_a | as_person | 456.8 | 458.5 | 0.447 | 2 | 0 | 0 | 42/42 | 54/60 | 10/119 | 8/190 | 0/39 |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | 403.0 | 404.7 | 0.2 | 0 | 0 | 0 | - | - | 4/28 | 2/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 0-100: +0.04 / 0.16 (56)
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.02 / 0.14 (60); 200-400: -0.10 / 0.17 (119); 400-700: +0.13 / 0.24 (126)
- R4_block: 0-100: -0.02 / 0.06 (59); 100-200: -0.09 / 0.13 (60); 200-400: -0.21 / 0.24 (119); 400-700: +0.26 / 0.41 (176)
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: -0.02 / 0.14 (60); 200-400: -0.15 / 0.17 (119); 400-700: +0.07 / 0.14 (190); 700+: +0.16 / 0.17 (39)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 1.2 s under false alarm (1.3 % of the ride).** Secondary: 1 episodes, 6 rows in 6 frames (1.3 % of frames); 0.67 / min, 95 % CI [np.float64(0.02), np.float64(3.72)] / min, [np.float64(0.04), np.float64(7.81)] / km. Person-class rows not on a person: 123.

- r2@turnout_2: 6 frames, 84.0-85.0 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | 93.2 | 94.9 | 1.0 | 0 | 0 | 0 | 56/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 476.1 | 477.7 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 46/126 | - |
| R2_person_a | as_person | 322.1 | 268.3 | 0.839 | 1 | 0 | 0 | 59/59 | 59/60 | 43/119 | 0/126 | - |
| R4_block | any_class | 446.9 | 448.6 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 28/176 | - |
| R1_person_a | any_class | 458.5 | 460.2 | 0.809 | 2 | 0 | 0 | 42/42 | 55/60 | 75/119 | 35/190 | 0/39 |
| R1_person_a | as_person | 456.8 | 458.5 | 0.447 | 2 | 0 | 0 | 42/42 | 54/60 | 10/119 | 8/190 | 0/39 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 0-100: +0.04 / 0.16 (56)
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.02 / 0.14 (60); 200-400: -0.10 / 0.17 (119); 400-700: +0.01 / 0.20 (46)
- R4_block: 0-100: -0.02 / 0.06 (59); 100-200: -0.09 / 0.13 (60); 200-400: -0.21 / 0.24 (119); 400-700: -0.20 / 0.22 (28)
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: -0.02 / 0.14 (55); 200-400: -0.15 / 0.17 (75); 400-700: +0.00 / 0.19 (35)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, np.float64(2.46)] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 123.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | 93.2 | 94.9 | 1.0 | 0 | 0 | 0 | 56/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 473.0 | 474.6 | 0.933 | 2 | 0 | 0 | 59/59 | 60/60 | 119/119 | 25/126 | - |
| R2_person_a | as_person | 322.1 | 268.3 | 0.839 | 1 | 0 | 0 | 59/59 | 59/60 | 43/119 | 0/126 | - |
| R4_block | any_class | 418.3 | 420.0 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 11/176 | - |
| R1_person_a | any_class | 329.0 | 330.7 | 0.503 | 2 | 0 | 0 | 42/42 | 43/60 | 5/119 | 0/190 | 0/39 |
| R1_person_a | as_person | 329.0 | 330.7 | 0.503 | 2 | 0 | 0 | 42/42 | 43/60 | 5/119 | 0/190 | 0/39 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 0-100: +0.04 / 0.16 (56)
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.02 / 0.14 (60); 200-400: -0.10 / 0.17 (119); 400-700: +0.13 / 0.20 (25)
- R4_block: 0-100: -0.02 / 0.06 (59); 100-200: -0.09 / 0.13 (60); 200-400: -0.21 / 0.24 (119); 400-700: -0.20 / 0.21 (11)
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: +0.00 / 0.12 (43); 200-400: -0.17 / 0.17 (5)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, np.float64(2.46)] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 109.


Confidence AUC, hazard rows vs other rows: 1.0 (n = 2251 / 6).
