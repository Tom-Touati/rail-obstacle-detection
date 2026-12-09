# Own evaluation: `runs\dev_v8.csv`

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 179/179 | 61/274 |
| person_near | as_person | 437.0 | 438.7 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 23/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 0.975 | 2 | 0 | 0 | 91/91 | 73/73 | 130/146 | 179/179 | 147/289 |
| person_far | as_person | 426.6 | 428.3 | 0.951 | 2 | 0 | 0 | 91/91 | 73/73 | 130/146 | 17/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | 39/39 | 85/85 | 132/132 | 201/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | 791.5 | 793.2 | 1.0 | 0 | 0 | 0 | 74/74 | 65/65 | 145/145 | 178/178 | 55/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.27 / 0.35 (179); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (130); 400-700: -0.67 / 0.91 (179); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.06 / 0.17 (201); 700+: -0.09 / 0.16 (293)

False alarms (conf>=0): 2 episodes, 578 rows in 517 frames (66.5 % of frames); 0.77 / min, 95 % CI [0.09, 2.79] / min, [0.22, 6.53] / km. Person-class rows not on a person: 125.

- r2@turnout_2: 517 frames, 37.8-141.0 s
- r4@turnout_1: 61 frames, 106.2-118.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 416.8 | 418.5 | 0.982 | 1 | 0 | 0 | 109/109 | 72/72 | 144/144 | 5/179 | 0/274 |
| person_near | as_person | 416.8 | 418.5 | 0.982 | 1 | 0 | 0 | 109/109 | 72/72 | 144/144 | 5/179 | 0/274 |
| person_far | any_class | 402.7 | 303.0 | 0.74 | 3 | 0 | 0 | 91/91 | 73/73 | 66/146 | 1/179 | 0/289 |
| person_far | as_person | 402.7 | 303.0 | 0.74 | 3 | 0 | 0 | 91/91 | 73/73 | 66/146 | 1/179 | 0/289 |
| tripod | any_class | 248.3 | 249.6 | 1.0 | 0 | 0 | 0 | 39/39 | 85/85 | 36/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.55 / 0.55 (5)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.78 (66); 400-700: -0.74 / 0.74 (1)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: +0.04 / 0.10 (36)

False alarms (conf>=0.3): 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [0.0, 3.34] / km. Person-class rows not on a person: 0.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 396.7 | 398.4 | 0.898 | 0 | 0 | 0 | 76/109 | 72/72 | 143/144 | 0/179 | 0/274 |
| person_near | as_person | 396.7 | 398.4 | 0.898 | 0 | 0 | 0 | 76/109 | 72/72 | 143/144 | 0/179 | 0/274 |
| person_far | any_class | 289.6 | 291.2 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 56/146 | 0/179 | 0/289 |
| person_far | as_person | 289.6 | 291.2 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 56/146 | 0/179 | 0/289 |
| tripod | any_class | 242.8 | 244.2 | 0.795 | 1 | 0 | 0 | 39/39 | 60/85 | 25/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.41 (76); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (143)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.78 (56)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (60); 200-400: +0.03 / 0.10 (25)

False alarms (conf>=0.5): 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [0.0, 3.34] / km. Person-class rows not on a person: 0.


Confidence AUC, hazard rows vs other rows: 0.818 (n = 1935 / 578).
