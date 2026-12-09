# Own evaluation: `runs\dev_v2.csv`

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 0.759 | 3 | 0 | 0 | 109/109 | 72/72 | 61/144 | 126/179 | 61/274 |
| person_near | as_person | 364.8 | 365.9 | 0.801 | 2 | 0 | 0 | 109/109 | 72/72 | 61/144 | 0/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 0.681 | 1 | 0 | 0 | 91/91 | 69/73 | 0/146 | 126/179 | 147/289 |
| person_far | as_person | 193.6 | 194.9 | 0.963 | 1 | 0 | 0 | 85/91 | 69/73 | 0/146 | 0/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 0.996 | 0 | 0 | 0 | 39/39 | 85/85 | 132/132 | 198/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | 791.5 | 793.2 | 0.679 | 1 | 0 | 0 | 0/74 | 47/65 | 124/145 | 125/178 | 55/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.44 / 0.51 (61); 400-700: -0.27 / 0.31 (126); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (69); 400-700: -0.65 / 0.71 (126); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.06 / 0.17 (198); 700+: -0.09 / 0.16 (293)

False alarms (conf>=0): 1 episodes, 351 rows in 351 frames (45.1 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 171.

- r2@turnout_2: 351 frames, 37.8-122.6 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 354.9 | 229.3 | 0.679 | 1 | 0 | 0 | 109/109 | 72/72 | 18/144 | 0/179 | 0/274 |
| person_near | as_person | 354.9 | 229.3 | 0.679 | 1 | 0 | 0 | 109/109 | 72/72 | 18/144 | 0/179 | 0/274 |
| person_far | any_class | 188.1 | 189.4 | 1.0 | 0 | 0 | 0 | 91/91 | 65/73 | 0/146 | 0/179 | 0/289 |
| person_far | as_person | 188.1 | 189.4 | 0.962 | 1 | 0 | 0 | 85/91 | 65/73 | 0/146 | 0/179 | 0/289 |
| tripod | any_class | 432.5 | 433.5 | 0.993 | 0 | 0 | 0 | 39/39 | 85/85 | 132/132 | 33/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | 357.6 | 352.6 | 0.618 | 0 | 0 | 0 | 0/74 | 43/65 | 117/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.41 / 0.43 (18)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (65)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: -0.13 / 0.18 (33)

False alarms (conf>=0.5): 1 episodes, 160 rows in 160 frames (20.6 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 160.

- r2@turnout_2: 160 frames, 89.4-121.8 s

Confidence AUC, hazard rows vs other rows: 0.552 (n = 1609 / 351).
