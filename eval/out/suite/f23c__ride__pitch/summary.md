# Own evaluation: `runs/suite/f23c__ride__pitch.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23c/band_width.json 1c5fa650b2ae6c59, solution_v23c/calibration.json 692be82c70270274, solution_v23c/camera.py b633831bdf1ae1fa, solution_v23c/confidence.py 8b5f30b9da56c3f0, solution_v23c/cue_llr.json 88d624d0da25a90f, solution_v23c/horizon_drift.json 4426fadb138b5aaa, solution_v23c/osm_infra.json 238bfb20563cac16, solution_v23c/osm_map.py d4a846d28245495f, solution_v23c/params.py 92aab1a5fd8069d6, solution_v23c/perception.py b600271f042b5550, solution_v23c/pitch_row_model.json a9166598f5df8657, solution_v23c/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 8ba6f3ced402310d

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 179/179 | 61/274 |
| person_near | as_person | 413.5 | 415.1 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 9/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 179/179 | 147/289 |
| person_far | as_person | 443.4 | 445.1 | 0.837 | 2 | 0 | 0 | 91/91 | 73/73 | 106/146 | 12/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | 39/39 | 85/85 | 132/132 | 201/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | 273.3 | 274.3 | 0.165 | 0 | 0 | 0 | 0/74 | 0/65 | 31/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.27 / 0.35 (179); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.67 / 0.91 (179); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.06 / 0.17 (201); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 14.6 s under false alarm (9.4 % of the ride).** Secondary: 2 episodes, 92 rows in 73 frames (9.4 % of frames); 0.77 / min, 95 % CI [0.0, 1.84] / min, [np.float64(0.0), np.float64(4.32)] / km. Person-class rows not on a person: 24.

- r2@turnout_2: 31 frames, 103.6-109.8 s
- r4@turnout_1: 61 frames, 106.2-118.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 413.5 | 415.1 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 9/179 | 0/274 |
| person_near | as_person | 413.5 | 415.1 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 9/179 | 0/274 |
| person_far | any_class | 443.4 | 445.1 | 0.837 | 2 | 0 | 0 | 91/91 | 73/73 | 106/146 | 12/179 | 0/289 |
| person_far | as_person | 443.4 | 445.1 | 0.837 | 2 | 0 | 0 | 91/91 | 73/73 | 106/146 | 12/179 | 0/289 |
| tripod | any_class | 1117.6 | 1118.9 | 0.173 | 2 | 0 | 0 | 0/39 | 36/85 | 75/132 | 0/201 | 11/321 |
| turnout_2 (non-hazard) | any_class | 254.3 | 254.3 | 0.04 | 0 | 0 | 0 | 0/74 | 0/65 | 7/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.51 / 0.52 (9)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (106); 400-700: -0.92 / 0.95 (12)
- tripod: 100-200: +0.05 / 0.05 (36); 200-400: +0.02 / 0.10 (75); 700+: -0.08 / 0.13 (11)

**False alarms (conf>=0.3): 1.4 s under false alarm (0.9 % of the ride).** Secondary: 1 episodes, 7 rows in 7 frames (0.9 % of frames); 0.39 / min, 95 % CI [0.0, 1.14] / min, [np.float64(0.0), np.float64(2.68)] / km. Person-class rows not on a person: 24.

- r2@turnout_2: 7 frames, 106.6-108.6 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 396.7 | 398.4 | 0.932 | 0 | 0 | 0 | 87/109 | 72/72 | 143/144 | 0/179 | 0/274 |
| person_near | as_person | 396.7 | 398.4 | 0.932 | 0 | 0 | 0 | 87/109 | 72/72 | 143/144 | 0/179 | 0/274 |
| person_far | any_class | 309.6 | 311.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 68/146 | 0/179 | 0/289 |
| person_far | as_person | 309.6 | 311.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 68/146 | 0/179 | 0/289 |
| tripod | any_class | 303.9 | 305.5 | 0.02 | 0 | 0 | 0 | 0/39 | 0/85 | 4/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (87); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (143)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.78 (68)
- tripod: 200-400: -0.03 / 0.03 (4)

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [np.float64(0.0), np.float64(3.34)] / km. Person-class rows not on a person: 4.


Confidence AUC, hazard rows vs other rows: 0.802 (n = 1951 / 92).
