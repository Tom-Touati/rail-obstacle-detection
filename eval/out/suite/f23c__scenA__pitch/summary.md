# Own evaluation: `runs/suite/f23c__scenA__pitch.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23c/band_width.json 1c5fa650b2ae6c59, solution_v23c/calibration.json 692be82c70270274, solution_v23c/camera.py b633831bdf1ae1fa, solution_v23c/confidence.py 8b5f30b9da56c3f0, solution_v23c/cue_llr.json 88d624d0da25a90f, solution_v23c/horizon_drift.json 4426fadb138b5aaa, solution_v23c/osm_infra.json 238bfb20563cac16, solution_v23c/osm_map.py d4a846d28245495f, solution_v23c/params.py 92aab1a5fd8069d6, solution_v23c/perception.py b600271f042b5550, solution_v23c/pitch_row_model.json a9166598f5df8657, solution_v23c/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 97df1917d2297a21

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 576.4 | 576.4 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 119/119 | 130/130 | - |
| P1 | as_person | 247.9 | 249.6 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 29/119 | 0/130 | - |
| P2 | any_class | 786.7 | 787.9 | 1.0 | 0 | 0 | 0 | 11/11 | 59/59 | 119/119 | 179/179 | 74/82 |
| P2 | as_person | 486.4 | 488.1 | 0.183 | 0 | 0 | 0 | 0/11 | 0/59 | 0/119 | 44/179 | 0/82 |
| phantom (non-hazard) | any_class | 676.4 | 676.4 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 118/118 | 190/190 | - |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | 411.8 | 413.5 | 1.0 | 0 | 0 | 0 | - | - | - | 5/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | 485.4 | 487.1 | 1.0 | 0 | 0 | 0 | - | - | 28/28 | 51/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 225.8 | 227.5 | 0.368 | 0 | 0 | 0 | - | 0/3 | 7/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: +0.02 / 0.18 (119); 400-700: +0.10 / 0.17 (130)
- P2: 0-100: +0.04 / 0.04 (11); 100-200: +0.04 / 0.05 (59); 200-400: +0.04 / 0.05 (119); 400-700: -0.08 / 0.11 (179); 700+: +0.00 / 0.06 (74)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 90.0 s under false alarm (100.0 % of the ride).** Secondary: 4 episodes, 516 rows in 450 frames (100.0 % of frames); 2.67 / min, 95 % CI [0.05, 5.29] / min, [np.float64(0.11), np.float64(11.1)] / km. Person-class rows not on a person: 129.

- r13@phantom: 427 frames, 0.0-85.2 s
- r2@turnout_2: 79 frames, 74.2-89.8 s
- c2@turnout_1: 7 frames, 86.2-87.4 s
- c2@nothing: 3 frames, 87.6-88.0 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 247.9 | 249.6 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 29/119 | 0/130 | - |
| P1 | as_person | 247.9 | 249.6 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 29/119 | 0/130 | - |
| P2 | any_class | 486.4 | 488.1 | 0.382 | 0 | 0 | 0 | 0/11 | 0/59 | 40/119 | 52/179 | 0/82 |
| P2 | as_person | 486.4 | 488.1 | 0.183 | 0 | 0 | 0 | 0/11 | 0/59 | 0/119 | 44/179 | 0/82 |
| phantom (non-hazard) | any_class | 403.4 | 405.1 | 0.662 | 0 | 0 | 0 | 0/59 | 38/60 | 118/118 | 3/190 | - |
| person_near | any_class | 416.8 | 418.5 | 1.0 | 0 | 0 | 0 | - | - | - | 8/176 | 0/274 |
| person_near | as_person | 411.8 | 413.5 | 1.0 | 0 | 0 | 0 | - | - | - | 5/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | 446.7 | 448.4 | 0.964 | 0 | 0 | 0 | - | - | 28/28 | 26/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 225.8 | 227.5 | 0.368 | 0 | 0 | 0 | - | 0/3 | 7/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.18 / 0.18 (29)
- P2: 200-400: +0.04 / 0.05 (40); 400-700: -0.05 / 0.07 (52)
- person_near: 400-700: -0.52 / 0.55 (8)
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 42.6 s under false alarm (47.3 % of the ride).** Secondary: 4 episodes, 223 rows in 213 frames (47.3 % of frames); 2.67 / min, 95 % CI [0.05, 5.29] / min, [np.float64(0.11), np.float64(11.1)] / km. Person-class rows not on a person: 129.

- r13@phantom: 159 frames, 37.4-69.0 s
- r2@turnout_2: 54 frames, 78.8-89.8 s
- c2@turnout_1: 7 frames, 86.2-87.4 s
- c2@nothing: 3 frames, 87.6-88.0 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 244.5 | 246.2 | 0.993 | 0 | 0 | 0 | 60/60 | 59/59 | 26/119 | 0/130 | - |
| P1 | as_person | 244.5 | 246.2 | 0.993 | 0 | 0 | 0 | 60/60 | 59/59 | 26/119 | 0/130 | - |
| P2 | any_class | 472.9 | 474.6 | 0.086 | 1 | 0 | 0 | 0/11 | 0/59 | 0/119 | 20/179 | 0/82 |
| P2 | as_person | 472.9 | 474.6 | 0.086 | 1 | 0 | 0 | 0/11 | 0/59 | 0/119 | 20/179 | 0/82 |
| phantom (non-hazard) | any_class | 400.0 | 401.7 | 0.462 | 0 | 0 | 0 | 0/59 | 0/60 | 109/118 | 1/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | 411.4 | 413.1 | 0.257 | 2 | 0 | 0 | - | - | 3/28 | 6/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 225.8 | 227.5 | 0.368 | 0 | 0 | 0 | - | 0/3 | 7/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.18 / 0.18 (26)
- P2: 400-700: -0.06 / 0.06 (20)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 25.8 s under false alarm (28.7 % of the ride).** Secondary: 4 episodes, 129 rows in 129 frames (28.7 % of frames); 2.67 / min, 95 % CI [0.05, 5.29] / min, [np.float64(0.11), np.float64(11.1)] / km. Person-class rows not on a person: 120.

- r13@phantom: 110 frames, 37.8-59.6 s
- r2@turnout_2: 9 frames, 83.0-88.8 s
- c2@turnout_1: 7 frames, 86.2-87.4 s
- c2@nothing: 3 frames, 87.6-88.0 s

Confidence AUC, hazard rows vs other rows: 0.468 (n = 1777 / 516).
