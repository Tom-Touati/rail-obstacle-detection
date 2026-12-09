# Own evaluation: `runs\synth_v5_scenB.csv`

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P3 | any_class | 166.6 | 96.1 | 0.46 | 1 | 1 | 0 | 44/60 | 2/59 | 0/119 | 0/160 | - |
| P3 | as_person | 166.6 | 96.1 | 0.46 | 1 | 1 | 0 | 44/60 | 2/59 | 0/119 | 0/160 | - |
| P4 | any_class | 236.1 | 237.8 | 1.0 | 0 | 0 | 0 | 35/35 | 59/59 | 22/119 | 0/186 | 0/51 |
| P4 | as_person | 155.4 | 157.1 | 1.0 | 0 | 0 | 0 | 35/35 | 33/59 | 0/119 | 0/186 | 0/51 |
| person_near | any_class | 802.0 | 803.6 | 0.789 | 0 | 0 | 0 | - | - | - | 126/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 0.89 | 0 | 0 | 0 | - | - | - | 127/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 0.995 | 0 | 0 | 0 | - | - | - | 127/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | 791.5 | 793.2 | 0.739 | 0 | 0 | 0 | - | - | 0/28 | 138/178 | 55/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P3: 0-100: +2.13 / 3.01 (44); 100-200: -2.10 / 2.76 (2)
- P4: 0-100: +0.04 / 0.04 (35); 100-200: +0.08 / 0.15 (59); 200-400: +0.13 / 0.20 (22)
- person_near: 400-700: -0.27 / 0.31 (126); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.71 (127); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (127); 700+: -0.09 / 0.16 (293)

False alarms (conf>=0): 2 episodes, 224 rows in 193 frames (42.9 % of frames); 1.34 / min, 95 % CI [0.16, 4.83] / min, [0.34, 10.12] / km. Person-class rows not on a person: 31.

- r2@turnout_2: 193 frames, 37.8-76.2 s
- c38@nothing: 31 frames, 62.0-68.0 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P3 | any_class | 166.6 | 96.1 | 0.46 | 1 | 1 | 0 | 44/60 | 2/59 | 0/119 | 0/160 | - |
| P3 | as_person | 166.6 | 96.1 | 0.46 | 1 | 1 | 0 | 44/60 | 2/59 | 0/119 | 0/160 | - |
| P4 | any_class | 150.4 | 152.1 | 1.0 | 0 | 0 | 0 | 35/35 | 30/59 | 0/119 | 0/186 | 0/51 |
| P4 | as_person | 150.4 | 152.1 | 1.0 | 0 | 0 | 0 | 35/35 | 30/59 | 0/119 | 0/186 | 0/51 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 909.3 | 911.0 | 0.091 | 0 | 0 | 0 | - | - | - | 0/161 | 26/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1110.5 | 1112.0 | 0.291 | 0 | 0 | 0 | - | - | - | 0/129 | 109/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P3: 0-100: +2.13 / 3.01 (44); 100-200: -2.10 / 2.76 (2)
- P4: 0-100: +0.04 / 0.04 (35); 100-200: +0.01 / 0.10 (30)
- person_near: 
- person_far: 700+: -0.93 / 0.99 (26)
- tripod: 700+: -0.13 / 0.16 (109)

False alarms (conf>=0.5): 1 episodes, 31 rows in 31 frames (6.9 % of frames); 0.67 / min, 95 % CI [0.02, 3.72] / min, [0.04, 7.81] / km. Person-class rows not on a person: 31.

- c38@nothing: 31 frames, 62.0-68.0 s

Confidence AUC, hazard rows vs other rows: 0.581 (n = 1043 / 224).
