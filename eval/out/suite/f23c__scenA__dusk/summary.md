# Own evaluation: `runs/suite/f23c__scenA__dusk.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23c/band_width.json 1c5fa650b2ae6c59, solution_v23c/calibration.json 692be82c70270274, solution_v23c/camera.py b633831bdf1ae1fa, solution_v23c/confidence.py 8b5f30b9da56c3f0, solution_v23c/cue_llr.json 88d624d0da25a90f, solution_v23c/horizon_drift.json 4426fadb138b5aaa, solution_v23c/osm_infra.json 238bfb20563cac16, solution_v23c/osm_map.py d4a846d28245495f, solution_v23c/params.py 92aab1a5fd8069d6, solution_v23c/perception.py b600271f042b5550, solution_v23c/pitch_row_model.json a9166598f5df8657, solution_v23c/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 0e903a0aeb018f98

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 338.7 | 340.4 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 83/119 | 0/130 | - |
| P1 | as_person | 241.2 | 242.8 | 0.674 | 2 | 0 | 0 | 60/60 | 27/59 | 10/119 | 0/130 | - |
| P2 | any_class | 558.7 | 560.4 | 0.627 | 1 | 0 | 0 | 7/11 | 0/59 | 76/119 | 95/179 | 0/82 |
| P2 | as_person | 439.3 | 441.0 | 0.305 | 1 | 0 | 0 | 0/11 | 0/59 | 45/119 | 20/179 | 0/82 |
| phantom (non-hazard) | any_class | 438.7 | 440.4 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 118/118 | 24/190 | - |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 905.9 | 907.6 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 123/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 960.7 | 962.3 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 155/321 |
| turnout_2 (non-hazard) | any_class | 429.9 | 431.6 | 0.522 | 0 | 0 | 0 | - | - | 6/28 | 18/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.12 / 0.18 (83)
- P2: 0-100: +0.04 / 0.04 (7); 200-400: +0.04 / 0.05 (76); 400-700: -0.06 / 0.12 (95)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.92 / 1.00 (123)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.10 / 0.17 (155)

**False alarms (conf>=0): 52.4 s under false alarm (58.2 % of the ride).** Secondary: 2 episodes, 285 rows in 262 frames (58.2 % of frames); 1.34 / min, 95 % CI [0.0, 3.19] / min, [np.float64(0.0), np.float64(6.69)] / km. Person-class rows not on a person: 92.

- r13@phantom: 261 frames, 33.2-85.2 s
- r2@turnout_2: 24 frames, 80.8-85.4 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 241.2 | 242.8 | 0.674 | 2 | 0 | 0 | 60/60 | 27/59 | 10/119 | 0/130 | - |
| P1 | as_person | 241.2 | 242.8 | 0.674 | 2 | 0 | 0 | 60/60 | 27/59 | 10/119 | 0/130 | - |
| P2 | any_class | 439.3 | 441.0 | 0.347 | 1 | 0 | 0 | 0/11 | 0/59 | 54/119 | 20/179 | 0/82 |
| P2 | as_person | 439.3 | 441.0 | 0.305 | 1 | 0 | 0 | 0/11 | 0/59 | 45/119 | 20/179 | 0/82 |
| phantom (non-hazard) | any_class | 331.1 | 332.7 | 0.604 | 0 | 0 | 0 | 0/59 | 41/60 | 78/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: +0.19 / 0.32 (27); 200-400: -0.18 / 0.18 (10)
- P2: 200-400: +0.04 / 0.05 (54); 400-700: +0.03 / 0.07 (20)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 23.8 s under false alarm (26.4 % of the ride).** Secondary: 1 episodes, 119 rows in 119 frames (26.4 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 92.

- r13@phantom: 119 frames, 46.0-69.6 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 236.1 | 133.5 | 0.582 | 2 | 0 | 0 | 60/60 | 20/59 | 2/119 | 0/130 | - |
| P1 | as_person | 236.1 | 133.5 | 0.582 | 2 | 0 | 0 | 60/60 | 20/59 | 2/119 | 0/130 | - |
| P2 | any_class | 417.4 | 409.0 | 0.15 | 0 | 0 | 0 | 0/11 | 0/59 | 22/119 | 8/179 | 0/82 |
| P2 | as_person | 417.4 | 409.0 | 0.15 | 0 | 0 | 0 | 0/11 | 0/59 | 22/119 | 8/179 | 0/82 |
| phantom (non-hazard) | any_class | 321.0 | 297.4 | 0.429 | 1 | 0 | 0 | 0/59 | 24/60 | 58/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: +0.32 / 0.32 (20); 200-400: -0.18 / 0.18 (2)
- P2: 200-400: +0.04 / 0.07 (22); 400-700: +0.05 / 0.08 (8)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 16.4 s under false alarm (18.2 % of the ride).** Secondary: 1 episodes, 82 rows in 82 frames (18.2 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 72.

- r13@phantom: 82 frames, 47.2-66.2 s

Confidence AUC, hazard rows vs other rows: 0.575 (n = 1185 / 285).
