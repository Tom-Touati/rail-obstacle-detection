time per echo and picture, one core: {'step': 140.4, 'seg': 5.8, 'gc': 134.3, 'stab': 1.0}

Object z (largest box-smoothed z inside the worker's label box) single picture -> accumulated; clutter = largest z in the search zone outside the labelled workers; control = beside the zone. Medians per range bin of the echo.

| echo | range m | pictures | z at the worker, 1 -> acc | clutter z in the zone, 1 -> acc | control zones z, 1 -> acc | worker z above the zone's clutter (share of pictures), 1 -> acc | standing piece on the worker: any, 1 -> acc; best piece | IoU with the label box: threshold piece / GrabCut | piece height m (label 1.6-1.8) |
|---|---|---|---|---|---|---|---|---|---|
| person_near | 700-800 | 60 | 3.6 -> 5.9 | 7.2 -> 8.1 | 10.4 -> 12.4 | 0 -> 2 % | 80 -> 98 %; 35 % | 0.3 / 0.4 | 1.0 (GrabCut 1.4) |
| person_near | 600-700 | 59 | 3.6 -> 6.4 | 9.0 -> 10.6 | 9.3 -> 10.8 | 0 -> 0 % | 80 -> 92 %; 83 % | 0.3 / 0.3 | 1.2 (GrabCut 1.0) |
| person_near | 500-600 | 60 | 4.4 -> 7.1 | 8.8 -> 9.5 | 8.7 -> 9.0 | 0 -> 2 % | 88 -> 100 %; 30 % | 0.4 / 0.4 | 1.2 (GrabCut 1.4) |
| person_near | 450-500 | 29 | 5.8 -> 9.5 | 8.2 -> 10.0 | 7.5 -> 7.4 | 3 -> 38 % | 41 -> 45 %; 0 % | 0.3 / - | 1.1 (GrabCut -) |
| person_near | 400-450 | 30 | 7.3 -> 12.2 | 7.1 -> 10.5 | 9.4 -> 9.9 | 60 -> 100 % | 17 -> 0 %; 0 % | - / - | - (GrabCut -) |
| person_near | 300-400 | 1 | 9.4 -> 12.4 | 6.5 -> 10.6 | 8.1 -> 8.6 | 100 -> 100 % | 0 -> 0 %; 0 % | - / - | - (GrabCut -) |
| person_far | 800-900 | 15 | 3.5 -> 4.0 | 5.5 -> 4.0 | 9.8 -> 8.5 | 0 -> 60 % | 73 -> 47 %; 47 % | 0.2 / 0.2 | 0.7 (GrabCut 0.5) |
| person_far | 700-800 | 59 | 3.4 -> 4.8 | 7.4 -> 9.4 | 7.5 -> 8.7 | 0 -> 0 % | 86 -> 86 %; 68 % | 0.4 / 0.3 | 1.4 (GrabCut 1.5) |
| person_far | 600-700 | 60 | 3.3 -> 4.7 | 9.0 -> 10.6 | 7.4 -> 7.6 | 0 -> 0 % | 65 -> 42 %; 0 % | - / - | 0.5 (GrabCut -) |
| person_far | 500-600 | 59 | 3.5 -> 4.7 | 9.2 -> 9.7 | 9.0 -> 8.6 | 0 -> 0 % | 69 -> 59 %; 0 % | 0.3 / - | 0.5 (GrabCut -) |
| person_far | 450-500 | 30 | 4.2 -> 4.9 | 9.1 -> 10.3 | 9.6 -> 7.9 | 0 -> 0 % | 30 -> 27 %; 0 % | - / - | 0.4 (GrabCut -) |
| person_far | 400-450 | 16 | 4.9 -> 8.3 | 7.7 -> 10.4 | 10.2 -> 11.2 | 0 -> 0 % | 12 -> 0 %; 0 % | - / - | - (GrabCut -) |

Where nothing stands at the echo (the switch-2 echo; three virtual places on plain track) and the control zones beside the track: standing pieces per picture that are on no labelled worker (pictures 215-453: the workers beyond are told apart by their labels; other pictures: every piece).

| place | range m | pictures | with >= 1 false standing piece, accumulated (single picture) | false pieces per picture | pieces per picture in the two control zones | zone peak z, 1 -> acc |
|---|---|---|---|---|---|---|
| switch-2 echo | 600-700 | 27 (27 labelled) | 100 % (100 %) | 4.19 | 3.19 | 7.7 -> 7.8 |
| switch-2 echo | 500-600 | 29 (29 labelled) | 100 % (100 %) | 4.52 | 3.97 | 7.9 -> 8.0 |
| switch-2 echo | 450-500 | 3 (3 labelled) | 100 % (100 %) | 5.00 | 3.00 | 7.8 -> 7.4 |
| switch-2 echo | 400-450 | 15 (15 labelled) | 100 % (100 %) | 7.07 | 2.53 | 7.4 -> 9.3 |
| switch-2 echo | 300-400 | 29 (14 labelled) | 100 % (100 %) | 5.31 | 4.41 | 7.8 -> 11.8 |
| tripod echo (tripod hidden) | 900-1200 | 103 (0 labelled) | 100 % (95 %) | 5.17 | 2.01 | 6.6 -> 8.5 |
| tripod echo (tripod hidden) | 800-900 | 60 (48 labelled) | 95 % (100 %) | 4.05 | 1.72 | 6.1 -> 6.6 |
| tripod echo (tripod hidden) | 700-800 | 59 (59 labelled) | 100 % (100 %) | 4.93 | 2.07 | 8.3 -> 9.1 |
| tripod echo (tripod hidden) | 600-700 | 60 (60 labelled) | 100 % (100 %) | 3.75 | 3.60 | 8.9 -> 10.0 |
| tripod echo (tripod hidden) | 500-600 | 59 (59 labelled) | 100 % (100 %) | 7.32 | 5.41 | 9.0 -> 12.6 |
| tripod echo (tripod hidden) | 450-500 | 32 (13 labelled) | 100 % (100 %) | 5.59 | 5.56 | 8.7 -> 16.8 |
| tripod echo (tripod hidden) | 400-450 | 50 (0 labelled) | 100 % (100 %) | 5.72 | 4.82 | 9.2 -> 19.0 |
| tripod echo (tripod hidden) | 300-400 | 63 (0 labelled) | 100 % (100 %) | 4.43 | 2.76 | 9.4 -> 15.8 |
| tripod echo (tripod hidden) | 150-300 | 55 (0 labelled) | 100 % (100 %) | 3.51 | 3.04 | 10.1 -> 15.3 |
| clear track (virtual) | 700-800 | 1 (0 labelled) | 100 % (100 %) | 8.00 | 5.00 | 9.1 -> 9.1 |
| clear track (virtual) | 600-700 | 60 (0 labelled) | 100 % (100 %) | 6.27 | 2.03 | 8.5 -> 10.0 |
| clear track (virtual) | 500-600 | 90 (5 labelled) | 100 % (100 %) | 4.66 | 1.91 | 8.7 -> 9.8 |
| clear track (virtual) | 450-500 | 60 (30 labelled) | 100 % (100 %) | 5.10 | 2.38 | 9.2 -> 9.8 |
| clear track (virtual) | 400-450 | 59 (30 labelled) | 100 % (100 %) | 4.85 | 2.19 | 9.4 -> 10.1 |
| clear track (virtual) | 300-400 | 150 (94 labelled) | 100 % (100 %) | 4.27 | 1.49 | 8.3 -> 8.8 |
| clear track (virtual) | 150-300 | 267 (183 labelled) | 100 % (100 %) | 3.90 | 1.50 | 7.2 -> 7.3 |

Lasting (step-9 rule: 90 % of the later labelled pictures, no miss run over 1 s), range of the echo from which a standing piece sits on its worker:
  person_near: any piece, accumulated: never (labels cover 800-399 m)
  person_near: the best piece, accumulated: never (labels cover 800-399 m)
  person_near: any piece, single picture: never (labels cover 800-399 m)
  person_far: any piece, accumulated: never (labels cover 824-424 m)
  person_far: the best piece, accumulated: never (labels cover 824-424 m)
  person_far: any piece, single picture: never (labels cover 824-424 m)
