# Own evaluation: `runs/suite/f23__scenI__shake.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23/band_width.json 1c5fa650b2ae6c59, solution_v23/calibration.json 692be82c70270274, solution_v23/camera.py 4f907fcdf74a4f3e, solution_v23/confidence.py 8b5f30b9da56c3f0, solution_v23/cue_llr.json 88d624d0da25a90f, solution_v23/horizon_drift.json 4426fadb138b5aaa, solution_v23/osm_infra.json 238bfb20563cac16, solution_v23/osm_map.py d4a846d28245495f, solution_v23/params.py d2581e2b1e11df12, solution_v23/perception.py b600271f042b5550, solution_v23/pitch_row_model.json a9166598f5df8657, solution_v23/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 8d6627a6eeda8337

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| I_box | any_class | 63.2 | 64.9 | 1.0 | 0 | 0 | 0 | 38/59 | 0/60 | 0/119 | 0/106 | - |
| I_rock | any_class | 656.4 | 656.4 | 0.277 | 1 | 0 | 0 | 59/59 | 50/59 | 0/119 | 6/178 | - |
| I_child | any_class | 776.4 | 304.9 | 0.324 | 1 | 0 | 0 | 23/23 | 59/59 | 62/119 | 0/181 | 2/68 |
| I_child | as_person | 214.1 | 109.8 | 0.319 | 1 | 0 | 0 | 23/23 | 5/59 | 1/119 | 0/181 | 0/68 |
| person_near | any_class | 645.5 | 647.2 | 0.146 | 1 | 0 | 0 | - | - | - | 21/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 670.4 | 672.1 | 0.146 | 1 | 0 | 0 | - | - | - | 21/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 725.1 | 726.8 | 0.153 | 1 | 0 | 0 | - | - | - | 15/129 | 7/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- I_box: 0-100: +0.15 / 0.18 (38)
- I_rock: 0-100: -0.02 / 0.13 (59); 100-200: -0.06 / 0.13 (50); 400-700: +0.43 / 0.43 (6)
- I_child: 0-100: +0.01 / 0.03 (23); 100-200: -0.01 / 0.14 (59); 200-400: -0.09 / 0.15 (62); 700+: +0.15 / 0.16 (2)
- person_near: 400-700: -0.35 / 0.55 (21)
- person_far: 400-700: -0.75 / 0.95 (21)
- tripod: 400-700: -0.13 / 0.17 (15); 700+: +0.11 / 0.11 (7)

**False alarms (conf>=0): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| I_box | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/106 | - |
| I_rock | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/178 | - |
| I_child | any_class | 214.1 | 109.8 | 0.319 | 1 | 0 | 0 | 23/23 | 5/59 | 1/119 | 0/181 | 0/68 |
| I_child | as_person | 214.1 | 109.8 | 0.319 | 1 | 0 | 0 | 23/23 | 5/59 | 1/119 | 0/181 | 0/68 |
| person_near | any_class | 428.6 | 430.3 | 0.267 | 0 | 0 | 0 | - | - | - | 4/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- I_box: 
- I_rock: 
- I_child: 0-100: +0.01 / 0.03 (23); 100-200: +0.03 / 0.03 (5); 200-400: -0.07 / 0.07 (1)
- person_near: 400-700: -0.35 / 0.35 (4)
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| I_box | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/106 | - |
| I_rock | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/178 | - |
| I_child | any_class | 101.4 | 103.1 | 1.0 | 0 | 0 | 0 | 23/23 | 1/59 | 0/119 | 0/181 | 0/68 |
| I_child | as_person | 101.4 | 103.1 | 1.0 | 0 | 0 | 0 | 23/23 | 1/59 | 0/119 | 0/181 | 0/68 |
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
- I_child: 0-100: +0.01 / 0.03 (23); 100-200: +0.02 / 0.02 (1)
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


