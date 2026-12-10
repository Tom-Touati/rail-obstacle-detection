# Own evaluation: `runs/suite/f23c__scenB.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23c/band_width.json 1c5fa650b2ae6c59, solution_v23c/calibration.json 692be82c70270274, solution_v23c/camera.py b633831bdf1ae1fa, solution_v23c/confidence.py 8b5f30b9da56c3f0, solution_v23c/cue_llr.json 88d624d0da25a90f, solution_v23c/horizon_drift.json 4426fadb138b5aaa, solution_v23c/osm_infra.json 238bfb20563cac16, solution_v23c/osm_map.py d4a846d28245495f, solution_v23c/params.py 92aab1a5fd8069d6, solution_v23c/perception.py b600271f042b5550, solution_v23c/pitch_row_model.json a9166598f5df8657, solution_v23c/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results ddbedeb381ad3e40

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P3 | any_class | 198.6 | 200.3 | 0.361 | 5 | 1 | 0 | 27/60 | 16/59 | 0/119 | 0/160 | - |
| P3 | as_person | 198.6 | 200.3 | 0.361 | 5 | 1 | 0 | 27/60 | 16/59 | 0/119 | 0/160 | - |
| P4 | any_class | 236.1 | 237.8 | 1.0 | 0 | 0 | 0 | 35/35 | 59/59 | 22/119 | 0/186 | 0/51 |
| P4 | as_person | 155.4 | 157.1 | 1.0 | 0 | 0 | 0 | 35/35 | 33/59 | 0/119 | 0/186 | 0/51 |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | 418.5 | 420.2 | 1.0 | 0 | 0 | 0 | - | - | - | 9/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P3: 0-100: +2.89 / 4.48 (27); 100-200: +2.25 / 4.55 (16)
- P4: 0-100: +0.04 / 0.04 (35); 100-200: +0.08 / 0.15 (59); 200-400: +0.13 / 0.20 (22)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 17.8 s under false alarm (19.8 % of the ride).** Secondary: 2 episodes, 89 rows in 89 frames (19.8 % of frames); 1.34 / min, 95 % CI [0.0, 3.19] / min, [np.float64(0.0), np.float64(6.69)] / km. Person-class rows not on a person: 89.

- c1@nothing: 46 frames, 43.2-59.4 s
- c5@nothing: 43 frames, 61.2-72.4 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P3 | any_class | 198.6 | 200.3 | 0.361 | 5 | 1 | 0 | 27/60 | 16/59 | 0/119 | 0/160 | - |
| P3 | as_person | 198.6 | 200.3 | 0.361 | 5 | 1 | 0 | 27/60 | 16/59 | 0/119 | 0/160 | - |
| P4 | any_class | 162.1 | 163.8 | 1.0 | 0 | 0 | 0 | 35/35 | 37/59 | 0/119 | 0/186 | 0/51 |
| P4 | as_person | 155.4 | 157.1 | 1.0 | 0 | 0 | 0 | 35/35 | 33/59 | 0/119 | 0/186 | 0/51 |
| person_near | any_class | 425.2 | 426.9 | 1.0 | 0 | 0 | 0 | - | - | - | 13/176 | 0/274 |
| person_near | as_person | 418.5 | 420.2 | 1.0 | 0 | 0 | 0 | - | - | - | 9/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P3: 0-100: +2.89 / 4.48 (27); 100-200: +2.25 / 4.55 (16)
- P4: 0-100: +0.04 / 0.04 (35); 100-200: +0.04 / 0.10 (37)
- person_near: 400-700: -0.51 / 0.55 (13)
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 17.8 s under false alarm (19.8 % of the ride).** Secondary: 2 episodes, 89 rows in 89 frames (19.8 % of frames); 1.34 / min, 95 % CI [0.0, 3.19] / min, [np.float64(0.0), np.float64(6.69)] / km. Person-class rows not on a person: 89.

- c1@nothing: 46 frames, 43.2-59.4 s
- c5@nothing: 43 frames, 61.2-72.4 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P3 | any_class | 198.6 | 200.3 | 0.361 | 5 | 1 | 0 | 27/60 | 16/59 | 0/119 | 0/160 | - |
| P3 | as_person | 198.6 | 200.3 | 0.361 | 5 | 1 | 0 | 27/60 | 16/59 | 0/119 | 0/160 | - |
| P4 | any_class | 153.7 | 153.7 | 0.985 | 0 | 0 | 0 | 35/35 | 31/59 | 0/119 | 0/186 | 0/51 |
| P4 | as_person | 153.7 | 153.7 | 0.985 | 0 | 0 | 0 | 35/35 | 31/59 | 0/119 | 0/186 | 0/51 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P3: 0-100: +2.89 / 4.48 (27); 100-200: +2.25 / 4.55 (16)
- P4: 0-100: +0.04 / 0.04 (35); 100-200: +0.01 / 0.10 (31)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 17.8 s under false alarm (19.8 % of the ride).** Secondary: 2 episodes, 89 rows in 89 frames (19.8 % of frames); 1.34 / min, 95 % CI [0.0, 3.19] / min, [np.float64(0.0), np.float64(6.69)] / km. Person-class rows not on a person: 89.

- c1@nothing: 46 frames, 43.2-59.4 s
- c5@nothing: 43 frames, 61.2-72.4 s

Confidence AUC, hazard rows vs other rows: 0.077 (n = 1126 / 89).
