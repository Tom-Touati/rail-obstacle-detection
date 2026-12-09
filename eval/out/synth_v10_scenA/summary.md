# Own evaluation: `runs\synth_v10_scenA.csv`

Solution files (sha256, first 16 hex): solution/band_width.json b084755da59c8978, solution/calibration.json a45c6a03ef87553f, solution/camera.py 2291c18eaa7b09d4, solution/confidence.py 360b373a9d8fa4c1, solution/cue_llr.json 2364a1bdead4782b, solution/params.py 62ccdb4e3439d541, solution/perception.py 3a30d7242fe4db37, solution/pitch_row_model.json e55508f2ee5efa57, solution/tracking.py 7ecf06b00d29d8ed, results d3c174a1e0735c36

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 576.4 | 576.4 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 119/119 | 130/130 | - |
| P1 | as_person | 308.4 | 310.1 | 0.989 | 0 | 0 | 0 | 60/60 | 59/59 | 63/119 | 0/130 | - |
| P2 | any_class | 786.7 | 787.9 | 0.758 | 0 | 0 | 0 | 0/11 | 0/59 | 82/119 | 179/179 | 74/82 |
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
- P2: 200-400: +0.04 / 0.05 (82); 400-700: -0.08 / 0.11 (179); 700+: +0.00 / 0.06 (74)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 90.0 s under false alarm (100.0 % of the ride).** Secondary: 2 episodes, 688 rows in 450 frames (100.0 % of frames); 1.34 / min, 95 % CI [0.16, 4.83] / min, [0.34, 10.12] / km. Person-class rows not on a person: 100.

- r13@phantom: 427 frames, 0.0-85.2 s
- r2@turnout_2: 261 frames, 37.8-89.8 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 308.4 | 310.1 | 0.989 | 0 | 0 | 0 | 60/60 | 59/59 | 63/119 | 0/130 | - |
| P1 | as_person | 308.4 | 310.1 | 0.989 | 0 | 0 | 0 | 60/60 | 59/59 | 63/119 | 0/130 | - |
| P2 | any_class | 578.9 | 568.8 | 0.378 | 2 | 0 | 0 | 0/11 | 0/59 | 19/119 | 93/179 | 0/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 664.2 | 665.5 | 0.353 | 2 | 0 | 0 | 0/59 | 38/60 | 93/118 | 16/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 939.6 | 941.3 | 0.385 | 1 | 0 | 0 | - | - | - | 31/161 | 86/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1139.4 | 1140.5 | 0.61 | 3 | 0 | 0 | - | - | - | 87/129 | 155/321 |
| turnout_2 (non-hazard) | any_class | 781.4 | 783.1 | 0.596 | 1 | 0 | 0 | - | - | 28/28 | 75/178 | 49/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.17 / 0.18 (63)
- P2: 200-400: +0.04 / 0.07 (19); 400-700: -0.06 / 0.12 (93)
- person_near: 
- person_far: 400-700: -0.65 / 0.65 (31); 700+: -0.93 / 1.08 (86)
- tripod: 400-700: +0.14 / 0.18 (87); 700+: -0.13 / 0.18 (155)

**False alarms (conf>=0.3): 50.2 s under false alarm (55.8 % of the ride).** Secondary: 2 episodes, 299 rows in 251 frames (55.8 % of frames); 1.34 / min, 95 % CI [0.16, 4.83] / min, [0.34, 10.12] / km. Person-class rows not on a person: 100.

- r13@phantom: 147 frames, 2.0-69.0 s
- r2@turnout_2: 152 frames, 39.0-89.8 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | any_class | 279.8 | 281.5 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 48/119 | 0/130 | - |
| P1 | as_person | 279.8 | 281.5 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 48/119 | 0/130 | - |
| P2 | any_class | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| P2 | as_person | None | None | - | - | - | - | 0/11 | 0/59 | 0/119 | 0/179 | 0/82 |
| phantom (non-hazard) | any_class | 280.6 | 282.3 | 0.251 | 0 | 0 | 0 | 0/59 | 0/60 | 42/118 | 0/190 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 637.7 | 634.3 | 0.098 | 0 | 0 | 0 | - | - | - | 9/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | 488.8 | 490.4 | 1.0 | 0 | 0 | 0 | - | - | 28/28 | 53/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P1: 0-100: +0.20 / 0.31 (60); 100-200: -0.02 / 0.32 (59); 200-400: -0.17 / 0.18 (48)
- P2: 
- person_near: 
- person_far: 
- tripod: 400-700: +0.13 / 0.13 (9)

**False alarms (conf>=0.5): 24.6 s under false alarm (27.3 % of the ride).** Secondary: 2 episodes, 123 rows in 123 frames (27.3 % of frames); 1.34 / min, 95 % CI [0.16, 4.83] / min, [0.34, 10.12] / km. Person-class rows not on a person: 42.

- r13@phantom: 42 frames, 52.0-60.2 s
- r2@turnout_2: 81 frames, 73.8-89.8 s

Confidence AUC, hazard rows vs other rows: 0.537 (n = 1670 / 688).
