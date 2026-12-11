# N10 amendments and log (dated)

## A1 2026-12-11 01:30, after a first look at 10 DEV runs (A and F stress only), before any CHECK score
Asked by the main conversation: why are scene A P1 (430, 340 m) and the child of scene I (250, 150 m) at 16 %? Real crops for these frames (`eval/n10/real_crops.py`, unchanged network, on the CPU):

| object | crop made | crop score (mean of 3) | credit | whole-frame sum | v25 |
|---|---|---|---|---|---|
| A P1 430 m, 18 px | yes | 0.016 (weak, over the threshold) | to another echo | -3.45 | 16 % |
| A P1 340 m, 23 px | yes | 0.39 | own, but not added because the whole frame saw a person in this one frame | -1.70 | 16 % |
| I child 250 m, 32 px (real height 21 px) | yes | 0.24 | to switch 2 or a ride person | -0.95 | 16 % |
| I child 150 m, 52 px (real height 35 px) | no, v25 stops at 200 m | 0.23 if a crop is made (map maximum 0.94) | own | -2.21 | 16 % |

So the network is not the limit at these places; the credit rule (d), the sinking whole-frame sum (c) and the 200 m stop are. Scene I is a CHECK scene: these four frames were looked at for the diagnosis, nothing was set on them.
Changes to the plan: (1) change 2 limits "nothing seen" at every size measured in the outside windows (up to 53 px = 150 m and beyond), not only where a crop was made. Detection rate of the whole frame at 24-53 px in the DEV windows: 41 %.
(2) Change 3 also covers what happens to the carried evidence when no new crop is made (nearer than 200 m): fade as fast as before, or hold longer.

## A2 2026-12-11 01:50: cause (e), the rail-width rule (requested by the main conversation), before any CHECK score
(e) = credit given, and the alarm would be on without the rail-width points. Beyond 495 m the cue table gives blobs 0 points, so the whole-frame sum there is the width rule alone.
Measured on the DEV scenes (`eval/n10/width_info.py`): the same frame and place with and without a pasted object, and as a control empty places of the same scenes (only saved and segmented again):

| person px (range) | width cell changes, place with object | control, empty place | table points per frame at the object |
|---|---|---|---|
| 10-13 (609-791 m) | 56 % | 66 % | -0.18 |
| 13-16 (495-609 m) | 54 % | 56 % | -0.31 |
| 16-20 (396-495 m) | 50 % | 37 % | -0.32 |
| 20-25 (317-396 m) | 44 % | 32 % | -0.01 |
| 25-45 (176-317 m) | 28-42 % | 20-30 % | about 0 |

Below 16 px saving and segmenting the picture again changes the cell as often as an object does, so it says nothing about the object; at 16-20 px the difference is small (13 points) and the rule still counts against a real object. From 20 px on its points are about 0.
Change added (switch N10_WIDTH_OFF_PX = 20): no width points where a person is under 20 px (beyond 396 m). Order of the iterations: 1 carry, 2 width rule, 3 better eye, 4 credit to another echo, 5-6 reserve.

## A3 2026-12-11 02:00: input curve (requested by the main conversation), before any CHECK score
Iteration 1 compares four inputs for one look: v25's step (2 above its threshold, 0 below), my steps from 150 DEV clear places, and N6's graded curve (1000 new clear places, DEV half) on the newest crop or on the mean of 3 crops.
N6's curve is for persons; here it is turned into "object = half person, half a thing that scores like a clear place": ln(0.5 e^v + 0.5), never below -0.69, capped at 3. Chosen on DEV by the same rule.

## A4 2026-12-11 02:05, before the credit rule is chosen
The only DEV echo that shares a body is scene A's phantom, which stands BEHIND a person; a rule "the nearest echo wins" would look perfect on it and fail at a switch in front of people. So the credit rule (change 3) is also read on invented echoes
50-60 m IN FRONT of a person (A at s = 540, F at s = 717). They are reported apart and do not count in the false-alarm total of rule 2.

## A5 2026-12-11 02:20: iterations 1-4 on DEV (49 runs: A 7 and F 10 stress versions, H 5; 34 person approaches of 4 pasted persons), before any CHECK score
Constants: memory 15 frames; N6 curve capped at 2 (v25's own limit for one crop term), because with cap 3 and memory 20 the clearing-time rule (5 s) fails (7 s). The own steps stop at 3 by construction. Clearing time now 3.4-3.8 s from 15 px up (4.6 s at 12 px).

| iteration | steadiness % | first steady alarm m | share 700-100 m % | 400-700 m % | false-alarm s: shared body + empty track (echo in front of a person, apart) | other obstacles share / steadiness % | DEV verdict |
|---|---|---|---|---|---|---|---|
| v25 | 50.7 | 568 | 44.1 | 32.3 | 260 + 64 (183) | 13.2 / 14.0 | |
| 1 carry, v25's step as input | 59.4 | 514 | 43.5 | 30.6 | 264 + 54 (186) | 13.2 / 15.0 | fails rule 3 |
| 1 carry, N6 curve, newest crop | 64.7 | 390 | 34.9 | 15.4 | 195 + 6 (132) | 8.8 / 13.1 | fails rules 3, 4 |
| 1 carry, N6 curve, mean of 3 | 64.0 | 432 | 36.8 | 18.9 | 216 + 7 (145) | 9.7 / 12.9 | fails rules 3, 4 |
| **1 carry, own steps** | **63.3** | 495 | 45.8 | 35.8 | 284 + 15 (234) | 13.7 / 15.8 | **accepted** |
| 2 + width rule off under 20 px (N6 mean of 3) | 62.1 | 535 | 49.7 | 46.8 | 387 + 13 (289) | 14.6 / 17.3 | fails rule 2 |
| 3 + better eye | 69.0 | 544 | 56.6 | 53.3 | 394 + 32 (318) | 16.4 / 20.3 | fails rule 2 |
| 4 = 1 + 2 + credit to the nearest echo whose averaged size fits (within 0.4 in ln) | **68.7** | 496 | 52.7 | 49.1 | 298 + 20 (179) | 10.5 / 14.2 | **accepted** |

The N6 curve gives the fewest false alarms on empty track, but alone it loses far alarms. Muting the width rule or the sinking sum only helps when the credit question is settled too: without it the empty echo that shares the body stays on just as steadily.
Iteration 4 was the best of about 30 combinations on 4 persons, so its DEV numbers are too good; neighbours (size limit 0.35-0.5, memory 10-20) give 64-70 % and 287-335 s. CHECK is read once, for iterations 1 and 4, when scenes B, D, E, G, I are complete.

## A6 2026-12-11 02:30: iteration 5, hysteresis on the alarm (DEV, 61 runs: H now 9 stress versions), before any CHECK score
After 5 alarm frames in a row the alarm holds until the confidence falls under a lower limit.

| | steadiness % | 700-100 m % | 400-700 m % | false-alarm s counted | echo in front of a person (apart) |
|---|---|---|---|---|---|
| v25 | 50.7 | 44.1 | 32.3 | 382 | 183 |
| iteration 4 | 68.7 | 52.7 | 49.1 | 337 | 179 |
| + hold until 27 % | 73.0 | 55.6 | 52.3 | 352 | 226 |
| + hold until 25 % | 75.2 | 57.3 | 54.4 | 371 | 265 |
| + hold until 20 % | 82.0 | 62.6 | 57.9 | 404 | 309 |

The first two pass the letter of the rule. Not adopted: with the echoes in front of a person included, false alarms are above v25's again (578 and 636 s against 565 s), so it only buys steadiness with false-alarm time. The switch stays in the code (hold_off, 0 = off).
**Final candidate: iteration 4.** The sixth iteration is not used.

## A7 2026-12-11 04:50: picture rule, written before CHECK is read
Four fixed distances (600, 450, 300, 150 m). Row 1: the ride's nearer person (the case that started this; report only). Row 2 (the failure): the CHECK person approach in a clean scene with the smallest gain in steadiness. Row 3: the false echo of the clean CHECK or DEV scenes with the most false-alarm seconds under N10.

## A8 2026-12-11 04:55: CHECK, read once (55 runs, 48 approaches of 6 persons)
| | steadiness % | clean scenes % | first steady alarm m | 700-100 m % | 400-700 m % | switch-offs | false-alarm s of 3733 |
|---|---|---|---|---|---|---|---|
| v25 | 57.6 | 65.7 | 559 | 51.4 | 38.0 | 17.7 | 278 |
| iteration 1 | 61.0 | 72.6 | 469 | 46.8 | 29.4 | 3.3 | 132 |
| iteration 4 | 62.5 | 80.3 | 502 | 52.6 | 43.5 | 3.2 | 189 |

Both meet the CHECK condition (steadiness up, false alarms not above v25). The gain is a third of the DEV gain (+5 against +16 points) and 48 approaches are only 6 persons. Iteration 1 loses far alarms. Iteration 4 stays the candidate.
