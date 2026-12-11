# v27: v25 + v19 + v20, closed after step 1

Plan: `v27_prereg.md` (frozen) and `v27_amendments.md`. Full table: `v27_step1.md`. `evaluate.py` was not read or run; the submission is unchanged.

**Result: no v27 candidate is proposed.** The two parts that pass change almost nothing, the part with a real use (v20's speed) misses a limit narrowly. The final suite and the live run (step 2) were not started: the work moved on to v28.

| part on top of v25 (ride + 8 packages) | verdict | what it does |
|---|---|---|
| v19: 0.16 floor at mapped structures, lost still objects kept | pass | no alarm changes; switch 2 gets a low-confidence row in 66 % of the ride's frames (v25 13 %) |
| v20 rule: a person blob that nearer persons explain is no class evidence | pass | wrong person rows 1109 -> 1082 on the packages, 35 -> 34 on the ride; nothing else |
| v20 cropped fp16 masks | fail P2, P3, P4 | wrong person rows on the ride 35 -> 60; farther person 657.0 -> 651.9 m (limit 652.0) and as 'person' 650.2 m |
| v20 complete | fail P3, P4 | the same two misses, 0.1 m and 1.8 m over the limit; switch 2 alarms 18 -> 12 frames, wrong person rows 35 -> 26, tripod alarmed 31 -> 81 % at 200-400 m; packages: hazards 17 -> 18 of 29, false alarm 172.8 -> 170.2 s |
| N6's graded far-crop curve | fail P3 to P7 | false alarm 172.8 -> 104.0 s, but the range gain of v25 on the ride is gone (684 / 655 -> 444 / 427 m) |

* With all parts off the output is v25's, byte for byte (ride and scenes A-J against its final run); with the far crop off too it is v16's. All seven variants pass the causality check.
* v25 itself on these 8 packages: false alarm 172.8 s against 66.6 s in v16, wrong person rows 1109 against 205.
* The far crop repairs v20's late 'person' label of the farther person (372 m without it, 649 m with it).
* **Speed stays open.** v25 takes 401 / 476 ms per frame live (its own measurement), the frames come every 200 ms. v20's masks are the only known way down (322 -> 204 ms for v16). On quality they are level with v25 except for 3-4 frames of the farther person's
  first alarm, so the limit, not the part, deserves a second look by a person. It was not softened here.
* By eye (24 errors on the ride; notes and pictures are in the night log, not in the repository): every switch 2 alarm and every 'person' label on the tripod has the box on one of the two real persons. The fault is the credit between radar echoes, not the masks. This led to v28.
* Not done: step 2 (83 packages, live run), the v27 picture grid.
