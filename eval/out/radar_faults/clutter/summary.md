# Own evaluation: `runs\radar_faults\results_clutter.csv`

Solution files (sha256, first 16 hex): solution/band_width.json b084755da59c8978, solution/calibration.json a45c6a03ef87553f, solution/camera.py 2291c18eaa7b09d4, solution/confidence.py 360b373a9d8fa4c1, solution/cue_llr.json 17c4dfe9c4106958, solution/osm_infra.json b32e30c4cfd7ddfe, solution/osm_map.py d4a846d28245495f, solution/params.py b2265949e88d0c57, solution/perception.py e9a0c3e3eacf4747, solution/pitch_row_model.json e55508f2ee5efa57, solution/tracking.py 7905da0f335802b6, results 1f0e7de88007dae6

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 179/179 | 61/274 |
| person_near | as_person | 437.0 | 438.7 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 23/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 179/179 | 147/289 |
| person_far | as_person | 421.6 | 423.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 14/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | 39/39 | 85/85 | 132/132 | 201/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | 359.3 | 361.0 | 0.088 | 0 | 0 | 0 | 0/74 | 0/65 | 23/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.27 / 0.35 (179); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.67 / 0.91 (179); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.06 / 0.17 (201); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 143.2 s under false alarm (92.0 % of the ride).** Secondary: 8 episodes, 1543 rows in 716 frames (92.0 % of frames); 3.09 / min, 95 % CI [1.33, 6.09] / min, [3.12, 14.25] / km. Person-class rows not on a person: 0.

- r200@nothing: 316 frames, 11.0-74.0 s
- r204@nothing: 308 frames, 14.2-75.6 s
- r203@nothing: 300 frames, 18.2-78.0 s
- r201@nothing: 315 frames, 66.2-129.0 s
- r2@turnout_2: 23 frames, 89.2-93.8 s
- r205@nothing: 95 frames, 94.6-113.4 s
- r4@turnout_1: 61 frames, 106.2-118.2 s
- r202@nothing: 125 frames, 130.6-155.4 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 443.7 | 445.4 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 27/179 | 0/274 |
| person_near | as_person | 437.0 | 438.7 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 23/179 | 0/274 |
| person_far | any_class | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| person_far | as_person | 421.6 | 423.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 14/179 | 0/289 |
| tripod | any_class | 1099.8 | 1101.4 | 0.191 | 2 | 0 | 0 | 0/39 | 85/85 | 41/132 | 0/201 | 7/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.35 / 0.55 (27)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.91 / 0.95 (17)
- tripod: 100-200: -0.01 / 0.05 (85); 200-400: +0.03 / 0.10 (41); 700+: -0.13 / 0.13 (7)

**False alarms (conf>=0.3): 14.0 s under false alarm (9.0 % of the ride).** Secondary: 2 episodes, 70 rows in 70 frames (9.0 % of frames); 0.77 / min, 95 % CI [0.09, 2.79] / min, [0.22, 6.53] / km. Person-class rows not on a person: 0.

- r204@nothing: 10 frames, 15.0-17.2 s
- r201@nothing: 60 frames, 117.2-129.0 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 418.5 | 420.2 | 0.941 | 0 | 0 | 0 | 89/109 | 72/72 | 144/144 | 12/179 | 0/274 |
| person_near | as_person | 418.5 | 420.2 | 0.941 | 0 | 0 | 0 | 89/109 | 72/72 | 144/144 | 12/179 | 0/274 |
| person_far | any_class | 402.7 | 404.2 | 0.994 | 0 | 0 | 0 | 91/91 | 73/73 | 144/146 | 2/179 | 0/289 |
| person_far | as_person | 402.7 | 404.2 | 0.994 | 0 | 0 | 0 | 91/91 | 73/73 | 144/146 | 2/179 | 0/289 |
| tripod | any_class | 246.9 | 248.3 | 0.289 | 1 | 0 | 0 | 0/39 | 11/85 | 35/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (89); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.51 / 0.55 (12)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (144); 400-700: -0.75 / 0.75 (2)
- tripod: 100-200: +0.05 / 0.08 (11); 200-400: +0.04 / 0.10 (35)

**False alarms (conf>=0.5): 11.2 s under false alarm (7.2 % of the ride).** Secondary: 1 episodes, 56 rows in 56 frames (7.2 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 0.

- r201@nothing: 56 frames, 118.0-129.0 s

Confidence AUC, hazard rows vs other rows: 0.856 (n = 1951 / 1543).
