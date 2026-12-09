# Own evaluation: `runs\synth_v5_scenA.csv`

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 576.4 | 576.4 | 0.503 | 2 | 0 | 0 | 60/60 | 59/59 | 31/119 | 35/130 | - |
| P1 | as_person | 251.2 | 252.9 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 31/119 | 0/130 | - |
| P2 | any_class | 783.1 | 784.2 | 0.462 | 1 | 0 | 0 | 0/11 | 0/59 | 0/119 | 137/179 | 66/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 676.4 | 676.4 | 0.576 | 3 | 0 | 0 | 0/59 | 39/60 | 78/118 | 129/190 | - |
| person_near | any_class | 802.0 | 803.6 | 0.789 | 0 | 0 | 0 | - | - | - | 126/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 0.893 | 0 | 0 | 0 | - | - | - | 128/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 0.998 | 0 | 0 | 0 | - | - | - | 128/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | 791.5 | 793.2 | 0.973 | 0 | 0 | 0 | - | - | 21/28 | 178/178 | 55/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.18 / 0.18 (31); 400-700: +0.15 / 0.18 (35)
- P2: 400-700: -0.08 / 0.11 (137); 700+: +0.00 / 0.05 (66)
- person_near: 400-700: -0.27 / 0.31 (126); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.71 (128); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (128); 700+: -0.09 / 0.16 (293)

False alarms (conf>=0): 2 episodes, 500 rows in 383 frames (85.1 % of frames); 1.34 / min, 95 % CI [0.16, 4.83] / min, [0.34, 10.12] / km. Person-class rows not on a person: 68.

- r13@phantom: 246 frames, 0.0-69.2 s
- r2@turnout_2: 254 frames, 37.8-88.4 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 246.2 | 247.9 | 0.966 | 0 | 0 | 0 | 60/60 | 57/59 | 25/119 | 0/130 | - |
| P1 | as_person | 246.2 | 247.9 | 0.966 | 0 | 0 | 0 | 60/60 | 57/59 | 25/119 | 0/130 | - |
| P2 | any_class | 560.4 | 560.4 | 0.123 | 0 | 0 | 0 | 0/11 | 0/59 | 0/119 | 35/179 | 0/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 294.1 | 294.1 | 0.12 | 0 | 0 | 0 | 0/59 | 0/60 | 21/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1129.1 | 1130.3 | 0.43 | 2 | 0 | 0 | - | - | - | 35/129 | 132/321 |
| turnout_2 (non-hazard) | any_class | 471.9 | 473.6 | 0.746 | 0 | 0 | 0 | - | - | 10/28 | 43/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: +0.08 / 0.32 (57); 200-400: -0.18 / 0.18 (25)
- P2: 400-700: -0.09 / 0.12 (35)
- person_near: 
- person_far: 
- tripod: 400-700: +0.14 / 0.18 (35); 700+: -0.13 / 0.16 (132)

False alarms (conf>=0.5): 2 episodes, 74 rows in 74 frames (16.4 % of frames); 1.34 / min, 95 % CI [0.16, 4.83] / min, [0.34, 10.12] / km. Person-class rows not on a person: 21.

- r13@phantom: 21 frames, 50.4-54.6 s
- r2@turnout_2: 53 frames, 75.8-86.2 s

Confidence AUC, hazard rows vs other rows: 0.591 (n = 1271 / 500).
