# Own evaluation: `runs/suite/v13__ride__overcast.csv`

Solution files (sha256, first 16 hex): solution/band_width.json b084755da59c8978, solution/calibration.json a45c6a03ef87553f, solution/camera.py 2291c18eaa7b09d4, solution/confidence.py 360b373a9d8fa4c1, solution/cue_llr.json 17c4dfe9c4106958, solution/osm_infra.json b32e30c4cfd7ddfe, solution/osm_map.py d4a846d28245495f, solution/params.py b2265949e88d0c57, solution/perception.py e9a0c3e3eacf4747, solution/pitch_row_model.json e55508f2ee5efa57, solution/tracking.py 7905da0f335802b6, results e952401a4977ae17

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 179/179 | 61/274 |
| person_near | as_person | 468.9 | 470.6 | 0.905 | 1 | 0 | 0 | 109/109 | 72/72 | 141/144 | 10/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 179/179 | 147/289 |
| person_far | as_person | 385.1 | 386.2 | 0.913 | 2 | 0 | 0 | 91/91 | 73/73 | 108/146 | 0/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | 39/39 | 85/85 | 132/132 | 201/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | 791.5 | 793.2 | 1.0 | 0 | 0 | 0 | 74/74 | 65/65 | 145/145 | 178/178 | 55/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.27 / 0.35 (179); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.67 / 0.91 (179); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.06 / 0.17 (201); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 103.4 s under false alarm (66.5 % of the ride).** Secondary: 2 episodes, 578 rows in 517 frames (66.5 % of frames); 0.77 / min, 95 % CI [np.float64(0.09), np.float64(2.79)] / min, [np.float64(0.22), np.float64(6.53)] / km. Person-class rows not on a person: 69.

- r2@turnout_2: 517 frames, 37.8-141.0 s
- r4@turnout_1: 61 frames, 106.2-118.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 468.9 | 470.6 | 0.989 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 38/179 | 0/274 |
| person_near | as_person | 468.9 | 470.6 | 0.905 | 1 | 0 | 0 | 109/109 | 72/72 | 141/144 | 10/179 | 0/274 |
| person_far | any_class | 386.2 | 387.4 | 0.913 | 2 | 0 | 0 | 91/91 | 73/73 | 109/146 | 0/179 | 0/289 |
| person_far | as_person | 385.1 | 386.2 | 0.913 | 2 | 0 | 0 | 91/91 | 73/73 | 108/146 | 0/179 | 0/289 |
| tripod | any_class | 362.7 | 364.4 | 0.961 | 0 | 0 | 0 | 30/39 | 85/85 | 107/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.34 / 0.53 (38)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (109)
- tripod: 0-100: -0.00 / 0.02 (30); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.10 (107)

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, np.float64(1.42)] / min, [np.float64(0.0), np.float64(3.34)] / km. Person-class rows not on a person: 69.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 390.1 | 373.6 | 0.909 | 1 | 0 | 0 | 89/109 | 72/72 | 130/144 | 0/179 | 0/274 |
| person_near | as_person | 390.1 | 373.6 | 0.909 | 1 | 0 | 0 | 89/109 | 72/72 | 130/144 | 0/179 | 0/274 |
| person_far | any_class | 338.2 | 339.5 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 87/146 | 0/179 | 0/289 |
| person_far | as_person | 338.2 | 339.5 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 87/146 | 0/179 | 0/289 |
| tripod | any_class | 340.9 | 342.6 | 0.624 | 1 | 0 | 0 | 0/39 | 49/85 | 87/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (89); 100-200: -0.35 / 0.39 (72); 200-400: -0.47 / 0.56 (130)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.78 (87)
- tripod: 100-200: +0.05 / 0.06 (49); 200-400: +0.02 / 0.10 (87)

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, np.float64(1.42)] / min, [np.float64(0.0), np.float64(3.34)] / km. Person-class rows not on a person: 49.


Confidence AUC, hazard rows vs other rows: 0.927 (n = 1951 / 578).
