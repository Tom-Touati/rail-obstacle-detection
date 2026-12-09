# Own evaluation: `runs\dev_v1.csv`

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 0.844 | 1 | 0 | 0 | 109/109 | 30/72 | 98/144 | 179/179 | 61/274 |
| person_near | as_person | 380.8 | 382.3 | 0.72 | 1 | 0 | 0 | 109/109 | 30/72 | 87/144 | 0/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 0.948 | 1 | 0 | 0 | 58/91 | 73/73 | 146/146 | 179/179 | 147/289 |
| person_far | as_person | 388.5 | 389.7 | 0.385 | 4 | 0 | 0 | 49/91 | 44/73 | 23/146 | 0/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 0.923 | 1 | 0 | 0 | 38/39 | 28/85 | 132/132 | 201/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | 791.5 | 793.2 | 0.509 | 0 | 0 | 0 | 0/74 | 0/65 | 30/145 | 178/178 | 55/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.31 / 0.39 (30); 200-400: -0.51 / 0.56 (98); 400-700: -0.27 / 0.35 (179); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (58); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.67 / 0.91 (179); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (38); 100-200: +0.05 / 0.07 (28); 200-400: -0.03 / 0.14 (132); 400-700: +0.06 / 0.17 (201); 700+: -0.09 / 0.16 (293)

False alarms (conf>=0): 1 episodes, 263 rows in 263 frames (33.8 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 41.

- r2@turnout_2: 263 frames, 37.8-90.2 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 489.1 | 490.8 | 0.636 | 3 | 0 | 0 | 109/109 | 22/72 | 56/144 | 54/179 | 0/274 |
| person_near | as_person | 380.8 | 382.3 | 0.561 | 3 | 0 | 0 | 109/109 | 22/72 | 45/144 | 0/179 | 0/274 |
| person_far | any_class | 488.8 | 490.5 | 0.698 | 2 | 0 | 0 | 45/91 | 66/73 | 89/146 | 54/179 | 0/289 |
| person_far | as_person | 388.5 | 389.7 | 0.342 | 3 | 0 | 0 | 43/91 | 37/73 | 23/146 | 0/179 | 0/289 |
| tripod | any_class | 491.4 | 493.1 | 0.565 | 0 | 0 | 0 | 0/39 | 0/85 | 111/132 | 77/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | 477.0 | 478.7 | 0.136 | 0 | 0 | 0 | 0/74 | 0/65 | 0/145 | 45/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.32 / 0.39 (22); 200-400: -0.51 / 0.56 (56); 400-700: -0.32 / 0.51 (54)
- person_far: 0-100: -0.78 / 0.78 (45); 100-200: -0.78 / 0.78 (66); 200-400: -0.78 / 0.91 (89); 400-700: -0.75 / 0.94 (54)
- tripod: 200-400: -0.05 / 0.18 (111); 400-700: -0.13 / 0.17 (77)

False alarms (conf>=0.5): 1 episodes, 45 rows in 45 frames (5.8 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 11.

- r2@turnout_2: 45 frames, 75.2-84.2 s

Confidence AUC, hazard rows vs other rows: 0.628 (n = 1772 / 263).
