# Own evaluation: `runs\dev_v7.csv`

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 0.754 | 3 | 0 | 0 | 109/109 | 72/72 | 144/144 | 40/179 | 61/274 |
| person_near | as_person | 435.3 | 437.0 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 22/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 0.698 | 6 | 0 | 0 | 91/91 | 73/73 | 108/146 | 29/179 | 143/289 |
| person_far | as_person | 421.6 | 411.8 | 0.864 | 5 | 0 | 0 | 91/91 | 73/73 | 108/146 | 8/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 0.772 | 2 | 0 | 0 | 39/39 | 85/85 | 51/132 | 112/201 | 292/321 |
| turnout_2 (non-hazard) | any_class | 791.5 | 793.2 | 0.133 | 0 | 0 | 0 | 0/74 | 0/65 | 0/145 | 14/178 | 55/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.34 / 0.52 (40); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (108); 400-700: -0.71 / 0.91 (29); 700+: -0.93 / 1.02 (143)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: +0.02 / 0.10 (51); 400-700: +0.13 / 0.18 (112); 700+: -0.09 / 0.16 (292)

False alarms (conf>=0): 1 episodes, 69 rows in 69 frames (8.9 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 0.

- r2@turnout_2: 69 frames, 37.8-51.4 s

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


Confidence AUC, hazard rows vs other rows: 0.725 (n = 1449 / 69).
