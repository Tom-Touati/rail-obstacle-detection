# N14 results (distance of persons only the camera sees)

## DEV (scenes B, F, G; matched plane; choice made here, before CHECK was read)
Outside = camera-only rows outside max(5 m, 3 %) of their own person; noisy = extra horizon jitter, 10 seeds; score = mean of both.

| iteration | variant | outside clean / noisy | score | rows inside | median error |
|---|---|---|---|---|---|
| 0 | v25, median of 15 | 24 / 31 % | 27.5 | 421 of 557 | +0.8 m |
| 1 | 25th percentile | 31 / 32 % | 31.8 | 431 of 625 | -0.4 m |
| 1 | 10th percentile | 35 / 38 % | 36.4 | 357 of 550 | -1.2 m |
| 2 | fit, last 40 rows | 22 / 29 % | 25.5 | 483 of 621 | +1.1 m |
| 2 | fit, all rows, leaning near 0.7 | 19 / 25 % | 21.6 | 511 of 629 | -0.2 m |
| 3 | height 1.7 m assumed | 50 / 58 % | 54.0 | 103 of 207 | -3.8 m |
| 3 | size change over distance | 33 / 25 % | 29.0 | 62 of 93 | +0.2 m |
| 4 | painted feet replaced by head + learnt height, leaning 0.6 (6 seeds) | 12 / 20 % | 15.9 | 543 of 616 | -0.2 m |
| 4 | same, only where the head fits (6 seeds) | 14 / 21 % | 17.5 | 544 of 631 | +0.1 m |
| **5** | **painted frames left out, leaning 0.6 = `solution_n14`** | 14 / 24 % | **18.5** | 538 of 622 | +0.3 m |

Chosen by "simplest within 2 points of the best". The frozen DEV rule (score at most half of v25's, 13.8) is **not met**: a third fewer
rows outside, 28 % more rows inside. CHECK is still read once, to say how real the gain is.
With the scenes as they are (feet pasted 4 % too far): v25 50 %, 25th percentile 35 %, 10th percentile 28 % outside.
