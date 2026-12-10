# Own evaluation: `runs/suite/f16__scenE.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v16/band_width.json 1c5fa650b2ae6c59, solution_v16/calibration.json 692be82c70270274, solution_v16/camera.py 77de7b293aa4c642, solution_v16/confidence.py 8b5f30b9da56c3f0, solution_v16/cue_llr.json 88d624d0da25a90f, solution_v16/horizon_drift.json 4426fadb138b5aaa, solution_v16/osm_infra.json 238bfb20563cac16, solution_v16/osm_map.py d4a846d28245495f, solution_v16/params.py dc7d5c7b811219b0, solution_v16/perception.py 2a6e42b2997f7cc9, solution_v16/pitch_row_model.json a9166598f5df8657, solution_v16/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 908ec167ac8c03ad

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E_person+E_drum | any_class | 616.4 | 616.4 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 119/119 | 154/154 | - |
| E_person+E_drum | as_person | 287.9 | 277.8 | 0.965 | 0 | 0 | 0 | 60/60 | 59/59 | 47/119 | 0/154 | - |
| E_small | any_class | 792.6 | 793.7 | 1.0 | 0 | 0 | 0 | - | 58/58 | 119/119 | 179/179 | 74/94 |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | 416.8 | 418.5 | 0.625 | 0 | 0 | 0 | - | - | - | 5/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- E_person+E_drum: 0-100: -0.09 / 0.15 (60); 100-200: -0.00 / 0.14 (59); 200-400: -0.10 / 0.17 (119); 400-700: +0.10 / 0.16 (154)
- E_small: 100-200: -0.06 / 0.10 (58); 200-400: -0.20 / 0.22 (119); 400-700: +0.07 / 0.31 (179); 700+: +0.17 / 0.22 (74)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 8.


## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E_person+E_drum | any_class | 434.3 | 435.9 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 119/119 | 21/154 | - |
| E_person+E_drum | as_person | 287.9 | 277.8 | 0.965 | 0 | 0 | 0 | 60/60 | 59/59 | 47/119 | 0/154 | - |
| E_small | any_class | 472.7 | 474.4 | 0.448 | 0 | 0 | 0 | - | 0/58 | 55/119 | 44/179 | 0/94 |
| person_near | any_class | 418.5 | 420.2 | 1.0 | 0 | 0 | 0 | - | - | - | 9/176 | 0/274 |
| person_near | as_person | 416.8 | 418.5 | 0.625 | 0 | 0 | 0 | - | - | - | 5/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- E_person+E_drum: 0-100: -0.09 / 0.15 (60); 100-200: -0.00 / 0.14 (59); 200-400: -0.10 / 0.17 (119); 400-700: -0.17 / 0.20 (21)
- E_small: 200-400: -0.20 / 0.24 (55); 400-700: +0.06 / 0.10 (44)
- person_near: 400-700: -0.52 / 0.55 (9)
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 8.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E_person+E_drum | any_class | 429.2 | 430.9 | 0.973 | 1 | 0 | 0 | 60/60 | 59/59 | 119/119 | 11/154 | - |
| E_person+E_drum | as_person | 287.9 | 277.8 | 0.965 | 0 | 0 | 0 | 60/60 | 59/59 | 47/119 | 0/154 | - |
| E_small | any_class | 464.3 | 466.0 | 0.333 | 1 | 0 | 0 | - | 0/58 | 33/119 | 39/179 | 0/94 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- E_person+E_drum: 0-100: -0.09 / 0.15 (60); 100-200: -0.00 / 0.14 (59); 200-400: -0.10 / 0.17 (119); 400-700: -0.01 / 0.18 (11)
- E_small: 200-400: -0.20 / 0.25 (33); 400-700: +0.06 / 0.10 (39)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 8.


