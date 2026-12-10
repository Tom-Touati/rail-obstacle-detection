# Own evaluation: `runs/suite/f23c__ride__dusk.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23c/band_width.json 1c5fa650b2ae6c59, solution_v23c/calibration.json 692be82c70270274, solution_v23c/camera.py b633831bdf1ae1fa, solution_v23c/confidence.py 8b5f30b9da56c3f0, solution_v23c/cue_llr.json 88d624d0da25a90f, solution_v23c/horizon_drift.json 4426fadb138b5aaa, solution_v23c/osm_infra.json 238bfb20563cac16, solution_v23c/osm_map.py d4a846d28245495f, solution_v23c/params.py 92aab1a5fd8069d6, solution_v23c/perception.py b600271f042b5550, solution_v23c/pitch_row_model.json a9166598f5df8657, solution_v23c/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 95a042257a691b7c

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 0.892 | 2 | 0 | 0 | 109/109 | 72/72 | 144/144 | 125/179 | 54/274 |
| person_near | as_person | 315.9 | 315.9 | 0.866 | 2 | 0 | 0 | 109/109 | 72/72 | 38/144 | 0/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 0.909 | 2 | 0 | 0 | 91/91 | 73/73 | 146/146 | 143/179 | 125/289 |
| person_far | as_person | 338.2 | 274.4 | 0.845 | 1 | 0 | 0 | 91/91 | 73/73 | 48/146 | 0/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 0.964 | 1 | 0 | 0 | 39/39 | 85/85 | 132/132 | 201/201 | 266/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.27 / 0.35 (125); 700+: -0.31 / 0.47 (54)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.68 / 0.91 (143); 700+: -0.93 / 1.03 (125)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.06 / 0.17 (201); 700+: -0.11 / 0.16 (266)

**False alarms (conf>=0): 12.2 s under false alarm (7.8 % of the ride).** Secondary: 1 episodes, 61 rows in 61 frames (7.8 % of frames); 0.39 / min, 95 % CI [0.0, 1.14] / min, [np.float64(0.0), np.float64(2.68)] / km. Person-class rows not on a person: 77.

- r4@turnout_1: 61 frames, 106.2-118.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 315.9 | 315.9 | 0.866 | 2 | 0 | 0 | 109/109 | 72/72 | 38/144 | 0/179 | 0/274 |
| person_near | as_person | 315.9 | 315.9 | 0.866 | 2 | 0 | 0 | 109/109 | 72/72 | 38/144 | 0/179 | 0/274 |
| person_far | any_class | 397.1 | 389.7 | 0.708 | 3 | 0 | 0 | 91/91 | 73/73 | 54/146 | 0/179 | 0/289 |
| person_far | as_person | 338.2 | 274.4 | 0.845 | 1 | 0 | 0 | 91/91 | 73/73 | 48/146 | 0/179 | 0/289 |
| tripod | any_class | 324.0 | 324.0 | 0.716 | 0 | 0 | 0 | 0/39 | 66/85 | 83/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.41 / 0.56 (38)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.87 (54)
- tripod: 100-200: -0.01 / 0.05 (66); 200-400: +0.02 / 0.10 (83)

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [np.float64(0.0), np.float64(3.34)] / km. Person-class rows not on a person: 77.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 246.1 | 247.8 | 0.904 | 0 | 0 | 0 | 89/109 | 72/72 | 28/144 | 0/179 | 0/274 |
| person_near | as_person | 246.1 | 247.8 | 0.904 | 0 | 0 | 0 | 89/109 | 72/72 | 28/144 | 0/179 | 0/274 |
| person_far | any_class | 267.6 | 269.3 | 0.99 | 0 | 0 | 0 | 91/91 | 73/73 | 41/146 | 0/179 | 0/289 |
| person_far | as_person | 267.6 | 269.3 | 0.99 | 0 | 0 | 0 | 91/91 | 73/73 | 41/146 | 0/179 | 0/289 |
| tripod | any_class | 299.0 | 300.6 | 0.264 | 0 | 0 | 0 | 0/39 | 0/85 | 51/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (89); 100-200: -0.35 / 0.39 (72); 200-400: -0.41 / 0.44 (28)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.78 (41)
- tripod: 200-400: +0.02 / 0.04 (51)

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [np.float64(0.0), np.float64(3.34)] / km. Person-class rows not on a person: 51.


Confidence AUC, hazard rows vs other rows: 0.973 (n = 1805 / 61).
