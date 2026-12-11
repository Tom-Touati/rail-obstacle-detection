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

## CHECK (read once, after the choice)
| | v25 | 10th percentile | N14 |
|---|---|---|---|
| scenes J, A, E, matched plane: outside (clean / noisy) | 24 / 26 % | 24 / 29 % | **12 / 14 %** |
| rows inside | 151 of 198 | 146 of 192 | 189 of 215 |
| median error | +1.0 m | -0.9 m | +1.4 m |
| J child / A P1 / E person outside | 6 / 31 / 23 % | 30 / 24 / 22 % | 0 / 22 / 8 % |
| same scenes as they are (feet pasted 4 % too far) | 46 % | 20 % | 61 % |
| B, F, G as they are | 50 % | 28 % | 54 % |
| RailGoerl24, 24 standing persons, 162 rows: foot distance off by more than 3 % | 14 % | 7 % | 13 % |

RailGoerl24 says little: most rows are persons of 30-60 px, whose feet the mask finds (typical foot error 0 px); below 20 px the feet are
14 % of the height too high, but that is only 7 rows. Its moving-train recordings were not used: no odometry, distances off by 20-40 %.

## Ride, all radar removed (report only, chose nothing; one approach, two persons; reference = their radar places)
Outside: v25 66 %, 10th percentile 76 %, 25th percentile 74 %, N14 **84 %**. Typical error v25 -10 m, N14 -12 m: **too near**, not too far.
In the pictures the mask reaches the shoes; the real ground in front of these persons does not lie where the horizon model expects it
(near person: feet about 8-23 rows lower than predicted at 65-150 m). Leaning to the near side or remembering more views cannot repair that. With the radar on, the
ride has no camera-only rows, so N14 changes nothing there.

## Other ways to read the distance (DEV, same frames, matched plane; typical = median absolute error)
| | 20-60 m | 60-100 m | 100-200 m | 200-320 m |
|---|---|---|---|---|
| foot row, median of 15 (v25) | 2 % | 2 % | 4 % | 3 % |
| height, 1.7 m assumed | 15 % | 14 % | 11 % | 3 % |
| head row, 1.7 m assumed | 111 % | 94 % | 45 % | 8 % |
| size change over travelled distance | 10 % | 15 % | 17 % | 14 % |

A 1.1 m child at an assumed 1.7 m is reported 1.7 / 1.1 = 55 % too far. Size change needs no height, but is 4 to 7 times worse than the foot row.

## Uncertainty
`camera_range.estimate` also returns a standard deviation (debug output only): typically 1.5 m below 100 m, 4 m at 100-200 m, 10 m beyond. Its
80 % range holds the truth in 79-92 % of DEV rows, 66-84 % with extra jitter. It does not know about the ground slope seen on the ride.

## Verdict: no gain, not to be merged
The DEV rule (half) was missed, CHECK passed, the only real approach got worse. Two findings matter more than the method:
1. Scenes A-J paste feet on the rail-top plane, 4 % farther than the solution's ballast plane. That alone makes 50 instead of 21-24 % of
   v25's camera-only rows "wrong", and it is why the low percentile looked so good. `eval/inject_synth.py` `place()` needs the ballast plane
   (add (10994 - 10572) / Z rows) before anybody tunes a camera distance on them.
2. On real ground the next step is the ground line itself (slope ahead), not the feet. A first post-hoc look at the rail-band width at the feet, which
   needs no horizon: typical error -1 % at 40-100 m and -3 % at 300-420 m, but +33 % at 100-200 m, where the turnout widens the band.

Checks: switch off gives byte-identical files to v25 (scene B and ride, far crop off, cached masks); N14 costs 3 ms per person and frame.
The solution code entered git one commit after the DEV table (a .gitignore rule hid it); it was not changed in between.
