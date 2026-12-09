# Own evaluation: `runs\synth_v8_scenB.csv`

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P3 | any_class | 176.8 | 178.5 | 0.302 | 1 | 0 | 0 | 25/60 | 7/59 | 0/119 | 0/160 | - |
| P3 | as_person | 176.8 | 178.5 | 0.302 | 1 | 0 | 0 | 25/60 | 7/59 | 0/119 | 0/160 | - |
| P4 | any_class | 236.1 | 237.8 | 1.0 | 0 | 0 | 0 | 35/35 | 59/59 | 22/119 | 0/186 | 0/51 |
| P4 | as_person | 155.4 | 157.1 | 1.0 | 0 | 0 | 0 | 35/35 | 33/59 | 0/119 | 0/186 | 0/51 |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | 418.5 | 420.2 | 0.556 | 0 | 0 | 0 | - | - | - | 5/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | 791.5 | 793.2 | 1.0 | 0 | 0 | 0 | - | - | 28/28 | 178/178 | 55/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P3: 0-100: +3.36 / 4.48 (25); 100-200: +3.36 / 3.84 (7)
- P4: 0-100: +0.04 / 0.04 (35); 100-200: +0.08 / 0.15 (59); 200-400: +0.13 / 0.20 (22)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

False alarms (conf>=0): 2 episodes, 387 rows in 261 frames (58.0 % of frames); 1.34 / min, 95 % CI [0.16, 4.83] / min, [0.34, 10.12] / km. Person-class rows not on a person: 126.

- r2@turnout_2: 261 frames, 37.8-89.8 s
- c0@nothing: 126 frames, 43.0-71.8 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P3 | any_class | 176.8 | 178.5 | 0.302 | 1 | 0 | 0 | 25/60 | 7/59 | 0/119 | 0/160 | - |
| P3 | as_person | 176.8 | 178.5 | 0.302 | 1 | 0 | 0 | 25/60 | 7/59 | 0/119 | 0/160 | - |
| P4 | any_class | 163.8 | 157.1 | 0.973 | 0 | 0 | 0 | 35/35 | 36/59 | 0/119 | 0/186 | 0/51 |
| P4 | as_person | 155.4 | 157.1 | 1.0 | 0 | 0 | 0 | 35/35 | 33/59 | 0/119 | 0/186 | 0/51 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 932.9 | 934.5 | 0.303 | 0 | 0 | 0 | - | - | - | 0/161 | 91/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1116.2 | 1117.6 | 0.458 | 1 | 0 | 0 | - | - | - | 9/129 | 164/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P3: 0-100: +3.36 / 4.48 (25); 100-200: +3.36 / 3.84 (7)
- P4: 0-100: +0.04 / 0.04 (35); 100-200: +0.04 / 0.11 (36)
- person_near: 
- person_far: 700+: -0.93 / 1.02 (91)
- tripod: 400-700: +0.13 / 0.14 (9); 700+: -0.14 / 0.16 (164)

False alarms (conf>=0.3): 1 episodes, 126 rows in 126 frames (28.0 % of frames); 0.67 / min, 95 % CI [0.02, 3.72] / min, [0.04, 7.81] / km. Person-class rows not on a person: 126.

- c0@nothing: 126 frames, 43.0-71.8 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P3 | any_class | 176.8 | 178.5 | 0.302 | 1 | 0 | 0 | 25/60 | 7/59 | 0/119 | 0/160 | - |
| P3 | as_person | 176.8 | 178.5 | 0.302 | 1 | 0 | 0 | 25/60 | 7/59 | 0/119 | 0/160 | - |
| P4 | any_class | 152.1 | 153.7 | 1.0 | 0 | 0 | 0 | 35/35 | 31/59 | 0/119 | 0/186 | 0/51 |
| P4 | as_person | 152.1 | 153.7 | 1.0 | 0 | 0 | 0 | 35/35 | 31/59 | 0/119 | 0/186 | 0/51 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 909.3 | 911.0 | 0.091 | 0 | 0 | 0 | - | - | - | 0/161 | 26/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1109.0 | 1103.0 | 0.279 | 0 | 0 | 0 | - | - | - | 0/129 | 104/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P3: 0-100: +3.36 / 4.48 (25); 100-200: +3.36 / 3.84 (7)
- P4: 0-100: +0.04 / 0.04 (35); 100-200: +0.01 / 0.10 (31)
- person_near: 
- person_far: 700+: -0.93 / 0.99 (26)
- tripod: 700+: -0.13 / 0.16 (104)

False alarms (conf>=0.5): 1 episodes, 126 rows in 126 frames (28.0 % of frames); 0.67 / min, 95 % CI [0.02, 3.72] / min, [0.04, 7.81] / km. Person-class rows not on a person: 126.

- c0@nothing: 126 frames, 43.0-71.8 s

Confidence AUC, hazard rows vs other rows: 0.538 (n = 1115 / 387).
