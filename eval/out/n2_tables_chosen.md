Option: 5 dino both, place only. CHECK recordings only. Every physical object has the same weight; brackets: 95 % intervals from a bootstrap over objects and recordings.

### By size: three answers (person / object, not a person / nothing)

| size px | crops (person, object, nothing) | balanced accuracy | v25 rule | persons found at 5 % false | v25 score at 5 % false |
|---|---|---|---|---|---|
| 45 | 44, 40, 171 | **85 [79-91]** | 84 [79-88] | **97 [92-100]** | 97 [92-100] |
| 30 | 62, 52, 171 | **85 [80-90]** | 80 [74-86] | **97 [91-100]** | 93 [83-100] |
| 20 | 63, 54, 171 | **82 [76-87]** | 71 [63-77] | **92 [79-100]** | 88 [70-99] |
| 14 | 63, 54, 171 | **79 [74-85]** | 64 [56-72] | **71 [41-91]** | 65 [41-85] |
| 10 | 63, 54, 171 | **75 [66-82]** | 46 [38-54] | **73 [29-90]** | 35 [14-56] |
| 10-20 | 189, 162, 513 | **78 [73-83]** | 60 [54-66] | **79 [55-92]** | 61 [46-77] |

### Confusion by size: share (%) of each true class that gets each answer

| size px | true class | person | object | nothing | crops | physical objects |
|---|---|---|---|---|---|---|
| 45 | person | **100** | 0 | 0 | 44 | 35 |
| 45 | object | 17 | **77** | 6 | 40 | 26 |
| 45 | nothing | 0 | 22 | **78** | 171 | 170 |
| 30 | person | **98** | 2 | 0 | 62 | 53 |
| 30 | object | 11 | **81** | 8 | 52 | 35 |
| 30 | nothing | 0 | 24 | **76** | 171 | 170 |
| 20 | person | **94** | 6 | 0 | 63 | 54 |
| 20 | object | 12 | **79** | 9 | 54 | 36 |
| 20 | nothing | 0 | 28 | **72** | 171 | 170 |
| 14 | person | **86** | 11 | 3 | 63 | 54 |
| 14 | object | 18 | **75** | 7 | 54 | 36 |
| 14 | nothing | 1 | 23 | **76** | 171 | 170 |
| 10 | person | **76** | 24 | 0 | 63 | 54 |
| 10 | object | 14 | **73** | 13 | 54 | 36 |
| 10 | nothing | 0 | 25 | **75** | 171 | 170 |

### Person or object? (only crops with something there: the planned use)

| size px | chance that a person scores above an object: identity | v25 score | difference | persons found when 5 % of the objects pass: identity | v25 score | difference |
|---|---|---|---|---|---|---|
| 45 | **100 [99-100]** | 100 [99-100] | 0 [-0, 1] | **97 [92-100]** | 97 [92-100] | 0 [-3, 7] |
| 30 | **99 [98-100]** | 98 [95-100] | 1 [-0, 4] | **95 [90-100]** | 93 [84-100] | 2 [-4, 10] |
| 20 | **98 [96-100]** | 97 [91-100] | 1 [-1, 5] | **91 [81-100]** | 88 [72-98] | 3 [-6, 15] |
| 14 | **92 [85-97]** | 84 [71-95] | 7 [-1, 18] | **64 [33-87]** | 65 [36-86] | -1 [-29, 33] |
| 10 | **88 [80-96]** | 72 [60-83] | 16 [6, 29] | **44 [12-83]** | 35 [13-56] | 9 [-19, 53] |
| 10-20 | **93 [88-98]** | 84 [77-91] | 9 [4, 15] | **70 [51-89]** | 61 [44-76] | 9 [-7, 27] |
| 10-20, objects pasted ON the track | **95 [90-98]** | 95 [91-98] | 0 [-4, 3] | **84 [71-93]** | 64 [49-89] | 20 [-5, 28] |

### Who is called a person at the working settings, 10-20 px (%)

| | persons | poles | low objects | vehicles | nothing, track | nothing, beside | pasted objects on the track |
|---|---|---|---|---|---|---|---|
| v25's own threshold | 74 | 20 | 28 | 12 | 11 | 21 | 13 |
| v25 with the threshold of the table | 69 | 17 | 22 | 6 | 6 | 9 | 12 |
| identity: person is the likeliest of three | 85 | 7 | 15 | 85 | 0 | 0 | 8 |
| identity: person likelier than object | 85 | 10 | 16 | 91 | 5 | 2 | 15 |
| identity: person likelier than object, vehicle counted as object | 90 | 9 | 20 | 61 | 7 | 4 | 22 |

### Five classes, 10-20 px (a look only: few objects per class)

| true class | person | pole | low | vehicle | nothing | physical objects |
|---|---|---|---|---|---|---|
| person | 82 | 9 | 8 | 1 | 1 | 54 |
| pole | 7 | 70 | 9 | 0 | 15 | 17 |
| low | 16 | 43 | 39 | 0 | 3 | 19 |
| vehicle | 22 | 10 | 0 | 68 | 0 | 7 |
| nothing | 0 | 6 | 26 | 0 | 68 | 170 |

### Calibration: is "80 % sure" right 80 % of the time?

| how sure | crops | mean stated | right |
|---|---|---|---|
| 45-30 px: 33-50 % | 5 | 42 | 33 |
| 45-30 px: 50-60 % | 64 | 55 | 61 |
| 45-30 px: 60-70 % | 71 | 64 | 49 |
| 45-30 px: 70-80 % | 78 | 75 | 82 |
| 45-30 px: 80-90 % | 92 | 85 | 95 |
| 45-30 px: 90-100 % | 230 | 96 | 99 |
| 45-30 px: mean gap | 540 | | 7 points |
| 20-10 px: 33-50 % | 47 | 47 | 57 |
| 20-10 px: 50-60 % | 109 | 55 | 45 |
| 20-10 px: 60-70 % | 109 | 65 | 63 |
| 20-10 px: 70-80 % | 112 | 75 | 81 |
| 20-10 px: 80-90 % | 159 | 86 | 87 |
| 20-10 px: 90-100 % | 328 | 96 | 95 |
| 20-10 px: mean gap | 864 | | 4 points |

### Log-odds person against object (equal priors), 10-20 px

| crop | 10th | median | 90th percentile |
|---|---|---|---|
| person | -0.3 | +3.2 | +6.8 |
| object | -3.3 | -1.9 | +0.1 |
| nothing | -3.6 | -2.2 | -0.5 |

### By source, 10-20 px: share right

| source | person | object | nothing |
|---|---|---|---|
| osdar1 | 67 (12) | 94 (18) | 0 (15) |
| osdar13 | 100 (30) | 33 (12) | - |
| osdar15 | 67 (6) | 83 (36) | - |
| osdar19 | - | 17 (6) | 0 (6) |
| osdar20 | - | 100 (12) | 33 (6) |
| osdar9 | 33 (6) | 78 (36) | 100 (9) |
| rg_container | 86 (135) | 83 (24) | 67 (228) |
| rg_curve | - | 94 (18) | 88 (249) |

Lying persons (report only, 36 crops, 12 persons, 10-20 px): answered person 19 %, object 42 %, nothing 39 %.

### Calibration of "person or object", 10-20 px

| how sure | crops | mean stated | right |
|---|---|---|---|
| 50-60 % | 35 | 55 | 34 |
| 60-70 % | 31 | 65 | 71 |
| 70-80 % | 36 | 75 | 89 |
| 80-90 % | 69 | 86 | 88 |
| 90-100 % | 180 | 96 | 94 |
| mean gap | 351 | | 5 points |
