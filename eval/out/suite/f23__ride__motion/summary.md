# Own evaluation: `runs/suite/f23__ride__motion.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23/band_width.json 1c5fa650b2ae6c59, solution_v23/calibration.json 692be82c70270274, solution_v23/camera.py 4f907fcdf74a4f3e, solution_v23/confidence.py 8b5f30b9da56c3f0, solution_v23/cue_llr.json 88d624d0da25a90f, solution_v23/horizon_drift.json 4426fadb138b5aaa, solution_v23/osm_infra.json 238bfb20563cac16, solution_v23/osm_map.py d4a846d28245495f, solution_v23/params.py d2581e2b1e11df12, solution_v23/perception.py b600271f042b5550, solution_v23/pitch_row_model.json a9166598f5df8657, solution_v23/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 7a06e601f5df0cfe

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 0.731 | 3 | 0 | 0 | 109/109 | 72/72 | 106/144 | 72/179 | 54/274 |
| person_near | as_person | 93.8 | 95.1 | 1.0 | 0 | 0 | 0 | 105/109 | 0/72 | 0/144 | 0/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 0.934 | 1 | 0 | 0 | 91/91 | 73/73 | 123/146 | 160/179 | 147/289 |
| person_far | as_person | 154.2 | 155.6 | 1.0 | 0 | 0 | 0 | 91/91 | 40/73 | 0/146 | 0/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 0.944 | 1 | 0 | 0 | 39/39 | 85/85 | 132/132 | 159/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | 331.5 | 333.0 | 0.037 | 0 | 0 | 0 | 0/74 | 0/65 | 9/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.44 / 0.56 (106); 400-700: -0.25 / 0.31 (72); 700+: -0.31 / 0.47 (54)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.78 (123); 400-700: -0.65 / 0.74 (160); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.13 / 0.18 (159); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 14.0 s under false alarm (9.0 % of the ride).** Secondary: 2 episodes, 70 rows in 70 frames (9.0 % of frames); 0.77 / min, 95 % CI [0.0, 1.84] / min, [np.float64(0.0), np.float64(4.32)] / km. Person-class rows not on a person: 68.

- r2@turnout_2: 9 frames, 92.6-94.2 s
- r4@turnout_1: 61 frames, 106.2-118.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 93.8 | 95.1 | 1.0 | 0 | 0 | 0 | 105/109 | 0/72 | 0/144 | 0/179 | 0/274 |
| person_near | as_person | 93.8 | 95.1 | 1.0 | 0 | 0 | 0 | 105/109 | 0/72 | 0/144 | 0/179 | 0/274 |
| person_far | any_class | 154.2 | 155.6 | 1.0 | 0 | 0 | 0 | 91/91 | 40/73 | 0/146 | 0/179 | 0/289 |
| person_far | as_person | 154.2 | 155.6 | 1.0 | 0 | 0 | 0 | 91/91 | 40/73 | 0/146 | 0/179 | 0/289 |
| tripod | any_class | 1099.8 | 237.4 | 0.174 | 1 | 0 | 0 | 7/39 | 85/85 | 27/132 | 0/201 | 2/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.38 / 0.40 (105)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (40)
- tripod: 0-100: -0.02 / 0.02 (7); 100-200: -0.01 / 0.05 (85); 200-400: +0.04 / 0.10 (27); 700+: -0.13 / 0.13 (2)

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [np.float64(0.0), np.float64(3.34)] / km. Person-class rows not on a person: 68.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 91.0 | 92.4 | 1.0 | 0 | 0 | 0 | 103/109 | 0/72 | 0/144 | 0/179 | 0/274 |
| person_near | as_person | 91.0 | 92.4 | 1.0 | 0 | 0 | 0 | 103/109 | 0/72 | 0/144 | 0/179 | 0/274 |
| person_far | any_class | 151.4 | 148.6 | 0.984 | 0 | 0 | 0 | 91/91 | 36/73 | 0/146 | 0/179 | 0/289 |
| person_far | as_person | 151.4 | 148.6 | 0.984 | 0 | 0 | 0 | 91/91 | 36/73 | 0/146 | 0/179 | 0/289 |
| tripod | any_class | 233.4 | 234.7 | 0.49 | 0 | 0 | 0 | 0/39 | 48/85 | 25/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.38 / 0.40 (103)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (36)
- tripod: 100-200: +0.05 / 0.06 (48); 200-400: +0.06 / 0.10 (25)

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [np.float64(0.0), np.float64(3.34)] / km. Person-class rows not on a person: 66.


Confidence AUC, hazard rows vs other rows: 0.863 (n = 1715 / 70).
