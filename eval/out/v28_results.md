# v28: v25 + N9 + N18 + person label. FAIL

Plan: `v28_plan.md` (frozen before any run with a part on). Tables: `v28_step1.md`, `v28_switch.md`, `v28_suite.md`. CPU replay of the whole solution with v25's stored crop maps; no live run, so no timing. `evaluate.py` was not read or run; the submission is unchanged.

**v28 fails its frozen marks and has more false alarms than v25. v25 stays the reference. The one part worth keeping is N9 alone (report only, see below).**

| mark | limit | v25 | v28 | |
|---|---|---|---|---|
| G1 false-alarm time, 83 packages | <= 329 s (v16) | 1150.8 | 1234.2 | fail |
| G2 hazards alarmed of 289 | >= 198 | 198 | 197 | fail (the child in `scenI__jpeg20`) |
| G3 wrong person rows | <= 9,724 | 9,724 | 10,021 | fail |
| G4 person on a switch, inside 200 m | not shorter than v25 | | not shorter in all 8 cases | pass |
| G5 causality, 4 cuts on the ride | identical | | identical | pass |

## The suite, all versions
The last two columns are report only: they were run after the choice and do not change the verdict.

| | v16 | v25 | v28 | N9 alone | N9 + N10 |
|---|---|---|---|---|---|
| all 83: hazards alarmed of 289 | 178 | 198 | 197 | 197 | 188 |
| all 83: false-alarm s | 329 | 1151 | 1234 | **929** | 890 |
| all 83: alarm s on true hazards | 5804 | 7443 | 7584 | 7584 | 8592 |
| all 83: persons alarmed, 200-700 m | 24 % | 40 % | 40 % | 40 % | 50 % |
| all 83: mean first 'person' m | 219 | 506 | 484 | 522 | 475 |
| all 83: wrong person rows | 2714 | 9724 | 10021 | 9836 | 12517 |
| scenes A-J: false-alarm s / hazards of 30 | 61 / 18 | 176 / 19 | 174 / 19 | 150 / 19 | 150 / 19 |
| 72 stress packages: false-alarm s / hazards of 256 | 268 / 157 | 971 / 176 | 1050 / 175 | **778** / 175 | 740 / 166 |

* **N18 and the label part cost 306 s of false alarm against N9 alone** (929 -> 1234). The label part changes no alarm, so this is N18's price, most of it on switch 2. Its benefit is the safety case: on a MAPPED switch the child's first steady alarm comes at 675 instead of 86 m,
  the person of scene A is alarmed for 28.8 instead of 26.2 s. Its latch never resets and three weak crop credits in 5 frames set it, so an empty switch with persons behind it loses its map point for good (on the ride at 691 m; 46 of v28's 51 false-alarm frames there exist only because of that).
* **N9 alone** takes 222 s (19 %) off v25's false alarms, keeps the alarm time on true hazards and the range, and loses one hazard: the child in scene I with strong picture compression, 2.4 s of alarm instead of 3.0 s and never steady (v25: steady from 320 m, v16: no alarm). On the ride switch 2 has 5 instead of 18 false-alarm frames; wrong person rows rise from 35 to 46 there and from 9,724 to 9,836 on the suite. It misses G1, G2 and G3 too.
* **N9 + N10** alarms persons in half of the frames at 200-700 m instead of 40 %, but loses 10 hazards of v25: the child and the rock of scene I in 4 packages each, the pole of H once, the ride's tripod once. In those 4 packages (dusk, night, motion blur, strong compression) the child gets no alarm at all, against 3.0 to 5.4 s in v25. That rules it out as it is.
* **N21 (one alarm per body)** did not help: the echo credited most often is often the empty one, so the one alarm lands there. The review also found a case in which a second body seen only in alternate frames is held down. It is off.
* **The label part** saves 147 wrong rows on A-J (1365 -> 1218), but has a fault found by the review: when the echo credited most often has not yet earned the label, nobody in that place gets it (22 ride frames with a real person). Not fixed, because v28 is closed.
* **No combination comes near 329 s.** By eye (28 of v28's longest errors; notes and pictures are in the night log, not in the repository): 9 of 16 false alarms are an empty echo holding the body of a nearer person or object that has no radar echo of its own, 3 are a camera-only person a few metres out of
  place. Of 12 silent persons 6 are visible but credited to another echo, 3 have no echo, 3 are hidden. Choosing between echoes can't repair bodies without an echo.

## Report only: objects without radar (v26d) on top of v28, scenes A-J
Hazards alarmed 19 -> 23 of 30, alarm time on true hazards 598 -> 658 s, false alarm 173.8 -> 180.8 s, ride one false-alarm frame more. `solution_v28_blob/`, `V26_BLOB=1`. v26d missed its own plan (a gate that hangs above the ground comes out 5-8 m too far).

## Checks
Parts off = v25: all rows equal on the 11 packages of step 1. v25 replayed on all 83 packages: 81 equal to its real run, 2 differ in a few rows. N9, and N10 with its own credit rule, equal their own branches byte for byte on scenes A and E. All 12 combinations were scored in step 1; the choice is printed at the end of `v28_step1.md`.

## Limits
Scenes A-J chose the parts; the 72 stress packages are cleaner, but they repeat the same approaches in other weather. Always taking N18 kept its price out of the choice rule, and the switch test looks only at its benefit: a gap in the plan. N9 removes all shared blobs from the nearer echo when one of them fits the
farther one better; with two bodies 25 m apart the nearer echo can lose both (review, synthetic). The live path of v28 was not run on a GPU.
