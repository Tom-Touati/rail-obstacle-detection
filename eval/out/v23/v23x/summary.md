# Own evaluation: `runs\v23\v23x.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23/band_width.json b084755da59c8978, solution_v23/calibration.json a45c6a03ef87553f, solution_v23/camera.py 2ca819cead9bca3a, solution_v23/confidence.py 360b373a9d8fa4c1, solution_v23/cue_llr.json 17c4dfe9c4106958, solution_v23/horizon_drift.json 2b1eef588ec475a2, solution_v23/osm_infra.json b32e30c4cfd7ddfe, solution_v23/osm_map.py a9c3281acfcb82d6, solution_v23/params.py 18abb956474dcfdb, solution_v23/perception.py 073e6167cfb2b89c, solution_v23/pitch_row_model.json e55508f2ee5efa57, solution_v23/tracking.py 7905da0f335802b6, eval/own_eval.py ebe88a83386b2aa5, sustained_rule legacy (window start), results 4ddf83f6d36cc0eb

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 0.933 | 1 | 0 | 0 | 109/109 | 72/72 | 144/144 | 141/179 | 61/274 |
| person_near | as_person | 435.3 | 437.0 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 22/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 0.943 | 1 | 0 | 0 | 91/91 | 73/73 | 146/146 | 143/179 | 147/289 |
| person_far | as_person | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | 39/39 | 85/85 | 132/132 | 201/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | 677.1 | 678.8 | 0.659 | 2 | 0 | 0 | 0/74 | 42/65 | 101/145 | 153/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.27 / 0.35 (141); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.71 / 0.91 (143); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.06 / 0.17 (201); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 59.2 s under false alarm (38.0 % of the ride).** Secondary: 2 episodes, 357 rows in 296 frames (38.0 % of frames); 0.77 / min, 95 % CI [0.09, 2.79] / min, [0.22, 6.53] / km. Person-class rows not on a person: 58.

- r2@turnout_2: 296 frames, 51.4-121.6 s
- r4@turnout_1: 61 frames, 106.2-118.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 719.5 | 721.2 | 0.87 | 1 | 0 | 0 | 109/109 | 72/72 | 144/144 | 112/179 | 12/274 |
| person_near | as_person | 435.3 | 437.0 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 22/179 | 0/274 |
| person_far | any_class | 741.1 | 742.7 | 0.831 | 2 | 0 | 0 | 91/91 | 73/73 | 146/146 | 92/179 | 25/289 |
| person_far | as_person | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| tripod | any_class | 1099.8 | 1101.4 | 0.377 | 3 | 0 | 0 | 39/39 | 84/85 | 48/132 | 28/201 | 63/321 |
| turnout_2 (non-hazard) | any_class | 614.9 | 259.9 | 0.143 | 2 | 0 | 0 | 0/74 | 18/65 | 40/145 | 1/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.28 / 0.49 (112); 700+: -0.27 / 0.28 (12)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.71 / 0.91 (92); 700+: -0.67 / 0.68 (25)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (84); 200-400: +0.02 / 0.10 (48); 400-700: +0.11 / 0.13 (28); 700+: +0.07 / 0.13 (63)

**False alarms (conf>=0.3): 11.8 s under false alarm (7.6 % of the ride).** Secondary: 1 episodes, 59 rows in 59 frames (7.6 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 58.

- r2@turnout_2: 59 frames, 58.8-117.0 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 395.0 | 396.7 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 142/144 | 0/179 | 0/274 |
| person_near | as_person | 395.0 | 396.7 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 142/144 | 0/179 | 0/274 |
| person_far | any_class | 388.5 | 389.7 | 0.997 | 0 | 0 | 0 | 91/91 | 73/73 | 136/146 | 0/179 | 0/289 |
| person_far | as_person | 388.5 | 389.7 | 0.997 | 0 | 0 | 0 | 91/91 | 73/73 | 136/146 | 0/179 | 0/289 |
| tripod | any_class | 154.4 | 146.4 | 0.934 | 1 | 0 | 0 | 39/39 | 46/85 | 0/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (142)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (136)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (46)

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [0.0, 3.34] / km. Person-class rows not on a person: 0.


Confidence AUC, hazard rows vs other rows: 0.888 (n = 1877 / 357).
