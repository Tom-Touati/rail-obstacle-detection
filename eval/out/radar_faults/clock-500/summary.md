# Own evaluation: `runs\radar_faults\results_clock-500.csv`

Solution files (sha256, first 16 hex): solution/band_width.json b084755da59c8978, solution/calibration.json a45c6a03ef87553f, solution/camera.py 2291c18eaa7b09d4, solution/confidence.py 360b373a9d8fa4c1, solution/cue_llr.json 17c4dfe9c4106958, solution/osm_infra.json b32e30c4cfd7ddfe, solution/osm_map.py d4a846d28245495f, solution/params.py b2265949e88d0c57, solution/perception.py e9a0c3e3eacf4747, solution/pitch_row_model.json e55508f2ee5efa57, solution/tracking.py 7905da0f335802b6, results 6ab9f6833292de44

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 807.0 | 808.7 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 179/179 | 64/274 |
| person_near | as_person | 437.0 | 438.7 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 23/179 | 0/274 |
| person_far | any_class | 951.2 | 953.1 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 179/179 | 150/289 |
| person_far | as_person | 421.6 | 411.8 | 0.985 | 1 | 0 | 0 | 91/91 | 73/73 | 146/146 | 9/179 | 0/289 |
| tripod | any_class | 1168.9 | 1170.0 | 1.0 | 0 | 0 | 0 | 39/39 | 85/85 | 132/132 | 201/201 | 296/321 |
| turnout_2 (non-hazard) | any_class | 200.3 | 200.3 | 0.971 | 0 | 0 | 0 | 71/74 | 64/65 | 1/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 101.2 | 102.6 | 0.952 | 0 | 0 | 0 | 59/62 | 1/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -3.50 / 3.80 (109); 100-200: -4.23 / 4.48 (72); 200-400: -3.98 / 4.54 (144); 400-700: -4.47 / 4.55 (179); 700+: -4.51 / 4.68 (64)
- person_far: 0-100: -4.05 / 4.06 (91); 100-200: -4.05 / 4.06 (73); 200-400: -4.05 / 4.59 (146); 400-700: -4.87 / 5.11 (179); 700+: -5.13 / 5.23 (150)
- tripod: 0-100: -2.00 / 2.83 (39); 100-200: -3.39 / 3.42 (85); 200-400: -3.85 / 4.11 (132); 400-700: -4.07 / 4.32 (201); 700+: -4.10 / 4.36 (296)

**False alarms (conf>=0): 34.8 s under false alarm (22.4 % of the ride).** Secondary: 2 episodes, 196 rows in 174 frames (22.4 % of frames); 0.77 / min, 95 % CI [0.09, 2.79] / min, [0.22, 6.53] / km. Person-class rows not on a person: 28.

- r4@turnout_1: 60 frames, 105.8-117.6 s
- r2@turnout_2: 136 frames, 113.2-140.4 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 457.2 | 457.2 | 0.997 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 34/179 | 0/274 |
| person_near | as_person | 437.0 | 438.7 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 23/179 | 0/274 |
| person_far | any_class | 448.4 | 423.3 | 0.959 | 1 | 0 | 0 | 91/91 | 73/73 | 146/146 | 16/179 | 0/289 |
| person_far | as_person | 421.6 | 411.8 | 0.985 | 1 | 0 | 0 | 91/91 | 73/73 | 146/146 | 9/179 | 0/289 |
| tripod | any_class | 1099.8 | 1101.4 | 0.282 | 4 | 0 | 0 | 16/39 | 85/85 | 65/132 | 23/201 | 7/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -3.50 / 3.80 (109); 100-200: -4.23 / 4.48 (72); 200-400: -3.98 / 4.54 (144); 400-700: -4.55 / 4.71 (34)
- person_far: 0-100: -4.05 / 4.06 (91); 100-200: -4.05 / 4.06 (73); 200-400: -4.05 / 4.59 (146); 400-700: -5.10 / 5.15 (16)
- tripod: 0-100: -2.67 / 2.85 (16); 100-200: -3.39 / 3.42 (85); 200-400: -3.60 / 4.00 (65); 400-700: -4.16 / 4.37 (23); 700+: -3.19 / 3.20 (7)

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [0.0, 3.34] / km. Person-class rows not on a person: 28.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 431.9 | 420.2 | 0.945 | 1 | 0 | 0 | 96/109 | 72/72 | 144/144 | 14/179 | 0/274 |
| person_near | as_person | 431.9 | 420.2 | 0.945 | 1 | 0 | 0 | 96/109 | 72/72 | 144/144 | 14/179 | 0/274 |
| person_far | any_class | 402.7 | 393.3 | 0.984 | 1 | 0 | 0 | 91/91 | 73/73 | 141/146 | 2/179 | 0/289 |
| person_far | as_person | 402.7 | 393.3 | 0.984 | 1 | 0 | 0 | 91/91 | 73/73 | 141/146 | 2/179 | 0/289 |
| tripod | any_class | 246.9 | 248.3 | 0.491 | 0 | 0 | 0 | 0/39 | 43/85 | 35/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -3.69 / 3.80 (96); 100-200: -4.23 / 4.48 (72); 200-400: -3.98 / 4.54 (144); 400-700: -4.71 / 4.71 (14)
- person_far: 0-100: -4.05 / 4.06 (91); 100-200: -4.05 / 4.06 (73); 200-400: -4.05 / 4.58 (141); 400-700: -4.94 / 4.94 (2)
- tripod: 100-200: -3.40 / 3.42 (43); 200-400: -3.59 / 4.00 (35)

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [0.0, 3.34] / km. Person-class rows not on a person: 0.


Confidence AUC, hazard rows vs other rows: 0.959 (n = 1960 / 196).
