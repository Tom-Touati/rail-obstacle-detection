# v38h: error analysis (eval30, 2026-12-13 21:14 UTC)

Version key `v38h-ed4be7008e18-6cc4e22f-a7c5ae-f3f39b`; evaluation took 695 s wall (694 s playing, played now; 4 cores). The ride is DEVELOPMENT data (one ride, two workers in hi-vis). The external radar is SIMULATED; external pictures beyond about 510 m are downscaled. evaluate.py was not read or run.

Played 2026-12-13 21:14 UTC: 2 packages, 1248 pictures in 245 s (4.1 min) with 1 processes on 4 cores (load average 2.6 at the end: not shared).

Played 2026-12-13 21:26 UTC: 22 packages, 8636 pictures in 694 s (11.6 min) with 3 processes on 4 cores (load average 2.5 at the end: not shared).

## Findings, ranked

| # | severity | finding |
|---|---|---|
| B1 | blocker | external: 4 of 26 things are lost within 200 m (alarmed inside 200 m, then no alarm row for more than 1 s; must be 0): x_rg11_A box at 59 m (picture 87), x_rg11_A~n box at 52 m (picture 82), x_rg12_A bicycle at 91 m (picture 69), x_rg12_A~n bicycle at 69 m (picture 82) |
| M1 | major | ride: the far worker is classified from 385 m at 1x, 42 m later than the submitted v16 (427 m) |
| M2 | major | ride: 2 false-alarm events, 24.45 s per minute at 0.30 over the whole ride (nothing 0.0 s, switches 63.4 s, infrastructure 0.0 s) |
| M3 | major | external (radar): 1 of 9 objects never reach a lasting alarm; median distance 84 m |
| M4 | major | external (competing echo): 0.62 wrong 'person' events per minute |
| M5 | major | external (no radar): 2 of 9 objects never reach a lasting alarm; median distance 43 m |
| M6 | major | external (no radar): 4.45 false-alarm s per minute over 12.0 min (crossing 0.0, parallel 18.5, plain 1.61, switch 0.77) |
| M7 | major | external (no radar): 0.50 wrong 'person' events per minute |
| M8 | major | external: 10 of 26 things carry a wrong name at alarm level: x_rg60_B person {'object at switch': 66}, x_rg60_B~g person {'object at switch': 14}, x_rgs29_B person {'object at switch': 8}, x_rg11_A box {'object at switch': 1, 'object on switch': 20}, x_rg12_A wheelchair {'object at switch': 4}, x_rg12_A bicycle {'object at switch': 24}, x_rg13_A bicycle {'object at switch': 1, 'object on switch': 7}, x_rg14_A ladder {'object at switch': 16}, x_rg46_A person lying {'object at switch': 94, 'object on switch': 12}, x_rg57a_A gate {'person': 142} |
| M9 | major | external cleanliness: the row's id changes (count), on 2 of 26 things: x_rg11_A~n box 1, x_rg12_A~n bicycle 1 |
| M10 | major | external cleanliness: two or more rows on one thing in more than 5 pictures, on 6 of 26 things: x_rg57a_A~n gate 41, x_rg12_A bicycle 16, x_rg57a_A gate 10, x_rg05a_B person 6, x_rg05a_B~g person 6, x_rg11_A~n box 6 |
| M11 | major | 1 code lines mention a colour / clothing cue (section E lists them; check whether they are active in this version) |
| M12 | major | 1 code lines carry ride-specific places or tables (section E) |
| m1 | minor | ride: rows on no hazard for 63.4 s (24.4 s per minute) when every row counts |
| m2 | minor | ride: 89 rows nearer than the visible track (28 m), down to 0.2 m (pictures 575-591, 685-705, 727-777) |
| m3 | minor | ride: 115 rows beyond 1000 m, up to 1165.5 m (pictures 28-142) |
| m4 | minor | person_near: the class changes 2 times (settles 42 s after the first row, at 452 m): object->object at switch @311, object at switch->person @421 |
| m5 | minor | person_far: the class changes 2 times (settles 68 s after the first row, at 385 m): object->object at switch @373, object at switch->person @480 |
| m6 | minor | switch-2 echo: confidence falls while the train approaches, 2 drops of 0.1 or more; largest 0.53->0.4 over pictures 543-605 (at 137 m): 0.52->0.41 @398-488, 0.53->0.4 @543-605 |
| m7 | minor | 'sources' names the camera on 51 rows nearer than 28 m, below the picture's lower edge (pictures 727-777) |
| m8 | minor | row r1 (person_far) is carried for 249 pictures (529-777) after the radar's last measurement of that track, up to 55 s stale |
| m9 | minor | 3 constants say in their own comment that they were set with the ride, the workers or this line in view (section E) |

1 blocker, 12 major, 9 minor.

## A. The ride (development data)

Fixed false-alarm point: 0.30 s per minute in the scored segments (v29_s8r at 0.30). Lasting rule: 90 % of all later pictures and no miss run over 1 s. Distances in m.

| point | threshold | near worker classified | far worker classified | near detected | far detected |
|---|---|---|---|---|---|
| 0.5 x | 0.53 | 452 | 385 | 467 | 392 |
| 1.0 x | 0.52 | 452 | 385 | 469 | 392 |
| 2.0 x | 0.51 | 452 | 385 | 471 | 392 |
| at 0.30 | 0.30 | 452 | 385 | 783 | 926 |

Every labelled thing (lasting detection from, m; first picture at or above the level in brackets):

| thing | in view m | first row | any row | at 0.30 | at the 1x threshold | at 0.50 | first specific class | classes of its row (pictures) |
|---|---|---|---|---|---|---|---|---|
| person_near | 1017-40 | 802 | 802 (802) | 783 (784) | 469 (469) | 472 (494) | object at switch from 637 m | {'person': 357, 'object at switch': 110, 'object': 98} |
| person_far | 1017-40 | 946 | 946 (946) | 926 (926) | 392 (392) | 393 (492) | object at switch from 558 m | {'person': 298, 'object': 231, 'object at switch': 107} |
| tripod | 930-92 | 930 | 930 (930) | 930 (930) | 250 (250) | 250 (411) | tripod from 99 m | {'object': 556, 'tripod': 38} |

False alarms over all 778 pictures (2.59 min); events (same id again after more than 1 s = new event), seconds, per minute:

| rows counted | on nothing | at switches (echo or region) | infrastructure (motor cover, bridge) | all |
|---|---|---|---|---|
| confidence >= 0.3 | 0 ev, 0.0 s (0.0 ev, 0.0 s /min) | 2 ev, 63.4 s (0.77 ev, 24.45 s /min) | 0 ev, 0.0 s (0.0 ev, 0.0 s /min) | 2 ev, 63.4 s (0.77 ev, 24.45 s /min) |
| confidence >= 0.5 | 0 ev, 0.0 s (0.0 ev, 0.0 s /min) | 5 ev, 2.2 s (1.93 ev, 0.85 s /min) | 0 ev, 0.0 s (0.0 ev, 0.0 s /min) | 5 ev, 2.2 s (1.93 ev, 0.85 s /min) |
| all rows | 0 ev, 0.0 s (0.0 ev, 0.0 s /min) | 2 ev, 63.4 s (0.77 ev, 24.45 s /min) | 0 ev, 0.0 s (0.0 ev, 0.0 s /min) | 2 ev, 63.4 s (0.77 ev, 24.45 s /min) |

The events (rows on no hazard), most confident first:

| id | on | pictures | peak (picture) | range at peak | classes |
|---|---|---|---|---|---|
| r2 | switch-2 echo | 389-705 (317) | 0.525 (543) | 239 m | {'object at switch': 282, 'switch (nothing seen)': 35} |
| r4 | switch-1 echo | 531-591 (61) | 0.431 (591) | 0 m | {'object at switch': 34, 'switch (nothing seen)': 27} |

Switch echoes, switch regions, motor cover, bridge: class and confidence (min / median / max) by range:

| place | rows (alarm rows) | ids | 0-100 m | 100-200 m | 200-400 m | 400-700 m | 700+ m |
|---|---|---|---|---|---|---|---|
| switch-2 echo | 317 (317: {'object at switch': 282, 'switch (nothing seen)': 35}) | {'r2': 317} | 74: {'object at switch': 39, 'switch (nothing seen)': 35}; 0.401 / 0.408 / 0.488 | 65: {'object at switch': 65}; 0.401 / 0.402 / 0.411 | 145: {'object at switch': 145}; 0.405 / 0.443 / 0.525 | 33: {'object at switch': 33}; 0.44 / 0.485 / 0.52 | - |
| switch-1 echo | 61 (49: {'object at switch': 22, 'switch (nothing seen)': 27}) | {'r4': 61} | 61: {'object at switch': 34, 'switch (nothing seen)': 27}; 0.198 / 0.401 / 0.431 | - | - | - | - |
| motor cover | no row | |  |  |  |  |  |
| road bridge | no row | |  |  |  |  |  |
| switch region | no row | |  |  |  |  |  |

Rows on a real thing at the wrong distance (misplaced): 200 (188 at alarm level; classes {'object': 68, 'object at switch': 120}), ids {'r2': 200}, pictures 189-388.

## B. Cleanliness of the output

2529 rows; rows per picture {'0': 28, '1': 114, '2': 47, '3': 96, '4': 432, '5': 61} (max 5); classes {'object': 1121, 'person': 655, 'object at switch': 653, 'switch (nothing seen)': 62, 'tripod': 38}; sources {'radar': 1671, 'radar+camera': 858}.
Rows nearer than 28 m: 89 (89 at alarm level; ids {'r4': 17, 'r2': 21, 'r3': 51}). Rows beyond 1000 m: 115 (ids {'r0': 115}).
Sources: radar named without a live track 0; radar left out 0; camera named beyond 700 m 0; camera named under 28 m 51; ids in the file 5 (0 live 1-2 pictures).

| object | pictures with a row / in view | class changes (settle s) | confidence: jumps > 0.2, drops >= 0.1 (largest), pictures falling | range step vs odometer: sd, max m | id switches (ids) | duplicate pictures | gaps > 1 s / short | missing at the end |
|---|---|---|---|---|---|---|---|---|
| person_near | 565 / 565 | 2 (41.6) | 0, 0 (0.0), 3 | 0.004, -0.2 | 0 (r3) | 0 | 0 / 0 | 0 |
| person_far | 636 / 636 | 2 (67.6) | 0, 0 (0.0), 0 | 0.004, -0.2 | 0 (r1) | 0 | 0 / 0 | 0 |
| tripod | 594 / 594 | 1 (111.2) | 0, 0 (0.0), 0 | 0.004, -0.2 | 0 (r0) | 0 | 0 / 0 | 0 |
| switch-2 echo | 317 / 317 | 1 (56.4) | 0, 2 (0.13), 0 | 0.004, -0.18 | 0 (r2) | 0 | 0 / 0 | 0 |
| switch-1 echo | 61 / 61 | 1 (6.8) | 0, 0 (0.0), 0 | 0.004, -0.07 | 0 (r4) | 0 | 0 / 0 | 0 |

Defects, one per line (picture numbers of the ride unless a package is named):

- [blocker] external: 4 of 26 things are lost within 200 m (alarmed inside 200 m, then no alarm row for more than 1 s; must be 0): x_rg11_A box at 59 m (picture 87), x_rg11_A~n box at 52 m (picture 82), x_rg12_A bicycle at 91 m (picture 69), x_rg12_A~n bicycle at 69 m (picture 82)
- [major] 1 code lines carry ride-specific places or tables (section E)
- [major] 1 code lines mention a colour / clothing cue (section E lists them; check whether they are active in this version)
- [major] external cleanliness: the row's id changes (count), on 2 of 26 things: x_rg11_A~n box 1, x_rg12_A~n bicycle 1
- [major] external cleanliness: two or more rows on one thing in more than 5 pictures, on 6 of 26 things: x_rg57a_A~n gate 41, x_rg12_A bicycle 16, x_rg57a_A gate 10, x_rg05a_B person 6, x_rg05a_B~g person 6, x_rg11_A~n box 6
- [major] external: 10 of 26 things carry a wrong name at alarm level: x_rg60_B person {'object at switch': 66}, x_rg60_B~g person {'object at switch': 14}, x_rgs29_B person {'object at switch': 8}, x_rg11_A box {'object at switch': 1, 'object on switch': 20}, x_rg12_A wheelchair {'object at switch': 4}, x_rg12_A bicycle {'object at switch': 24}, x_rg13_A bicycle {'object at switch': 1, 'object on switch': 7}, x_rg14_A ladder {'object at switch': 16}, x_rg46_A person lying {'object at switch': 94, 'object on switch': 12}, x_rg57a_A gate {'person': 142}
- [minor] 'sources' names the camera on 51 rows nearer than 28 m, below the picture's lower edge (pictures 727-777)
- [minor] 3 constants say in their own comment that they were set with the ride, the workers or this line in view (section E)
- [minor] person_far: the class changes 2 times (settles 68 s after the first row, at 385 m): object->object at switch @373, object at switch->person @480
- [minor] person_near: the class changes 2 times (settles 42 s after the first row, at 452 m): object->object at switch @311, object at switch->person @421
- [minor] row r1 (person_far) is carried for 249 pictures (529-777) after the radar's last measurement of that track, up to 55 s stale
- [minor] switch-2 echo: confidence falls while the train approaches, 2 drops of 0.1 or more; largest 0.53->0.4 over pictures 543-605 (at 137 m): 0.52->0.41 @398-488, 0.53->0.4 @543-605

## C. Several objects

- The two workers (25 m apart) have separate rows in 502 of 502 pictures (213-714: from the first row of the later worker to 40 m).
- Workers and tripod all three separate: 502 of 502 pictures (213-714).
- While the switch-2 echo (51 m in front of the near worker) has a row, both workers keep their own rows in 317 of 317 pictures.
- Ids used on more than one thing: none. 'person' on something that is no person: none. Infrastructure class on a real thing: none. Alarm rows on a real thing at the wrong distance: 188 (201-388).

## D. External transfer (DEV subset, fixed)

Read at the version's own 1x threshold of the ride (0.52). 25 packages. Distances in metres of our lens; lasting rule as on the ride; a thing counts from 40 m outwards.

| radar | persons: detected n/N, median m | persons: classified n/N, median m | objects: detected n/N, median m | objects: named with their class n/N | wrong names (things) | lost within 200 m | switch / infrastructure on a real thing |
|---|---|---|---|---|---|---|---|
| radar | 4/4, 694 | 4/4, 680 | 8/9, 84 | 6/9 | 9 | 2 | 0 |
| competing echo | 2/2, 723 | 2/2, 615 | - | - | 1 | 0 | 0 |
| no radar | 2/2, 209 | 2/2, 206 | 7/9, 43 | 6/9 | 0 | 2 | 0 |

False alarms per minute by zone (events, seconds; wrong 'person' events):

| radar | crossing | parallel | plain | switch | unlabelled | all |
|---|---|---|---|---|---|---|
| radar | 0.3 min: 0.0 ev, 0.0 s; wp 0.0 | 3.1 min: 0.0 ev, 0.0 s; wp 0.0 | 5.4 min: 0.19 ev, 1.07 s; wp 0.19 | 5.5 min: 0.73 ev, 0.8 s; wp 0.18 | 1.2 min: 0.0 ev, 0.0 s; wp 0.0 | 15.4 min: 0.32 ev, 0.66 s; wp 0.13 |
| competing echo | - | 1.7 min: 0.0 ev, 0.0 s; wp 1.2 | 1.6 min: 0.0 ev, 0.0 s; wp 0.0 | - | - | 3.2 min: 0.0 ev, 0.0 s; wp 0.62 |
| no radar | 0.3 min: 0.0 ev, 0.0 s; wp 0.0 | 2.3 min: 2.59 ev, 18.5 s; wp 2.59 | 3.8 min: 0.26 ev, 1.61 s; wp 0.0 | 5.5 min: 0.18 ev, 0.77 s; wp 0.0 | - | 12.0 min: 0.67 ev, 4.45 s; wp 0.5 |

Per thing (cleanliness of its rows: class changes, confidence jumps over 0.2, largest confidence drop, id switches, pictures with two rows on it):

| package | thing | pixels | in view m | detected from (first alarm) | first row | classified from (first named) | names at alarm (pictures) | lost < 200 m | class changes, jumps, largest drop, id switches, duplicates |
|---|---|---|---|---|---|---|---|---|---|
| x_rg05a_A | person | real | 447-49 | 419 (419) | 431 | 414 (414) | {'person': 213, 'object': 3} |  | 1, 0, 0.0, 0, 0 |
| x_rg05a_A~n | person | real | 447-49 | 177 (177) | 182 | 173 (173) | {'person': 73, 'object': 2} |  | 1, 0, 0.0, 0, 1 |
| x_rg05a_B | person | simulated | 898-99 | 696 (696) | 799 | 682 (682) | {'person': 340, 'object': 8} |  | 1, 0, 0.0, 0, 6 |
| x_rg05a_B~g | person | simulated | 898-99 | 726 (726) | 799 | 534 (534) | {'person': 254, 'object': 112} |  | 1, 0, 0.0, 0, 6 |
| x_rg60_B | person | simulated | 898-42 | 795 (795) | 802 | 682 (682) | {'person': 373, 'object at switch': 66} |  | 1, 0, 0.0, 0, 0 |
| x_rg60_B~g | person | simulated | 898-42 | 720 (720) | 802 | 696 (696) | {'person': 381, 'object at switch': 14} |  | 1, 0, 0.0, 0, 0 |
| x_rg60_B~n | person | simulated | 898-42 | 241 (241) | 254 | 238 (238) | {'person': 115, 'object': 2} |  | 1, 0, 0.0, 0, 0 |
| x_rgs29_B | person | simulated | 898-291 | 692 (692) | 790 | 678 (678) | {'person': 226, 'object at switch': 8} |  | 1, 0, 0.0, 0, 0 |
| x_rg11_A | branch | real | 151-41 | never (never) | 144 | never (never) | {} |  | 1, 0, 0.0, 0, 0 |
| x_rg11_A | box | real | 209-41 | 53 (99) | 194 | never (never) | {'object on switch': 20, 'object at switch': 1} | at 59 m | 1, 0, 0.0, 0, 5 |
| x_rg11_A~n | branch | real | 151-41 | never (never) | never | never (never) | {} |  | 0, 0, 0.0, 0, 0 |
| x_rg11_A~n | box | real | 209-41 | 44 (86) | 103 | never (never) | {'object': 10} | at 52 m | 0, 0, 0.18, 1, 6 |
| x_rg12_A | wheelchair | real | 126-40 | 95 (95) | 112 | 88 (88) | {'wheelchair': 29, 'object at switch': 4} |  | 1, 0, 0.0, 0, 0 |
| x_rg12_A | bicycle | real | 209-41 | 84 (150) | 194 | 84 (84) | {'bicycle': 26, 'object at switch': 24} | at 91 m | 1, 0, 0.0, 0, 16 |
| x_rg12_A~n | wheelchair | real | 126-40 | 43 (43) | 43 | 43 (43) | {'wheelchair': 3} |  | 0, 0, 0.0, 0, 0 |
| x_rg12_A~n | bicycle | real | 209-41 | 41 (82) | 89 | 41 (79) | {'object': 2, 'bicycle': 2} | at 69 m | 1, 0, 0.0, 1, 0 |
| x_rg13_A | bicycle | real | 210-41 | 67 (67) | 201 | 53 (53) | {'bicycle': 8, 'object on switch': 7, 'object at switch': 1} |  | 2, 0, 0.0, 0, 0 |
| x_rg13_A~n | bicycle | real | 210-41 | 50 (50) | 69 | 50 (50) | {'bicycle': 6} |  | 1, 0, 0.0, 0, 5 |
| x_rg14_A | ladder | real | 228-40 | 66 (66) | 136 | never (never) | {'object at switch': 16} |  | 0, 0, 0.0, 0, 0 |
| x_rg14_A~n | ladder | real | 228-40 | never (never) | 52 | never (never) | {} |  | 0, 0, 0.0, 0, 0 |
| x_rg46_A | person lying | real | 386-40 | 233 (284) | 295 | 54 (54) | {'object at switch': 94, 'object on switch': 12, 'person': 9} |  | 2, 0, 0.13, 0, 0 |
| x_rg46_A~n | person lying | real | 386-40 | 42 (42) | 80 | 42 (42) | {'person': 2} |  | 1, 0, 0.0, 0, 0 |
| x_rg48_A | person lying | real | 489-42 | 389 (389) | 403 | 368 (368) | {'person': 191, 'object': 12} |  | 1, 0, 0.0, 0, 0 |
| x_rg48_A~n | person lying | real | 489-42 | 73 (73) | 88 | 69 (69) | {'person': 17, 'object': 2} |  | 1, 0, 0.0, 0, 0 |
| x_rg57a_A | gate | real | 2036-41 | 574 (622) | 641 | 41 (41) | {'object': 181, 'person': 142, 'gate': 1} |  | 2, 0, 0.14, 0, 10 |
| x_rg57a_A~n | gate | real | 2036-41 | 110 (110) | 110 | 110 (110) | {'gate': 41} |  | 0, 0, 0.0, 0, 41 |

'Lost within 200 m' here = inside 200 m, after the thing's first alarm picture there, no alarm row on it for more than 1 s (down to 40 m). quickx.py counts from the lasting distance, where by the lasting rule no such run can exist, so its figure is always 0.

## E. Rule checks

Prepared files the version loads (from the variant's file list and switches):

| file | bytes | samples from | note |
|---|---|---|---|
| eval/harness/out/step16/store_v3.npz | 1637947 | rg05a, rg05c, rg11, rg12, rg13, rg14, rg46, rg48, rg54, rg55, rg57a, rg60, rgs29 |  |
| eval/harness/out/step18/llr18_v3.json | 804 | {"note": "variants/dino18.py install: evidence term of a confirmed track, LLR = w . (mean Z capped at 15, ln pictures seen capped at 100, k-NN share for a thing |  |
| eval/harness/out/step18/store18_v3.npz | 2289699 | rg05a, rg05c, rg11, rg12, rg13, rg14, rg46, rg48, rg54, rg55, rg57a, rg60, rgs29 |  |
| eval/harness/out/step39/namemap_levels.json | 3434 | {} |  |
| solution_v26/anchor.json | 205 | {"source": "ride frames 0-449 every 10th, label-free, railaxis.calibrate_anchor"} | its own description names the ride |
| solution_v26/band_width.json | 430 | {} |  |
| solution_v26/blob_llr.json | 532 | {"source": "DEV only, B6R, eval/v26b_fit.py; step 0 (no blob) is reported but never used as evidence against an object"} |  |
| solution_v26/calibration.json | 9473 | {"description": "Forward camera calibration for this ride (tools/calib/README.md). Pinhole, no distortion model. Ground plane = plane of the rail tops. For a ra | its own description names the ride |
| solution_v26/cue_llr.json | 4786 | {"source": "eval/fit_cue_llr.py: H0 original frames 0-449 random ranges (labelled objects +-30 m excluded); H1 eval/synth/fit pastes (near-person cut-outs). shr |  |
| solution_v26/far25.json | 495 | {"source": "eval/v25_make_table.py, FAR set DEV half only (eval/out/v25_amendments.md A1)"} |  |
| solution_v26/horizon_drift.json | 226 | {} |  |
| solution_v26/osm_infra.json | 1756 | {"source": "OpenStreetMap (ODbL), Overpass query of the ride bounding box, 2026-12-08"} | its own description names the ride |
| solution_v26/pitch_row_model.json | 429 | {"n": 832} |  |

Causality: a separate run of the first 470 ride pictures gives the same rows as the full run in 470 of 470 pictures.

Switches of the variant: `{"name": "v38h", "all30": {"DOWN": 0.12, "name": true, "txt": true, "NAVG": 5, "dino_store": "out/step18/store18_v3.npz", "dino_table": "out/step18/llr18_v3.json", "dino_spec": "any:c2-8+b2-8@5", "hold": true, "merge": true, "decide": true, "FAR_T": 0.025, "FAR_Z": 400.0, "moving": true, "OWN_KEEP": 0.2, "K_HOLD": 2.0, "dbody": true, "wide": true, "did_fix": true, "look": true, "LOOK_SHARE": 0.3, "GC_VOTES": 6, "dfoot": "person", "swname": true, "sw_safe": true, "span_shape": true, "BACK_N": 25, "nmap": "swap", "echo_first": true, "R_AT": -1.4, "R_STEP": 0.25, "R_CAP": -0.4, "swword": true, "onsw": true, "ONSW_Q": "dino", "stab": true, "foot": "soft"}, "masks": "own", "track": true, "env": {"V26_BLOB": "1", "V26_ALONE": "1", "V26_RADAR": "0", "V25_CROP": "1", "D16_MODEL": "v3"}, "forks": false, "n9": false, "naming": null, "conf7": null, "branch": false, "option_a": null, "veto": null, "crossing": false, "far_hold": 0.0, "vest9": null, "far_excl": false, "mask_lag": 0, "far_prev": false, "person9": null, "folder": "solution_v26"}`

Code lines that mention a colour or clothing cue: 1
- `eval/harness/variants/words8.py:2: PERSON = ['a person', 'a railway worker in a high-visibility vest', 'people standing on a railway track', 'a person lying on a railway track', 'a child']`

Code lines with ride-specific places or tables: 1
- `solution_v26/osm_map.py:12: def __init__(self, path=os.path.join(HERE, 'osm_infra.json')):`

Constants whose own comment names the ride, the workers or this line: 3
- `eval/harness/variants/dino18.py:177: DEFAULT = 'any:c2-8+b2-8@5'            # step 16's term first, then the before-only term at its own level 5: on DEV the false tracks of the ride stay at 0 (RESULTS.md 18.2)`
- `eval/harness/variants/dino18.py:178: SENSITIVE = 'any:c2-8+b2-8'            # both at Z 3: more of everything (tripod from 103 m, 2.7 false tracks per minute on the ride): only behind a second stage`
- `solution_v26/params.py:66: DRIFT_DEADBAND_PX = 6.0                         # corrections smaller than this are not applied (clean ride: |change| <= 2.5)`

All module-level numbers of the version's code files, with the comment that says where each was set (first 120; all in eval30.json): 139
- `eval/harness/segmenters.py:12: MODEL = 'facebook/mask2former-swin-large-mapillary-vistas-semantic'`
- `eval/harness/segmenters.py:13: RAIL = 12`
- `eval/harness/segmenters.py:14: CFGS = {'band': dict(above=163, cols=None), 'narrow': dict(above=163, cols=768)}`
- `eval/harness/variants/all30.py:165: DEF = dict(R_AT=-1.8, R_STEP=0.15, R_CAP=-1.2, R_STALE=0.01, R_GONE=0.05, CAM_PRIOR=-2.0, E_SEG=0.5, E_PERSON=0.7, E_FAR=0.5, E_HOLE=0.4, E_HOLE_T=0.2, E_DINO=0.3, E_NEG=-0.12, S_NEG=15.0,`
- `eval/harness/variants/dino16.py:30: MODEL = os.environ.get('D16_MODEL', 'v2')                              # v2 = facebook/dinov2-small (patch 14); v3 = facebook/dinov3-vits16-pretrain-lvd1689m (patch 16, 4 register tokens; Meta's DINOv3 licence, loaded from a local folder D16_V3)`
- `eval/harness/variants/dino16.py:31: P, RES, S_MIN, HALF_M = (14, 42.0, 6.0, 2.5) if MODEL == 'v2' else (16, 48.0, 6.0, 2.5)          # both: a patch is 1 / 3 m, the strip 15 patches wide`
- `eval/harness/variants/dino16.py:32: NC = int(2 * HALF_M * RES) // P; PM = P / RES`
- `eval/harness/variants/dino16.py:33: BUF_N, BUF_M, BUF_MIN, SIG0 = int(os.environ.get('D16_BUF', '100')), 0.5, 8, float(os.environ.get('D16_SIG0', '0.02'))`
- `eval/harness/variants/dino16.py:34: ZT = float(os.environ.get('D16_ZT', '3.0')); MIN_PATCH = int(os.environ.get('D16_MINP', '2')); CLEAR_M = float(os.environ.get('D16_CLEAR', '1.7'))`
- `eval/harness/variants/dino16.py:35: TOL_M, TOL_R, LAT_M = 3.0, 0.15, 1.0`
- `eval/harness/variants/dino16.py:36: HITS, WIN, STAND, MISS = int(os.environ.get('D16_HITS', '6')), int(os.environ.get('D16_WIN', '8')), 10, 2`
- `eval/harness/variants/dino16.py:37: AVG = int(os.environ.get('D16_AVG', '5'))                              # pictures averaged on their place of the line before the level is applied`
- `eval/harness/variants/dino16.py:38: MOVE = float(os.environ.get('D16_MOVE', '1.0'))                      # the train must have moved MOVE x the place tolerance`
- `eval/harness/variants/dino16.py:39: RING, RED, MIN_AX = 1.15, (0, 0, 255), 9`
- `eval/harness/variants/dino16.py:40: FOOT = float(os.environ.get('D16_FOOT', '0.75' if MODEL == 'v2' else '1.2'))`
- `eval/harness/variants/dino16.py:189: KCLS = ['person', 'bicycle', 'wheelchair', 'box', 'ladder', 'branch', 'gate', 'track furniture', 'clear track']; K_NN = 10`
- `eval/harness/variants/dino18.py:33: MEM_K, MEM_STEP, MEM_DEPTH, MEM_MIN = int(os.environ.get('D18_MEMK', '24')), float(os.environ.get('D18_MEMSTEP', '1.0')), float(os.environ.get('D18_MEMDEPTH', '500')), 3`
- `eval/harness/variants/dino18.py:177: DEFAULT = 'any:c2-8+b2-8@5'            # step 16's term first, then the before-only term at its own level 5: on DEV the false tracks of the ride stay at 0 (RESULTS.md 18.2)`
- `eval/harness/variants/dino18.py:178: SENSITIVE = 'any:c2-8+b2-8'            # both at Z 3: more of everything (tripod from 103 m, 2.7 false tracks per minute on the ride): only behind a second stage`
- `eval/harness/variants/highlight.py:24: MIN_AX, RED, DIM, BLUR = 9, (0, 0, 255), 0.55, 4.0`
- `eval/harness/variants/nmap39.py:19: ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)`
- `eval/harness/variants/region.py:20: BAND_W, H_NOM = 1.70, 1.8`
- `eval/harness/variants/region.py:21: ONE = (0.7, 1.3)`
- `eval/harness/variants/track.py:14: ROWS, Q, GATE2, COAST, HOLD = 4.0, 0.02, 9.0, 15, 2`
- `solution_v26/align25.py:16: ROW_MAX = 80             # features down to this many rows under the horizon (ground beyond about 130 m): near ballast aliases`
- `solution_v26/align25.py:17: LK = dict(winSize=(21, 21), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))`
- `solution_v26/align25.py:18: FB_MAX_PX = 0.5          # forward-backward tracking check`
- `solution_v26/align25.py:19: MIN_PTS = 25`
- `solution_v26/camera.py:26: RAIL, PERSON, BICYCLIST, MOTORCYCLIST, OTHER_RIDER = 12, 19, 20, 21, 22`
- `solution_v26/camera.py:27: BRIDGE = 16`
- `solution_v26/camera.py:28: ANIMAL = 1`
- `solution_v26/camera.py:29: VEHICLES = (52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62)`
- `solution_v26/camera.py:32: BACKGROUND = {2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 23, 24, 25, 26, 27, 28, 29, 30, 31, 36, 41, 43,`
- `solution_v26/camera.py:37: MODEL = 'facebook/mask2former-swin-large-mapillary-vistas-semantic'`
- `solution_v26/confidence.py:28: TIERS = [0.0, 10.0, 13.0, 16.0, 20.0, 25.0, 30.0, 45.0]`
- `solution_v26/confidence.py:29: ZERO_TABLE = {'tiers': TIERS, 'kappa': 0.5, 'joint': {}, 'width': {}}`
- `solution_v26/confidence.py:30: LLR_FRAME_CAP = 2.0`
- `solution_v26/crop25.py:17: CROP, STACK = os.environ.get('V25_CROP', '0') == '1', os.environ.get('V25_STACK', '0') == '1'`
- `solution_v26/crop25.py:18: N, SC, FX, FY = 96, 4, 48, 70                     # crop in source px, upsampling, foot point in the crop`
- `solution_v26/crop25.py:19: Z_MIN, Z_MAX, MAX_TRACKS = 200.0, 700.0, 4`
- `solution_v26/crop25.py:22: H3 = lambda M: np.vstack([M, [0, 0, 1]])`
- `solution_v26/params.py:17: FRAME_LATENCY_MS = 175                          # frames match the INS 150-200 ms before time_ms`
- `solution_v26/params.py:18: IMG_W, IMG_H = 1280, 720`
- `solution_v26/params.py:19: RAIL_BAND_W = 1.70                              # m: width of the "rail track" mask band (gauge 1.435 + heads + margin)`
- `solution_v26/params.py:22: RADAR_CLOCK_OFFSET_MS = 0                       # residual minimum between -170 and -10 ms`
- `solution_v26/params.py:23: CONFIRM_N = 3                                   # measured reports before a track is an object (M-of-N, literature a/c)`
- `solution_v26/params.py:24: STILL_SD_MAX_M = 1.5                            # sd of range+odometer allowed for a still object (observed 0.26-0.40 m)`
- `solution_v26/params.py:25: STALE_AFTER_S = 2.5                             # ~3 missed reports at 0.8 s`
- `solution_v26/params.py:26: STALE_DROP_S = 60.0                             # forget a stale track after this long without measurement`
- `solution_v26/params.py:27: DROP_BEHIND_M = 2.0                             # drop an object once it is this far behind the antenna`
- `solution_v26/params.py:30: PRIOR_LOGODDS = -2.0                            # p = 0.12 before any evidence`
- `solution_v26/params.py:31: RADAR_LLR_PER_MEAS = 0.35                       # per measured, still-consistent report`
- `solution_v26/params.py:32: RADAR_LLR_CAP = 1.0                             # radar alone tops out at p ~ 0.27 above the prior... see DECISIONS`
- `solution_v26/params.py:33: STALE_DECAY_PER_S = 0.01                        # log-odds lost per second while stale`
- `solution_v26/params.py:34: CAM_LOGODDS_MIN, CAM_LOGODDS_MAX = -4.0, 5.0    # clamp of the accumulated camera evidence`
- `solution_v26/params.py:35: CAM_FORGET = 0.97                               # per-frame forgetting of camera evidence (memory ~ 33 frames = 6.6 s)`
- `solution_v26/params.py:36: INFRA_GATE_M = 8.0                              # radar object within this (or 3 % of range) of a mapped structure`
- `solution_v26/params.py:37: INFRA_LLR = 1.0                                 # log-odds removed for a radar object explained by the map`
- `solution_v26/params.py:38: KAPPA_SCALE = 1.0                               # multiplies the cue table's kappa (sensitivity only)`
- `solution_v26/params.py:39: REPORT_MIN_P = 0.15                             # rows below this confidence are not reported`
- `solution_v26/params.py:40: PERSON_MIN_P = 0.3                              # class 'person' only on rows at least this confident`
- `solution_v26/params.py:41: RADAR_FLOOR_P = 0.16                            # floor for a radar-confirmed object while the radar still measures it`
- `solution_v26/params.py:44: PERSON_H_M = 1.7`
- `solution_v26/params.py:45: MIN_PERSON_PX_FOR_ID = 14                       # person height (px) from which the person label is trusted`
- `solution_v26/params.py:46: CORRIDOR_HALF_M = 1.6                           # objects within +-1.6 m of the track centre (gauge/2 + margin)`
- `solution_v26/params.py:47: HORIZON_SD_PX = _CAL['vanishing_point_px']['frame_to_frame_sd_px'][0]   # 3.7 px per-frame horizon jitter`
- `solution_v26/params.py:48: GRADE_TOL_PX = 2.0                              # residual grade effect after the pitch model (sd ~2.4-2.9 px, absorbed with the jitter term)`
- `solution_v26/params.py:50: UNMATCHED_COST = 1.5                            # assignment: cost of leaving a radar object without a blob`
- `solution_v26/params.py:56: LATCH_P = 1.01                                  # latch OFF in v16 (v16L experiment used 0.9: it also locks in false confirmations, DECISIONS #40)`
- `solution_v26/params.py:57: LATCH_HOLD_P = 0.5`
- `solution_v26/params.py:64: DRIFT_WINDOW = 100                              # valid frames in the rolling median (~20 s)`
- `solution_v26/params.py:65: DRIFT_MIN_N = 30                                # valid frames before any correction`
- `solution_v26/params.py:66: DRIFT_DEADBAND_PX = 6.0                         # corrections smaller than this are not applied (clean ride: |change| <= 2.5)`
- `solution_v26/params.py:67: DRIFT_GATE_PX = 40.0                            # single-frame estimates farther than this from the reference are ignored`
- `solution_v26/params.py:68: DRIFT_BUSY_M = (20.0, 170.0)                    # skip frames with a radar object in this range (it widens the band)`
- `solution_v26/perception.py:27: BLOB = os.environ.get('V26_BLOB', '0') == '1'            # v26: missing rail as evidence for a radar object`
- `solution_v26/perception.py:28: BLOB_ALONE = BLOB and os.environ.get('V26_ALONE', '1') == '1'      # v26: a steady blob without radar is an object of its own`
- `solution_v26/perception.py:29: BLOB_RADAR = BLOB and os.environ.get('V26_RADAR', '0') == '1'      # v26: blob evidence for radar objects (off in v26b)`
- `solution_v26/railaxis.py:12: K_HUBER = 1.5            # Huber knee in units of the robust scale`
- `solution_v26/railaxis.py:13: SCALE_MIN_PX = 1.5       # lower bound of the robust residual scale (mask edge jitter)`
- `solution_v26/railaxis.py:14: N_PRIOR = 20.0           # ridge weight (observations per coefficient) towards the previous frame's coefficients`
- `solution_v26/railaxis.py:15: N_PRIOR_FIRST = 2.0`
- `solution_v26/railaxis.py:16: MIN_OBS = 60             # edge observations needed to update the model`
- `solution_v26/railaxis.py:17: D_MIN = 8                # rows closer to the horizon than this are not used`
- `solution_v26/railaxis.py:18: HOLE_RUN_M = 0.2         # a row is a hole row if the expected band has a not-seen stretch at least this wide (m, and >= 4 px)`
- `solution_v26/railaxis.py:19: MIN_ROWS = 3             # a blob needs this many hole rows`
- `solution_v26/railaxis.py:20: GAP_ROWS = 1             # hole rows closer than this many rows are one blob`
- `solution_v26/railaxis.py:21: MIN_BAND_PX = 6.0        # rows whose expected band is narrower are not judged`
- `solution_v26/railaxis.py:22: REACH_FRAC = 0.5         # reach limit: the top-most row where this share of the band is seen`
- `solution_v26/railaxis.py:30: MAX_STEP_M = 0.10        # F1: largest lateral move of the model per frame at 20 / 50 / 100 m`
- `solution_v26/railaxis.py:31: PAIR_OK = (0.85, 1.15)   # F2: run width / expected width of a trusted pair`
- `solution_v26/railaxis.py:32: PAIR_W_BAD = 0.2         # F2: weight of the edges of a row that is not a trusted pair`
- `solution_v26/railaxis.py:33: EDGE_GATE = 0.35         # F2: such an edge only votes if within this many widths of the carried line`
- `solution_v26/railaxis.py:34: KAPPA_MAX = 1.0 / 300.0  # F3: m^-1`
- `solution_v26/railaxis.py:35: REF_Z = (20.0, 50.0, 100.0)`
- `solution_v26/railaxis.py:216: W_EDGE, W_COV = 1.0, 1.0`
- `solution_v26/railaxis.py:217: W_DK = 30.0              # penalty of 1/500 m^-1 of curvature change = W_DK score points (score = 100 x mean rows)`
- `solution_v26/railaxis.py:218: W_DK1 = 30.0             # penalty weight of |k1 - k0| (the far segment may bend; post-hoc split from W_DK, amendment 2d)`
- `solution_v26/railaxis.py:219: W_INS_FRAC = 0.5         # INS curvature prior weight relative to W_DK`
- `solution_v26/railaxis.py:220: MAX_DK = 1.0 / 60000.0   # carried k0 may change by this much per frame`
- `solution_v26/railaxis.py:221: Z_BREAK = 60.0`
- `solution_v26/railaxis.py:222: K_MAX = 1.0 / 200.0`
- `solution_v26/railaxis.py:223: N_K = 161`
- `solution_v26/railaxis.py:224: Z_FAR = 200.0`
- `solution_v26/railaxis.py:225: Z_JUDGE = 110.0          # blobs are judged out to this range only (the coordinator's prototype: first 110 m)`
- `solution_v26/railaxis.py:226: SUPPORT_WIN = 15`
- `solution_v26/railaxis.py:227: SUPPORT_MIN = 0.5`
- `solution_v26/railblob.py:21: RATE = 1.0 / 100000.0    # near curvature may change by this much per metre travelled`
- `solution_v26/railblob.py:22: GAIN = 5.0               # a second, far curvature needs this many score points (100 x share of rows)`
- `solution_v26/railblob.py:23: W_DK = 30.0              # penalty points for a curvature change of 1/500 per m`
- `solution_v26/railblob.py:24: PEN_CAP = 15.0           # B3: the penalty for a curvature change never exceeds this many points (a tight curve is allowed if the rail shows it very clearly)`
- `solution_v26/railblob.py:25: DK_DS = 1.0 / 30000.0    # beyond the last rail seen, the curvature can change by this much per metre (60 m transition into a 500 m curve)`
- `solution_v26/railblob.py:26: Z_NEAR = 60.0            # rows nearer than this fit the near curvature`
- `solution_v26/railblob.py:27: BREAKS = (40.0, 70.0, 100.0)`
- `solution_v26/railblob.py:28: FAR_GAIN = 0.3           # share of an accepted far curvature that enters the map per frame`
- `solution_v26/railblob.py:29: Z_CAP = 200.0            # nothing is judged beyond this`
- `solution_v26/railblob.py:30: Z_FIT = 200.0            # rows out to here take part in the fit`
- `solution_v26/railblob.py:31: HOLD_M = 0.05            # v26b: below this travel since the last frame the train stands`
- `solution_v26/railblob.py:32: CELL = 5.0               # m, cell of the curvature map`
- `solution_v26/railblob.py:33: PLAUS = 3.0              # curvatures within this many points of the chosen one are still plausible`

Code files read: eval/harness/segmenters.py, eval/harness/variants/all30.py, eval/harness/variants/base.py, eval/harness/variants/compose.py, eval/harness/variants/dino16.py, eval/harness/variants/dino18.py, eval/harness/variants/dtxt30.py, eval/harness/variants/highlight.py, eval/harness/variants/nmap39.py, eval/harness/variants/region.py, eval/harness/variants/span38.py, eval/harness/variants/track.py, eval/harness/variants/v29.py, eval/harness/variants/v38e.py, eval/harness/variants/v38f.py, eval/harness/variants/v38h.py, eval/harness/variants/v38s.py, eval/harness/variants/words8.py, solution_v26/align25.py, solution_v26/camera.py, solution_v26/confidence.py, solution_v26/crop25.py, solution_v26/osm_map.py, solution_v26/params.py, solution_v26/perception.py, solution_v26/railaxis.py, solution_v26/railblob.py, solution_v26/tracking.py. Optional modules whose switch is off in this version (not read): branch, conf7, forks, n9, naming, option_a, order11, order9, person9, vest9, veto.

## F. Latency

Live latency not run (no GPU here or --no-latency).

Replay from stored masks and memo (not a latency figure; network stages are read from disk): median total 116.3 ms per picture; stages {'a30_assign': 0.3, 'a30_dino': 36.9, 'a30_imap': 4.7, 'a30_txt': 0.0, 'a30_txt_crops': 0.0, 'all30': 46.9, 'blobs': 34.8, 'evidence': 33.4, 'farcrop': 1.9, 'read': 14.0, 'rest': 2.6, 'total': 116.3}.

Pictures: errors.jpg (12 tiles).
