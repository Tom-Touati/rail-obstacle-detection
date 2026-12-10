# Own evaluation: `runs/suite/f23c__scenI__underexp.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23c/band_width.json 1c5fa650b2ae6c59, solution_v23c/calibration.json 692be82c70270274, solution_v23c/camera.py b633831bdf1ae1fa, solution_v23c/confidence.py 8b5f30b9da56c3f0, solution_v23c/cue_llr.json 88d624d0da25a90f, solution_v23c/horizon_drift.json 4426fadb138b5aaa, solution_v23c/osm_infra.json 238bfb20563cac16, solution_v23c/osm_map.py d4a846d28245495f, solution_v23c/params.py 92aab1a5fd8069d6, solution_v23c/perception.py b600271f042b5550, solution_v23c/pitch_row_model.json a9166598f5df8657, solution_v23c/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 07027724db3bb5e6

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| I_box | any_class | 88.5 | 90.1 | 1.0 | 0 | 0 | 0 | 53/59 | 0/60 | 0/119 | 0/106 | - |
| I_rock | any_class | 656.4 | 656.4 | 0.653 | 1 | 0 | 0 | 59/59 | 59/59 | 119/119 | 34/178 | - |
| I_child | any_class | 776.4 | 776.4 | 0.438 | 4 | 0 | 0 | 22/23 | 0/59 | 90/119 | 54/181 | 31/68 |
| I_child | as_person | 69.5 | 71.2 | 1.0 | 0 | 0 | 0 | 5/23 | 0/59 | 0/119 | 0/181 | 0/68 |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | 470.6 | 472.3 | 0.7 | 1 | 0 | 0 | - | - | - | 28/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 0.997 | 0 | 0 | 0 | - | - | - | 160/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 0.998 | 0 | 0 | 0 | - | - | - | 128/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- I_box: 0-100: +0.15 / 0.19 (53)
- I_rock: 0-100: -0.02 / 0.13 (59); 100-200: -0.10 / 0.13 (59); 200-400: -0.14 / 0.22 (119); 400-700: +0.41 / 0.43 (34)
- I_child: 0-100: +0.01 / 0.03 (22); 200-400: -0.10 / 0.18 (90); 400-700: +0.02 / 0.18 (54); 700+: +0.14 / 0.15 (31)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.74 (160); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (128); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| I_box | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/106 | - |
| I_rock | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/178 | - |
| I_child | any_class | 69.5 | 71.2 | 1.0 | 0 | 0 | 0 | 5/23 | 0/59 | 0/119 | 0/181 | 0/68 |
| I_child | as_person | 69.5 | 71.2 | 1.0 | 0 | 0 | 0 | 5/23 | 0/59 | 0/119 | 0/181 | 0/68 |
| person_near | any_class | 477.3 | 479.0 | 0.977 | 0 | 0 | 0 | - | - | - | 43/176 | 0/274 |
| person_near | as_person | 470.6 | 472.3 | 0.7 | 1 | 0 | 0 | - | - | - | 28/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- I_box: 
- I_rock: 
- I_child: 0-100: +0.01 / 0.02 (5)
- person_near: 400-700: -0.32 / 0.52 (43)
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| I_box | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/106 | - |
| I_rock | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/178 | - |
| I_child | any_class | 66.1 | None | 1.0 | 0 | 0 | 0 | 3/23 | 0/59 | 0/119 | 0/181 | 0/68 |
| I_child | as_person | 66.1 | None | 1.0 | 0 | 0 | 0 | 3/23 | 0/59 | 0/119 | 0/181 | 0/68 |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- I_box: 
- I_rock: 
- I_child: 0-100: +0.02 / 0.02 (3)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


