# v26b result (2026-12-11): NOT PASSED as frozen, 3 of 4 marks met, the distance mark missed by 0.9 m

v25 + one thing: a hole in the expected rail seen in 6 of the last 10 frames at one place on the line becomes an object without radar (60 %). Plan and hashes: `v26b_plan.md`, `v26b_plan.FROZEN.txt`; raw output `v26b_test.txt`; tested once.

| mark | result | |
|---|---|---|
| 1 gains | scenes: beam J never to 111 m, barrier F 81 to 144 m, pole J never to 46 m, child J 125 to 138 m, no object nearer than v25. Outside: closed gate 9 m and 12 m, person lying 8 m (v25: nothing) | met |
| 2 new false alarms | our camera 0 s in 4.5 min (scenes E, F, J); outside 0 s in 911 m of driving (5.7 min moving, 8.7 min in all), switches and curves included: none | met |
| 3 place error | scenes below 100 m: 90 % within 2.1 m (limit 5); **above 100 m: 12.9 m (limit 12)**; outside at most 1.3 m (limit 3) | **missed** |
| 4 switched off | byte-identical to v25 (ride, scene E; far crop off) | met |

*Correction (same day): the next sentence is wrong about the cause. The feet are not hidden; the horizon taken from the INS pitch moves by 9 rows within 2 s (`v26c_plan.md`).*
The distance miss is one object: in scene F the person 114 m behind the barrier has hidden feet, so the hole starts too high and the place is 13 m too far; the row lives on for 1.8 s beside the correct radar row. Without it the largest error above 100 m is 7.4 m (looked up after the test, not a verdict).
Under the 5 m / 3 % rule the new rows are misplaced for 3.2 s more than v25's in 4.5 min (about 7 s per 10 min), and two rows sit on one object for 2.0 s. The alarm distances under that rule: beam 111 m, barrier 132 m (v25 81), pole 46 m, child 138 m (v25 121).

Not gained: grey blocks in E and F (the network is fully sure of rail; v25 has a radar row there at 16 %, no alarm). Scene E: no change at all. Outside the person is seen from 8 m only (40 m in our lens); at 21 m the network paints rail over them. The gate's hole is there from 26 m, but at 1 frame per second six sightings take 18 m.
Cost: 13 to 25 ms more per frame on a CPU running at twice its load. Outside there is no odometer: travel comes from the ballast texture; reverse runs are played backwards.

DEV, rule and the images looked at: `v26b_plan.md`. Second look, 21 images of the test (`eval/v26c_errors.py`): gate 5 (hole clear in all, late in 2), person lying 3 (none at 21 m, weak at 14 m, clear at 11 m), blocks 2 (no trace), beam 2 (clear, thin), barrier 2, pole 1, child 1 and person 1 (clear), clear places with switch or curve 4 (line on the track to at least 20 m, no hole).

Not run, because the test did not pass: scenes A-J and the ride, the suite. No pull request.
