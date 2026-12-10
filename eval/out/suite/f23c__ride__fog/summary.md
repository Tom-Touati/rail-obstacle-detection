# Own evaluation: `runs/suite/f23c__ride__fog.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23c/band_width.json 1c5fa650b2ae6c59, solution_v23c/calibration.json 692be82c70270274, solution_v23c/camera.py b633831bdf1ae1fa, solution_v23c/confidence.py 8b5f30b9da56c3f0, solution_v23c/cue_llr.json 88d624d0da25a90f, solution_v23c/horizon_drift.json 4426fadb138b5aaa, solution_v23c/osm_infra.json 238bfb20563cac16, solution_v23c/osm_map.py d4a846d28245495f, solution_v23c/params.py 92aab1a5fd8069d6, solution_v23c/perception.py b600271f042b5550, solution_v23c/pitch_row_model.json a9166598f5df8657, solution_v23c/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 99697ea8c119cf02

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 790.2 | 791.9 | 0.708 | 2 | 0 | 0 | 109/109 | 72/72 | 144/144 | 65/179 | 5/274 |
| person_near | as_person | 144.4 | 145.7 | 1.0 | 0 | 0 | 0 | 109/109 | 33/72 | 0/144 | 0/179 | 0/274 |
| person_far | any_class | 932.9 | 934.5 | 0.804 | 2 | 0 | 0 | 91/91 | 73/73 | 146/146 | 88/179 | 107/289 |
| person_far | as_person | 163.8 | 165.2 | 1.0 | 0 | 0 | 0 | 91/91 | 47/73 | 0/146 | 0/179 | 0/289 |
| tripod | any_class | 1093.4 | 1095.0 | 0.894 | 1 | 0 | 0 | 39/39 | 85/85 | 132/132 | 201/201 | 161/321 |
| turnout_2 (non-hazard) | any_class | 778.1 | None | 0.004 | 0 | 0 | 0 | 0/74 | 0/65 | 0/145 | 0/178 | 2/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.25 / 0.32 (65); 700+: -0.31 / 0.36 (5)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.65 / 0.91 (88); 700+: -0.93 / 1.02 (107)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.06 / 0.17 (201); 700+: -0.14 / 0.16 (161)

**False alarms (conf>=0): 12.6 s under false alarm (8.1 % of the ride).** Secondary: 2 episodes, 63 rows in 63 frames (8.1 % of frames); 0.77 / min, 95 % CI [0.0, 1.84] / min, [np.float64(0.0), np.float64(4.32)] / km. Person-class rows not on a person: 6.

- r2@turnout_2: 2 frames, 39.4-39.6 s
- r4@turnout_1: 61 frames, 106.2-118.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 144.4 | 145.7 | 1.0 | 0 | 0 | 0 | 109/109 | 33/72 | 0/144 | 0/179 | 0/274 |
| person_near | as_person | 144.4 | 145.7 | 1.0 | 0 | 0 | 0 | 109/109 | 33/72 | 0/144 | 0/179 | 0/274 |
| person_far | any_class | 401.3 | 402.7 | 0.46 | 1 | 0 | 0 | 91/91 | 47/73 | 4/146 | 1/179 | 0/289 |
| person_far | as_person | 163.8 | 165.2 | 1.0 | 0 | 0 | 0 | 91/91 | 47/73 | 0/146 | 0/179 | 0/289 |
| tripod | any_class | 1034.7 | 1036.4 | 0.049 | 3 | 0 | 0 | 0/39 | 0/85 | 6/132 | 7/201 | 19/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.32 / 0.38 (33)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (47); 200-400: -0.92 / 0.92 (4); 400-700: -0.75 / 0.75 (1)
- tripod: 200-400: -0.01 / 0.03 (6); 400-700: -0.13 / 0.13 (7); 700+: -0.07 / 0.16 (19)

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [np.float64(0.0), np.float64(3.34)] / km. Person-class rows not on a person: 6.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 137.6 | 138.9 | 0.854 | 0 | 0 | 0 | 89/109 | 28/72 | 0/144 | 0/179 | 0/274 |
| person_near | as_person | 137.6 | 138.9 | 0.854 | 0 | 0 | 0 | 89/109 | 28/72 | 0/144 | 0/179 | 0/274 |
| person_far | any_class | 158.3 | 159.7 | 1.0 | 0 | 0 | 0 | 91/91 | 43/73 | 0/146 | 0/179 | 0/289 |
| person_far | as_person | 158.3 | 159.7 | 1.0 | 0 | 0 | 0 | 91/91 | 43/73 | 0/146 | 0/179 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | 0/39 | 0/85 | 0/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (89); 100-200: -0.31 / 0.39 (28)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (43)
- tripod: 

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [np.float64(0.0), np.float64(3.34)] / km. Person-class rows not on a person: 0.


Confidence AUC, hazard rows vs other rows: 0.853 (n = 1518 / 63).
