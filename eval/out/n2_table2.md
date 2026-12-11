Balanced accuracy of three answers (person / object, not a person / nothing), crops of 10, 14 and 20 px. "Nothing" = half on the track, half beside it. Brackets: 95 % intervals (bootstrap over objects and recordings).

| option | DEV | leave one place out (TRAIN + DEV) | CHECK | CHECK minus v25 [95 %] | CHECK persons found at 5 % false | minus v25 [95 %] | real objects ON the track not called "nothing" | pasted objects ON the track, CHECK, not called "nothing" | setting |
|---|---|---|---|---|---|---|---|---|---|
| 0 v25 score | 67 | 67 [62-71] | **60** [54-66] | 0 [0, 0] | **61** [47-76] | 0 [0, 0] | 89 (right: 74) | 51 (right: 39) | person > 0.0053, thing > 0.0053 |
| 0b person classes at the place | 71 | 70 [67-73] | **60** [55-64] | -0 [-4, 4] | **64** [49-76] | 2 [-4, 6] | 93 (right: 85) | 82 (right: 70) | person > 0.0026, thing > 0.0004 |
| 0c + animal, rider, bicycle | 72 | 70 [67-73] | **62** [56-67] | 2 [-1, 6] | **62** [49-76] | 1 [-4, 6] | 85 (right: 78) | 69 (right: 57) | person > 0.0042, thing > 0.0005 |
| 3 dino 3.0 | 79 | 66 [62-70] | **77** [71-82] | 16 [11, 22] | **73** [50-90] | 12 [-6, 26] | 74 (right: 67) | 38 (right: 32) | C=0.001, T=0.94 |
| 3 dino both | 78 | 67 [63-71] | **76** [70-82] | 16 [10, 22] | **75** [56-92] | 14 [-1, 32] | 78 (right: 70) | 40 (right: 30) | C=0.001, T=1.05 |
| 5 dino 3.0, place only | 80 | 68 [64-74] | **72** [65-77] | 11 [5, 18] | **70** [53-88] | 8 [-3, 23] | 74 (right: 67) | 37 (right: 34) | C=0.0003, T=0.60 |
| 5 dino both, place only | 80 | 70 [67-74] | **78** [74-84] | 18 [12, 24] | **79** [56-92] | 18 [-0, 33] | 78 (right: 70) | 38 (right: 30) | C=0.001, T=0.95 |
| 5 six segmenter numbers | 68 | 66 [62-71] | **67** [61-72] | 7 [3, 10] | **64** [51-77] | 2 [-3, 7] | 52 (right: 44) | 30 (right: 23) | C=0.001, T=0.94 |
| 5 dino 3.0 + six segmenter numbers | 79 | 67 [63-71] | **77** [71-82] | 16 [11, 22] | **73** [51-89] | 12 [-5, 27] | 59 (right: 52) | 39 (right: 31) | C=0.003, T=1.34 |
| 5 dino both + six segmenter numbers | 77 | 67 [63-70] | **75** [70-81] | 15 [9, 21] | **75** [52-93] | 13 [-3, 31] | 74 (right: 67) | 38 (right: 29) | C=0.001, T=1.10 |
| 5 dino both, place only + six segmenter numbers | 80 | 72 [69-76] | **78** [73-83] | 18 [12, 24] | **81** [54-94] | 20 [-1, 33] | 78 (right: 70) | 39 (right: 31) | C=0.001, T=1.13 |

Crops: CHECK 897 (persons 189, objects 162, nothing 513); real objects on the track 27 crops of 7 objects, each judged by a model that never saw its recording; pasted 120 crops of 7 cut-outs.
