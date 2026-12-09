# Own evaluation: `runs/suite/v13__scenA__overcast.csv`

Solution files (sha256, first 16 hex): solution/band_width.json b084755da59c8978, solution/calibration.json a45c6a03ef87553f, solution/camera.py 2291c18eaa7b09d4, solution/confidence.py 360b373a9d8fa4c1, solution/cue_llr.json 17c4dfe9c4106958, solution/osm_infra.json b32e30c4cfd7ddfe, solution/osm_map.py d4a846d28245495f, solution/params.py b2265949e88d0c57, solution/perception.py e9a0c3e3eacf4747, solution/pitch_row_model.json e55508f2ee5efa57, solution/tracking.py 7905da0f335802b6, results 3fae200eddce3228

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 576.4 | 576.4 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 119/119 | 130/130 | - |
| P1 | as_person | 278.2 | 279.8 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 47/119 | 0/130 | - |
| P2 | any_class | 786.7 | 787.9 | 1.0 | 0 | 0 | 0 | 11/11 | 59/59 | 119/119 | 179/179 | 74/82 |
| P2 | as_person | 451.1 | 424.1 | 0.136 | 1 | 0 | 0 | 0/11 | 0/59 | 16/119 | 14/179 | 0/82 |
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

**False alarms (conf>=0): 90.0 s under false alarm (100.0 % of the ride).** Secondary: 2 episodes, 688 rows in 450 frames (100.0 % of frames); 1.34 / min, 95 % CI [np.float64(0.16), np.float64(4.83)] / min, [np.float64(0.34), np.float64(10.12)] / km. Person-class rows not on a person: 58.

- r13@phantom: 427 frames, 0.0-85.2 s
- r2@turnout_2: 261 frames, 37.8-89.8 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 278.2 | 279.8 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 47/119 | 0/130 | - |
| P1 | as_person | 278.2 | 279.8 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 47/119 | 0/130 | - |
| P2 | any_class | 464.5 | 466.2 | 0.338 | 0 | 0 | 0 | 0/11 | 0/59 | 38/119 | 39/179 | 0/82 |
| P2 | as_person | 451.1 | 424.1 | 0.136 | 1 | 0 | 0 | 0/11 | 0/59 | 16/119 | 14/179 | 0/82 |
| phantom (non-hazard) | any_class | 300.8 | 302.5 | 0.38 | 1 | 0 | 0 | 0/59 | 17/60 | 51/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | 458.5 | 460.2 | 0.905 | 1 | 0 | 0 | - | - | 22/28 | 35/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.17 / 0.18 (47)
- P2: 200-400: +0.04 / 0.05 (38); 400-700: -0.05 / 0.06 (39)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 25.0 s under false alarm (27.8 % of the ride).** Secondary: 2 episodes, 125 rows in 125 frames (27.8 % of frames); 1.34 / min, 95 % CI [np.float64(0.16), np.float64(4.83)] / min, [np.float64(0.34), np.float64(10.12)] / km. Person-class rows not on a person: 58.

- r13@phantom: 68 frames, 49.6-64.8 s
- r2@turnout_2: 57 frames, 77.4-89.8 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 274.8 | 276.5 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 45/119 | 0/130 | - |
| P1 | as_person | 274.8 | 276.5 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 45/119 | 0/130 | - |
| P2 | any_class | 409.0 | 410.7 | 0.072 | 0 | 0 | 0 | 0/11 | 0/59 | 8/119 | 6/179 | 0/82 |
| P2 | as_person | 409.0 | 410.7 | 0.072 | 0 | 0 | 0 | 0/11 | 0/59 | 8/119 | 6/179 | 0/82 |
| phantom (non-hazard) | any_class | 297.4 | 299.1 | 0.04 | 0 | 0 | 0 | 0/59 | 0/60 | 7/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | 357.6 | None | 0.333 | 0 | 0 | 0 | - | - | 1/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.17 / 0.18 (45)
- P2: 200-400: +0.06 / 0.07 (8); 400-700: +0.07 / 0.08 (6)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 1.6 s under false alarm (1.8 % of the ride).** Secondary: 2 episodes, 8 rows in 8 frames (1.8 % of frames); 1.34 / min, 95 % CI [np.float64(0.16), np.float64(4.83)] / min, [np.float64(0.34), np.float64(10.12)] / km. Person-class rows not on a person: 8.

- r13@phantom: 7 frames, 50.0-51.2 s
- r2@turnout_2: 1 frames, 89.4-89.4 s

Confidence AUC, hazard rows vs other rows: 0.535 (n = 1777 / 688).
