# Own evaluation: `runs\v19\ride_nogrid_noclear.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v19/band_width.json b084755da59c8978, solution_v19/calibration.json a45c6a03ef87553f, solution_v19/camera.py 46757d3d4d01b083, solution_v19/confidence.py 360b373a9d8fa4c1, solution_v19/cue_llr.json 17c4dfe9c4106958, solution_v19/horizon_drift.json 2b1eef588ec475a2, solution_v19/osm_infra.json b32e30c4cfd7ddfe, solution_v19/osm_map.py a9c3281acfcb82d6, solution_v19/params.py 5ae7f26111f12572, solution_v19/perception.py c23f25020a80313e, solution_v19/pitch_row_model.json e55508f2ee5efa57, solution_v19/tracking.py 3bad7f2a600e9c76, eval/own_eval.py ebe88a83386b2aa5, sustained_rule legacy (window start), results 6b9ecdd50a14a093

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
| turnout_2 (non-hazard) | any_class | 791.5 | 793.2 | 0.998 | 0 | 0 | 0 | 73/74 | 65/65 | 145/145 | 178/178 | 55/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 0.984 | 0 | 0 | 0 | 60/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.58 / 0.64 (109); 100-200: -0.67 / 0.69 (72); 200-400: -0.73 / 0.77 (144); 400-700: -0.27 / 0.35 (179); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.98 / 1.01 (91); 100-200: -1.03 / 1.04 (73); 200-400: -1.05 / 1.08 (146); 400-700: -0.67 / 0.91 (179); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.05 / 0.13 (39); 100-200: -0.22 / 0.28 (85); 200-400: -0.35 / 0.39 (132); 400-700: +0.06 / 0.33 (201); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 103.2 s under false alarm (66.3 % of the ride).** Secondary: 2 episodes, 576 rows in 516 frames (66.3 % of frames); 0.77 / min, 95 % CI [0.09, 2.79] / min, [0.22, 6.53] / km. Person-class rows not on a person: 0.

- r2@turnout_2: 516 frames, 37.8-140.8 s
- r4@turnout_1: 60 frames, 106.2-118.0 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 443.7 | 445.4 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 27/179 | 0/274 |
| person_near | as_person | 437.0 | 438.7 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 23/179 | 0/274 |
| person_far | any_class | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| person_far | as_person | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| tripod | any_class | 1099.8 | 1101.4 | 0.191 | 2 | 0 | 0 | 0/39 | 85/85 | 41/132 | 0/201 | 7/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.58 / 0.64 (109); 100-200: -0.67 / 0.69 (72); 200-400: -0.73 / 0.77 (144); 400-700: -0.35 / 0.55 (27)
- person_far: 0-100: -0.98 / 1.01 (91); 100-200: -1.03 / 1.04 (73); 200-400: -1.05 / 1.08 (146); 400-700: -0.91 / 0.95 (17)
- tripod: 100-200: -0.22 / 0.28 (85); 200-400: -0.30 / 0.38 (41); 700+: -0.13 / 0.13 (7)

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [0.0, 3.34] / km. Person-class rows not on a person: 0.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 418.5 | 420.2 | 0.941 | 0 | 0 | 0 | 89/109 | 72/72 | 144/144 | 12/179 | 0/274 |
| person_near | as_person | 418.5 | 420.2 | 0.941 | 0 | 0 | 0 | 89/109 | 72/72 | 144/144 | 12/179 | 0/274 |
| person_far | any_class | 402.7 | 404.2 | 0.994 | 0 | 0 | 0 | 91/91 | 73/73 | 144/146 | 2/179 | 0/289 |
| person_far | as_person | 402.7 | 404.2 | 0.994 | 0 | 0 | 0 | 91/91 | 73/73 | 144/146 | 2/179 | 0/289 |
| tripod | any_class | 246.9 | 248.3 | 0.346 | 1 | 0 | 0 | 0/39 | 20/85 | 35/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.58 / 0.65 (89); 100-200: -0.67 / 0.69 (72); 200-400: -0.73 / 0.77 (144); 400-700: -0.51 / 0.55 (12)
- person_far: 0-100: -0.98 / 1.01 (91); 100-200: -1.03 / 1.04 (73); 200-400: -1.05 / 1.08 (144); 400-700: -0.75 / 0.75 (2)
- tripod: 100-200: -0.22 / 0.26 (20); 200-400: -0.30 / 0.31 (35)

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [0.0, 3.34] / km. Person-class rows not on a person: 0.


Confidence AUC, hazard rows vs other rows: 0.954 (n = 1951 / 576).
