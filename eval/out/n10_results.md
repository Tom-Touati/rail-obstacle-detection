# N10: keep the far alarm on (results)

Plans frozen before scoring: `n10_plan.md`, `n10b_plan.md` (SHA-256 in the .FROZEN files); log with every iteration: `n10_amendments.md`. Code: `solution_n10/` (switches off = v25 byte for byte on the ride, scene A rain, scene F glare), `eval/n10/`.
`evaluate.py` was not read or run. Picture: `n10_grid.png` (kept outside the repository, with the other pictures).

**Verdict.** N10 (iteration 4) meets its frozen rule on DEV and CHECK, but the gain on CHECK is small and on new material it costs false alarms. N10 + N16 + N18 fails its frozen rule (false alarms). Neither should replace v25 alone. The main cause, one body claimed by several echoes, is not solved here.

## 1. Why the alarm goes off again
Frames at 400-700 m after the first steady alarm with the alarm off:

| cause | ride (2 persons, 208 frames) | DEV (A, F: 2,897 frames) |
|---|---|---|
| (a) crop score low for more than 2 s | 0 % | 1 % |
| (b) crop saw the person within the last 2 s, evidence not carried | 15 % | 13 % |
| (c) credit given, whole-frame "nothing seen" too strong | 0 % | 0 % |
| (d) crop saw the person, credit given to another echo | **83 %** | **80 %** |
| (e) credit given, the rail-width points alone keep it under 30 % | 2 % | 6 % |

Repairing (d) alone would switch on 85 % of the ride's off frames (DEV 67 %), carrying the evidence alone 17 % (13 %).
P1 of scene A at 340 m: the crop sees it clearly, the whole-frame sum is too low and v25 adds no crop points in a frame where the whole frame shows a person. At 430 m its crop score is weak and goes to another echo. The child of scene I at 250 m: seen, credit to another echo. At 150 m v25 makes no crop (limit 200 m); a crop made there for this check sees the child (map maximum 0.94).

## 2. What N10 changes
1. Crop evidence is a running average per echo (15 frames, score steps from outside pictures). 2. No rail-width points where a person is under 20 px (beyond 396 m): there the width cell changes about as often without an object as with one.
3. When several echoes claim one body, the nearest echo whose expected height fits the body over time gets it. An alarm held by the crop alone is off 3.4-3.8 s after the crop shows nobody (4.6 s at 12 px).

| | steadiness % (first steady alarm to 100 m) | 400-700 m % | switch-offs | first steady alarm m | false-alarm s |
|---|---|---|---|---|---|
| DEV v25 / N10 (44 approaches, 4 persons) | 49.1 / **64.9** | 31 / 49 | 12.4 / 1.9 | 560 / 509 | 569 / 517 of 4,238 |
| CHECK v25 / N10 (48 approaches, 6 persons) | 57.6 / **62.5** | 38 / 44 | 17.7 / 3.2 | 559 / 502 | 278 / 189 of 3,733 |

DEV was the best of about 30 combinations, so CHECK is the fair number. Not adopted: limiting the "nothing seen" sum and hysteresis (both cost false alarms); N6's graded curve as input (fewest false alarms on empty track, loses far alarms).

## 3. Second step: strict start / easy hold (N16) and the map rule (N18)
New material: scenes B and J, 3 persons with a simulated radar echo (person on a switch = one echo), 14 layouts with and without another, empty echo.

| version | alarm 200-700 m %, no map | person on a MAPPED switch | without / with another echo (no map) | first steady alarm m | changes | false-alarm s of the empty echo: not mapped / mapped |
|---|---|---|---|---|---|---|
| v25 | 54.8 | 31.4 | 65 / 52 | 623 | 23.2 | 299 / 149 |
| N10 | **72.4** | 52.4 | 84 / 73 | 579 | 4.4 | 358 / 238 |
| v25 + N16 | 55.0 | 33.1 | 59 / 51 | 538 | 2.7 | 303 / 169 |
| N10 + N16 | 66.7 | 54.8 | 72 / 68 | 525 | 1.4 | 339 / 265 |
| N10 + N16 + N18 | 66.7 | **66.7** | 72 / 68 | 525 | 1.4 | 339 / 339 |

- Frozen rule for N10 + N16 + N18: alarm share yes, changes yes, safety at a mapped place yes (loss 0 points), clearing time yes (6.8-7.4 s from 13 px up), **false alarms no** (339 against 299 s, over 901 s). So it fails.
- N16's halved false alarms did not repeat here (v25 299, with the rule 303 s). On scenes A and C-I with the stress versions and the added echoes it raises them (1,073 to 1,301 s).
- Weakness of N16: an echo with full radar evidence and no camera evidence sits at 27 %, above the 20 % limit, so an alarm whose credit moved away, or that gets no crop any more, need not end. Only negative whole-frame evidence ends it.
- N18 works: a person on a mapped switch keeps the full alarm share. The price is that an empty mapped echo which borrows a body loses its penalty too.

## 4. The ride (report only, one replay per version, nothing chosen on it)

| version | first steady alarm near / far m | 400-700 m near / far % | switch-offs near / far | switch 2 false-alarm frames | wrong person rows: switch 2 + tripod | tripod alarm 400-700 m % |
|---|---|---|---|---|---|---|
| v25 | 684 / 655 | 40 / 27 | 21 / 13 | 18 | 15 + 20 | 11 |
| N10 | 656 / 677 | 40 / 60 | 3 / 5 | 14 | 14 + 118 | 58 |
| N10 + N16 | 434 / 404 | 12 / 2 | 0 / 0 | 0 | 14 + 124 | 77 |
| N10 + N16 + N18 | 434 / 404 | 12 / 2 | 0 / 0 | **62** | 173 + 124 | 77 |

N10 does not help the nearer person at 400-700 m. The tripod is a real obstacle, so its earlier alarm is right, but it is called a person.

## 5. What got worse, and limits
- First steady alarm about 50 m later in the scenes. Other obstacles (block, barrier, drum) alarm less at 100-700 m: DEV 8.6 to 6.6 %, CHECK 5.4 to 4.2 %. More rows call the tripod a person.
- In scene G at 300 m the search spot lies beside the track, because a nearer object bends the track line (second row of the picture). No evidence rule can repair that; the anchored track of v26 may.
- 4 + 6 + 3 persons, pasted, one background; the stress versions repeat the same approaches. The pasted persons stand about 4 % farther than the ballast row the solution expects (found by N14), which helps wrong echoes. Invented echoes' crop maps are cut from a neighbour's.
- All numbers are CPU replays of stored crops; no live run, no timing, no causality run. N10 uses only past frames by construction.

## 6. Recommendation
Do not ship N10 alone. Give its first two parts (carried evidence, no width points beyond 396 m) to the combined version together with a better credit rule (N1 / N9 / N17), and judge it on false alarms of echoes that share a body. Leave N16 out: it costs about 250 m of warning on the ride. N18 belongs in every version for safety, but only together with the better credit rule.
