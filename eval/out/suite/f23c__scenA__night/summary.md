# Own evaluation: `runs/suite/f23c__scenA__night.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23c/band_width.json 1c5fa650b2ae6c59, solution_v23c/calibration.json 692be82c70270274, solution_v23c/camera.py b633831bdf1ae1fa, solution_v23c/confidence.py 8b5f30b9da56c3f0, solution_v23c/cue_llr.json 88d624d0da25a90f, solution_v23c/horizon_drift.json 4426fadb138b5aaa, solution_v23c/osm_infra.json 238bfb20563cac16, solution_v23c/osm_map.py d4a846d28245495f, solution_v23c/params.py 92aab1a5fd8069d6, solution_v23c/perception.py b600271f042b5550, solution_v23c/pitch_row_model.json a9166598f5df8657, solution_v23c/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results ea69111fd410505a

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 576.4 | 305.1 | 0.495 | 1 | 0 | 0 | 60/60 | 59/59 | 62/119 | 1/130 | - |
| P1 | as_person | 173.9 | 160.4 | 0.721 | 2 | 0 | 0 | 60/60 | 15/59 | 0/119 | 0/130 | - |
| P2 | any_class | 523.4 | 404.0 | 0.308 | 1 | 0 | 0 | 0/11 | 0/59 | 76/119 | 5/179 | 0/82 |
| P2 | as_person | 378.7 | 380.4 | 0.023 | 0 | 0 | 0 | 0/11 | 0/59 | 4/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 403.4 | 405.1 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 118/118 | 3/190 | - |
| person_near | any_class | 802.0 | 726.3 | 0.333 | 1 | 0 | 0 | - | - | - | 63/176 | 16/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 932.9 | 934.5 | 0.417 | 2 | 0 | 0 | - | - | - | 48/161 | 77/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1053.2 | 1054.9 | 0.726 | 2 | 0 | 0 | - | - | - | 129/129 | 117/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.17 / 0.18 (62); 400-700: -0.01 / 0.01 (1)
- P2: 200-400: +0.04 / 0.05 (76); 400-700: -0.09 / 0.12 (5)
- person_near: 400-700: -0.28 / 0.32 (63); 700+: -0.27 / 0.28 (16)
- person_far: 400-700: -0.71 / 0.72 (48); 700+: -0.93 / 1.05 (77)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: +0.07 / 0.18 (117)

**False alarms (conf>=0): 48.0 s under false alarm (53.3 % of the ride).** Secondary: 1 episodes, 240 rows in 240 frames (53.3 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 42.

- r13@phantom: 240 frames, 37.4-85.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 173.9 | 160.4 | 0.721 | 2 | 0 | 0 | 60/60 | 15/59 | 0/119 | 0/130 | - |
| P1 | as_person | 173.9 | 160.4 | 0.721 | 2 | 0 | 0 | 60/60 | 15/59 | 0/119 | 0/130 | - |
| P2 | any_class | 378.7 | 380.4 | 0.023 | 0 | 0 | 0 | 0/11 | 0/59 | 4/119 | 0/179 | 0/82 |
| P2 | as_person | 378.7 | 380.4 | 0.023 | 0 | 0 | 0 | 0/11 | 0/59 | 4/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 290.7 | 240.2 | 0.37 | 2 | 0 | 0 | 0/59 | 35/60 | 29/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 868.9 | 870.6 | 0.015 | 0 | 0 | 0 | - | - | - | 0/161 | 4/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: +0.32 / 0.32 (15)
- P2: 200-400: +0.04 / 0.04 (4)
- person_near: 
- person_far: 700+: -0.93 / 0.93 (4)
- tripod: 

**False alarms (conf>=0.3): 12.8 s under false alarm (14.2 % of the ride).** Secondary: 1 episodes, 64 rows in 64 frames (14.2 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 42.

- r13@phantom: 64 frames, 50.8-68.4 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 113.3 | 115.0 | 1.0 | 0 | 0 | 0 | 60/60 | 8/59 | 0/119 | 0/130 | - |
| P1 | as_person | 113.3 | 115.0 | 1.0 | 0 | 0 | 0 | 60/60 | 8/59 | 0/119 | 0/130 | - |
| P2 | any_class | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 235.2 | None | 0.014 | 0 | 0 | 0 | 0/59 | 0/60 | 2/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: +0.32 / 0.32 (8)
- P2: 
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.4 s under false alarm (0.4 % of the ride).** Secondary: 1 episodes, 2 rows in 2 frames (0.4 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 2.

- r13@phantom: 2 frames, 57.4-57.6 s

Confidence AUC, hazard rows vs other rows: 0.606 (n = 713 / 240).
