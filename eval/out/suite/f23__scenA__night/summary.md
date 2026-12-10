# Own evaluation: `runs/suite/f23__scenA__night.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23/band_width.json 1c5fa650b2ae6c59, solution_v23/calibration.json 692be82c70270274, solution_v23/camera.py 4f907fcdf74a4f3e, solution_v23/confidence.py 8b5f30b9da56c3f0, solution_v23/cue_llr.json 88d624d0da25a90f, solution_v23/horizon_drift.json 4426fadb138b5aaa, solution_v23/osm_infra.json 238bfb20563cac16, solution_v23/osm_map.py d4a846d28245495f, solution_v23/params.py d2581e2b1e11df12, solution_v23/perception.py b600271f042b5550, solution_v23/pitch_row_model.json a9166598f5df8657, solution_v23/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results acc0b2a03c5039a4

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 576.4 | 305.1 | 0.495 | 1 | 0 | 0 | 60/60 | 59/59 | 62/119 | 1/130 | - |
| P1 | as_person | 173.9 | 162.1 | 0.75 | 2 | 0 | 0 | 60/60 | 18/59 | 0/119 | 0/130 | - |
| P2 | any_class | 523.4 | 404.0 | 0.308 | 1 | 0 | 0 | 0/11 | 0/59 | 76/119 | 5/179 | 0/82 |
| P2 | as_person | 378.7 | None | 0.017 | 0 | 0 | 0 | 0/11 | 0/59 | 3/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 403.4 | 405.1 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 118/118 | 3/190 | - |
| person_near | any_class | 802.0 | 726.3 | 0.333 | 1 | 0 | 0 | - | - | - | 63/176 | 16/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 932.9 | 934.5 | 0.433 | 3 | 0 | 0 | - | - | - | 48/161 | 82/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1053.2 | 1054.9 | 0.726 | 2 | 0 | 0 | - | - | - | 129/129 | 117/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.17 / 0.18 (62); 400-700: -0.01 / 0.01 (1)
- P2: 200-400: +0.04 / 0.05 (76); 400-700: -0.09 / 0.12 (5)
- person_near: 400-700: -0.28 / 0.32 (63); 700+: -0.27 / 0.28 (16)
- person_far: 400-700: -0.71 / 0.72 (48); 700+: -0.93 / 1.03 (82)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: +0.07 / 0.18 (117)

**False alarms (conf>=0): 48.0 s under false alarm (53.3 % of the ride).** Secondary: 1 episodes, 240 rows in 240 frames (53.3 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 55.

- r13@phantom: 240 frames, 37.4-85.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 173.9 | 162.1 | 0.75 | 2 | 0 | 0 | 60/60 | 18/59 | 0/119 | 0/130 | - |
| P1 | as_person | 173.9 | 162.1 | 0.75 | 2 | 0 | 0 | 60/60 | 18/59 | 0/119 | 0/130 | - |
| P2 | any_class | 378.7 | None | 0.017 | 0 | 0 | 0 | 0/11 | 0/59 | 3/119 | 0/179 | 0/82 |
| P2 | as_person | 378.7 | None | 0.017 | 0 | 0 | 0 | 0/11 | 0/59 | 3/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 299.1 | 292.4 | 0.449 | 2 | 0 | 0 | 0/59 | 38/60 | 42/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 870.6 | 872.3 | 0.099 | 0 | 0 | 0 | - | - | - | 0/161 | 26/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 922.0 | 923.6 | 0.015 | 0 | 0 | 0 | - | - | - | 0/129 | 4/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: +0.31 / 0.32 (18)
- P2: 200-400: +0.04 / 0.04 (3)
- person_near: 
- person_far: 700+: -0.93 / 1.09 (26)
- tripod: 700+: -0.15 / 0.15 (4)

**False alarms (conf>=0.3): 16.0 s under false alarm (17.8 % of the ride).** Secondary: 1 episodes, 80 rows in 80 frames (17.8 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 55.

- r13@phantom: 80 frames, 49.8-69.0 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 113.3 | 115.0 | 1.0 | 0 | 0 | 0 | 60/60 | 8/59 | 0/119 | 0/130 | - |
| P1 | as_person | 113.3 | 115.0 | 1.0 | 0 | 0 | 0 | 60/60 | 8/59 | 0/119 | 0/130 | - |
| P2 | any_class | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 235.2 | 236.9 | 0.029 | 0 | 0 | 0 | 0/59 | 0/60 | 4/118 | 0/190 | - |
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

**False alarms (conf>=0.5): 0.8 s under false alarm (0.9 % of the ride).** Secondary: 1 episodes, 4 rows in 4 frames (0.9 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 4.

- r13@phantom: 4 frames, 57.4-58.0 s

Confidence AUC, hazard rows vs other rows: 0.597 (n = 718 / 240).
