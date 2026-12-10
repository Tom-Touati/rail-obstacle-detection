# Own evaluation: `runs/suite/it_I2__scenD.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23c/band_width.json 1c5fa650b2ae6c59, solution_v23c/calibration.json 692be82c70270274, solution_v23c/camera.py b633831bdf1ae1fa, solution_v23c/confidence.py 8b5f30b9da56c3f0, solution_v23c/cue_llr.json 88d624d0da25a90f, solution_v23c/horizon_drift.json 4426fadb138b5aaa, solution_v23c/osm_infra.json 238bfb20563cac16, solution_v23c/osm_map.py d4a846d28245495f, solution_v23c/params.py 94b7b2fa448cab3f, solution_v23c/perception.py b600271f042b5550, solution_v23c/pitch_row_model.json a9166598f5df8657, solution_v23c/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 298ef9328c574edd

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D_beside (non-hazard) | any_class | 496.4 | 496.4 | 0.897 | 1 | 0 | 0 | 59/59 | 60/60 | 119/119 | 49/82 | - |
| D_barrier | any_class | 88.1 | 89.8 | 1.0 | 0 | 0 | 0 | 53/60 | 0/59 | 0/119 | 0/130 | - |
| D_drum | any_class | 696.4 | 696.4 | 0.936 | 1 | 0 | 0 | 59/59 | 60/60 | 119/119 | 173/201 | - |
| person_near | any_class | 802.0 | 803.6 | 0.768 | 1 | 0 | 0 | - | - | - | 121/176 | 61/274 |
| person_near | as_person | 413.5 | 415.1 | 1.0 | 0 | 0 | 0 | - | - | - | 6/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 0.854 | 1 | 0 | 0 | - | - | - | 116/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- D_barrier: 0-100: +0.02 / 0.09 (53)
- D_drum: 0-100: -0.13 / 0.13 (59); 100-200: -0.05 / 0.08 (60); 200-400: -0.05 / 0.12 (119); 400-700: +0.13 / 0.23 (173)
- person_near: 400-700: -0.28 / 0.35 (121); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.67 / 0.75 (116); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 57.4 s under false alarm (63.8 % of the ride).** Secondary: 1 episodes, 287 rows in 287 frames (63.8 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 0.

- r26@D_beside: 287 frames, 0.0-63.8 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D_beside (non-hazard) | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/82 | - |
| D_barrier | any_class | 88.1 | 89.8 | 1.0 | 0 | 0 | 0 | 53/60 | 0/59 | 0/119 | 0/130 | - |
| D_drum | any_class | 484.0 | 485.7 | 0.76 | 0 | 0 | 0 | 0/59 | 50/60 | 119/119 | 50/201 | - |
| person_near | any_class | 418.5 | 420.2 | 1.0 | 0 | 0 | 0 | - | - | - | 9/176 | 0/274 |
| person_near | as_person | 413.5 | 415.1 | 1.0 | 0 | 0 | 0 | - | - | - | 6/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- D_barrier: 0-100: +0.02 / 0.09 (53)
- D_drum: 100-200: -0.05 / 0.08 (50); 200-400: -0.05 / 0.12 (119); 400-700: -0.13 / 0.14 (50)
- person_near: 400-700: -0.52 / 0.55 (9)
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D_beside (non-hazard) | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/82 | - |
| D_barrier | any_class | 88.1 | 89.8 | 1.0 | 0 | 0 | 0 | 53/60 | 0/59 | 0/119 | 0/130 | - |
| D_drum | any_class | 478.9 | 480.6 | 0.733 | 1 | 0 | 0 | 0/59 | 43/60 | 119/119 | 47/201 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- D_barrier: 0-100: +0.02 / 0.09 (53)
- D_drum: 100-200: -0.04 / 0.08 (43); 200-400: -0.05 / 0.12 (119); 400-700: -0.13 / 0.14 (47)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


Confidence AUC, hazard rows vs other rows: 0.948 (n = 1331 / 287).
