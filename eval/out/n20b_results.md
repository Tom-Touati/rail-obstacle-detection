# N20b: the average of both networks as the far-crop person term

Plan frozen first (`n20b_plan.md`); nothing was changed after the first number. Tables: `n20b_tables.md`. Code `solution_n20/` (N9 + `tiny20.py`, switch `N20_AVG`) and `eval/n20/`. `evaluate.py` was not read or run.

**FAIL: 2 of 3 marks missed.** The average cuts the suite's false-alarm time by 44 %, but it also takes alarms away from real hazards.

| 83 packages | false-alarm s | hazards alarmed of 289 | persons with an alarm, 200-700 m | 200-400 / 400-700 m | wrong person rows | mean first steady alarm |
|---|---|---|---|---|---|---|
| v25 (equal to its final test) | 1150.8 | 198 | 39.5 % | 56.6 / 26.7 | 9724 | 526 m |
| N9 alone | 928.6 | 197 | 39.8 % | 55.7 / 27.8 | 9836 | 536 m |
| **N20b = N9 + average** | **517.6** | **179** | **30.2 %** | 50.2 / 15.1 | 5154 | 387 m |
| mark | at most 742.9: met | at least 194: **missed** | at least 39.8 %: **missed** | | | |

| group, N9 -> N20b | false-alarm s | hazards | persons 200-700 m | wrong person rows |
|---|---|---|---|---|
| scenes A-J (10) | 149.6 -> 91.0 | 19 -> 18 of 30 | 34.9 -> 27.7 % | 1250 -> 608 |
| A-J stressed (54) | 736.8 -> 403.0 | 121 -> 104 of 202 | 36.8 -> 26.3 % | 6158 -> 2856 |
| ride stressed (18) | 41.2 -> 22.4 | 54 -> 54 of 54 | 46.6 -> 38.1 % | 2382 -> 1666 |
| ride (report only) | 1.0 -> 1.2 | 3 -> 3 of 3 | 64.2 -> 57.3 % | 46 -> 24 |

Ride, first steady alarm near / far person: v25 686 / 657 m, N9 686 / 677, N20b **447 / 482**: the early alarm is gone, about back to v16 (445 / 428).

## The evidence weight
Average m of N6's curve and the network's calibrated log-odds, then a monotone curve fitted on N20's DEV outside data (355 persons, 1,700 clear places). Log-odds added: below 450 m 0 up to m = 0.5, 1.4 at 1.75, 2 from about 2.2; from 450 m 0.5 at 0.25, 1.1 at 1, 2 from about 1.4. At most 2.0, as v25. v25 adds 1.4-2.0 as soon as its score passes 0.002.

## Why it fails
* **What it does well:** switch 2 false-alarm frames 2906 -> 935, wrong person rows halved. The network only accepts a body of the right size for the distance.
* **Children.** They look like adults farther away. Alarm share of children at 200-700 m 21 -> 4 %; 14 of the 18 lost hazards are in scene I (1 clean, 13 stressed), the scene with the child; 3 are in scene A, 1 in H.
* **The ride's real people and dark, foggy or blurred pictures.** N20 already missed them beyond 500 m. Persons with nobody in front of them: 400-700 m 30 -> 18 %.
* **Borrowed alarms.** Persons hidden behind a nearer one lose too (36 -> 27 %): the body in the crop was the nearer person's, so this part of the loss is correct, but it is not the main part.
* v25's early alarms rest on very weak answers (score above 0.002). My reading, not measured: with a radar echo already there, even a weak answer is worth something. The outside test asked for 1 false in 1000 places without any radar, which is a stricter question than the solution asks.

## Is it at least the better ranking? Not clearly (post hoc)
The same rows with other alarm levels: at about 518 s of false alarms, N9 with the alarm from 40 % keeps **192 hazards and 33.9 %** of the person frames, N20b at 30 % only 179 and 30.2 %. At low levels the order turns: N20b with the alarm from 20 % has 800 s, 215 hazards and 49.3 %, better than N9 at 30 % on all three. That level lies close above what radar alone gives, was seen on these scenes, and proves nothing.

## Use
* Do not replace v25's step by this average.
* If fewer false alarms are wanted, raising the alarm level of N9 is cheaper and loses less. It needs its own frozen test.
* The network may still serve where it is strong: as a **veto on size** (a body much too tall for the echo's distance belongs to someone nearer), never for bodies that are too small. Test on new scenes.
* Children need their own training examples: people of 0.9-1.4 m at the distance of the echo, not scaled to 1.7 m. N20's training scaled every person by his own height, so it never saw a small person at a given distance.

## Checks
* Both switches off: v25's rows byte for byte on A, E, J and the ride (line endings aside). v25's totals equal its final test.
* 24 files were computed on both servers: all identical. No crop or network map was missing.
* Cached network maps per package: 83 files, 116 MB, keys as in `eval/n20/score_pkgs.py`; kept on the GPU server in `n20b/cache20`.
* Limits: the network saw clear ride background of frames 0-449 in training, and all scenes are pasted on that ride. The packages are 11 base scenes under different conditions, not 83 independent tests.
