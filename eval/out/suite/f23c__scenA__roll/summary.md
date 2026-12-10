# Own evaluation: `runs/suite/f23c__scenA__roll.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23c/band_width.json 1c5fa650b2ae6c59, solution_v23c/calibration.json 692be82c70270274, solution_v23c/camera.py b633831bdf1ae1fa, solution_v23c/confidence.py 8b5f30b9da56c3f0, solution_v23c/cue_llr.json 88d624d0da25a90f, solution_v23c/horizon_drift.json 4426fadb138b5aaa, solution_v23c/osm_infra.json 238bfb20563cac16, solution_v23c/osm_map.py d4a846d28245495f, solution_v23c/params.py 92aab1a5fd8069d6, solution_v23c/perception.py b600271f042b5550, solution_v23c/pitch_row_model.json a9166598f5df8657, solution_v23c/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results d1a18c38bb1f89db

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 576.4 | 576.4 | 0.571 | 1 | 0 | 0 | 60/60 | 59/59 | 83/119 | 8/130 | - |
| P1 | as_person | 276.5 | 278.2 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 46/119 | 0/130 | - |
| P2 | any_class | 558.7 | 560.4 | 0.908 | 1 | 0 | 0 | 11/11 | 59/59 | 93/119 | 95/179 | 0/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 676.4 | 676.4 | 0.63 | 1 | 0 | 0 | 59/59 | 60/60 | 118/118 | 32/190 | - |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | 488.8 | 490.4 | 1.0 | 0 | 0 | 0 | - | - | 28/28 | 53/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.12 / 0.18 (83); 400-700: +0.04 / 0.10 (8)
- P2: 0-100: +0.04 / 0.04 (11); 100-200: +0.04 / 0.05 (59); 200-400: +0.04 / 0.05 (93); 400-700: -0.06 / 0.12 (95)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 58.4 s under false alarm (64.9 % of the ride).** Secondary: 2 episodes, 350 rows in 292 frames (64.9 % of frames); 1.34 / min, 95 % CI [0.0, 3.19] / min, [np.float64(0.0), np.float64(6.69)] / km. Person-class rows not on a person: 67.

- r13@phantom: 269 frames, 0.0-85.2 s
- r2@turnout_2: 81 frames, 73.8-89.8 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 276.5 | 278.2 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 46/119 | 0/130 | - |
| P1 | as_person | 276.5 | 278.2 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 46/119 | 0/130 | - |
| P2 | any_class | 441.0 | 442.7 | 0.131 | 0 | 0 | 0 | 0/11 | 0/59 | 4/119 | 24/179 | 0/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 369.8 | 337.8 | 0.459 | 1 | 0 | 0 | 0/59 | 22/60 | 79/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | 483.7 | 485.4 | 0.949 | 0 | 0 | 0 | - | - | 24/28 | 50/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.17 / 0.18 (46)
- P2: 200-400: +0.04 / 0.06 (4); 400-700: -0.01 / 0.07 (24)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 35.0 s under false alarm (38.9 % of the ride).** Secondary: 2 episodes, 175 rows in 175 frames (38.9 % of frames); 1.34 / min, 95 % CI [0.0, 3.19] / min, [np.float64(0.0), np.float64(6.69)] / km. Person-class rows not on a person: 67.

- r13@phantom: 101 frames, 41.4-65.8 s
- r2@turnout_2: 74 frames, 74.4-89.0 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 273.1 | 274.8 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 44/119 | 0/130 | - |
| P1 | as_person | 273.1 | 274.8 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 44/119 | 0/130 | - |
| P2 | any_class | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | 475.3 | 477.0 | 0.767 | 0 | 0 | 0 | - | - | 11/28 | 45/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.17 / 0.18 (44)
- P2: 
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 11.2 s under false alarm (12.4 % of the ride).** Secondary: 1 episodes, 56 rows in 56 frames (12.4 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 0.

- r2@turnout_2: 56 frames, 75.4-86.4 s

Confidence AUC, hazard rows vs other rows: 0.436 (n = 1435 / 350).
