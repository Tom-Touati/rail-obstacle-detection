# v26c result (2026-12-11): the frozen marks are met, but they prove little; not for adoption

**After the independent review (`v26c_review_response.md`) this file was corrected.** The marks were weak: mark 1 could hardly fail, mark 4 ran on scenes already used, mark 3 passed by 0.2 m. The review also found two faults in the module that need a new test before any use:
holes cut off by the bottom edge of the picture are given a distance, and with the far crop running live the tested foot rule is overwritten. On the real ride the module adds only wrong rows.

v26c = v25 + blob objects without radar (v26b) + "a hole on a body that is reported already is no second object". Plan: `v26c_plan.md` (hashes in `v26c_plan.FROZEN.txt`), raw output `v26c_check.txt`, tested once on six new variants (204 frames).

| mark | v26b | v26c | |
|---|---|---|---|
| 1 rows too many (limit 2) | 0 | 0 | met, but it does not separate the two |
| 2 frames in which two rows are reported for two visible objects (C2, C4, C6; 102 frames) | 16 | 51 | met as written; frames in which the second object itself was found: 15 and 46 |
| (not a mark) rows that repeat an object v25 already reports | 1 | 5 | worse |
| 3 place error above 100 m, 90 % (limit 12 m) | 11.8 m | 11.8 m | met, narrowly |
| 4 scenes C-J: alarm distances of v26b kept, no new false place, off = byte-identical to v25 | | | met (ride and scene G, far crop off) |

The test shows that a second object within 10 m of a reported one is no longer swallowed. It does not show a cure of duplicates: the variants hardly produced any, "too many" was counted only beyond the number of real objects, and repeats went up from 1 to 5.
The second object's distance is poor: in C2 it stands 4 m behind the front one, at least 9 of 25 rows put it 13-16 m behind; in C6 all 4 are 6 m off. These miss the 5 m / 3 % rule. In scene F (seen) v26b's double row is gone.

## Report-only (changes no verdict): far crop from v25's finished runs, blob rows added afterwards
The composition gives the same rows as a live run on scenes F and J **without the far crop**. With the far crop live, v25's image alignment changes the blob distances as well (see the faults below); that configuration was never run.

**Scenes A-J, 15 min.** First steady alarm, v25 to v26c, by the wide rule (within 15 m or 10 %) and by the assignment's rule (5 m or 3 %):

| object | v25 | wide | 5 m / 3 % |
|---|---|---|---|
| beam H | never | 123 m | 123 m |
| beam J | never | 111 m | 111 m |
| box I | never | 159 m | 142 m |
| pole J | never | 46 m | 46 m |
| barrier F | 81 m | 144 m | 132 m |
| barrier D | 76 m | 145 m | 90 m |
| child I | 85 m | 128 m | 86 m |

(Far crop off; from `v26c_check.txt`. With the far crop v25 alarms on the child from 567 m, but not steadily.) Grey blocks, tripod C, branch, rock: never.
False alarms 163.6 s for v25, 163.8 s with v26b or v26c. Misplaced rows (within 15 m or 10 % of the object, outside 5 m or 3 %): v25 4.2 s, v26b 25.4 s, v26c 23.2 s. Two rows at one place: 0 / 6.2 / 10.6 s; 7.6 s of v26c's are the person beside the drum in scene E, a real second object.

**Ride, 2.6 min.** v25: no false alarm, persons from 669 and 415 m, tripod from 241 m. v26b and v26c change none of these and find nothing new. They add wrong rows:

| | v26b | v26c |
|---|---|---|
| no object within 15 m or 10 % | 5.2 s | 3.4 s |
| second row on a person | 2.8 s | 5.8 s |

* Frames 662-676: the near person again, 16 m too near. The hole runs down to a dark box at the person's foot; v25's person body ends 14 rows higher, just outside the rule's tolerance.
* Frames 749-777: the hole under the **near** person (13 m away) is cut off by the bottom edge of the picture; the module reads the edge as a foot at 30 m. These are the 5.8 s of "second row". (An earlier version of this file called it the far person.) v25 refuses such cut bodies, v26b / v26c do not.
* Frames 619-628 (3 rows): the cover of the point machine between the rails of switch 2, a real thing but not an obstacle.

**Ride without radar (a look):** v25's camera-only path has the persons from 286 and 183 m; v26c adds rows on them only from 151 m and nearer, many at the wrong place, and never sees the tripod.

## Faults found by the review, not fixed here (a change needs its own test)
1. Holes cut off by the bottom edge are used as if their foot were visible (`BlobTracks.update`, `BlobLayer.alone`).
2. With `V25_CROP=1 V25_STACK=1` and a radar object at 200-700 m, `BlobLayer.frame` recomputes the distance from the lowest row and drops the half-depth foot rule that was tested: 3 m (median) to 8 m (90 %) difference at 100-230 m on the ride.
3. A created object within 32 m is kept until passed even if the hole is gone; if the train stands, for ever. A hole that returns gets a second row.

## What this means
On pasted low objects that the radar does not report, the gain is clear (beam, box, pole, barrier F). On our one real ride there is no such object, and 9 s of wrong rows in 2.6 min are left. Recommendation: switched off by default, not for v27. Faults 1 and 2 first, then a new frozen test with the far crop live.
