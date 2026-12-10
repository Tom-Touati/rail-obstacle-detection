# Own evaluation: `runs/suite/f23c__scenA__fog.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23c/band_width.json 1c5fa650b2ae6c59, solution_v23c/calibration.json 692be82c70270274, solution_v23c/camera.py b633831bdf1ae1fa, solution_v23c/confidence.py 8b5f30b9da56c3f0, solution_v23c/cue_llr.json 88d624d0da25a90f, solution_v23c/horizon_drift.json 4426fadb138b5aaa, solution_v23c/osm_infra.json 238bfb20563cac16, solution_v23c/osm_map.py d4a846d28245495f, solution_v23c/params.py 92aab1a5fd8069d6, solution_v23c/perception.py b600271f042b5550, solution_v23c/pitch_row_model.json a9166598f5df8657, solution_v23c/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 96778fb2d28ecbb1

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 187.3 | 189.0 | 1.0 | 0 | 0 | 0 | 60/60 | 52/59 | 0/119 | 0/130 | - |
| P1 | as_person | 140.2 | 141.9 | 1.0 | 0 | 0 | 0 | 60/60 | 24/59 | 0/119 | 0/130 | - |
| P2 | any_class | 407.3 | 409.0 | 0.5 | 1 | 0 | 0 | 4/11 | 0/59 | 88/119 | 5/179 | 0/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 287.3 | 289.0 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 52/118 | 0/190 | - |
| person_near | any_class | 729.6 | 731.3 | 0.871 | 1 | 0 | 0 | - | - | - | 151/176 | 18/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 932.9 | 934.5 | 0.833 | 2 | 0 | 0 | - | - | - | 136/161 | 114/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1095.0 | 1096.6 | 0.934 | 1 | 0 | 0 | - | - | - | 129/129 | 211/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: +0.08 / 0.32 (52)
- P2: 0-100: +0.04 / 0.04 (4); 200-400: +0.04 / 0.05 (88); 400-700: +0.07 / 0.08 (5)
- person_near: 400-700: -0.27 / 0.35 (151); 700+: -0.28 / 0.29 (18)
- person_far: 400-700: -0.67 / 0.75 (136); 700+: -0.93 / 1.02 (114)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.12 / 0.16 (211)

**False alarms (conf>=0): 34.2 s under false alarm (38.0 % of the ride).** Secondary: 1 episodes, 171 rows in 171 frames (38.0 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 31.

- r13@phantom: 171 frames, 51.2-85.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 140.2 | 141.9 | 1.0 | 0 | 0 | 0 | 60/60 | 24/59 | 0/119 | 0/130 | - |
| P1 | as_person | 140.2 | 141.9 | 1.0 | 0 | 0 | 0 | 60/60 | 24/59 | 0/119 | 0/130 | - |
| P2 | any_class | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 262.1 | 263.8 | 0.205 | 0 | 0 | 0 | 0/59 | 0/60 | 32/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1041.4 | 1043.1 | 0.03 | 2 | 0 | 0 | - | - | - | 0/129 | 10/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: +0.31 / 0.32 (24)
- P2: 
- person_near: 
- person_far: 
- tripod: 700+: -0.15 / 0.16 (10)

**False alarms (conf>=0.3): 6.4 s under false alarm (7.1 % of the ride).** Secondary: 1 episodes, 32 rows in 32 frames (7.1 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 31.

- r13@phantom: 32 frames, 54.2-61.0 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 135.2 | 136.9 | 1.0 | 0 | 0 | 0 | 60/60 | 21/59 | 0/119 | 0/130 | - |
| P1 | as_person | 135.2 | 136.9 | 1.0 | 0 | 0 | 0 | 60/60 | 21/59 | 0/119 | 0/130 | - |
| P2 | any_class | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: +0.31 / 0.32 (21)
- P2: 
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


Confidence AUC, hazard rows vs other rows: 0.554 (n = 968 / 171).
