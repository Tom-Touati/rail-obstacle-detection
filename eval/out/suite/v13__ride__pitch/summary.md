# Own evaluation: `runs/suite/v13__ride__pitch.csv`

Solution files (sha256, first 16 hex): solution/band_width.json b084755da59c8978, solution/calibration.json a45c6a03ef87553f, solution/camera.py 2291c18eaa7b09d4, solution/confidence.py 360b373a9d8fa4c1, solution/cue_llr.json 17c4dfe9c4106958, solution/osm_infra.json b32e30c4cfd7ddfe, solution/osm_map.py d4a846d28245495f, solution/params.py b2265949e88d0c57, solution/perception.py e9a0c3e3eacf4747, solution/pitch_row_model.json e55508f2ee5efa57, solution/tracking.py 7905da0f335802b6, results b54e1ce57a12e635

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 179/179 | 61/274 |
| person_near | as_person | 127.9 | 129.3 | 1.0 | 0 | 0 | 0 | 109/109 | 21/72 | 0/144 | 0/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 179/179 | 147/289 |
| person_far | as_person | 59.8 | 60.8 | 1.0 | 0 | 0 | 0 | 59/91 | 0/73 | 0/146 | 0/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | 39/39 | 85/85 | 132/132 | 201/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | 791.5 | 793.2 | 1.0 | 0 | 0 | 0 | 74/74 | 65/65 | 145/145 | 178/178 | 55/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.27 / 0.35 (179); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.67 / 0.91 (179); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.06 / 0.17 (201); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 104.8 s under false alarm (67.4 % of the ride).** Secondary: 5 episodes, 697 rows in 524 frames (67.4 % of frames); 1.93 / min, 95 % CI [np.float64(0.63), np.float64(4.51)] / min, [np.float64(1.47), np.float64(10.55)] / km. Person-class rows not on a person: 213.

- r2@turnout_2: 517 frames, 37.8-141.0 s
- c1@nothing: 55 frames, 101.2-114.6 s
- r4@turnout_1: 61 frames, 106.2-118.2 s
- c3@nothing: 57 frames, 126.0-137.2 s
- c5@nothing: 7 frames, 141.2-142.4 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 362.5 | 363.6 | 0.953 | 1 | 0 | 0 | 109/109 | 72/72 | 105/144 | 0/179 | 0/274 |
| person_near | as_person | 127.9 | 129.3 | 1.0 | 0 | 0 | 0 | 109/109 | 21/72 | 0/144 | 0/179 | 0/274 |
| person_far | any_class | 416.6 | 418.3 | 0.804 | 3 | 0 | 0 | 65/91 | 62/73 | 122/146 | 9/179 | 0/289 |
| person_far | as_person | 59.8 | 60.8 | 1.0 | 0 | 0 | 0 | 59/91 | 0/73 | 0/146 | 0/179 | 0/289 |
| tripod | any_class | 493.1 | 494.7 | 0.611 | 3 | 0 | 0 | 3/39 | 85/85 | 110/132 | 6/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | 327.0 | 322.8 | 0.821 | 0 | 0 | 0 | 37/74 | 65/65 | 95/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (105)
- person_far: 0-100: -0.78 / 0.78 (65); 100-200: -0.78 / 0.78 (62); 200-400: -0.78 / 0.91 (122); 400-700: -0.92 / 0.95 (9)
- tripod: 0-100: -0.01 / 0.02 (3); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.18 (110); 400-700: -0.13 / 0.15 (6)

**False alarms (conf>=0.3): 44.4 s under false alarm (28.5 % of the ride).** Secondary: 4 episodes, 316 rows in 222 frames (28.5 % of frames); 1.54 / min, 95 % CI [np.float64(0.42), np.float64(3.95)] / min, [np.float64(0.99), np.float64(9.26)] / km. Person-class rows not on a person: 213.

- r2@turnout_2: 197 frames, 93.2-133.6 s
- c1@nothing: 55 frames, 101.2-114.6 s
- c3@nothing: 57 frames, 126.0-137.2 s
- c5@nothing: 7 frames, 141.2-142.4 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 348.0 | 349.0 | 0.706 | 3 | 0 | 0 | 81/109 | 50/72 | 71/144 | 0/179 | 0/274 |
| person_near | as_person | 127.9 | 129.3 | 0.785 | 0 | 0 | 0 | 81/109 | 21/72 | 0/144 | 0/179 | 0/274 |
| person_far | any_class | 384.1 | 316.2 | 0.468 | 4 | 0 | 0 | 63/91 | 22/73 | 54/146 | 0/179 | 0/289 |
| person_far | as_person | 59.8 | 60.8 | 1.0 | 0 | 0 | 0 | 59/91 | 0/73 | 0/146 | 0/179 | 0/289 |
| tripod | any_class | 394.2 | 295.8 | 0.357 | 4 | 0 | 0 | 0/39 | 68/85 | 22/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | 306.2 | 303.1 | 0.668 | 2 | 0 | 0 | 28/74 | 56/65 | 65/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (81); 100-200: -0.36 / 0.37 (50); 200-400: -0.51 / 0.56 (71)
- person_far: 0-100: -0.78 / 0.78 (63); 100-200: -0.78 / 0.78 (22); 200-400: -0.78 / 0.78 (54)
- tripod: 100-200: -0.01 / 0.05 (68); 200-400: +0.04 / 0.17 (22)

**False alarms (conf>=0.5): 40.8 s under false alarm (26.2 % of the ride).** Secondary: 4 episodes, 268 rows in 204 frames (26.2 % of frames); 1.54 / min, 95 % CI [np.float64(0.42), np.float64(3.95)] / min, [np.float64(0.99), np.float64(9.26)] / km. Person-class rows not on a person: 203.

- r2@turnout_2: 149 frames, 96.6-131.8 s
- c1@nothing: 55 frames, 101.2-114.6 s
- c3@nothing: 57 frames, 126.0-137.2 s
- c5@nothing: 7 frames, 141.2-142.4 s

Confidence AUC, hazard rows vs other rows: 0.482 (n = 1951 / 697).
