# Own evaluation: `runs\dev_cache.csv`

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 465.6 | 428.6 | 0.948 | 1 | 0 | 0 | 109/109 | 72/72 | 144/144 | 21/179 | 0/274 |
| person_near | as_person | 426.9 | 428.6 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 17/179 | 0/274 |
| person_far | any_class | 490.5 | 441.7 | 0.926 | 1 | 0 | 0 | 91/91 | 73/73 | 146/146 | 28/179 | 0/289 |
| person_far | as_person | 441.7 | 441.7 | 0.997 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 25/179 | 0/289 |
| tripod | any_class | 543.9 | 480.1 | 0.899 | 1 | 0 | 0 | 41/41 | 84/84 | 132/132 | 71/200 | 0/321 |
| turnout_2 (non-hazard) | any_class | 413.5 | 383.2 | 0.945 | 1 | 0 | 0 | 74/74 | 65/65 | 134/144 | 3/179 | 0/243 |
| turnout_1 (non-hazard) | any_class | 97.2 | 98.6 | 0.683 | 0 | 0 | 0 | 41/62 | 0/83 | 0/119 | 0/178 | 0/149 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.51 / 0.55 (21)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.91 / 0.95 (28)
- tripod: 0-100: +1.25 / 1.25 (41); 100-200: +1.24 / 1.30 (84); 200-400: +1.22 / 1.29 (132); 400-700: +1.12 / 1.25 (71)

False alarms (conf>=0): 6 episodes, 334 rows in 281 frames (36.1 % of frames); 2.32 / min, 95 % CI [0.85, 5.04] / min, [1.99, 11.81] / km. Person-class rows not on a person: 657.

- r2@turnout_2: 276 frames, 82.6-140.8 s
- r4@turnout_1: 41 frames, 106.2-114.2 s
- c7@nothing: 9 frames, 111.4-117.6 s
- c13@nothing: 3 frames, 118.8-119.2 s
- r2@nothing: 1 frames, 141.0-141.0 s
- c25@nothing: 4 frames, 149.4-150.0 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 425.2 | 418.5 | 0.941 | 1 | 0 | 0 | 93/109 | 72/72 | 144/144 | 12/179 | 0/274 |
| person_near | as_person | 425.2 | 418.5 | 0.941 | 1 | 0 | 0 | 93/109 | 72/72 | 144/144 | 12/179 | 0/274 |
| person_far | any_class | 436.7 | 438.4 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 23/179 | 0/289 |
| person_far | as_person | 436.7 | 438.4 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 23/179 | 0/289 |
| tripod | any_class | 476.7 | 478.4 | 1.0 | 0 | 0 | 0 | 41/41 | 84/84 | 132/132 | 68/200 | 0/321 |
| turnout_2 (non-hazard) | any_class | 373.1 | 368.1 | 0.993 | 0 | 0 | 0 | 74/74 | 65/65 | 127/144 | 0/179 | 0/243 |
| turnout_1 (non-hazard) | any_class | 91.4 | 92.9 | 0.625 | 0 | 0 | 0 | 35/62 | 0/83 | 0/119 | 0/178 | 0/149 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (93); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.51 / 0.55 (12)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.91 / 0.94 (23)
- tripod: 0-100: +1.25 / 1.25 (41); 100-200: +1.24 / 1.30 (84); 200-400: +1.22 / 1.29 (132); 400-700: +1.12 / 1.25 (68)

False alarms (conf>=0.5): 6 episodes, 318 rows in 271 frames (34.8 % of frames); 2.32 / min, 95 % CI [0.85, 5.04] / min, [1.99, 11.81] / km. Person-class rows not on a person: 643.

- r2@turnout_2: 266 frames, 87.4-140.8 s
- r4@turnout_1: 35 frames, 107.0-113.8 s
- c7@nothing: 9 frames, 111.4-117.6 s
- c13@nothing: 3 frames, 118.8-119.2 s
- r2@nothing: 1 frames, 141.0-141.0 s
- c25@nothing: 4 frames, 149.4-150.0 s

Confidence AUC, hazard rows vs other rows: 0.503 (n = 1012 / 334).
