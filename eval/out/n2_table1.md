Balanced accuracy of three answers (person / object, not a person / nothing), crops of 10, 14 and 20 px. "Nothing" = half on the track, half beside it. Brackets: 95 % intervals (bootstrap over objects and recordings).

| option | DEV | leave one place out (TRAIN + DEV) | CHECK | CHECK minus v25 [95 %] | CHECK persons found at 5 % false | minus v25 [95 %] | real objects ON the track not called "nothing" | pasted objects ON the track, CHECK, not called "nothing" | setting |
|---|---|---|---|---|---|---|---|---|---|
| 0 v25 score | 67 | 67 [62-71] | **60** [54-66] | 0 [0, 0] | **61** [47-76] | 0 [0, 0] | 89 (right: 74) | 51 (right: 39) | person > 0.0053, thing > 0.0053 |
| 0b person classes at the place | 71 | 70 [67-73] | **60** [55-64] | -0 [-4, 4] | **64** [49-76] | 2 [-4, 6] | 93 (right: 85) | 82 (right: 70) | person > 0.0026, thing > 0.0004 |
| 0c + animal, rider, bicycle | 72 | 70 [67-73] | **62** [56-67] | 2 [-1, 6] | **62** [49-76] | 1 [-4, 6] | 85 (right: 78) | 69 (right: 57) | person > 0.0042, thing > 0.0005 |
| 1 segmenter classes | 66 | 59 [55-64] | **60** [53-67] | 0 [-5, 5] | **56** [42-74] | -5 [-10, 2] | 70 (right: 63) | 27 (right: 18) | C=0.0003, T=0.51 |
| 2 clip zero-shot | 69 | 60 [55-65] | **67** [61-72] | 7 [0, 14] | **36** [24-54] | -26 [-39, -5] | 4 (right: 4) | 13 (right: 9) | context 3.0, prompts c_lowres, offsets from DEV |
| 2 siglip zero-shot | 70 | 58 [53-63] | **70** [64-75] | 10 [4, 17] | **48** [35-65] | -14 [-28, 4] | 11 (right: 4) | 11 (right: 5) | context 3.0, prompts c_lowres, offsets from DEV |
| 3 dino 3.0 | 79 | 66 [62-70] | **77** [71-82] | 16 [11, 22] | **73** [50-90] | 12 [-6, 26] | 74 (right: 67) | 38 (right: 32) | C=0.001, T=0.94 |
| 3 dino 1.8 | 71 | 63 [59-66] | **71** [66-77] | 11 [6, 17] | **67** [52-86] | 6 [-6, 25] | 78 (right: 74) | 27 (right: 22) | C=0.0003, T=0.67 |
| 3 dino both | 78 | 67 [63-71] | **76** [70-82] | 16 [10, 22] | **75** [56-92] | 14 [-1, 32] | 78 (right: 70) | 40 (right: 30) | C=0.001, T=1.05 |
| 3 clip 3.0 | 72 | 64 [58-68] | **71** [66-77] | 11 [5, 18] | **78** [63-90] | 16 [3, 29] | 56 (right: 44) | 33 (right: 25) | C=0.01, T=1.70 |
| 3 clip 1.8 | 71 | 65 [60-69] | **69** [64-75] | 9 [4, 15] | **72** [57-84] | 10 [1, 18] | 63 (right: 59) | 43 (right: 37) | C=0.001, T=0.80 |
| 3 clip both | 75 | 67 [63-71] | **74** [68-79] | 14 [8, 20] | **80** [65-91] | 19 [7, 27] | 63 (right: 52) | 40 (right: 30) | C=0.003, T=1.35 |
| 3 siglip 3.0 | 69 | 60 [57-64] | **69** [62-75] | 9 [3, 15] | **75** [56-88] | 14 [-1, 25] | 63 (right: 48) | 52 (right: 50) | C=0.001, T=1.00 |
| 3 siglip 1.8 | 71 | 58 [55-60] | **65** [61-70] | 5 [1, 11] | **76** [60-90] | 15 [3, 27] | 30 (right: 15) | 21 (right: 8) | C=0.0001, T=0.53 |
| 3 siglip both | 70 | 63 [59-67] | **71** [65-78] | 11 [5, 19] | **76** [55-90] | 14 [-1, 26] | 78 (right: 59) | 54 (right: 50) | C=0.001, T=0.98 |
| 4 segmenter + shape | 65 | 59 [56-64] | **61** [54-67] | 0 [-5, 5] | **57** [42-73] | -5 [-11, 2] | 63 (right: 56) | 27 (right: 18) | C=0.0003, T=0.55 |
| 4 dino both + shape | 78 | 68 [63-71] | **76** [71-82] | 16 [10, 22] | **75** [56-92] | 14 [-1, 31] | 74 (right: 67) | 39 (right: 30) | C=0.001, T=1.07 |

Crops: CHECK 897 (persons 189, objects 162, nothing 513); real objects on the track 27 crops of 7 objects, each judged by a model that never saw its recording; pasted 120 crops of 7 cut-outs.
