# v26d plan (2026-12-11), the last step; frozen before any of the test scenes is segmented or run

v26c stands as "not for adoption". v26d repairs the faults found in its review. If it fails, the work stops there.

## Changes (switch `V26_BLOB=1`, off = v25)
1. A hole cut off by the bottom edge of the picture gets no distance and starts nothing; it only keeps an object alive that was placed before.
2. With the far crop running live, the alignment shift is added to the half-depth foot instead of replacing it.
3. An object below the picture's edge is carried for at most 25 frames (5 s) without its hole, also while the train stands.
4. The place is one point on the line, held by the odometer: the average over all calm measurements with weight 1 / distance^4. While the horizon is more than 4 rows off its 3 s median nothing is measured and nothing starts. A place needs 5 measurements that agree within 3 % (at least 2 m).
5. An object is reported only once 4 rows of foot error are worth at most 5 m: 117 m in our camera. This gives up the earlier alarms (to 159 m), most of which missed the 5 m / 3 % rule.
6. A hole that starts up to a third of a person's height below the body v25 reports still belongs to that body (the network often leaves out the legs). **This need was seen on the ride** (frames 662-676), so the ride cannot confirm it.

Set on DEV only: scenes C-J (far crop off) and the 12 outside sequences. DEV result: beams 99 and 97 m, box 107 m, barriers 91 and 107 m, poles 41 m (5 m / 3 % rule); wrong rows 2.2 s in the 9 min without scenes E and G (there the second rows are real second objects); no false place outside in 1553 m.
The live far crop was tried once on 70 frames of scene J, only to see that it runs.

## Test, once, on the GPU server with the far crop live (`V25_CROP=1 V25_STACK=1`)
Six new scenes (`eval/v26d_scenes.py`, 112 frames each, object 175 m ahead at the start, no radar echo, on the ballast plane; the beam on the rails): T1 beam, T2 box 0.4 m, T3 pole 2 m, T4 closed gate 1.3 m high (new drawing), T5 drum, T6 orange barrier. Looked at: one frame of each, no output. Plus the ride, live; its frames 0-449 count as clear running in mark 2.
v25 = the same run without the blob rows (checked on T4 against a v25 run).

## Marks
1. At least 4 of the 6 object types get a steady alarm (8 of 10 frames, 5 m / 3 % rule) that v25 never gives, or 30 m earlier than v25.
2. Wrong rows of blob objects (misplaced = outside 5 m / 3 % of every object, nothing there, or a second row on an object v25 reports) at most 5 s per 10 min over the six scenes and the clear ride 0-449 (3.7 min, so at most 1.9 s). Counted by `eval/v26d_count.py`.
3. Ride, whole: at most 1 s of rows without an object (farther than 15 m or 10 % from every object). Report-only material, but the mark counts. Second and misplaced rows on the two persons are reported beside it.
4. On T4 the rows without the blob rows equal v25's run.
Limits stated now: pasted objects again; all six backgrounds are the same straight track; the ride has been looked at many times.
