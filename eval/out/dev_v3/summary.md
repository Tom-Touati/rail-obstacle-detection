# Own evaluation: `runs\dev_v3.csv`

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 0.844 | 1 | 0 | 0 | 109/109 | 72/72 | 125/144 | 110/179 | 61/274 |
| person_near | as_person | 369.6 | 370.9 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 125/144 | 0/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 0.604 | 2 | 0 | 0 | 91/91 | 20/73 | 0/146 | 126/179 | 147/289 |
| person_far | as_person | 148.6 | 126.8 | 0.803 | 2 | 0 | 0 | 82/91 | 20/73 | 0/146 | 0/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 0.924 | 1 | 0 | 0 | 39/39 | 85/85 | 132/132 | 144/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | 786.5 | 788.2 | 0.475 | 2 | 0 | 0 | 0/74 | 8/65 | 102/145 | 82/178 | 52/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.45 / 0.56 (125); 400-700: -0.27 / 0.31 (110); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (20); 400-700: -0.65 / 0.71 (126); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.13 / 0.18 (144); 700+: -0.09 / 0.16 (293)

False alarms (conf>=0): 1 episodes, 244 rows in 244 frames (31.4 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 110.

- r2@turnout_2: 244 frames, 38.4-120.2 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 363.6 | 363.6 | 0.997 | 0 | 0 | 0 | 109/109 | 72/72 | 119/144 | 0/179 | 0/274 |
| person_near | as_person | 363.6 | 363.6 | 0.997 | 0 | 0 | 0 | 109/109 | 72/72 | 119/144 | 0/179 | 0/274 |
| person_far | any_class | 120.0 | 121.4 | 1.0 | 0 | 0 | 0 | 91/91 | 15/73 | 0/146 | 0/179 | 0/289 |
| person_far | as_person | 120.0 | 121.4 | 0.915 | 1 | 0 | 0 | 82/91 | 15/73 | 0/146 | 0/179 | 0/289 |
| tripod | any_class | 409.7 | 410.7 | 0.887 | 1 | 0 | 0 | 39/39 | 85/85 | 102/132 | 10/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | 340.9 | 342.6 | 0.181 | 2 | 0 | 0 | 0/74 | 0/65 | 45/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.45 / 0.56 (119)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (15)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: +0.02 / 0.18 (102); 400-700: -0.18 / 0.18 (10)

False alarms (conf>=0.5): 1 episodes, 45 rows in 45 frames (5.8 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 45.

- r2@turnout_2: 45 frames, 91.4-109.8 s

Confidence AUC, hazard rows vs other rows: 0.664 (n = 1554 / 244).
