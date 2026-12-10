# Own evaluation: `runs/suite/f23c__scenA__overcast.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23c/band_width.json 1c5fa650b2ae6c59, solution_v23c/calibration.json 692be82c70270274, solution_v23c/camera.py b633831bdf1ae1fa, solution_v23c/confidence.py 8b5f30b9da56c3f0, solution_v23c/cue_llr.json 88d624d0da25a90f, solution_v23c/horizon_drift.json 4426fadb138b5aaa, solution_v23c/osm_infra.json 238bfb20563cac16, solution_v23c/osm_map.py d4a846d28245495f, solution_v23c/params.py 92aab1a5fd8069d6, solution_v23c/perception.py b600271f042b5550, solution_v23c/pitch_row_model.json a9166598f5df8657, solution_v23c/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 9f30aba6b16c3b14

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 576.4 | 576.4 | 0.918 | 1 | 0 | 0 | 60/60 | 59/59 | 119/119 | 100/130 | - |
| P1 | as_person | 278.2 | 279.8 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 47/119 | 0/130 | - |
| P2 | any_class | 786.7 | 787.9 | 0.67 | 2 | 0 | 0 | 5/11 | 0/59 | 68/119 | 179/179 | 44/82 |
| P2 | as_person | 451.1 | 424.1 | 0.136 | 1 | 0 | 0 | 0/11 | 0/59 | 16/119 | 14/179 | 0/82 |
| phantom (non-hazard) | any_class | 676.4 | 676.4 | 0.93 | 1 | 0 | 0 | 59/59 | 60/60 | 118/118 | 160/190 | - |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | 455.1 | 456.8 | 0.869 | 1 | 0 | 0 | - | - | 20/28 | 33/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: +0.02 / 0.18 (119); 400-700: +0.07 / 0.17 (100)
- P2: 0-100: +0.04 / 0.04 (5); 200-400: +0.04 / 0.05 (68); 400-700: -0.08 / 0.11 (179); 700+: +0.01 / 0.07 (44)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 82.4 s under false alarm (91.6 % of the ride).** Secondary: 2 episodes, 450 rows in 412 frames (91.6 % of frames); 1.34 / min, 95 % CI [0.0, 3.19] / min, [np.float64(0.0), np.float64(6.69)] / km. Person-class rows not on a person: 55.

- r13@phantom: 397 frames, 0.0-85.2 s
- r2@turnout_2: 53 frames, 77.8-89.8 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 278.2 | 279.8 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 47/119 | 0/130 | - |
| P1 | as_person | 278.2 | 279.8 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 47/119 | 0/130 | - |
| P2 | any_class | 464.5 | 466.2 | 0.355 | 0 | 0 | 0 | 0/11 | 0/59 | 42/119 | 39/179 | 0/82 |
| P2 | as_person | 451.1 | 424.1 | 0.136 | 1 | 0 | 0 | 0/11 | 0/59 | 16/119 | 14/179 | 0/82 |
| phantom (non-hazard) | any_class | 300.8 | 302.5 | 0.374 | 1 | 0 | 0 | 0/59 | 16/60 | 51/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.17 / 0.18 (47)
- P2: 200-400: +0.04 / 0.05 (42); 400-700: -0.05 / 0.06 (39)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 13.4 s under false alarm (14.9 % of the ride).** Secondary: 1 episodes, 67 rows in 67 frames (14.9 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 55.

- r13@phantom: 67 frames, 49.6-64.6 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 274.8 | 276.5 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 45/119 | 0/130 | - |
| P1 | as_person | 274.8 | 276.5 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 45/119 | 0/130 | - |
| P2 | any_class | 409.0 | 410.7 | 0.077 | 0 | 0 | 0 | 0/11 | 0/59 | 9/119 | 6/179 | 0/82 |
| P2 | as_person | 409.0 | 410.7 | 0.077 | 0 | 0 | 0 | 0/11 | 0/59 | 9/119 | 6/179 | 0/82 |
| phantom (non-hazard) | any_class | 297.4 | 299.1 | 0.04 | 0 | 0 | 0 | 0/59 | 0/60 | 7/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.17 / 0.18 (45)
- P2: 200-400: +0.04 / 0.07 (9); 400-700: +0.07 / 0.08 (6)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 1.4 s under false alarm (1.6 % of the ride).** Secondary: 1 episodes, 7 rows in 7 frames (1.6 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 7.

- r13@phantom: 7 frames, 50.0-51.2 s

Confidence AUC, hazard rows vs other rows: 0.706 (n = 1601 / 450).
