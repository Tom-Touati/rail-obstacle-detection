# Own evaluation: `runs/suite/f23c__ride__shake.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23c/band_width.json 1c5fa650b2ae6c59, solution_v23c/calibration.json 692be82c70270274, solution_v23c/camera.py b633831bdf1ae1fa, solution_v23c/confidence.py 8b5f30b9da56c3f0, solution_v23c/cue_llr.json 88d624d0da25a90f, solution_v23c/horizon_drift.json 4426fadb138b5aaa, solution_v23c/osm_infra.json 238bfb20563cac16, solution_v23c/osm_map.py d4a846d28245495f, solution_v23c/params.py 92aab1a5fd8069d6, solution_v23c/perception.py b600271f042b5550, solution_v23c/pitch_row_model.json a9166598f5df8657, solution_v23c/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results bd8393acb0d56ea5

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 662.3 | 664.0 | 0.724 | 2 | 0 | 0 | 109/109 | 72/72 | 137/144 | 31/179 | 0/274 |
| person_near | as_person | 357.0 | 342.5 | 0.953 | 1 | 0 | 0 | 109/109 | 72/72 | 100/144 | 0/179 | 0/274 |
| person_far | any_class | 687.2 | 688.9 | 0.724 | 2 | 0 | 0 | 91/91 | 73/73 | 139/146 | 46/179 | 0/289 |
| person_far | as_person | 404.2 | 404.2 | 0.914 | 1 | 0 | 0 | 91/91 | 73/73 | 120/146 | 2/179 | 0/289 |
| tripod | any_class | 742.0 | 743.6 | 0.732 | 1 | 0 | 0 | 39/39 | 85/85 | 132/132 | 84/201 | 13/321 |
| turnout_2 (non-hazard) | any_class | 322.8 | 290.8 | 0.451 | 2 | 0 | 0 | 0/74 | 40/65 | 67/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (137); 400-700: -0.35 / 0.55 (31)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (139); 400-700: -0.91 / 0.95 (46)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: -0.13 / 0.17 (84); 700+: +0.11 / 0.11 (13)

**False alarms (conf>=0): 25.0 s under false alarm (16.1 % of the ride).** Secondary: 2 episodes, 168 rows in 125 frames (16.1 % of frames); 0.77 / min, 95 % CI [0.0, 1.84] / min, [np.float64(0.0), np.float64(4.32)] / km. Person-class rows not on a person: 179.

- r2@turnout_2: 107 frames, 93.8-124.6 s
- r4@turnout_1: 61 frames, 106.2-118.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 357.0 | 342.5 | 0.953 | 1 | 0 | 0 | 109/109 | 72/72 | 100/144 | 0/179 | 0/274 |
| person_near | as_person | 357.0 | 342.5 | 0.953 | 1 | 0 | 0 | 109/109 | 72/72 | 100/144 | 0/179 | 0/274 |
| person_far | any_class | 404.2 | 405.7 | 0.917 | 1 | 0 | 0 | 91/91 | 73/73 | 120/146 | 3/179 | 0/289 |
| person_far | as_person | 404.2 | 404.2 | 0.914 | 1 | 0 | 0 | 91/91 | 73/73 | 120/146 | 2/179 | 0/289 |
| tripod | any_class | 476.3 | 478.0 | 0.781 | 1 | 0 | 0 | 0/39 | 81/85 | 132/132 | 40/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | 284.7 | 285.5 | 0.34 | 1 | 0 | 0 | 0/74 | 20/65 | 48/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.44 / 0.56 (100)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.78 (120); 400-700: -0.74 / 0.75 (3)
- tripod: 100-200: -0.01 / 0.05 (81); 200-400: -0.03 / 0.14 (132); 400-700: -0.13 / 0.18 (40)

**False alarms (conf>=0.3): 13.6 s under false alarm (8.7 % of the ride).** Secondary: 1 episodes, 68 rows in 68 frames (8.7 % of frames); 0.39 / min, 95 % CI [0.0, 1.14] / min, [np.float64(0.0), np.float64(2.68)] / km. Person-class rows not on a person: 179.

- r2@turnout_2: 68 frames, 101.2-122.4 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 338.1 | 319.5 | 0.855 | 3 | 0 | 0 | 81/109 | 72/72 | 82/144 | 0/179 | 0/274 |
| person_near | as_person | 338.1 | 319.5 | 0.855 | 3 | 0 | 0 | 81/109 | 72/72 | 82/144 | 0/179 | 0/274 |
| person_far | any_class | 361.3 | 361.3 | 0.993 | 0 | 0 | 0 | 91/91 | 73/73 | 107/146 | 0/179 | 0/289 |
| person_far | as_person | 361.3 | 361.3 | 0.993 | 0 | 0 | 0 | 91/91 | 73/73 | 107/146 | 0/179 | 0/289 |
| tripod | any_class | 415.1 | 413.3 | 0.607 | 0 | 0 | 0 | 0/39 | 19/85 | 132/132 | 14/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | 276.4 | 276.4 | 0.079 | 2 | 0 | 0 | 0/74 | 0/65 | 15/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (81); 100-200: -0.35 / 0.39 (72); 200-400: -0.44 / 0.56 (82)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.78 (107)
- tripod: 100-200: +0.05 / 0.07 (19); 200-400: -0.03 / 0.14 (132); 400-700: -0.14 / 0.18 (14)

**False alarms (conf>=0.5): 3.0 s under false alarm (1.9 % of the ride).** Secondary: 1 episodes, 15 rows in 15 frames (1.9 % of frames); 0.39 / min, 95 % CI [0.0, 1.14] / min, [np.float64(0.0), np.float64(2.68)] / km. Person-class rows not on a person: 126.

- r2@turnout_2: 15 frames, 103.0-109.6 s

Confidence AUC, hazard rows vs other rows: 0.854 (n = 1051 / 168).
