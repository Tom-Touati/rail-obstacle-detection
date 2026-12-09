# Own evaluation: `runs\dev_v5.csv`

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 0.855 | 1 | 0 | 0 | 109/109 | 72/72 | 131/144 | 110/179 | 61/274 |
| person_near | as_person | 377.8 | 379.3 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 131/144 | 0/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 0.785 | 1 | 0 | 0 | 91/91 | 73/73 | 65/146 | 123/179 | 147/289 |
| person_far | as_person | 306.3 | 306.3 | 0.996 | 0 | 0 | 0 | 91/91 | 73/73 | 65/146 | 0/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 0.773 | 2 | 0 | 0 | 39/39 | 76/85 | 46/132 | 126/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | 786.5 | 788.2 | 0.28 | 2 | 0 | 0 | 0/74 | 0/65 | 10/145 | 82/178 | 52/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.45 / 0.56 (131); 400-700: -0.27 / 0.31 (110); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.78 (65); 400-700: -0.65 / 0.71 (123); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (76); 200-400: +0.02 / 0.10 (46); 400-700: +0.13 / 0.18 (126); 700+: -0.09 / 0.16 (293)

False alarms (conf>=0): 1 episodes, 144 rows in 144 frames (18.5 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 10.

- r2@turnout_2: 144 frames, 38.4-108.4 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 367.1 | 368.4 | 0.882 | 0 | 0 | 0 | 73/109 | 72/72 | 123/144 | 0/179 | 0/274 |
| person_near | as_person | 367.1 | 368.4 | 0.882 | 0 | 0 | 0 | 73/109 | 72/72 | 123/144 | 0/179 | 0/274 |
| person_far | any_class | 289.6 | 291.2 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 56/146 | 0/179 | 0/289 |
| person_far | as_person | 289.6 | 291.2 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 56/146 | 0/179 | 0/289 |
| tripod | any_class | 246.9 | 248.3 | 0.736 | 1 | 0 | 0 | 39/39 | 58/85 | 20/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.42 (73); 100-200: -0.35 / 0.39 (72); 200-400: -0.45 / 0.56 (123)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.78 (56)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (58); 200-400: +0.02 / 0.10 (20)

False alarms (conf>=0.5): 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [0.0, 3.34] / km. Person-class rows not on a person: 0.


Confidence AUC, hazard rows vs other rows: 0.801 (n = 1562 / 144).
