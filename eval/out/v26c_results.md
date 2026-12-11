# v26c result (2026-12-11): frozen test passed, but on the real ride it adds only wrong rows

v26c = v25 + blob objects without radar (v26b) + "a hole on a body that is reported already is no second object". Plan: `v26c_plan.md` (hashes in `v26c_plan.FROZEN.txt`), raw output `v26c_check.txt`, tested once on six new variants (204 frames).

| mark | v26b | v26c | |
|---|---|---|---|
| 1 rows too many (limit 2) | 0 | 0 | met, but it does not separate the two |
| 2 frames in which both visible objects are reported (C2, C4, C6; 102 frames) | 16 | 51 | met |
| 3 place error above 100 m, 90 % (limit 12 m) | 11.8 m | 11.8 m | met, narrowly |
| 4 scenes C-J: alarm distances of v26b kept, no new false place, off = byte-identical to v25 | | | met (ride and scene G, far crop off) |

The test showed the gain (a second object within 10 m of a reported one is no longer swallowed), not the cure of duplicates: the variants hardly produced any. In scene F (seen) v26b's double row is gone.

## Report-only (changes no verdict): far crop from v25's finished runs, blob rows added afterwards
The composition gives the same rows as a live run (checked on scenes F and J without the far crop).

**Scenes A-J, 15 min.** Alarms that v25 does not have or has later: beam H never to 123 m, beam J never to 111 m, box I never to 159 m, pole J never to 46 m, barrier D 76 to 145 m, barrier F 81 to 144 m; drum D 0.45 to 1.00 of the frames at 30-200 m, child I 0.27 to 0.59. A and B: no change. Grey blocks, tripod C, branch, rock: never.
False alarms 163.6 s for v25, 163.8 s with v26b or v26c. Misplaced rows (within 15 m or 10 % of the object, outside 5 m or 3 %): v25 4.2 s, v26b 25.4 s, v26c 23.2 s. Two rows at one place: 0 / 6.2 / 10.6 s; 7.6 s of v26c's are the person beside the drum in scene E, a real second object.

**Ride, 2.6 min.** v25: no false alarm, persons from 669 and 415 m, tripod from 241 m. v26b and v26c change none of these and find nothing new. They add wrong rows:

| | v26b | v26c |
|---|---|---|
| no object within 15 m or 10 % | 5.2 s | 3.4 s |
| second row on a person | 2.8 s | 5.8 s |

* Frames 662-676: the near person again, 16 m too near. The hole runs down to a dark box at the person's foot; v25's person body ends 14 rows higher, just outside the rule's tolerance.
* Frames 749-777: the far person again, 8-12 m too near, while the train stands.
* Frames 619-628 (3 rows): the cover of the point machine between the rails of switch 2, a real thing but not an obstacle.

**Ride without radar (a look):** v25's camera-only path has the persons from 286 and 183 m; v26c adds rows on them only from 151 m and nearer, many at the wrong place, and never sees the tripod.

## What this means
On pasted low objects that the radar does not report, the gain is clear. On our one real ride there is no such object, so all that is left there are 9 s of wrong rows in 2.6 min. Recommendation: keep it switched off by default; do not merge it into v27 as it is.
