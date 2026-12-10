# Own evaluation: `runs/suite/f23__scenJ.csv`

Solution files, scorer and rule (sha256, first 16 hex): solution_v23/band_width.json 1c5fa650b2ae6c59, solution_v23/calibration.json 692be82c70270274, solution_v23/camera.py 4f907fcdf74a4f3e, solution_v23/confidence.py 8b5f30b9da56c3f0, solution_v23/cue_llr.json 88d624d0da25a90f, solution_v23/horizon_drift.json 4426fadb138b5aaa, solution_v23/osm_infra.json 238bfb20563cac16, solution_v23/osm_map.py d4a846d28245495f, solution_v23/params.py d2581e2b1e11df12, solution_v23/perception.py b600271f042b5550, solution_v23/pitch_row_model.json a9166598f5df8657, solution_v23/tracking.py 041a3a8793d6f28b, eval/own_eval.py f7c40c170839a3d4, sustained_rule legacy (window start), results b35d2a1fa66e7cc6

Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).

Labels `s_label_m`; 450 frames, 1.497 min, 0.714 km. Gate max(5 m, 3 %).

## conf>=0

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| J_pole | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/106 | - |
| J_mast (non-hazard) | any_class | None | None | - | - | - | - | 0/60 | 0/59 | 0/119 | 0/142 | - |
| J_beam | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| J_child | any_class | 126.4 | 128.1 | 1.0 | 0 | 0 | 0 | 11/11 | 16/59 | 0/119 | 0/179 | 0/82 |
| J_child | as_person | 126.4 | 128.1 | 1.0 | 0 | 0 | 0 | 11/11 | 16/59 | 0/119 | 0/179 | 0/82 |
| person_near | any_class | 802.0 | 803.6 | 1.0 | 0 | 0 | 0 | - | - | - | 176/176 | 61/274 |
| person_near | as_person | 468.9 | 470.6 | 0.949 | 0 | 0 | 0 | - | - | - | 37/176 | 0/274 |
| person_far | any_class | 946.3 | 948.0 | 1.0 | 0 | 0 | 0 | - | - | - | 161/161 | 147/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | 1165.7 | 1166.8 | 1.0 | 0 | 0 | 0 | - | - | - | 129/129 | 293/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- J_pole: 
- J_beam: 
- J_child: 0-100: +3.19 / 4.16 (11); 100-200: +2.15 / 4.16 (16)
- person_near: 400-700: -0.27 / 0.34 (176); 700+: -0.31 / 0.47 (61)
- person_far: 400-700: -0.65 / 0.75 (161); 700+: -0.93 / 1.02 (147)
- tripod: 400-700: +0.13 / 0.18 (129); 700+: -0.09 / 0.16 (293)

**False alarms (conf>=0): 0.6 s under false alarm (0.7 % of the ride).** Secondary: 1 episodes, 3 rows in 3 frames (0.7 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 3.

- c4@nothing: 3 frames, 84.0-84.4 s

## conf>=0.3

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| J_pole | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/106 | - |
| J_mast (non-hazard) | any_class | None | None | - | - | - | - | 0/60 | 0/59 | 0/119 | 0/142 | - |
| J_beam | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| J_child | any_class | 126.4 | 128.1 | 1.0 | 0 | 0 | 0 | 11/11 | 16/59 | 0/119 | 0/179 | 0/82 |
| J_child | as_person | 126.4 | 128.1 | 1.0 | 0 | 0 | 0 | 11/11 | 16/59 | 0/119 | 0/179 | 0/82 |
| person_near | any_class | 472.3 | 474.0 | 1.0 | 0 | 0 | 0 | - | - | - | 41/176 | 0/274 |
| person_near | as_person | 468.9 | 470.6 | 0.949 | 0 | 0 | 0 | - | - | - | 37/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- J_pole: 
- J_beam: 
- J_child: 0-100: +3.19 / 4.16 (11); 100-200: +2.15 / 4.16 (16)
- person_near: 400-700: -0.34 / 0.52 (41)
- person_far: 
- tripod: 

**False alarms (conf>=0.3): 0.6 s under false alarm (0.7 % of the ride).** Secondary: 1 episodes, 3 rows in 3 frames (0.7 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 3.

- c4@nothing: 3 frames, 84.0-84.4 s

## conf>=0.5

| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | cov 0-100 | cov 100-200 | cov 200-400 | cov 400-700 | cov 700+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| J_pole | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/119 | 0/106 | - |
| J_mast (non-hazard) | any_class | None | None | - | - | - | - | 0/60 | 0/59 | 0/119 | 0/142 | - |
| J_beam | any_class | None | None | - | - | - | - | 0/59 | 0/60 | 0/118 | 0/190 | - |
| J_child | any_class | 126.4 | 128.1 | 1.0 | 0 | 0 | 0 | 11/11 | 16/59 | 0/119 | 0/179 | 0/82 |
| J_child | as_person | 126.4 | 128.1 | 1.0 | 0 | 0 | 0 | 11/11 | 16/59 | 0/119 | 0/179 | 0/82 |
| person_near | any_class | 413.5 | None | 0.5 | 0 | 0 | 0 | - | - | - | 3/176 | 0/274 |
| person_near | as_person | 413.5 | None | 0.5 | 0 | 0 | 0 | - | - | - | 3/176 | 0/274 |
| person_far | any_class | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| person_far | as_person | None | None | - | - | - | - | - | - | - | 0/161 | 0/289 |
| tripod | any_class | None | None | - | - | - | - | - | - | - | 0/129 | 0/321 |
| turnout_2 (non-hazard) | any_class | None | None | - | - | - | - | - | - | 0/28 | 0/178 | 0/244 |
| turnout_1 (non-hazard) | any_class | None | None | - | - | - | - | - | 0/3 | 0/119 | 0/178 | 0/150 |

Range error (reported - label), median / p90 |err| (n):

- J_pole: 
- J_beam: 
- J_child: 0-100: +3.19 / 4.16 (11); 100-200: +2.15 / 4.16 (16)
- person_near: 400-700: -0.52 / 0.54 (3)
- person_far: 
- tripod: 

**False alarms (conf>=0.5): 0.6 s under false alarm (0.7 % of the ride).** Secondary: 1 episodes, 3 rows in 3 frames (0.7 % of frames); 0.67 / min, 95 % CI [0.0, 1.98] / min, [np.float64(0.0), np.float64(4.15)] / km. Person-class rows not on a person: 3.

- c4@nothing: 3 frames, 84.0-84.4 s

Confidence AUC, hazard rows vs other rows: 0.014 (n = 994 / 3).
