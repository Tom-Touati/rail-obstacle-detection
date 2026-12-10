# N6 and N7: results

Plan frozen before any score: `n6n7_plan.md` (SHA-256 in `n6n7_plan.FROZEN.txt`). No rule was changed after it. Tables: `n6n7_tables.md`.

## N7, larger or clearer crop: FAIL
Persons at 450-800 m above 0.05, one frame (pass = +4 on DEV and +3 on CHECK):

| crop | DEV | CHECK | false in 150 clear places |
|---|---|---|---|
| x4 (v25) | 10 of 24 | 13 of 24 | 0 / 0 |
| x8 | 8 | not read | 0 |
| x4 / x8 with percentile stretch | 10 / 8 | not read | 0 |
| x4 with CLAHE (picked on DEV) | 11 | 12 | 0 / 0 |
| x8 with CLAHE | 11 | not read | 0 |

- Real video persons alone: x4 8 of 10 in both halves, x4 + CLAHE 8 of 10 in both. Half the field (x8) loses two in DEV.
- Dark background: v25's crop already finds 16 of 16 (DEV) and 28 of 30 (CHECK) at 450-800 m; CLAHE finds fewer (13 and 24). So dark trees behind the person are not what stops the network. Those persons were filmed sharply in good light and then shrunk, many in bright clothes, so the set is easier than the ride.
- The missed persons of DEV were looked at: most are hardly visible to the eye either. No further change was tried (0 of 6 iterations used).

## N6, graded evidence: FAIL by its rule, but a clearly better term than the step
The strong level came out at 0.3, not 0.05: with 1000 new DEV clear places 0.05 is not clean.

| CHECK, one crop | clear places firing of 1000 | persons beyond 250 m | real video persons |
|---|---|---|---|
| v25 step (0.0029) | 121 | 38 of 48 | 19 of 20 |
| 0.05 (the idea's line) | 15 | 35 | 18 |
| **strong level 0.3** | **1** | **25 (52 %; needed 29)** | 16 |

| CHECK, three aligned crops (as v25 runs) | clear places firing of 750 | persons beyond 250 m | real video persons |
|---|---|---|---|
| v25 step (0.0021) | 115 | 42 of 48 | 20 of 20 |
| 0.05 | 12 | 36 | 20 |
| strong level 0.2 | 1 | 31 (65 %) | 18 |

- The three-crop line is beside the rule, not a pass: it was not the frozen deciding number, it has no RailGoerl24 places (single pictures), and 1 in 750 is above 1 in 1000.
- On the x4 + CLAHE crop (the planned repeat): 32 of 48 with 3 of 1000 firing. Also a fail.
- At equal false alarms on the same 750 places, chosen afterwards and so only indicative: 1 false: one crop 27, CLAHE 32, three crops 32 of 48 persons; 5 false: 34, 33, 34. DEV: 25, 24, 26 and 29, 28, 31. No crop is reliably better.
- Quality of the evidence (Cllr in bits, CHECK, lower is better): three crops 0.80 with the step, 0.37 graded, 0.65 graded without negative values. One crop 0.80 / 0.48 / 0.67.
- Mean log-odds added, three crops, graded with v25's own limit of 2: persons 1.55 (v25 1.65), clear places 0.048 (v25 0.282). About the same help for persons, about one sixth of the false push.

**What fires on clear places:** real things that look like a person when small: switch lanterns and bells beside the track, signs and signal feet, a trackside display, a dark bush. These are exactly the places where radar also answers, so N2 (what is it) and N1/N9 remain necessary.

**Why the earlier "0 of 300 above 0.05" was too good:** v25's clear places were mostly empty track or embankment. The new ones include yards and station ends. The rates here are per place in few scenes, not field rates.

## The ride's two persons (a look, chose nothing)
Frames above 0.05, v25's crop: 300-400 m 24 of 24, 400-500 m 15 of 22, 500-600 m 4 of 24, 600-900 m 2 of 72. With CLAHE: 24, 14, 5, 3. Steady recognition starts at about 430-450 m with every crop. A single strong frame beyond 600 m happens and means little.

## Use
`eval/n6/far_evidence.py` with `far_llr.json`: `FarEvidence()(score, Z, frames=3)`. Positive part only, limited to 2 as in v25. The curve rests on 24 persons per distance group for three crops (37 and 40 for one), so it is coarse.

Cost: network time unchanged per crop (32 ms measured by v25 on the free GPU; 57-146 ms here with other jobs on it). CPU per crop: x4 or x8 1.1 ms, percentile 7 ms, CLAHE 24 ms on a loaded machine; the curve costs nothing measurable. GPU time used: 20 minutes, 1.6 GB.
