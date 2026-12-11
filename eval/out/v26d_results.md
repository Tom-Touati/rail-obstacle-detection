# v26d result (2026-12-11): NOT PASSED, 3 of 4 marks met; the work on v26 stops here

Frozen plan `v26d_plan.md`, tested once with the far crop live on the GPU (18 minutes in all, beside another job).

| mark | result | |
|---|---|---|
| 1 at least 4 of 6 object types alarmed that v25 never alarms | 6 of 6, v25 none | met |
| 2 wrong rows at most 5 s per 10 min (six scenes + clear ride, 3.7 min) | **11.8** (4.4 s, all on one object) | **failed** |
| 3 ride: at most 1 s of rows without an object | 0.2 s | met |
| 4 without the blob rows identical to v25's run | T4 and the whole ride identical | met |

First steady alarm (8 of 10 frames, 5 m / 3 % rule), objects the radar does not see; v25 never alarms on any of them:
box 108 m, beam 83 m, closed gate 54 m (91 m by the wide rule), pole 53 m, drum 51 m, barrier 49 m.

**The failed mark is the gate.** Its lowest bar hangs about 15 cm above the ground, so the hole starts too high and the place comes out 5-8 m too far from 110 to about 60 m. A real gate, and anything that does not stand on the ground, does the same. The other five objects and the clear stretch had no wrong row.

**Ride:** the wrong rows of v26c (3.4 s without an object, 5.8 s second rows) are gone except one frame on the cover of the switch motor. Persons and tripod are as with v25. Part of the fix was found on this ride, so it does not confirm itself.

**Drum and barrier came late.** Their holes were there in every frame from 130 m, the place right within 7 m and mostly within 4 m, but the new check "measurements agree within 3 %" looks at up to 60 past measurements, the far ones included, and let them through only at 54-64 m. Looked up after the test; not changed.

Limits: pasted objects, one straight track, 3.7 minutes. Grey blocks, tripod, branch and rock stay invisible (earlier steps). Not adopted, no pull request; #192 stays as documentation of v26 to v26c.
