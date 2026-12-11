| version | frames averaged | DEV bal. acc. 10-20 px | CHECK bal. acc. 10-20 px | 30 px | 20 px | 14 px | 10 px | persons found at 5 % wrong (CHECK, 10-20 px) | the segmenter's person score, same test | right per class: person / pole / box / nothing |
|---|---|---|---|---|---|---|---|---|---|---|
| shape only | 1 | 43 | **49** | 53 | 54 | 52 | 40 | 24 | 53 | 57 / 38 / 20 / 79 |
| shape only | 3 | 45 | **50** | 54 | 57 | 52 | 41 | 47 | 53 | 59 / 42 / 20 / 78 |
| shape only | 5 | 47 | **47** | 52 | 56 | 51 | 36 | 38 | 53 | 57 / 39 / 15 / 78 |
| shape + class shares | 1 | 65 | **61** | 76 | 72 | 67 | 44 | 54 | 53 | 55 / 47 / 60 / 82 |
| shape + class shares | 3 | 65 | **63** | 75 | 75 | 67 | 46 | 58 | 53 | 58 / 54 / 58 / 81 |
| shape + class shares | 5 | 66 | **65** | 79 | 76 | 71 | 49 | 58 | 53 | 56 / 68 / 55 / 81 |
| control, added after the first table: class shares without shape | 1 | 66 | **66** | 71 | 73 | 68 | 57 | 52 | 53 | 53 / 62 / 60 / 89 |
| control, added after the first table: class shares without shape | 3 | 68 | **67** | 73 | 73 | 72 | 57 | 55 | 53 | 56 / 64 / 61 / 89 |
| control, added after the first table: class shares without shape | 5 | 69 | **68** | 73 | 74 | 72 | 59 | 56 | 53 | 56 / 65 / 63 / 90 |

shape only, 3 frames against 1: +1.4 points of balanced accuracy on CHECK, 95 % interval -1.0 to +3.9 (drawn by object)

shape only, 5 frames against 1: -1.3 points of balanced accuracy on CHECK, 95 % interval -4.7 to +1.8 (drawn by object)

shape + class shares, 3 frames against 1: +1.5 points of balanced accuracy on CHECK, 95 % interval -3.5 to +6.9 (drawn by object)

shape + class shares, 5 frames against 1: +3.9 points of balanced accuracy on CHECK, 95 % interval -0.0 to +7.7 (drawn by object)

control, added after the first table: class shares without shape, 3 frames against 1: +1.3 points of balanced accuracy on CHECK, 95 % interval -0.3 to +3.0 (drawn by object)

control, added after the first table: class shares without shape, 5 frames against 1: +2.3 points of balanced accuracy on CHECK, 95 % interval +0.3 to +4.5 (drawn by object)

The segmenter's person score alone, persons found at 5 % wrong: 53 % from one frame, 56 % from the mean of up to 5 maps
