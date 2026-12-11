# v26 part B, result (2026-12-11): CHECK NOT PASSED

v26 = v25 + "what hides our own rail is an object" (`solution_v26/railblob.py`, switch `V26_BLOB`). Off = byte-identical to v25 (full ride and scene H, far crop off).
Protocol: `v26_partB.md` + amendment 1, both hashed before scoring; code state hashed before CHECK (`v26_partB_state.FROZEN.txt`). CHECK was run once. Raw output: `v26_partB_check.log`.

## Marks (CHECK)
| mark | v25 | v26 | result |
|---|---|---|---|
| 1 low / non-person objects found (share of frames, mean over objects) | 37 % | 62 %, both 64 % | +25 points, wanted +10: met |
| 1 false blobs per 100 clear frames | 6.5 | 17.1 (limit 8.5) | **failed** |
| 2 steady at least 20 m farther for 2 of 5 scene objects (both against v25 alone, counted from 200 m) | | box never to 144 m; drum and barrier +2 m; block 0; rock never | **failed** (1 of 5) |
| 3 persons on our track | 71 % | blobs 79 %, both 79 % | met |
| 4 switch, parallel and blade frames | T 16.7, P 0, blades 0 | T 33.3, P 14.3, blades 0 | **failed** |
| 5 no false camera-only object on the clear ride stretch and in scenes G, I | | none (one row is the box itself, 13 m off) | met |

Scene I (seen before in the N13 picture): box 0 to 72 %, rock 0 to 1 %. Scene G (unseen): drum 84 / 89 %, barrier 60 / 60 %, block 21 / 7 %. Real objects: ladder 0 / 64 %, person lying across 20 / 100 %, wheelchair 62 / 75 %, bicycle 90 / 90 %.

## Where the false blobs come from (looked at after the verdict; nothing was changed)
* None on our own camera: 0 on 40 clear / blade frames and 0 on 281 frames of the clear ride stretch, DEV and CHECK alike. All are on single outside pictures, where the track line has no history.
* 11 of 21 are on OSDaR23 sequence 18: my test calibrated its track line from switch pictures and got a lateral offset of -3.5 m, which is impossible. A fault of the test, for v25's 3 false ones there too.
* Two are a real locomotive standing on our track in pictures labelled only "switch"; v25 "fails" on it as well.
* The remaining 8 to 10 are real failures: thin slivers along one rail, the last rows before the mask ends, and three frames where the line follows the wrong rails at a switch (recording 54).
* The threshold was too low: in amendment 1 I counted outside pictures out to 39 m, the part B definition goes to 52 m. With the part B range the same threshold gives 4.0, not 1, false per 100 on DEV.

## Post-hoc, not a verdict: without OSDaR23 18, locomotive labelled (113 clear frames)
v25 2.7 false per 100; v26 8.8; still above the limit of 4.7, so marks 1 and 4 fail either way. At the **same number of false blobs as v25** (score 0.107): v26 alone finds 45 %, both together 57 %, v25 40 %
(objects counted from 350 m). The ladder and the lying person stay (64 %, 90 %), the box drops to 3 %. Table per object with first steady distance: `v26_partB_posthoc.txt`.

First steady distance, v25 / v26 / both (v25 not cut at 200 m): barrier D 337 / 160 / 337 m, drum D 218 / 149 / 218, beam H 267 (short) / 134 / 267, pole 55 / 50 / 55, drum G 336 / 171 / 336, barrier G 337 / 179 / 337, block G 126 / - / 126, box - / 144 / 144, child I 120 / 133 / 133.
The network's other labels see large objects much farther than the hole does; the hole adds small and flat things.

## Whole system in the scenes (no far crop; alarm = confidence 0.3 in 8 of 10 frames)
| object | v25 | v26 |
|---|---|---|
| beam H (DEV) | never | 119 m, without radar |
| barrier D (DEV) | 76 m | 123 m, without radar |
| box I (CHECK) | never | 144 m, without radar |
| child I (CHECK) | 85 m | 130 m |
| drum D 0-100 m (DEV) | 0 % of frames | 100 % |
| block, tripod, branch, rock | never | never: the network paints rail over them at every distance |
False alarms: no new places in C, D, G, H, I; the blob object itself is up to 13 m off for its first 1-2 s (+1.4 to +1.8 s in D, I). Cost: about 11-17 ms more per frame on a busy CPU.

## How often there is a hole at all
Share of frames in which at least a quarter of the object is below the limit (0.5 mask / 0.8 / 0.9 probability): barrier D 0.93 / 0.94 / 0.94, drum 0.93 / 0.95 / 0.96, beam 0.21 / 0.48 / 0.57, box 0.39 / 0.73 / 0.83, pole 0.20 / 0.25 / 0.28,
block 0 / 0.01 / 0.02, tripod, branch, rock 0. The stored rail maps are graded (0-255).

## What follows
v26 is not adopted, no pull request, scenes A-J and the suite were not run. The part that held everywhere on our own camera is the steady blob object without radar. To claim it, it needs its own frozen test on material not used here
(scenes E, F, J were never looked at with v26), with the threshold set on the full judged range and outside sequences with real history instead of single pictures.
