# Own evaluation: `runs/suite/f16__ride__roll.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v16/band_width.json 1c5fa650b2ae6c59, solution_v16/calibration.json 692be82c70270274, solution_v16/camera.py 77de7b293aa4c642, solution_v16/confidence.py 8b5f30b9da56c3f0, solution_v16/cue_llr.json 88d624d0da25a90f, solution_v16/horizon_drift.json 4426fadb138b5aaa, solution_v16/osm_infra.json 238bfb20563cac16, solution_v16/osm_map.py d4a846d28245495f, solution_v16/params.py dc7d5c7b811219b0, solution_v16/perception.py 2a6e42b2997f7cc9, solution_v16/pitch_row_model.json a9166598f5df8657, solution_v16/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 8bc75f8d6322c658

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 179/179 | 61/274 |
| person_near | as_person | 390.1 | 391.7 | 0.991 | 0 | 0 | 0 | 109/109 | 72/72 | 136/144 | 0/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 179/179 | 147/289 |
| person_far | as_person | 398.5 | 399.9 | 0.997 | 0 | 0 | 0 | 91/91 | 73/73 | 144/146 | 0/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | 39/39 | 85/85 | 132/132 | 201/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.27 / 0.35 (179); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.67 / 0.91 (179); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.06 / 0.17 (201); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 12.2 s under false alarm (7.8 % of the ride).** Secondary: 1 episodes, 61 rows in 61 frames (7.8 % of frames); 0.39 / min, 95 % CI [0.0, 1.14] / min, [np.float64(0.0), np.float64(2.68)] / km. Person-class rows not on a person: 74.

- r4@turnout_1: 61 frames, 106.2-118.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 391.7 | 393.4 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 140/144 | 0/179 | 0/274 |
| person_near | as_person | 390.1 | 391.7 | 0.991 | 0 | 0 | 0 | 109/109 | 72/72 | 136/144 | 0/179 | 0/274 |
| person_far | any_class | 407.2 | 408.7 | 0.997 | 0 | 0 | 0 | 91/91 | 73/73 | 145/146 | 5/179 | 0/289 |
| person_far | as_person | 398.5 | 399.9 | 0.997 | 0 | 0 | 0 | 91/91 | 73/73 | 144/146 | 0/179 | 0/289 |
| tripod | any_class | 1157.2 | 1158.3 | 0.387 | 2 | 0 | 0 | 0/39 | 66/85 | 108/132 | 38/201 | 75/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (140)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (145); 400-700: -0.75 / 0.92 (5)
- tripod: 100-200: -0.01 / 0.05 (66); 200-400: -0.03 / 0.10 (108); 400-700: -0.13 / 0.15 (38); 700+: -0.08 / 0.16 (75)

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [np.float64(0.0), np.float64(3.34)] / km. Person-class rows not on a person: 74.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 348.0 | 349.0 | 0.927 | 0 | 0 | 0 | 89/109 | 72/72 | 104/144 | 0/179 | 0/274 |
| person_near | as_person | 348.0 | 349.0 | 0.927 | 0 | 0 | 0 | 89/109 | 72/72 | 104/144 | 0/179 | 0/274 |
| person_far | any_class | 390.8 | 392.0 | 0.927 | 1 | 0 | 0 | 91/91 | 73/73 | 117/146 | 0/179 | 0/289 |
| person_far | as_person | 390.8 | 392.0 | 0.927 | 1 | 0 | 0 | 91/91 | 73/73 | 117/146 | 0/179 | 0/289 |
| tripod | any_class | 361.1 | 362.7 | 0.352 | 1 | 0 | 0 | 0/39 | 12/85 | 69/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (89); 100-200: -0.35 / 0.39 (72); 200-400: -0.44 / 0.56 (104)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (117)
- tripod: 100-200: +0.05 / 0.08 (12); 200-400: -0.03 / 0.10 (69)

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [np.float64(0.0), np.float64(3.34)] / km. Person-class rows not on a person: 32.


Confidence AUC, hazard rows vs other rows: 0.92 (n = 1951 / 61).
