# Own evaluation: `runs/suite/f16__ride__shake.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v16/band_width.json 1c5fa650b2ae6c59, solution_v16/calibration.json 692be82c70270274, solution_v16/camera.py 77de7b293aa4c642, solution_v16/confidence.py 8b5f30b9da56c3f0, solution_v16/cue_llr.json 88d624d0da25a90f, solution_v16/horizon_drift.json 4426fadb138b5aaa, solution_v16/osm_infra.json 238bfb20563cac16, solution_v16/osm_map.py d4a846d28245495f, solution_v16/params.py dc7d5c7b811219b0, solution_v16/perception.py 2a6e42b2997f7cc9, solution_v16/pitch_row_model.json a9166598f5df8657, solution_v16/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 952688f1be91cdbb

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 179/179 | 61/274 |
| person_near | as_person | 377.8 | 379.3 | 0.981 | 1 | 0 | 0 | 109/109 | 72/72 | 125/144 | 0/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 179/179 | 147/289 |
| person_far | as_person | 404.2 | 404.2 | 0.984 | 0 | 0 | 0 | 91/91 | 73/73 | 142/146 | 2/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | 39/39 | 85/85 | 132/132 | 201/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | 322.8 | 290.8 | 0.456 | 2 | 0 | 0 | 0/74 | 40/65 | 68/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.27 / 0.35 (179); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.67 / 0.91 (179); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.06 / 0.17 (201); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 25.2 s under false alarm (16.2 % of the ride).** Secondary: 2 episodes, 169 rows in 126 frames (16.2 % of frames); 0.77 / min, 95 % CI [0.0, 1.84] / min, [np.float64(0.0), np.float64(4.32)] / km. Person-class rows not on a person: 179.

- r2@turnout_2: 108 frames, 93.8-124.6 s
- r4@turnout_1: 61 frames, 106.2-118.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 388.5 | 379.3 | 0.966 | 2 | 0 | 0 | 109/109 | 72/72 | 127/144 | 0/179 | 0/274 |
| person_near | as_person | 377.8 | 379.3 | 0.981 | 1 | 0 | 0 | 109/109 | 72/72 | 125/144 | 0/179 | 0/274 |
| person_far | any_class | 404.2 | 405.7 | 0.987 | 0 | 0 | 0 | 91/91 | 73/73 | 142/146 | 3/179 | 0/289 |
| person_far | as_person | 404.2 | 404.2 | 0.984 | 0 | 0 | 0 | 91/91 | 73/73 | 142/146 | 2/179 | 0/289 |
| tripod | any_class | 790.7 | 792.4 | 0.37 | 3 | 0 | 0 | 0/39 | 11/85 | 127/132 | 47/201 | 4/321 |
| turnout_2 (non-hazard) | any_class | 284.7 | 285.5 | 0.34 | 1 | 0 | 0 | 0/74 | 20/65 | 48/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.45 / 0.56 (127)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (142); 400-700: -0.74 / 0.75 (3)
- tripod: 100-200: +0.05 / 0.08 (11); 200-400: -0.03 / 0.15 (127); 400-700: -0.13 / 0.18 (47); 700+: +0.11 / 0.11 (4)

**False alarms (conf>=0.3): 13.6 s under false alarm (8.7 % of the ride).** Secondary: 1 episodes, 68 rows in 68 frames (8.7 % of frames); 0.39 / min, 95 % CI [0.0, 1.14] / min, [np.float64(0.0), np.float64(2.68)] / km. Person-class rows not on a person: 179.

- r2@turnout_2: 68 frames, 101.2-122.4 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 359.2 | 360.2 | 0.879 | 0 | 0 | 0 | 89/109 | 72/72 | 100/144 | 0/179 | 0/274 |
| person_near | as_person | 359.2 | 360.2 | 0.879 | 0 | 0 | 0 | 89/109 | 72/72 | 100/144 | 0/179 | 0/274 |
| person_far | any_class | 361.3 | 361.3 | 0.993 | 0 | 0 | 0 | 91/91 | 73/73 | 107/146 | 0/179 | 0/289 |
| person_far | as_person | 361.3 | 361.3 | 0.993 | 0 | 0 | 0 | 91/91 | 73/73 | 107/146 | 0/179 | 0/289 |
| tripod | any_class | 404.8 | 405.8 | 0.448 | 0 | 0 | 0 | 0/39 | 0/85 | 112/132 | 5/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | 276.4 | 277.4 | 0.105 | 1 | 0 | 0 | 0/74 | 0/65 | 20/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (89); 100-200: -0.35 / 0.39 (72); 200-400: -0.44 / 0.56 (100)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.78 (107)
- tripod: 200-400: -0.03 / 0.18 (112); 400-700: -0.13 / 0.18 (5)

**False alarms (conf>=0.5): 4.0 s under false alarm (2.6 % of the ride).** Secondary: 1 episodes, 20 rows in 20 frames (2.6 % of frames); 0.39 / min, 95 % CI [0.0, 1.14] / min, [np.float64(0.0), np.float64(2.68)] / km. Person-class rows not on a person: 116.

- r2@turnout_2: 20 frames, 103.0-109.8 s

Confidence AUC, hazard rows vs other rows: 0.691 (n = 1951 / 169).
