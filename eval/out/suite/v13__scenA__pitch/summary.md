# Own evaluation: `runs/suite/v13__scenA__pitch.csv`

Solution files (sha256, first 16 hex): solution/band_width.json b084755da59c8978, solution/calibration.json a45c6a03ef87553f, solution/camera.py 2291c18eaa7b09d4, solution/confidence.py 360b373a9d8fa4c1, solution/cue_llr.json 17c4dfe9c4106958, solution/osm_infra.json b32e30c4cfd7ddfe, solution/osm_map.py d4a846d28245495f, solution/params.py b2265949e88d0c57, solution/perception.py e9a0c3e3eacf4747, solution/pitch_row_model.json e55508f2ee5efa57, solution/tracking.py 7905da0f335802b6, results 22d6920d4293b6a5

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 576.4 | 576.4 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 119/119 | 130/130 | - |
| P1 | as_person | 288.3 | 289.9 | 0.843 | 1 | 0 | 0 | 60/60 | 59/59 | 26/119 | 0/130 | - |
| P2 | any_class | 786.7 | 787.9 | 1.0 | 0 | 0 | 0 | 11/11 | 59/59 | 119/119 | 179/179 | 74/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 676.4 | 676.4 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 118/118 | 190/190 | - |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | 791.5 | 793.2 | 1.0 | 0 | 0 | 0 | - | - | 28/28 | 178/178 | 55/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: +0.02 / 0.18 (119); 400-700: +0.10 / 0.17 (130)
- P2: 0-100: +0.04 / 0.04 (11); 100-200: +0.04 / 0.05 (59); 200-400: +0.04 / 0.05 (119); 400-700: -0.08 / 0.11 (179); 700+: +0.00 / 0.06 (74)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 90.0 s under false alarm (100.0 % of the ride).** Secondary: 6 episodes, 723 rows in 450 frames (100.0 % of frames); 4.01 / min, 95 % CI [np.float64(1.47), np.float64(8.73)] / min, [np.float64(3.09), np.float64(18.3)] / km. Person-class rows not on a person: 35.

- r13@phantom: 427 frames, 0.0-85.2 s
- r2@turnout_2: 261 frames, 37.8-89.8 s
- c2@nothing: 12 frames, 49.4-53.2 s
- c3@nothing: 6 frames, 56.0-57.4 s
- c4@nothing: 7 frames, 60.6-61.8 s
- c5@nothing: 10 frames, 86.2-88.0 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 305.1 | 305.1 | 0.995 | 0 | 0 | 0 | 60/60 | 59/59 | 62/119 | 0/130 | - |
| P1 | as_person | 288.3 | 289.9 | 0.843 | 1 | 0 | 0 | 60/60 | 59/59 | 26/119 | 0/130 | - |
| P2 | any_class | 486.4 | 488.1 | 0.809 | 0 | 0 | 0 | 0/11 | 25/59 | 119/119 | 51/179 | 0/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 213.3 | 206.6 | 0.094 | 1 | 0 | 0 | 0/59 | 8/60 | 4/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 472.0 | 473.6 | 0.269 | 0 | 0 | 0 | - | - | - | 7/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.17 / 0.18 (62)
- P2: 100-200: +0.04 / 0.05 (25); 200-400: +0.04 / 0.05 (119); 400-700: -0.05 / 0.07 (51)
- person_near: 
- person_far: 400-700: -0.72 / 0.74 (7)
- tripod: 

**False alarms (conf>=0.3): 8.4 s under false alarm (9.3 % of the ride).** Secondary: 5 episodes, 47 rows in 42 frames (9.3 % of frames); 3.34 / min, 95 % CI [np.float64(1.08), np.float64(7.8)] / min, [np.float64(2.28), np.float64(16.35)] / km. Person-class rows not on a person: 35.

- c2@nothing: 12 frames, 49.4-53.2 s
- c3@nothing: 6 frames, 56.0-57.4 s
- r13@phantom: 12 frames, 60.0-63.0 s
- c4@nothing: 7 frames, 60.6-61.8 s
- c5@nothing: 10 frames, 86.2-88.0 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 296.7 | 298.4 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 58/119 | 0/130 | - |
| P1 | as_person | 288.3 | 289.9 | 0.843 | 1 | 0 | 0 | 60/60 | 59/59 | 26/119 | 0/130 | - |
| P2 | any_class | 430.9 | 409.0 | 0.562 | 2 | 0 | 0 | 0/11 | 15/59 | 97/119 | 5/179 | 0/82 |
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

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.17 / 0.18 (58)
- P2: 100-200: +0.04 / 0.05 (15); 200-400: +0.04 / 0.05 (97); 400-700: +0.07 / 0.08 (5)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 7.0 s under false alarm (7.8 % of the ride).** Secondary: 4 episodes, 35 rows in 35 frames (7.8 % of frames); 2.67 / min, 95 % CI [np.float64(0.73), np.float64(6.84)] / min, [np.float64(1.53), np.float64(14.35)] / km. Person-class rows not on a person: 35.

- c2@nothing: 12 frames, 49.4-53.2 s
- c3@nothing: 6 frames, 56.0-57.4 s
- c4@nothing: 7 frames, 60.6-61.8 s
- c5@nothing: 10 frames, 86.2-88.0 s

Confidence AUC, hazard rows vs other rows: 0.598 (n = 1777 / 723).
