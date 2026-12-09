# Own evaluation: `runs\dev_v4.csv`

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 0.85 | 1 | 0 | 0 | 109/109 | 72/72 | 128/144 | 110/179 | 61/274 |
| person_near | as_person | 375.0 | 375.0 | 0.997 | 0 | 0 | 0 | 109/109 | 72/72 | 128/144 | 0/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 0.689 | 1 | 0 | 0 | 91/91 | 73/73 | 1/146 | 126/179 | 147/289 |
| person_far | as_person | 148.6 | 150.0 | 0.929 | 1 | 0 | 0 | 82/91 | 36/73 | 0/146 | 0/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 0.925 | 1 | 0 | 0 | 39/39 | 85/85 | 132/132 | 145/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | 786.5 | 788.2 | 0.698 | 1 | 0 | 0 | 41/74 | 65/65 | 119/145 | 82/178 | 52/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.45 / 0.56 (128); 400-700: -0.27 / 0.31 (110); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.78 (1); 400-700: -0.65 / 0.71 (126); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.13 / 0.18 (145); 700+: -0.09 / 0.16 (293)

False alarms (conf>=0): 1 episodes, 359 rows in 359 frames (46.1 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 225.

- r2@turnout_2: 359 frames, 38.4-134.4 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 364.8 | 365.9 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 121/144 | 0/179 | 0/274 |
| person_near | as_person | 364.8 | 365.9 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 121/144 | 0/179 | 0/274 |
| person_far | any_class | 194.9 | 196.3 | 0.913 | 2 | 0 | 0 | 91/91 | 56/73 | 0/146 | 0/179 | 0/289 |
| person_far | as_person | 148.6 | 150.0 | 0.89 | 2 | 0 | 0 | 82/91 | 31/73 | 0/146 | 0/179 | 0/289 |
| tripod | any_class | 410.7 | 411.6 | 0.903 | 1 | 0 | 0 | 39/39 | 85/85 | 106/132 | 11/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | 340.9 | 342.6 | 0.715 | 3 | 0 | 0 | 37/74 | 64/65 | 77/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.45 / 0.56 (121)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (56)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.18 (106); 400-700: -0.18 / 0.18 (11)

False alarms (conf>=0.5): 1 episodes, 178 rows in 178 frames (22.9 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 178.

- r2@turnout_2: 178 frames, 91.4-133.6 s

Confidence AUC, hazard rows vs other rows: 0.509 (n = 1612 / 359).
