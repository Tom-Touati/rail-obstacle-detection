# Own evaluation: `runs/suite/f16__scenA__rain.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v16/band_width.json 1c5fa650b2ae6c59, solution_v16/calibration.json 692be82c70270274, solution_v16/camera.py 77de7b293aa4c642, solution_v16/confidence.py 8b5f30b9da56c3f0, solution_v16/cue_llr.json 88d624d0da25a90f, solution_v16/horizon_drift.json 4426fadb138b5aaa, solution_v16/osm_infra.json 238bfb20563cac16, solution_v16/osm_map.py d4a846d28245495f, solution_v16/params.py dc7d5c7b811219b0, solution_v16/perception.py 2a6e42b2997f7cc9, solution_v16/pitch_row_model.json a9166598f5df8657, solution_v16/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 0017397f5e90041f

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 576.4 | 576.4 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 119/119 | 130/130 | - |
| P1 | as_person | 263.0 | 264.7 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 38/119 | 0/130 | - |
| P2 | any_class | 786.7 | 787.9 | 1.0 | 0 | 0 | 0 | 11/11 | 59/59 | 119/119 | 179/179 | 74/82 |
| P2 | as_person | 451.1 | 452.7 | 0.264 | 0 | 0 | 0 | 0/11 | 0/59 | 27/119 | 31/179 | 0/82 |
| phantom (non-hazard) | any_class | 676.4 | 676.4 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 118/118 | 190/190 | - |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | 480.4 | 482.0 | 0.724 | 0 | 0 | 0 | - | - | 7/28 | 48/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: +0.02 / 0.18 (119); 400-700: +0.10 / 0.17 (130)
- P2: 0-100: +0.04 / 0.04 (11); 100-200: +0.04 / 0.05 (59); 200-400: +0.04 / 0.05 (119); 400-700: -0.08 / 0.11 (179); 700+: +0.00 / 0.06 (74)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 85.8 s under false alarm (95.3 % of the ride).** Secondary: 2 episodes, 482 rows in 429 frames (95.3 % of frames); 1.34 / min, 95 % CI [0.0, 3.19] / min, [np.float64(0.0), np.float64(6.69)] / km. Person-class rows not on a person: 98.

- r13@phantom: 427 frames, 0.0-85.2 s
- r2@turnout_2: 55 frames, 74.8-85.6 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 263.0 | 264.7 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 38/119 | 0/130 | - |
| P1 | as_person | 263.0 | 264.7 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 38/119 | 0/130 | - |
| P2 | any_class | 451.1 | 452.7 | 0.305 | 0 | 0 | 0 | 0/11 | 0/59 | 36/119 | 31/179 | 0/82 |
| P2 | as_person | 451.1 | 452.7 | 0.264 | 0 | 0 | 0 | 0/11 | 0/59 | 27/119 | 31/179 | 0/82 |
| phantom (non-hazard) | any_class | 351.2 | 352.9 | 0.598 | 1 | 0 | 0 | 0/59 | 39/60 | 86/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 932.9 | 934.5 | 0.063 | 0 | 0 | 0 | - | - | - | 0/161 | 19/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1158.3 | 1159.3 | 0.388 | 0 | 0 | 0 | - | - | - | 0/129 | 161/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.18 / 0.18 (38)
- P2: 200-400: +0.04 / 0.06 (36); 400-700: -0.05 / 0.07 (31)
- person_near: 
- person_far: 700+: -0.93 / 1.12 (19)
- tripod: 700+: -0.13 / 0.16 (161)

**False alarms (conf>=0.3): 25.0 s under false alarm (27.8 % of the ride).** Secondary: 1 episodes, 125 rows in 125 frames (27.8 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 98.

- r13@phantom: 125 frames, 43.6-69.2 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 259.7 | 261.3 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 36/119 | 0/130 | - |
| P1 | as_person | 259.7 | 261.3 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 36/119 | 0/130 | - |
| P2 | any_class | 441.0 | 442.7 | 0.103 | 1 | 0 | 0 | 0/11 | 0/59 | 4/119 | 18/179 | 0/82 |
| P2 | as_person | 441.0 | 442.7 | 0.103 | 1 | 0 | 0 | 0/11 | 0/59 | 4/119 | 18/179 | 0/82 |
| phantom (non-hazard) | any_class | 326.0 | 326.0 | 0.51 | 1 | 0 | 0 | 0/59 | 29/60 | 70/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1078.4 | 1080.1 | 0.093 | 1 | 0 | 0 | - | - | - | 0/129 | 33/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.18 / 0.18 (36)
- P2: 200-400: +0.04 / 0.06 (4); 400-700: +0.03 / 0.07 (18)
- person_near: 
- person_far: 
- tripod: 700+: -0.16 / 0.16 (33)

**False alarms (conf>=0.5): 19.8 s under false alarm (22.0 % of the ride).** Secondary: 1 episodes, 99 rows in 99 frames (22.0 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 83.

- r13@phantom: 99 frames, 46.6-67.2 s

Confidence AUC, hazard rows vs other rows: 0.592 (n = 1777 / 482).
