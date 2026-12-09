# Own evaluation: `runs\dev_v6.csv`

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 0.664 | 1 | 0 | 0 | 109/109 | 72/72 | 138/144 | 0/179 | 56/274 |
| person_near | as_person | 388.5 | 390.1 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 138/144 | 0/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 0.604 | 1 | 0 | 0 | 91/91 | 73/73 | 90/146 | 0/179 | 130/289 |
| person_far | as_person | 342.0 | 343.2 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 90/146 | 0/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 0.72 | 3 | 0 | 0 | 39/39 | 85/85 | 45/132 | 114/201 | 257/321 |
| turnout_2 (non-hazard) | any_class | 791.5 | 791.5 | 0.133 | 0 | 0 | 0 | 0/74 | 0/65 | 0/145 | 15/178 | 54/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.47 / 0.56 (138); 700+: -0.31 / 0.47 (56)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.78 (90); 700+: -0.93 / 1.02 (130)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: +0.03 / 0.10 (45); 400-700: +0.14 / 0.18 (114); 700+: -0.12 / 0.16 (257)

False alarms (conf>=0): 1 episodes, 69 rows in 69 frames (8.9 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 0.

- r2@turnout_2: 69 frames, 37.8-51.6 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 369.6 | 370.9 | 0.882 | 0 | 0 | 0 | 73/109 | 72/72 | 125/144 | 0/179 | 0/274 |
| person_near | as_person | 369.6 | 370.9 | 0.882 | 0 | 0 | 0 | 73/109 | 72/72 | 125/144 | 0/179 | 0/274 |
| person_far | any_class | 306.3 | 306.3 | 0.996 | 0 | 0 | 0 | 91/91 | 73/73 | 65/146 | 0/179 | 0/289 |
| person_far | as_person | 306.3 | 306.3 | 0.996 | 0 | 0 | 0 | 91/91 | 73/73 | 65/146 | 0/179 | 0/289 |
| tripod | any_class | 242.8 | 244.2 | 0.718 | 1 | 0 | 0 | 39/39 | 54/85 | 19/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.42 (73); 100-200: -0.35 / 0.39 (72); 200-400: -0.45 / 0.56 (125)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.78 (65)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (54); 200-400: +0.02 / 0.04 (19)

False alarms (conf>=0.5): 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [0.0, 3.34] / km. Person-class rows not on a person: 0.


Confidence AUC, hazard rows vs other rows: 0.866 (n = 1299 / 69).
