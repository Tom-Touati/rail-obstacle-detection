# Own evaluation: `runs\dev_v10.csv`

Solution files (sha256, first 16 hex): solution/band_width.json b084755da59c8978, solution/calibration.json a45c6a03ef87553f, solution/camera.py 2291c18eaa7b09d4, solution/confidence.py 360b373a9d8fa4c1, solution/cue_llr.json 2364a1bdead4782b, solution/params.py 62ccdb4e3439d541, solution/perception.py 3a30d7242fe4db37, solution/pitch_row_model.json e55508f2ee5efa57, solution/tracking.py 7ecf06b00d29d8ed, results b18c9cfa2a5fab96

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 179/179 | 61/274 |
| person_near | as_person | 437.0 | 438.7 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 23/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 179/179 | 147/289 |
| person_far | as_person | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | 39/39 | 85/85 | 132/132 | 201/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | 791.5 | 793.2 | 1.0 | 0 | 0 | 0 | 74/74 | 65/65 | 145/145 | 178/178 | 55/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.27 / 0.35 (179); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.67 / 0.91 (179); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.06 / 0.17 (201); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 103.4 s under false alarm (66.5 % of the ride).** Secondary: 2 episodes, 578 rows in 517 frames (66.5 % of frames); 0.77 / min, 95 % CI [0.09, 2.79] / min, [0.22, 6.53] / km. Person-class rows not on a person: 27.

- r2@turnout_2: 517 frames, 37.8-141.0 s
- r4@turnout_1: 61 frames, 106.2-118.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 440.3 | 440.3 | 0.997 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 24/179 | 0/274 |
| person_near | as_person | 437.0 | 438.7 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 23/179 | 0/274 |
| person_far | any_class | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| person_far | as_person | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| tripod | any_class | 354.4 | 252.4 | 0.73 | 1 | 0 | 0 | 39/39 | 85/85 | 41/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | 359.3 | 361.0 | 0.104 | 0 | 0 | 0 | 0/74 | 0/65 | 27/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.43 / 0.55 (24)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.91 / 0.95 (17)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: +0.03 / 0.10 (41)

**False alarms (conf>=0.3): 5.4 s under false alarm (3.5 % of the ride).** Secondary: 1 episodes, 27 rows in 27 frames (3.5 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 27.

- r2@turnout_2: 27 frames, 89.2-94.4 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 418.5 | 420.2 | 0.941 | 0 | 0 | 0 | 89/109 | 72/72 | 144/144 | 12/179 | 0/274 |
| person_near | as_person | 418.5 | 420.2 | 0.941 | 0 | 0 | 0 | 89/109 | 72/72 | 144/144 | 12/179 | 0/274 |
| person_far | any_class | 402.7 | 404.2 | 0.994 | 0 | 0 | 0 | 91/91 | 73/73 | 144/146 | 2/179 | 0/289 |
| person_far | as_person | 402.7 | 404.2 | 0.994 | 0 | 0 | 0 | 91/91 | 73/73 | 144/146 | 2/179 | 0/289 |
| tripod | any_class | 246.9 | 248.3 | 0.969 | 1 | 0 | 0 | 39/39 | 80/85 | 35/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | 339.3 | None | 0.004 | 0 | 0 | 0 | 0/74 | 0/65 | 1/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (89); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.51 / 0.55 (12)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (144); 400-700: -0.75 / 0.75 (2)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (80); 200-400: +0.04 / 0.10 (35)

**False alarms (conf>=0.5): 0.2 s under false alarm (0.1 % of the ride).** Secondary: 1 episodes, 1 rows in 1 frames (0.1 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 1.

- r2@turnout_2: 1 frames, 91.6-91.6 s

Confidence AUC, hazard rows vs other rows: 0.881 (n = 1951 / 578).
