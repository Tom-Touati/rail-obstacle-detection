# Own evaluation: `runs/suite/f23__scenI__fog.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23/band_width.json 1c5fa650b2ae6c59, solution_v23/calibration.json 692be82c70270274, solution_v23/camera.py 4f907fcdf74a4f3e, solution_v23/confidence.py 8b5f30b9da56c3f0, solution_v23/cue_llr.json 88d624d0da25a90f, solution_v23/horizon_drift.json 4426fadb138b5aaa, solution_v23/osm_infra.json 238bfb20563cac16, solution_v23/osm_map.py d4a846d28245495f, solution_v23/params.py d2581e2b1e11df12, solution_v23/perception.py b600271f042b5550, solution_v23/pitch_row_model.json a9166598f5df8657, solution_v23/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 4dc1f99d82c4354e

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| I_box | any_class | 51.4 | 53.1 | 1.0 | 0 | 0 | 0 | 31/59 | 0/60 | 0/119 | 0/106 | - |
| I_rock | any_class | 171.4 | 173.1 | 1.0 | 0 | 0 | 0 | 59/59 | 43/59 | 0/119 | 0/178 | - |
| I_child | any_class | 776.4 | 293.1 | 0.153 | 2 | 0 | 0 | 7/23 | 6/59 | 55/119 | 0/181 | 1/68 |
| I_child | as_person | None | None | - | - | - | - | 0/23 | 0/59 | 0/119 | 0/181 | 0/68 |
| person_near | any_class | 633.7 | 635.4 | 0.993 | 0 | 0 | 0 | - | - | - | 136/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | 932.9 | 934.5 | 0.67 | 1 | 0 | 0 | - | - | - | 136/161 | 65/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1095.0 | 1096.6 | 0.742 | 1 | 0 | 0 | - | - | - | 128/129 | 142/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- I_box: 0-100: +0.10 / 0.18 (31)
- I_rock: 0-100: -0.02 / 0.13 (59); 100-200: -0.06 / 0.13 (43)
- I_child: 0-100: +0.01 / 0.02 (7); 100-200: -0.01 / 0.07 (6); 200-400: -0.09 / 0.15 (55); 700+: +0.16 / 0.16 (1)
- person_near: 400-700: -0.25 / 0.35 (136)
- person_far: 400-700: -0.65 / 0.75 (136); 700+: -0.94 / 1.09 (65)
- tripod: 400-700: +0.13 / 0.18 (128); 700+: -0.15 / 0.19 (142)

**False alarms (conf>=0): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| I_box | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/106 | - |
| I_rock | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/178 | - |
| I_child | any_class | None | None | - | - | - | - | 0/23 | 0/59 | 0/119 | 0/181 | 0/68 |
| I_child | as_person | None | None | - | - | - | - | 0/23 | 0/59 | 0/119 | 0/181 | 0/68 |
| person_near | any_class | 426.9 | 428.6 | 0.929 | 0 | 0 | 0 | - | - | - | 13/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1036.4 | 1038.1 | 0.067 | 2 | 0 | 0 | - | - | - | 0/129 | 22/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- I_box: 
- I_rock: 
- I_child: 
- person_near: 400-700: -0.51 / 0.55 (13)
- person_far: 
- tripod: 700+: -0.13 / 0.16 (22)

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| I_box | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/106 | - |
| I_rock | any_class | None | None | - | - | - | - | 0/59 | 0/59 | 0/119 | 0/178 | - |
| I_child | any_class | None | None | - | - | - | - | 0/23 | 0/59 | 0/119 | 0/181 | 0/68 |
| I_child | as_person | None | None | - | - | - | - | 0/23 | 0/59 | 0/119 | 0/181 | 0/68 |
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
- I_child: 
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


