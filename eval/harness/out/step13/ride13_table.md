time per echo and picture, one core: {'step': 68.1, 'seg': 8.3, 'gc': 184.1, 'stab': 1.4}

Object z (largest box-smoothed z inside the worker's label box) single picture -> accumulated; clutter = largest z in the search zone outside the labelled workers; control = beside the zone. Medians per range bin of the echo.

| echo | range m | pictures | z at the worker, 1 -> acc | clutter z in the zone, 1 -> acc | control zones z, 1 -> acc | worker z above the zone's clutter (share of pictures), 1 -> acc | standing piece on the worker: any, 1 -> acc; best piece | IoU with the label box: threshold piece / GrabCut / SAM | piece height m (label 1.6-1.8) |
|---|---|---|---|---|---|---|---|---|---|
| person_near | 700-800 | 60 | 3.6 -> 5.9 | 7.0 -> 7.9 | 10.3 -> 12.4 | 2 -> 2 % | 78 -> 98 %; 37 % | 0.3 / 0.4 / 0.3 | 1.0 (GrabCut 1.3, SAM 1.9) |
| person_near | 600-700 | 59 | 3.6 -> 6.4 | 8.9 -> 10.4 | 9.2 -> 10.7 | 0 -> 0 % | 80 -> 92 %; 83 % | 0.3 / 0.3 / 0.4 | 1.2 (GrabCut 1.1, SAM 1.7) |
| person_near | 500-600 | 60 | 4.4 -> 7.1 | 8.7 -> 9.4 | 8.6 -> 8.6 | 0 -> 5 % | 88 -> 100 %; 23 % | 0.4 / 0.4 / 0.3 | 1.2 (GrabCut 1.4, SAM 1.8) |
| person_near | 450-500 | 29 | 5.8 -> 9.5 | 8.1 -> 10.0 | 7.4 -> 7.4 | 3 -> 38 % | 41 -> 45 %; 0 % | 0.3 / - / - | 1.1 (GrabCut -, SAM -) |
| person_near | 400-450 | 30 | 7.3 -> 12.2 | 7.1 -> 10.5 | 9.4 -> 9.9 | 60 -> 100 % | 17 -> 0 %; 0 % | - / - / - | - (GrabCut -, SAM -) |
| person_near | 300-400 | 1 | 9.4 -> 12.4 | 6.5 -> 10.6 | 8.0 -> 8.6 | 100 -> 100 % | 0 -> 0 %; 0 % | - / - / - | - (GrabCut -, SAM -) |
| person_far | 800-900 | 15 | 3.5 -> 4.0 | 5.4 -> 3.8 | 9.5 -> 8.1 | 0 -> 67 % | 73 -> 47 %; 47 % | 0.2 / 0.2 / 0.3 | 0.7 (GrabCut 0.5, SAM 1.0) |
| person_far | 700-800 | 59 | 3.4 -> 4.8 | 7.3 -> 9.4 | 7.4 -> 8.7 | 0 -> 0 % | 86 -> 85 %; 68 % | 0.4 / 0.3 / 0.4 | 1.4 (GrabCut 1.5, SAM 1.8) |
| person_far | 600-700 | 60 | 3.3 -> 4.7 | 8.9 -> 10.4 | 7.1 -> 7.4 | 0 -> 0 % | 67 -> 42 %; 0 % | 0.3 / - / - | 0.5 (GrabCut -, SAM -) |
| person_far | 500-600 | 59 | 3.5 -> 4.7 | 9.1 -> 9.6 | 9.0 -> 8.6 | 0 -> 0 % | 71 -> 59 %; 0 % | 0.3 / - / - | 0.5 (GrabCut -, SAM -) |
| person_far | 450-500 | 30 | 4.2 -> 4.9 | 9.0 -> 10.2 | 9.6 -> 7.9 | 0 -> 0 % | 30 -> 27 %; 0 % | - / - / - | 0.4 (GrabCut -, SAM -) |
| person_far | 400-450 | 16 | 4.9 -> 8.3 | 7.5 -> 10.4 | 10.2 -> 11.2 | 0 -> 0 % | 12 -> 0 %; 0 % | - / - / - | - (GrabCut -, SAM -) |

Where nothing stands at the echo (the switch-2 echo; three virtual places on plain track) and the control zones beside the track: standing pieces per picture that are on no labelled worker (pictures 215-453: the workers beyond are told apart by their labels; other pictures: every piece).

| place | range m | pictures | with >= 1 false standing piece, accumulated (single picture) | false pieces per picture | pieces per picture in the two control zones | zone peak z, 1 -> acc |
|---|---|---|---|---|---|---|
| switch-2 echo | 600-700 | 27 (27 labelled) | 100 % (100 %) | 3.96 | 3.63 | 7.5 -> 7.7 |
| switch-2 echo | 500-600 | 29 (29 labelled) | 100 % (100 %) | 4.41 | 3.76 | 7.7 -> 7.8 |
| switch-2 echo | 450-500 | 3 (3 labelled) | 100 % (100 %) | 4.33 | 3.00 | 7.7 -> 7.4 |
| switch-2 echo | 400-450 | 15 (15 labelled) | 100 % (100 %) | 6.67 | 2.47 | 7.4 -> 9.3 |
| switch-2 echo | 300-400 | 29 (14 labelled) | 100 % (100 %) | 5.41 | 4.38 | 7.7 -> 11.8 |
| tripod echo (tripod hidden) | 900-1200 | 103 (0 labelled) | 100 % (94 %) | 5.05 | 1.67 | 6.2 -> 8.2 |
| tripod echo (tripod hidden) | 800-900 | 60 (48 labelled) | 95 % (100 %) | 3.98 | 1.72 | 6.1 -> 6.6 |
| tripod echo (tripod hidden) | 700-800 | 59 (59 labelled) | 100 % (100 %) | 4.85 | 2.46 | 8.3 -> 9.1 |
| tripod echo (tripod hidden) | 600-700 | 60 (60 labelled) | 100 % (100 %) | 3.67 | 3.48 | 8.7 -> 9.9 |
| tripod echo (tripod hidden) | 500-600 | 59 (59 labelled) | 100 % (100 %) | 7.32 | 5.31 | 8.9 -> 12.6 |
| tripod echo (tripod hidden) | 450-500 | 32 (13 labelled) | 100 % (100 %) | 5.78 | 5.62 | 8.7 -> 16.8 |
| tripod echo (tripod hidden) | 400-450 | 50 (0 labelled) | 100 % (100 %) | 5.20 | 4.82 | 9.2 -> 19.0 |
| tripod echo (tripod hidden) | 300-400 | 63 (0 labelled) | 100 % (100 %) | 4.76 | 2.89 | 9.4 -> 15.8 |
| tripod echo (tripod hidden) | 150-300 | 55 (0 labelled) | 100 % (100 %) | 3.51 | 3.16 | 10.1 -> 15.2 |
| clear track (virtual) | 700-800 | 1 (0 labelled) | 100 % (100 %) | 6.00 | 3.00 | 9.0 -> 9.0 |
| clear track (virtual) | 600-700 | 60 (0 labelled) | 100 % (100 %) | 5.65 | 1.45 | 8.3 -> 9.8 |
| clear track (virtual) | 500-600 | 90 (5 labelled) | 100 % (100 %) | 4.73 | 1.77 | 8.4 -> 9.5 |
| clear track (virtual) | 450-500 | 60 (30 labelled) | 100 % (100 %) | 5.38 | 2.32 | 8.8 -> 9.4 |
| clear track (virtual) | 400-450 | 59 (30 labelled) | 100 % (100 %) | 4.93 | 2.22 | 9.2 -> 9.6 |
| clear track (virtual) | 300-400 | 150 (94 labelled) | 100 % (100 %) | 4.44 | 1.49 | 8.1 -> 8.5 |
| clear track (virtual) | 150-300 | 267 (183 labelled) | 99 % (100 %) | 4.11 | 1.52 | 7.1 -> 7.2 |

Lasting (step-9 rule: 90 % of the later labelled pictures, no miss run over 1 s), range of the echo from which a standing piece sits on its worker:
  person_near: any piece, accumulated: never (labels cover 800-399 m)
  person_near: the best piece, accumulated: never (labels cover 800-399 m)
  person_near: any piece, single picture: never (labels cover 800-399 m)
  person_far: any piece, accumulated: never (labels cover 824-424 m)
  person_far: the best piece, accumulated: never (labels cover 824-424 m)
  person_far: any piece, single picture: never (labels cover 824-424 m)
