# Own evaluation: `runs/suite/v13__scenF__pitch.csv`

Solution files (sha256, first 16 hex): solution/band_width.json b084755da59c8978, solution/calibration.json a45c6a03ef87553f, solution/camera.py 2291c18eaa7b09d4, solution/confidence.py 360b373a9d8fa4c1, solution/cue_llr.json 17c4dfe9c4106958, solution/osm_infra.json b32e30c4cfd7ddfe, solution/osm_map.py d4a846d28245495f, solution/params.py b2265949e88d0c57, solution/perception.py e9a0c3e3eacf4747, solution/pitch_row_model.json e55508f2ee5efa57, solution/tracking.py 7905da0f335802b6, results 463576d203c00da7

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | 93.2 | 94.9 | 1.0 | 0 | 0 | 0 | 56/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 569.9 | 569.9 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 126/126 | - |
| R2_person_a | as_person | 123.6 | 125.3 | 1.0 | 0 | 0 | 0 | 59/59 | 15/60 | 0/119 | 0/126 | - |
| R4_block | any_class | 654.3 | 654.3 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 176/176 | - |
| R1_person_a | any_class | 743.3 | 743.3 | 1.0 | 0 | 0 | 0 | 42/42 | 60/60 | 119/119 | 190/190 | 39/39 |
| R1_person_a | as_person | 137.3 | 139.0 | 0.969 | 0 | 0 | 0 | 42/42 | 21/60 | 0/119 | 0/190 | 0/39 |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | 791.5 | 793.2 | 1.0 | 0 | 0 | 0 | - | - | 28/28 | 178/178 | 55/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 0-100: +0.04 / 0.16 (56)
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.02 / 0.14 (60); 200-400: -0.10 / 0.17 (119); 400-700: +0.13 / 0.24 (126)
- R4_block: 0-100: -0.02 / 0.06 (59); 100-200: -0.09 / 0.13 (60); 200-400: -0.21 / 0.24 (119); 400-700: +0.26 / 0.41 (176)
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: -0.02 / 0.14 (60); 200-400: -0.15 / 0.17 (119); 400-700: +0.07 / 0.14 (190); 700+: +0.16 / 0.17 (39)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 52.2 s under false alarm (58.0 % of the ride).** Secondary: 4 episodes, 354 rows in 261 frames (58.0 % of frames); 2.67 / min, 95 % CI [np.float64(0.73), np.float64(6.84)] / min, [np.float64(1.53), np.float64(14.35)] / km. Person-class rows not on a person: 93.

- r2@turnout_2: 261 frames, 37.8-89.8 s
- c1@nothing: 43 frames, 38.0-53.0 s
- c3@nothing: 16 frames, 55.6-61.0 s
- c4@nothing: 34 frames, 72.0-79.4 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | 44.5 | 46.1 | 1.0 | 0 | 0 | 0 | 27/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 483.6 | 485.0 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 51/126 | - |
| R2_person_a | as_person | 123.6 | 125.3 | 1.0 | 0 | 0 | 0 | 59/59 | 15/60 | 0/119 | 0/126 | - |
| R4_block | any_class | 282.0 | 283.7 | 0.637 | 0 | 0 | 0 | 0/59 | 58/60 | 49/119 | 0/176 | - |
| R1_person_a | any_class | 487.1 | 488.8 | 0.725 | 1 | 0 | 0 | 42/42 | 56/60 | 68/119 | 32/190 | 0/39 |
| R1_person_a | as_person | 137.3 | 139.0 | 0.969 | 0 | 0 | 0 | 42/42 | 21/60 | 0/119 | 0/190 | 0/39 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 491.4 | 493.1 | 1.0 | 0 | 0 | 0 | - | - | - | 5/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 0-100: +0.04 / 0.16 (27)
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.02 / 0.14 (60); 200-400: -0.10 / 0.17 (119); 400-700: +0.02 / 0.20 (51)
- R4_block: 100-200: -0.09 / 0.13 (58); 200-400: -0.19 / 0.21 (49)
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: -0.02 / 0.14 (56); 200-400: -0.10 / 0.17 (68); 400-700: +0.10 / 0.14 (32)
- person_near: 
- person_far: 
- tripod: 400-700: -0.13 / 0.14 (5)

**False alarms (conf>=0.3): 18.6 s under false alarm (20.7 % of the ride).** Secondary: 3 episodes, 93 rows in 93 frames (20.7 % of frames); 2.0 / min, 95 % CI [np.float64(0.41), np.float64(5.86)] / min, [np.float64(0.87), np.float64(12.29)] / km. Person-class rows not on a person: 93.

- c1@nothing: 43 frames, 38.0-53.0 s
- c3@nothing: 16 frames, 55.6-61.0 s
- c4@nothing: 34 frames, 72.0-79.4 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3_barrier | any_class | 41.1 | 42.8 | 0.48 | 0 | 0 | 0 | 12/60 | 0/59 | 0/127 | 0/50 | - |
| R2_person_a | any_class | 468.2 | 469.8 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 41/126 | - |
| R2_person_a | as_person | 123.6 | 125.3 | 1.0 | 0 | 0 | 0 | 59/59 | 15/60 | 0/119 | 0/126 | - |
| R4_block | any_class | 256.8 | 258.5 | 0.588 | 0 | 0 | 0 | 0/59 | 56/60 | 34/119 | 0/176 | - |
| R1_person_a | any_class | 310.5 | 312.2 | 0.72 | 4 | 0 | 0 | 42/42 | 21/60 | 58/119 | 0/190 | 0/39 |
| R1_person_a | as_person | 117.1 | 118.8 | 1.0 | 0 | 0 | 0 | 42/42 | 11/60 | 0/119 | 0/190 | 0/39 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- R3_barrier: 0-100: +0.10 / 0.16 (12)
- R2_person_a: 0-100: -0.09 / 0.20 (59); 100-200: -0.02 / 0.14 (60); 200-400: -0.10 / 0.17 (119); 400-700: +0.00 / 0.18 (41)
- R4_block: 100-200: -0.10 / 0.13 (56); 200-400: -0.13 / 0.19 (34)
- R1_person_a: 0-100: +0.01 / 0.08 (42); 100-200: +0.01 / 0.04 (21); 200-400: -0.09 / 0.17 (58)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 18.6 s under false alarm (20.7 % of the ride).** Secondary: 3 episodes, 93 rows in 93 frames (20.7 % of frames); 2.0 / min, 95 % CI [np.float64(0.41), np.float64(5.86)] / min, [np.float64(0.87), np.float64(12.29)] / km. Person-class rows not on a person: 93.

- c1@nothing: 43 frames, 38.0-53.0 s
- c3@nothing: 16 frames, 55.6-61.0 s
- c4@nothing: 34 frames, 72.0-79.4 s

Confidence AUC, hazard rows vs other rows: 0.495 (n = 2251 / 354).
