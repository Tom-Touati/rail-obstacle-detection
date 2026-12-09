# Own evaluation: `runs/suite/v13__scenB.csv`

Solution files (sha256, first 16 hex): solution/band_width.json b084755da59c8978, solution/calibration.json a45c6a03ef87553f, solution/camera.py 2291c18eaa7b09d4, solution/confidence.py 360b373a9d8fa4c1, solution/cue_llr.json 17c4dfe9c4106958, solution/osm_infra.json b32e30c4cfd7ddfe, solution/osm_map.py d4a846d28245495f, solution/params.py b2265949e88d0c57, solution/perception.py e9a0c3e3eacf4747, solution/pitch_row_model.json e55508f2ee5efa57, solution/tracking.py 7905da0f335802b6, results 1c12df82dd4388d1

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P3 | any_class | 198.6 | 200.3 | 0.361 | 5 | 1 | 0 | 27/60 | 16/59 | 0/119 | 0/160 | - |
| P3 | as_person | 198.6 | 200.3 | 0.361 | 5 | 1 | 0 | 27/60 | 16/59 | 0/119 | 0/160 | - |
| P4 | any_class | 236.1 | 237.8 | 1.0 | 0 | 0 | 0 | 35/35 | 59/59 | 22/119 | 0/186 | 0/51 |
| P4 | as_person | 155.4 | 157.1 | 1.0 | 0 | 0 | 0 | 35/35 | 33/59 | 0/119 | 0/186 | 0/51 |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | 413.5 | 415.1 | 0.833 | 0 | 0 | 0 | - | - | - | 5/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | 791.5 | 793.2 | 1.0 | 0 | 0 | 0 | - | - | 28/28 | 178/178 | 55/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P3: 0-100: +2.89 / 4.48 (27); 100-200: +2.25 / 4.55 (16)
- P4: 0-100: +0.04 / 0.04 (35); 100-200: +0.08 / 0.15 (59); 200-400: +0.13 / 0.20 (22)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 52.2 s under false alarm (58.0 % of the ride).** Secondary: 3 episodes, 350 rows in 261 frames (58.0 % of frames); 2.0 / min, 95 % CI [np.float64(0.41), np.float64(5.86)] / min, [np.float64(0.87), np.float64(12.29)] / km. Person-class rows not on a person: 89.

- r2@turnout_2: 261 frames, 37.8-89.8 s
- c1@nothing: 46 frames, 43.2-59.4 s
- c5@nothing: 43 frames, 61.2-72.4 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P3 | any_class | 198.6 | 200.3 | 0.361 | 5 | 1 | 0 | 27/60 | 16/59 | 0/119 | 0/160 | - |
| P3 | as_person | 198.6 | 200.3 | 0.361 | 5 | 1 | 0 | 27/60 | 16/59 | 0/119 | 0/160 | - |
| P4 | any_class | 160.4 | 160.4 | 0.986 | 0 | 0 | 0 | 35/35 | 35/59 | 0/119 | 0/186 | 0/51 |
| P4 | as_person | 155.4 | 157.1 | 1.0 | 0 | 0 | 0 | 35/35 | 33/59 | 0/119 | 0/186 | 0/51 |
| person_near | any_class | 418.5 | 420.2 | 1.0 | 0 | 0 | 0 | - | - | - | 9/176 | 0/274 |
| person_near | as_person | 413.5 | 415.1 | 0.833 | 0 | 0 | 0 | - | - | - | 5/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | 445.0 | 446.7 | 0.564 | 0 | 0 | 0 | - | - | 5/28 | 26/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P3: 0-100: +2.89 / 4.48 (27); 100-200: +2.25 / 4.55 (16)
- P4: 0-100: +0.04 / 0.04 (35); 100-200: +0.04 / 0.10 (35)
- person_near: 400-700: -0.52 / 0.55 (9)
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 24.0 s under false alarm (26.7 % of the ride).** Secondary: 3 episodes, 120 rows in 120 frames (26.7 % of frames); 2.0 / min, 95 % CI [np.float64(0.41), np.float64(5.86)] / min, [np.float64(0.87), np.float64(12.29)] / km. Person-class rows not on a person: 89.

- c1@nothing: 46 frames, 43.2-59.4 s
- c5@nothing: 43 frames, 61.2-72.4 s
- r2@turnout_2: 31 frames, 79.0-85.2 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P3 | any_class | 198.6 | 200.3 | 0.361 | 5 | 1 | 0 | 27/60 | 16/59 | 0/119 | 0/160 | - |
| P3 | as_person | 198.6 | 200.3 | 0.361 | 5 | 1 | 0 | 27/60 | 16/59 | 0/119 | 0/160 | - |
| P4 | any_class | 150.4 | 152.1 | 1.0 | 0 | 0 | 0 | 35/35 | 30/59 | 0/119 | 0/186 | 0/51 |
| P4 | as_person | 150.4 | 152.1 | 1.0 | 0 | 0 | 0 | 35/35 | 30/59 | 0/119 | 0/186 | 0/51 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- P3: 0-100: +2.89 / 4.48 (27); 100-200: +2.25 / 4.55 (16)
- P4: 0-100: +0.04 / 0.04 (35); 100-200: +0.01 / 0.10 (30)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 17.8 s under false alarm (19.8 % of the ride).** Secondary: 2 episodes, 89 rows in 89 frames (19.8 % of frames); 1.34 / min, 95 % CI [np.float64(0.16), np.float64(4.83)] / min, [np.float64(0.34), np.float64(10.12)] / km. Person-class rows not on a person: 89.

- c1@nothing: 46 frames, 43.2-59.4 s
- c5@nothing: 43 frames, 61.2-72.4 s

Confidence AUC, hazard rows vs other rows: 0.312 (n = 1126 / 350).
