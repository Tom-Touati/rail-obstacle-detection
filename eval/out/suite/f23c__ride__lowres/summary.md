# Own evaluation: `runs/suite/f23c__ride__lowres.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23c/band_width.json 1c5fa650b2ae6c59, solution_v23c/calibration.json 692be82c70270274, solution_v23c/camera.py b633831bdf1ae1fa, solution_v23c/confidence.py 8b5f30b9da56c3f0, solution_v23c/cue_llr.json 88d624d0da25a90f, solution_v23c/horizon_drift.json 4426fadb138b5aaa, solution_v23c/osm_infra.json 238bfb20563cac16, solution_v23c/osm_map.py d4a846d28245495f, solution_v23c/params.py 92aab1a5fd8069d6, solution_v23c/perception.py b600271f042b5550, solution_v23c/pitch_row_model.json a9166598f5df8657, solution_v23c/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results ec1ff59b0380cc42

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 0.933 | 1 | 0 | 0 | 109/109 | 72/72 | 144/144 | 141/179 | 61/274 |
| person_near | as_person | 391.7 | 393.4 | 0.984 | 1 | 0 | 0 | 109/109 | 72/72 | 135/144 | 0/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 0.956 | 1 | 0 | 0 | 91/91 | 73/73 | 146/146 | 151/179 | 147/289 |
| person_far | as_person | 390.8 | 392.0 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 139/146 | 0/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 0.964 | 1 | 0 | 0 | 39/39 | 85/85 | 132/132 | 174/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.27 / 0.35 (141); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.68 / 0.91 (151); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.04 / 0.17 (174); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 12.2 s under false alarm (7.8 % of the ride).** Secondary: 1 episodes, 61 rows in 61 frames (7.8 % of frames); 0.39 / min, 95 % CI [0.0, 1.14] / min, [np.float64(0.0), np.float64(2.68)] / km. Person-class rows not on a person: 79.

- r4@turnout_1: 61 frames, 106.2-118.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 418.5 | 420.2 | 0.976 | 1 | 0 | 0 | 109/109 | 72/72 | 140/144 | 8/179 | 0/274 |
| person_near | as_person | 391.7 | 393.4 | 0.984 | 1 | 0 | 0 | 109/109 | 72/72 | 135/144 | 0/179 | 0/274 |
| person_far | any_class | 404.2 | 405.7 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 3/179 | 0/289 |
| person_far | as_person | 390.8 | 392.0 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 139/146 | 0/179 | 0/289 |
| tripod | any_class | 442.1 | 443.2 | 0.693 | 2 | 0 | 0 | 0/39 | 82/85 | 108/132 | 18/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (140); 400-700: -0.53 / 0.55 (8)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.74 / 0.75 (3)
- tripod: 100-200: -0.01 / 0.05 (82); 200-400: -0.03 / 0.10 (108); 400-700: -0.13 / 0.18 (18)

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [np.float64(0.0), np.float64(3.34)] / km. Person-class rows not on a person: 79.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 364.8 | 360.2 | 0.927 | 0 | 0 | 0 | 89/109 | 72/72 | 119/144 | 0/179 | 0/274 |
| person_near | as_person | 364.8 | 360.2 | 0.927 | 0 | 0 | 0 | 89/109 | 72/72 | 119/144 | 0/179 | 0/274 |
| person_far | any_class | 385.1 | 386.2 | 0.916 | 2 | 0 | 0 | 91/91 | 73/73 | 109/146 | 0/179 | 0/289 |
| person_far | as_person | 385.1 | 386.2 | 0.916 | 2 | 0 | 0 | 91/91 | 73/73 | 109/146 | 0/179 | 0/289 |
| tripod | any_class | 333.9 | 335.8 | 0.22 | 2 | 0 | 0 | 0/39 | 10/85 | 37/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (89); 100-200: -0.35 / 0.39 (72); 200-400: -0.45 / 0.56 (119)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.78 (109)
- tripod: 100-200: -0.01 / 0.06 (10); 200-400: +0.04 / 0.10 (37)

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [np.float64(0.0), np.float64(3.34)] / km. Person-class rows not on a person: 41.


Confidence AUC, hazard rows vs other rows: 0.995 (n = 1858 / 61).
