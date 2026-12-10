# Own evaluation: `runs/suite/it_I3__scenC.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23c/band_width.json 1c5fa650b2ae6c59, solution_v23c/calibration.json 692be82c70270274, solution_v23c/camera.py b633831bdf1ae1fa, solution_v23c/confidence.py 8b5f30b9da56c3f0, solution_v23c/cue_llr.json 88d624d0da25a90f, solution_v23c/horizon_drift.json 4426fadb138b5aaa, solution_v23c/osm_infra.json 238bfb20563cac16, solution_v23c/osm_map.py d4a846d28245495f, solution_v23c/params.py 94b7b2fa448cab3f, solution_v23c/perception.py b600271f042b5550, solution_v23c/pitch_row_model.json a9166598f5df8657, solution_v23c/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results 7e36b0be19ff1cc9

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C_block | any_class | 536.4 | 536.4 | 1.0 | 0 | 0 | 0 | 59/59 | 60/60 | 119/119 | 106/106 | - |
| C_tripod | any_class | 736.4 | 736.4 | 1.0 | 0 | 0 | 0 | 46/46 | 60/60 | 119/119 | 193/193 | 32/32 |
| C_ground (non-hazard) | any_class | 636.4 | 636.4 | 1.0 | 0 | 0 | 0 | 60/60 | 59/59 | 119/119 | 166/166 | - |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | 416.8 | 418.5 | 0.625 | 0 | 0 | 0 | - | - | - | 5/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- C_block: 0-100: +0.01 / 0.03 (59); 100-200: -0.10 / 0.13 (60); 200-400: -0.10 / 0.21 (119); 400-700: +0.16 / 0.20 (106)
- C_tripod: 0-100: -0.10 / 0.11 (46); 100-200: -0.01 / 0.05 (60); 200-400: -0.04 / 0.13 (119); 400-700: +0.07 / 0.17 (193); 700+: -0.34 / 0.35 (32)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 80.8 s under false alarm (89.8 % of the ride).** Secondary: 1 episodes, 404 rows in 404 frames (89.8 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 0.

- r23@C_ground: 404 frames, 0.0-80.6 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/106 | - |
| C_tripod | any_class | None | None | - | - | - | - | 0/46 | 0/60 | 0/119 | 0/193 | 0/32 |
| C_ground (non-hazard) | any_class | None | None | - | - | - | - | 0/60 | 0/59 | 0/119 | 0/166 | - |
| person_near | any_class | 418.5 | 420.2 | 1.0 | 0 | 0 | 0 | - | - | - | 9/176 | 0/274 |
| person_near | as_person | 416.8 | 418.5 | 0.625 | 0 | 0 | 0 | - | - | - | 5/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- C_block: 
- C_tripod: 
- person_near: 400-700: -0.52 / 0.55 (9)
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C_block | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/106 | - |
| C_tripod | any_class | None | None | - | - | - | - | 0/46 | 0/60 | 0/119 | 0/193 | 0/32 |
| C_ground (non-hazard) | any_class | None | None | - | - | - | - | 0/60 | 0/59 | 0/119 | 0/166 | - |
| person_near | any_class | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_near | as_person | None | None | - | - | - | - | - | - | - | 0/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- C_block: 
- C_tripod: 
- person_near: 
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.0 s under false alarm (0.0 % of the ride).** Secondary: 0 episodes, 0 rows in 0 frames (0.0 % of frames); 0.0 / min, 95 % CI [0.0, 2.47] / min, [np.float64(0.0), np.float64(5.17)] / km. Person-class rows not on a person: 0.


Confidence AUC, hazard rows vs other rows: 0.734 (n = 1761 / 404).
