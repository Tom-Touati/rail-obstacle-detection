# Own evaluation: `runs\synth_v8_scenA.csv`

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 576.4 | 576.4 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 119/119 | 130/130 | - |
| P1 | as_person | 258.0 | 259.7 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 35/119 | 0/130 | - |
| P2 | any_class | 786.7 | 787.9 | 0.731 | 0 | 0 | 0 | 0/11 | 0/59 | 70/119 | 179/179 | 74/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 676.4 | 676.4 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 118/118 | 190/190 | - |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | 791.5 | 793.2 | 1.0 | 0 | 0 | 0 | - | - | 28/28 | 178/178 | 55/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: +0.02 / 0.18 (119); 400-700: +0.10 / 0.17 (130)
- P2: 200-400: +0.04 / 0.05 (70); 400-700: -0.08 / 0.11 (179); 700+: +0.00 / 0.06 (74)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

False alarms (conf>=0): 2 episodes, 688 rows in 450 frames (100.0 % of frames); 1.34 / min, 95 % CI [0.16, 4.83] / min, [0.34, 10.12] / km. Person-class rows not on a person: 110.

- r13@phantom: 427 frames, 0.0-85.2 s
- r2@turnout_2: 261 frames, 37.8-89.8 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 247.9 | 249.6 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 29/119 | 0/130 | - |
| P1 | as_person | 247.9 | 249.6 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 29/119 | 0/130 | - |
| P2 | any_class | 543.6 | 545.3 | 0.036 | 1 | 0 | 0 | 0/11 | 0/59 | 0/119 | 10/179 | 0/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 663.1 | 395.0 | 0.139 | 3 | 0 | 0 | 0/59 | 0/60 | 57/118 | 1/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 937.9 | 939.6 | 0.373 | 1 | 0 | 0 | - | - | - | 44/161 | 69/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1160.3 | 1161.4 | 0.861 | 1 | 0 | 0 | - | - | - | 86/129 | 273/321 |
| turnout_2 (non-hazard) | any_class | 779.8 | 781.4 | 0.524 | 2 | 0 | 0 | - | - | 21/28 | 72/178 | 40/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.18 / 0.18 (29)
- P2: 400-700: -0.09 / 0.12 (10)
- person_near: 
- person_far: 400-700: -0.65 / 0.72 (44); 700+: -0.96 / 1.09 (69)
- tripod: 400-700: +0.13 / 0.18 (86); 700+: -0.10 / 0.16 (273)

False alarms (conf>=0.3): 2 episodes, 191 rows in 176 frames (39.1 % of frames); 1.34 / min, 95 % CI [0.16, 4.83] / min, [0.34, 10.12] / km. Person-class rows not on a person: 57.

- r13@phantom: 58 frames, 2.2-60.2 s
- r2@turnout_2: 133 frames, 39.2-88.4 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 244.5 | 246.2 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 27/119 | 0/130 | - |
| P1 | as_person | 244.5 | 246.2 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 27/119 | 0/130 | - |
| P2 | any_class | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 278.9 | None | 0.006 | 0 | 0 | 0 | 0/59 | 0/60 | 1/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 907.6 | None | 0.004 | 0 | 0 | 0 | - | - | - | 0/161 | 1/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1126.6 | 1127.9 | 0.404 | 4 | 0 | 0 | - | - | - | 31/129 | 125/321 |
| turnout_2 (non-hazard) | any_class | 482.0 | 483.7 | 0.831 | 0 | 0 | 0 | - | - | 15/28 | 49/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.18 / 0.18 (27)
- P2: 
- person_near: 
- person_far: 700+: -0.93 / 0.93 (1)
- tripod: 400-700: +0.13 / 0.14 (31); 700+: -0.13 / 0.16 (125)

False alarms (conf>=0.5): 2 episodes, 65 rows in 65 frames (14.4 % of frames); 1.34 / min, 95 % CI [0.16, 4.83] / min, [0.34, 10.12] / km. Person-class rows not on a person: 1.

- r13@phantom: 1 frames, 52.2-52.2 s
- r2@turnout_2: 64 frames, 74.6-87.2 s

Confidence AUC, hazard rows vs other rows: 0.573 (n = 1658 / 688).
