# Own evaluation: `..\..\AppData\Local\Temp\claude\s\019434620896\scratchpad\h2_v20.csv`

Solution files, scorer and rule (sha256, first 16 hex): ../v20/solution_v20/band_width.json b084755da59c8978, ../v20/solution_v20/calibration.json a45c6a03ef87553f, ../v20/solution_v20/camera.py d5bef491702d1e35, ../v20/solution_v20/confidence.py 23228be76389b479, ../v20/solution_v20/cue_llr.json 17c4dfe9c4106958, ../v20/solution_v20/horizon_drift.json 2b1eef588ec475a2, ../v20/solution_v20/osm_infra.json b32e30c4cfd7ddfe, ../v20/solution_v20/osm_map.py a9c3281acfcb82d6, ../v20/solution_v20/params.py 95a22d4548b92772, ../v20/solution_v20/perception.py a428271b80b4b95b, ../v20/solution_v20/pitch_row_model.json e55508f2ee5efa57, ../v20/solution_v20/tracking.py 7905da0f335802b6, eval/own_eval.py ebe88a83386b2aa5, sustained_rule legacy (window start), results e2a3def8d626ea45

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 179/179 | 61/274 |
| person_near | as_person | 431.9 | 433.6 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 20/179 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 179/179 | 147/289 |
| person_far | as_person | 388.5 | 374.9 | 0.96 | 1 | 0 | 0 | 91/91 | 73/73 | 125/146 | 0/179 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | 39/39 | 85/85 | 132/132 | 201/201 | 293/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 98.5 | 99.9 | 1.0 | 0 | 0 | 0 | 61/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.27 / 0.35 (179); 700+: -0.31 / 0.47 (61)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.67 / 0.91 (179); 700+: -0.93 / 1.02 (147)
- tripod: 0-100: -0.00 / 0.02 (39); 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.14 (132); 400-700: +0.06 / 0.17 (201); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 12.2 s under false alarm (7.8 % of the ride).** Secondary: 1 episodes, 61 rows in 61 frames (7.8 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 0.

- r4@turnout_1: 61 frames, 106.2-118.2 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 435.3 | 437.0 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 22/179 | 0/274 |
| person_near | as_person | 431.9 | 433.6 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 20/179 | 0/274 |
| person_far | any_class | 428.3 | 430.0 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 18/179 | 0/289 |
| person_far | as_person | 388.5 | 374.9 | 0.96 | 1 | 0 | 0 | 91/91 | 73/73 | 125/146 | 0/179 | 0/289 |
| tripod | any_class | 1109.0 | 1110.5 | 0.307 | 1 | 0 | 0 | 0/39 | 85/85 | 107/132 | 0/201 | 23/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (109); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.51 / 0.55 (22)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.91 / 0.94 (18)
- tripod: 100-200: -0.01 / 0.05 (85); 200-400: -0.03 / 0.10 (107); 700+: -0.13 / 0.13 (23)

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [0.0, 3.34] / km. Person-class rows not on a person: 0.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 416.8 | 418.5 | 0.94 | 0 | 0 | 0 | 89/109 | 72/72 | 144/144 | 11/179 | 0/274 |
| person_near | as_person | 416.8 | 418.5 | 0.94 | 0 | 0 | 0 | 89/109 | 72/72 | 144/144 | 11/179 | 0/274 |
| person_far | any_class | 407.2 | 408.7 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 5/179 | 0/289 |
| person_far | as_person | 388.5 | 374.9 | 0.96 | 1 | 0 | 0 | 91/91 | 73/73 | 125/146 | 0/179 | 0/289 |
| tripod | any_class | 248.3 | 249.6 | 0.369 | 0 | 0 | 0 | 0/39 | 23/85 | 36/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: -0.39 / 0.40 (89); 100-200: -0.35 / 0.39 (72); 200-400: -0.50 / 0.56 (144); 400-700: -0.51 / 0.55 (11)
- person_far: 0-100: -0.78 / 0.78 (91); 100-200: -0.78 / 0.78 (73); 200-400: -0.78 / 0.91 (146); 400-700: -0.75 / 0.92 (5)
- tripod: 100-200: +0.05 / 0.07 (23); 200-400: +0.04 / 0.10 (36)

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [0.0, 3.34] / km. Person-class rows not on a person: 0.


Confidence AUC, hazard rows vs other rows: 0.96 (n = 1951 / 61).
