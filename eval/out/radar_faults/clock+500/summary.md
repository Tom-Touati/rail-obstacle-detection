# Own evaluation: `runs\radar_faults\results_clock+500.csv`

Solution files (sha256, first 16 hex): solution/band_width.json b084755da59c8978, solution/calibration.json a45c6a03ef87553f, solution/camera.py 2291c18eaa7b09d4, solution/confidence.py 360b373a9d8fa4c1, solution/cue_llr.json 17c4dfe9c4106958, solution/osm_infra.json b32e30c4cfd7ddfe, solution/osm_map.py d4a846d28245495f, solution/params.py b2265949e88d0c57, solution/perception.py e9a0c3e3eacf4747, solution/pitch_row_model.json e55508f2ee5efa57, solution/tracking.py 7905da0f335802b6, results cf468e84c1a4a5b5

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 778 frames, 2.59 min, 1.106 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 798.6 | 800.3 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 179/179 | 59/274 |
| person_near | as_person | 460.5 | 462.2 | 0.986 | 1 | 0 | 0 | 109/109 | 72/72 | 144/144 | 32/179 | 0/274 |
| person_far | any_class | 942.9 | 944.6 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 179/179 | 145/289 |
| person_far | as_person | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| tripod | any_class | 1163.6 | 1164.5 | 1.0 | 0 | 0 | 0 | 39/39 | 85/85 | 132/132 | 201/201 | 291/321 |
| turnout_2 (non-hazard) | any_class | 359.3 | 361.0 | 0.15 | 1 | 0 | 0 | 0/74 | 0/65 | 39/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | 94.2 | 95.6 | 1.0 | 0 | 0 | 0 | 58/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: +2.79 / 3.07 (109); 100-200: +3.52 / 3.75 (72); 200-400: +3.41 / 3.68 (144); 400-700: +3.93 / 4.00 (179); 700+: +3.90 / 3.93 (59)
- person_far: 0-100: +1.83 / 1.84 (91); 100-200: +1.83 / 1.84 (73); 200-400: +1.83 / 3.16 (146); 400-700: +3.53 / 3.60 (179); 700+: +3.28 / 3.53 (145)
- tripod: 0-100: +1.95 / 2.78 (39); 100-200: +3.40 / 3.49 (85); 200-400: +3.90 / 4.12 (132); 400-700: +4.27 / 4.35 (201); 700+: +4.06 / 4.31 (291)

**False alarms (conf>=0): 17.4 s under false alarm (11.2 % of the ride).** Secondary: 3 episodes, 99 rows in 87 frames (11.2 % of frames); 1.16 / min, 95 % CI [0.24, 3.38] / min, [0.56, 7.93] / km. Person-class rows not on a person: 2.

- r2@turnout_2: 39 frames, 89.2-109.0 s
- r4@turnout_1: 58 frames, 106.8-118.2 s
- r4@nothing: 2 frames, 118.4-118.6 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 460.5 | 462.2 | 1.0 | 0 | 0 | 0 | 109/109 | 72/72 | 144/144 | 37/179 | 0/274 |
| person_near | as_person | 460.5 | 462.2 | 0.986 | 1 | 0 | 0 | 109/109 | 72/72 | 144/144 | 32/179 | 0/274 |
| person_far | any_class | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| person_far | as_person | 426.6 | 428.3 | 1.0 | 0 | 0 | 0 | 91/91 | 73/73 | 146/146 | 17/179 | 0/289 |
| tripod | any_class | 1099.8 | 1101.4 | 0.191 | 2 | 0 | 0 | 0/39 | 85/85 | 41/132 | 0/201 | 7/321 |
| turnout_2 (non-hazard) | any_class | 339.3 | None | 0.008 | 1 | 0 | 0 | 0/74 | 0/65 | 2/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: +2.79 / 3.07 (109); 100-200: +3.52 / 3.75 (72); 200-400: +3.41 / 3.68 (144); 400-700: +3.86 / 4.00 (37)
- person_far: 0-100: +1.83 / 1.84 (91); 100-200: +1.83 / 1.84 (73); 200-400: +1.83 / 3.16 (146); 400-700: +3.28 / 3.28 (17)
- tripod: 100-200: +3.40 / 3.49 (85); 200-400: +3.89 / 4.00 (41); 700+: +2.71 / 2.74 (7)

**False alarms (conf>=0.3): 0.4 s under false alarm (0.3 % of the ride).** Secondary: 1 episodes, 2 rows in 2 frames (0.3 % of frames); 0.39 / min, 95 % CI [0.01, 2.15] / min, [0.02, 5.04] / km. Person-class rows not on a person: 2.

- r2@turnout_2: 2 frames, 91.6-107.4 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| person_near | any_class | 431.9 | 433.6 | 0.933 | 0 | 0 | 0 | 86/109 | 72/72 | 144/144 | 20/179 | 0/274 |
| person_near | as_person | 431.9 | 433.6 | 0.933 | 0 | 0 | 0 | 86/109 | 72/72 | 144/144 | 20/179 | 0/274 |
| person_far | any_class | 402.7 | 392.0 | 0.965 | 1 | 0 | 0 | 91/91 | 73/73 | 136/146 | 1/179 | 0/289 |
| person_far | as_person | 402.7 | 392.0 | 0.965 | 1 | 0 | 0 | 91/91 | 73/73 | 136/146 | 1/179 | 0/289 |
| tripod | any_class | 248.3 | 249.6 | 0.312 | 1 | 0 | 0 | 0/39 | 14/85 | 36/132 | 0/201 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | 0/74 | 0/65 | 0/145 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | 0/62 | 0/83 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- person_near: 0-100: +3.01 / 3.08 (86); 100-200: +3.52 / 3.75 (72); 200-400: +3.41 / 3.68 (144); 400-700: +3.86 / 3.86 (20)
- person_far: 0-100: +1.83 / 1.84 (91); 100-200: +1.83 / 1.84 (73); 200-400: +1.83 / 3.01 (136); 400-700: +3.28 / 3.28 (1)
- tripod: 100-200: +3.43 / 3.65 (14); 200-400: +3.90 / 4.00 (36)

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 1.42] / min, [0.0, 3.34] / km. Person-class rows not on a person: 0.


Confidence AUC, hazard rows vs other rows: 0.876 (n = 1945 / 99).
