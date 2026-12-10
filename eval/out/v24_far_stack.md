# v24 far-range denoising study (GPU): stacked image crops, Mask2Former on the crop

Person-labelled = person label share of the expected 0.8 hp x 1.1 hp box >= 0.2; blob = non-background share >= 0.4. Positives = the ride persons and tripod (held out, truth range only places the box); negatives = random clear-track ranges (60-950 m), label-free.

## Seen as person-labelled: ride hazards (positives) by range band

| config | 0-100 m | 100-200 m | 200-400 m | 400-700 m | 700-+ m |
|---|---|---|---|---|---|
| cached whole frame (reference) | 88 % [82-93] n=146 | 92 % [87-96] n=145 | 62 % [56-67] n=291 | 10 % [8-14] n=357 | 0 % [0-1] n=298 |
| crop N=1 x1 (control, native) | 72 % [64-79] n=146 | 88 % [81-92] n=145 | 22 % [17-27] n=291 | 1 % [0-3] n=357 | 0 % [0-1] n=298 |
| crop N=1 x4 | 71 % [63-78] n=146 | 90 % [84-94] n=145 | 93 % [89-95] n=291 | 12 % [9-16] n=357 | 1 % [0-2] n=298 |
| crop N=3 x4 | 38 % [30-46] n=146 | 66 % [58-73] n=145 | 44 % [38-49] n=291 | 6 % [4-9] n=357 | 0 % [0-1] n=298 |
| crop N=3 x4 + image-registration refinement (post-hoc A2) | 40 % [33-49] n=146 | 66 % [57-73] n=145 | 49 % [44-55] n=291 | 6 % [4-9] n=357 | 0 % [0-1] n=298 |
| crop N=5 x4 | 31 % [24-39] n=146 | 63 % [55-70] n=145 | 34 % [29-40] n=291 | 4 % [3-7] n=357 | 0 % [0-1] n=298 |
| crop N=5 x4 + image-registration refinement (post-hoc A2) | 28 % [21-36] n=146 | 64 % [56-71] n=145 | 35 % [30-41] n=291 | 6 % [4-8] n=357 | 0 % [0-1] n=298 |
| crop N=9 x4 | 26 % [20-34] n=146 | 57 % [49-65] n=145 | 17 % [13-22] n=291 | 3 % [2-5] n=357 | 0 % [0-1] n=298 |
| crop N=9 x4 + image-registration refinement (post-hoc A2) | 27 % [21-35] n=146 | 61 % [53-69] n=145 | 19 % [15-24] n=291 | 5 % [3-7] n=357 | 0 % [0-1] n=298 |

## Seen as person-labelled: clear track (false rate) by range band

| config | 0-100 m | 100-200 m | 200-400 m | 400-700 m | 700-+ m |
|---|---|---|---|---|---|
| cached whole frame (reference) | 1 % [0-2] n=361 | 5 % [3-7] n=514 | 5 % [3-7] n=522 | 2 % [1-3] n=375 | 0 % [0-1] n=255 |
| crop N=1 x1 (control, native) | 0 % [0-1] n=361 | 1 % [1-3] n=514 | 2 % [1-3] n=522 | 2 % [1-3] n=375 | 0 % [0-1] n=255 |
| crop N=1 x4 | 0 % [0-1] n=361 | 4 % [3-6] n=514 | 9 % [7-12] n=522 | 7 % [5-10] n=375 | 2 % [1-5] n=255 |
| crop N=3 x4 | 0 % [0-1] n=361 | 4 % [3-6] n=512 | 7 % [6-10] n=522 | 4 % [2-7] n=373 | 2 % [1-5] n=253 |
| crop N=3 x4 + image-registration refinement (post-hoc A2) | 0 % [0-2] n=361 | 4 % [3-6] n=512 | 8 % [6-10] n=522 | 3 % [2-6] n=373 | 1 % [0-3] n=253 |
| crop N=5 x4 | 0 % [0-2] n=360 | 4 % [2-6] n=508 | 8 % [6-11] n=522 | 2 % [1-5] n=373 | 2 % [1-4] n=252 |
| crop N=5 x4 + image-registration refinement (post-hoc A2) | 0 % [0-2] n=360 | 4 % [3-6] n=508 | 7 % [5-10] n=522 | 2 % [1-4] n=373 | 0 % [0-2] n=252 |
| crop N=9 x4 | 1 % [0-2] n=360 | 4 % [3-6] n=506 | 7 % [5-10] n=516 | 1 % [1-3] n=371 | 0 % [0-2] n=250 |
| crop N=9 x4 + image-registration refinement (post-hoc A2) | 1 % [0-2] n=360 | 3 % [2-5] n=506 | 7 % [5-10] n=516 | 1 % [1-3] n=371 | 0 % [0-2] n=250 |

## Seen as blob (any object): ride hazards (positives) by range band

| config | 0-100 m | 100-200 m | 200-400 m | 400-700 m | 700-+ m |
|---|---|---|---|---|---|
| cached whole frame (reference) | 39 % [32-47] n=146 | 14 % [9-20] n=145 | 13 % [10-18] n=291 | 3 % [2-5] n=357 | 0 % [0-1] n=298 |
| crop N=1 x1 (control, native) | 25 % [19-33] n=146 | 12 % [8-19] n=145 | 9 % [6-13] n=291 | 0 % [0-1] n=357 | 0 % [0-1] n=298 |
| crop N=1 x4 | 25 % [19-33] n=146 | 15 % [10-22] n=145 | 32 % [27-38] n=291 | 7 % [5-10] n=357 | 1 % [0-2] n=298 |
| crop N=3 x4 | 18 % [12-25] n=146 | 9 % [5-15] n=145 | 11 % [8-15] n=291 | 5 % [3-8] n=357 | 0 % [0-1] n=298 |
| crop N=3 x4 + image-registration refinement (post-hoc A2) | 18 % [12-25] n=146 | 10 % [6-16] n=145 | 13 % [10-18] n=291 | 5 % [3-8] n=357 | 0 % [0-1] n=298 |
| crop N=5 x4 | 12 % [7-18] n=146 | 5 % [2-10] n=145 | 8 % [5-11] n=291 | 4 % [3-7] n=357 | 0 % [0-1] n=298 |
| crop N=5 x4 + image-registration refinement (post-hoc A2) | 14 % [9-20] n=146 | 7 % [4-12] n=145 | 9 % [6-12] n=291 | 5 % [3-7] n=357 | 0 % [0-2] n=298 |
| crop N=9 x4 | 10 % [6-16] n=146 | 3 % [1-7] n=145 | 4 % [2-7] n=291 | 3 % [1-5] n=357 | 0 % [0-1] n=298 |
| crop N=9 x4 + image-registration refinement (post-hoc A2) | 9 % [5-15] n=146 | 5 % [2-10] n=145 | 2 % [1-5] n=291 | 4 % [2-6] n=357 | 0 % [0-2] n=298 |

## Seen as blob (any object): clear track (false rate) by range band

| config | 0-100 m | 100-200 m | 200-400 m | 400-700 m | 700-+ m |
|---|---|---|---|---|---|
| cached whole frame (reference) | 0 % [0-1] n=361 | 3 % [2-5] n=514 | 6 % [4-8] n=522 | 7 % [5-10] n=375 | 6 % [4-9] n=255 |
| crop N=1 x1 (control, native) | 0 % [0-2] n=361 | 3 % [1-4] n=514 | 7 % [5-9] n=522 | 9 % [7-12] n=375 | 5 % [3-9] n=255 |
| crop N=1 x4 | 0 % [0-2] n=361 | 3 % [1-4] n=514 | 9 % [7-11] n=522 | 11 % [8-14] n=375 | 9 % [6-14] n=255 |
| crop N=3 x4 | 1 % [0-2] n=361 | 1 % [1-3] n=512 | 4 % [2-6] n=522 | 2 % [1-5] n=373 | 4 % [2-7] n=253 |
| crop N=3 x4 + image-registration refinement (post-hoc A2) | 0 % [0-1] n=361 | 1 % [1-3] n=512 | 4 % [2-6] n=522 | 2 % [1-4] n=373 | 4 % [2-7] n=253 |
| crop N=5 x4 | 0 % [0-2] n=360 | 0 % [0-1] n=508 | 2 % [1-4] n=522 | 2 % [1-3] n=373 | 2 % [1-4] n=252 |
| crop N=5 x4 + image-registration refinement (post-hoc A2) | 0 % [0-2] n=360 | 0 % [0-1] n=508 | 2 % [1-3] n=522 | 2 % [1-4] n=373 | 3 % [1-6] n=252 |
| crop N=9 x4 | 0 % [0-1] n=360 | 0 % [0-1] n=506 | 1 % [0-2] n=516 | 1 % [0-3] n=371 | 1 % [0-3] n=250 |
| crop N=9 x4 + image-registration refinement (post-hoc A2) | 0 % [0-1] n=360 | 0 % [0-1] n=506 | 1 % [0-2] n=516 | 1 % [0-3] n=371 | 0 % [0-2] n=250 |

## First range seen (3 of 4 consecutive frames), person-labelled

| config | person_near | person_far |
|---|---|---|
| cached whole frame (reference) | 405 m | 430 m |
| crop N=1 x1 (control, native) | 283 m | 337 m |
| crop N=1 x4 | 438 m | 475 m |
| crop N=3 x4 | 342 m | 462 m |
| crop N=3 x4 + image-registration refinement (post-hoc A2) | 437 m | 462 m |
| crop N=5 x4 | 433 m | 462 m |
| crop N=5 x4 + image-registration refinement (post-hoc A2) | 440 m | 462 m |
| crop N=9 x4 | 337 m | 455 m |
| crop N=9 x4 + image-registration refinement (post-hoc A2) | 338 m | 457 m |
