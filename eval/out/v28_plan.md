# v28: v25 + the parts that survived the night. Frozen plan

FROZEN 2026-12-11 before any run of `solution_v28` with a part switched on. SHA-256 in `eval/out/v28_plan.FROZEN.txt`. `evaluate.py` is not read or run; `solution/`, `results.csv` and other
candidates are not changed. v28 is a candidate, not the submission.

## Parts (each behind its own switch, `V28_PARTS`; '' = v25)
* **n9** one body, two echoes: the body goes to the echo it fits by foot row and size (code and numbers of experiment N9; its rejected neighbour N1 is left out).
* **n10** far-crop evidence as a running average over 15 frames, no rail-width points where a person is under 20 px (numbers of N10). **n10own** N10's own credit rule instead of n9's. Never both.
* **n18** the map's penalty ends for good once a body was credited to the echo in 3 of 5 frames. Safety part: always in.
* **n21** one alarm per body and place. Place = echoes whose foot rows lie within 4 px of its nearest echo. Bodies of a place = the largest number of its echoes that were credited a body in the same frame, in at
  least 2 of the last 15 frames. That many echoes, the ones credited most often, may alarm (at least at the level that the place reached); the others are held at 0.29. No body seen: nothing changes. So two bodies seen together keep two alarms.
* **id** 'person' only for an echo that was itself credited a person body in 5 of 15 frames, and at most as many persons per place as person bodies seen together.
No number is fitted here; all come from the experiments or were set by reasoning before the first run.

## How it is run
CPU replay of the whole solution with v25's stored crop maps (83 of 83 packages) and v16's masks. v25's replay is compared row by row with its real run first. No live run, so no timing.

## Known before
N9 and N10 were chosen on scenes A-J (N10 also on their stress versions, with invented echoes), N21's idea on A-J and the ride. So scenes A-J and the ride are in-sample. The 72 stress packages are cleaner evidence for the combination, but they repeat
the same approaches in other weather, and N10 saw 43 of them. Known numbers: v25 suite 198 of 289 hazards, 1151 s false alarm, 9,724 wrong person rows; v16 178, 329 s, 2,714.

## Step 1: part by part on the ride and scenes A-J
Columns: v25; each part alone; and the 12 combinations {no credit part, n9, n10own} x {n10 off, on} x {n21 off, on}, all with n18. False alarm = rows at 0.3 or more on something that is no hazard, seconds, per frame (own_eval).
**Choice (scenes A-J only; the ride is report-only).** Among the 12, a combination is allowed if
1. hazards alarmed >= v25's on A-J;
2. alarm time on true hazards >= 95 % of v25's;
3. switch cases (a person standing ON a switch, experiment N1's SA, SF, SG, SI, each also with the place marked as mapped): alarm time inside 200 m not shorter than v25's on the unmapped case, in all eight.
The allowed one with the fewest false-alarm seconds wins; within 5 % of the fewest, the one with more alarm time on true hazards. If none is allowed, the one that breaks the fewest conditions is taken and the plan has failed at step 1.
**id** is added if, on A-J, wrong person rows fall and the mean first 'person' range falls by no more than 25 m.

## Step 2: the suite, once
All 83 packages with the chosen combination, against v25 and v16. Totals for all 83, for scenes A-J, and for the 72 stress packages (the cleaner evidence) separately.

| id | mark | limit |
|---|---|---|
| G1 | false-alarm time, 83 packages | <= 329 s (v16); this is the goal, the distance to it is reported |
| G2 | hazards alarmed | >= 198 of 289 |
| G3 | wrong person rows | <= v25's 9,724; v16's 2,714 is given |
| G4 | person on a switch | as condition 3 |
| G5 | causality (4 cuts on the ride) | identical rows |
Report only: the ride (first steady alarm, 'person', alarm share per band, false-alarm frames on switch 2, tripod), mean first 'person' range, coverage.
PASS = G1 to G5. If G1 alone fails, the result is "better than v25, goal missed" with the number. No second attempt with changed numbers.

## Picture (rule)
`v28_grid.png`: near and far person, switch 2 and the tripod of the ride, the empty echo of scene A: confidence over distance for v16, v25, v28, next to the zoomed picture at the frame where v25 and v28 differ most (all frames with the object between 100 and 700 m).
