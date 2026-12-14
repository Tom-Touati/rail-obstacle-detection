# v28 suite (made with eval/v28_score.py; the rows marked report only were run after the choice)

all 83

| version | hazards alarmed | false-alarm s | alarm s on true hazards | persons alarmed 200-700 m | mean first person m | wrong person rows |
|---|---|---|---|---|---|---|
| v16 | 178 / 289 | 328.8 | 5804 | 24 % | 219 | 2714 |
| v25 | 198 / 289 | 1150.8 | 7443 | 40 % | 506 | 9724 |
| v28 = N9 + N18 + label | 197 / 289 | 1234.2 | 7584 | 40 % | 484 | 10021 |
| N9 alone (report only) | 197 / 289 | 928.6 | 7584 | 40 % | 522 | 9836 |
| N9 + N10 (report only) | 188 / 289 | 890.0 | 8592 | 50 % | 475 | 12517 |

scenes A-J

| version | hazards alarmed | false-alarm s | alarm s on true hazards | persons alarmed 200-700 m | mean first person m | wrong person rows |
|---|---|---|---|---|---|---|
| v16 | 18 / 30 | 60.6 | 434 | 20 % | 177 | 256 |
| v25 | 19 / 30 | 176.0 | 607 | 35 % | 461 | 1332 |
| v28 = N9 + N18 + label | 19 / 30 | 173.8 | 598 | 35 % | 438 | 1218 |
| N9 alone (report only) | 19 / 30 | 149.6 | 598 | 35 % | 439 | 1250 |
| N9 + N10 (report only) | 19 / 30 | 149.8 | 732 | 49 % | 447 | 1762 |

72 stress packages

| version | hazards alarmed | false-alarm s | alarm s on true hazards | persons alarmed 200-700 m | mean first person m | wrong person rows |
|---|---|---|---|---|---|---|
| v16 | 157 / 256 | 268.2 | 5208 | 24 % | 221 | 2458 |
| v25 | 176 / 256 | 971.2 | 6654 | 40 % | 508 | 8357 |
| v28 = N9 + N18 + label | 175 / 256 | 1050.2 | 6798 | 40 % | 487 | 8732 |
| N9 alone (report only) | 175 / 256 | 778.0 | 6798 | 40 % | 529 | 8540 |
| N9 + N10 (report only) | 166 / 256 | 740.0 | 7629 | 50 % | 475 | 10610 |

19 ride packages

| version | hazards alarmed | false-alarm s | alarm s on true hazards | persons alarmed 200-700 m | mean first person m | wrong person rows |
|---|---|---|---|---|---|---|
| v16 | 57 / 57 | 15.0 | 2748 | 33 % | 346 | 1068 |
| v25 | 57 / 57 | 77.8 | 3170 | 46 % | 553 | 1945 |
| v28 = N9 + N18 + label | 57 / 57 | 150.4 | 3336 | 48 % | 517 | 2695 |
| N9 alone (report only) | 57 / 57 | 42.2 | 3336 | 48 % | 574 | 2428 |
| N9 + N10 (report only) | 56 / 57 | 12.2 | 3513 | 54 % | 501 | 3252 |

| package | hazards v25 -> v28 of n | false-alarm s v16 / v25 / v28 | wrong person rows v25 -> v28 |
|---|---|---|---|
| ride | 3 -> 3 of 3 | 0.0 / 3.6 / 10.2 | 35 -> 71 |
| ride__blur_jpeg | 3 -> 3 of 3 | 0.0 / 0.8 / 4.0 | 85 -> 156 |
| ride__dirty | 3 -> 3 of 3 | 0.0 / 4.4 / 6.2 | 154 -> 166 |
| ride__dusk | 3 -> 3 of 3 | 0.0 / 0.8 / 2.0 | 67 -> 81 |
| ride__fog | 3 -> 3 of 3 | 0.0 / 0.4 / 3.2 | 51 -> 81 |
| ride__glare | 3 -> 3 of 3 | 0.0 / 3.0 / 7.2 | 83 -> 122 |
| ride__jpeg20 | 3 -> 3 of 3 | 0.0 / 1.2 / 9.0 | 106 -> 179 |
| ride__lowres | 3 -> 3 of 3 | 0.0 / 3.6 / 6.6 | 123 -> 189 |
| ride__motion | 3 -> 3 of 3 | 0.0 / 7.6 / 13.4 | 166 -> 207 |
| ride__night | 3 -> 3 of 3 | 0.0 / 1.4 / 5.8 | 26 -> 54 |
| ride__noise | 3 -> 3 of 3 | 0.0 / 5.0 / 7.8 | 89 -> 130 |
| ride__overcast | 3 -> 3 of 3 | 0.0 / 3.8 / 5.8 | 90 -> 105 |
| ride__overexp | 3 -> 3 of 3 | 0.0 / 2.8 / 7.6 | 32 -> 57 |
| ride__pitch | 3 -> 3 of 3 | 1.4 / 2.0 / 6.4 | 53 -> 92 |
| ride__rain | 3 -> 3 of 3 | 0.0 / 0.0 / 0.8 | 177 -> 224 |
| ride__roll | 3 -> 3 of 3 | 0.0 / 0.0 / 7.8 | 120 -> 181 |
| ride__shake | 3 -> 3 of 3 | 13.6 / 28.2 / 29.4 | 309 -> 339 |
| ride__underexp | 3 -> 3 of 3 | 0.0 / 4.8 / 7.4 | 68 -> 100 |
| ride__yaw | 3 -> 3 of 3 | 0.0 / 4.4 / 9.8 | 111 -> 161 |
| scenA | 2 -> 2 of 2 | 41.6 / 62.0 / 57.8 | 326 -> 228 |
| scenA__blur_jpeg | 2 -> 2 of 2 | 0.0 / 37.0 / 32.4 | 183 -> 163 |
| scenA__dusk | 2 -> 2 of 2 | 23.8 / 53.0 / 49.4 | 262 -> 230 |
| scenA__fog | 2 -> 2 of 2 | 6.4 / 23.4 / 32.6 | 115 -> 151 |
| scenA__glare | 2 -> 2 of 2 | 40.4 / 60.8 / 54.8 | 278 -> 218 |
| scenA__night | 2 -> 2 of 2 | 13.6 / 33.0 / 32.0 | 157 -> 128 |
| scenA__overcast | 2 -> 2 of 2 | 13.6 / 49.0 / 46.8 | 267 -> 246 |
| scenA__pitch | 2 -> 2 of 2 | 42.2 / 68.6 / 66.6 | 367 -> 324 |
| scenA__rain | 2 -> 2 of 2 | 25.0 / 48.2 / 43.2 | 252 -> 209 |
| scenA__roll | 2 -> 2 of 2 | 33.2 / 60.4 / 50.0 | 306 -> 237 |
| scenA__yaw | 2 -> 2 of 2 | 46.8 / 66.2 / 65.6 | 340 -> 302 |
| scenB | 2 -> 2 of 2 | 17.8 / 33.2 / 35.6 | 212 -> 223 |
| scenC | 0 -> 0 of 2 | 0.0 / 3.2 / 10.2 | 39 -> 79 |
| scenD | 2 -> 2 of 2 | 0.0 / 11.4 / 11.4 | 130 -> 154 |
| scenE | 2 -> 2 of 2 | 0.0 / 4.8 / 4.2 | 107 -> 77 |
| scenF | 4 -> 4 of 4 | 0.0 / 3.4 / 2.0 | 162 -> 134 |
| scenF__blur_jpeg | 4 -> 4 of 4 | 0.0 / 4.8 / 1.4 | 158 -> 137 |
| scenF__dusk | 4 -> 4 of 4 | 0.0 / 5.4 / 13.6 | 168 -> 189 |
| scenF__fog | 4 -> 4 of 4 | 0.0 / 10.0 / 9.2 | 148 -> 143 |
| scenF__glare | 4 -> 4 of 4 | 0.0 / 3.6 / 2.4 | 183 -> 156 |
| scenF__night | 4 -> 4 of 4 | 0.0 / 10.0 / 8.6 | 130 -> 127 |
| scenF__overcast | 4 -> 4 of 4 | 0.0 / 5.0 / 1.6 | 216 -> 203 |
| scenF__pitch | 4 -> 4 of 4 | 0.0 / 3.0 / 2.2 | 153 -> 147 |
| scenF__rain | 4 -> 4 of 4 | 0.0 / 6.2 / 2.4 | 200 -> 185 |
| scenF__roll | 4 -> 4 of 4 | 0.0 / 1.4 / 0.6 | 167 -> 158 |
| scenF__yaw | 4 -> 4 of 4 | 0.0 / 2.0 / 0.2 | 170 -> 150 |
| scenG | 3 -> 3 of 7 | 0.0 / 4.4 / 6.2 | 26 -> 21 |
| scenG__blur_jpeg | 4 -> 4 of 7 | 0.0 / 4.4 / 11.0 | 18 -> 11 |
| scenG__dusk | 4 -> 4 of 7 | 2.0 / 14.0 / 19.4 | 76 -> 83 |
| scenG__fog | 3 -> 3 of 7 | 0.4 / 9.0 / 5.0 | 41 -> 19 |
| scenG__glare | 4 -> 4 of 7 | 0.0 / 5.8 / 12.2 | 28 -> 28 |
| scenG__night | 3 -> 3 of 7 | 0.0 / 19.0 / 13.0 | 94 -> 66 |
| scenG__overcast | 3 -> 3 of 7 | 3.2 / 10.6 / 15.8 | 55 -> 43 |
| scenG__pitch | 3 -> 3 of 7 | 0.0 / 4.8 / 8.2 | 28 -> 21 |
| scenG__rain | 3 -> 3 of 7 | 2.6 / 12.4 / 17.4 | 58 -> 80 |
| scenG__roll | 3 -> 3 of 7 | 0.0 / 5.8 / 16.2 | 27 -> 30 |
| scenG__yaw | 3 -> 3 of 7 | 0.0 / 3.4 / 7.4 | 18 -> 0 |
| scenH | 1 -> 1 of 3 | 0.0 / 6.4 / 10.0 | 50 -> 76 |
| scenH__dirty | 1 -> 1 of 3 | 0.0 / 7.8 / 7.6 | 47 -> 51 |
| scenH__dusk | 1 -> 1 of 3 | 0.0 / 8.8 / 8.6 | 47 -> 45 |
| scenH__fog | 1 -> 1 of 3 | 0.0 / 4.2 / 3.6 | 55 -> 49 |
| scenH__glare | 1 -> 1 of 3 | 0.0 / 4.8 / 7.0 | 45 -> 61 |
| scenH__jpeg20 | 1 -> 1 of 3 | 0.0 / 7.2 / 12.0 | 62 -> 91 |
| scenH__lowres | 1 -> 1 of 3 | 0.0 / 8.6 / 9.8 | 80 -> 121 |
| scenH__motion | 0 -> 0 of 3 | 0.0 / 15.4 / 18.2 | 84 -> 100 |
| scenH__night | 1 -> 1 of 3 | 0.0 / 2.4 / 6.2 | 25 -> 40 |
| scenH__noise | 1 -> 1 of 3 | 0.0 / 12.2 / 15.0 | 75 -> 87 |
| scenH__overexp | 1 -> 1 of 3 | 0.0 / 8.2 / 10.4 | 52 -> 73 |
| scenH__shake | 1 -> 1 of 3 | 0.0 / 15.2 / 13.4 | 93 -> 106 |
| scenH__underexp | 1 -> 1 of 3 | 0.0 / 12.4 / 9.0 | 69 -> 47 |
| scenI | 2 -> 2 of 3 | 0.0 / 14.8 / 12.2 | 102 -> 85 |
| scenI__dirty | 2 -> 2 of 3 | 0.0 / 12.8 / 11.4 | 75 -> 76 |
| scenI__dusk | 1 -> 1 of 3 | 0.0 / 7.4 / 6.0 | 38 -> 30 |
| scenI__fog | 2 -> 2 of 3 | 0.0 / 8.8 / 5.4 | 166 -> 149 |
| scenI__glare | 2 -> 2 of 3 | 0.0 / 12.8 / 16.8 | 120 -> 134 |
| scenI__jpeg20 | 1 -> 0 of 3 | 0.0 / 11.2 / 16.6 | 69 -> 109 |
| scenI__lowres | 1 -> 1 of 3 | 0.0 / 12.8 / 16.8 | 76 -> 116 |
| scenI__motion | 1 -> 1 of 3 | 0.0 / 21.2 / 11.6 | 117 -> 69 |
| scenI__night | 2 -> 2 of 3 | 0.0 / 5.6 / 10.6 | 53 -> 69 |
| scenI__noise | 1 -> 1 of 3 | 0.0 / 11.0 / 13.6 | 67 -> 61 |
| scenI__overexp | 2 -> 2 of 3 | 0.0 / 14.8 / 13.2 | 78 -> 75 |
| scenI__shake | 1 -> 1 of 3 | 0.0 / 17.4 / 13.6 | 114 -> 103 |
| scenI__underexp | 2 -> 2 of 3 | 0.0 / 13.8 / 12.4 | 77 -> 62 |
| scenJ | 1 -> 1 of 3 | 1.2 / 32.4 / 24.2 | 178 -> 141 |
