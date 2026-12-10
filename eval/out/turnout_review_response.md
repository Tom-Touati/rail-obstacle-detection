# Independent review of the turnout study code (subagent, given the code and the frozen pre-registration, not the conclusions) and response

No finding was fixed in `solution_v23/`: it is the frozen candidate and its verdict is the verdict of its first complete run. Fixes would be a
new post-hoc candidate; none was built (the verdict is FAIL on the detection criteria regardless). Each finding is answered below.

| # | finding (short) | response |
|---|---|---|
| 1 | a zone's far edge is not capped (could be thousands of metres); the study filters on the near edge only | **Accepted, limitation.** In the study the largest stored far edge was 213.7 m (zones with near edge <= 250 m only are stored). Perception applies no cap. Part of why the explanation penalty reaches the persons (with 2). Not fixed. |
| 2 | zones only grow: +-5 m merge tolerance (not in the prereg), union keeps min/max, no length cap, Z_near = 0 pins the near edge | **Accepted.** The +-5 m tolerance is my addition to the prereg (deviation D5, added now). The growth is the mechanism by which the penalty hit the two persons for 36 and 38 frames (zone [948 m, 1155 m]). Not fixed; a zone should be replaced by its latest observation and capped. |
| 3 | `_zones` closes gaps of up to 2 rows | **Accepted** (deviation D6, added now). |
| 4 | rows kept as v16 had them never test for a close second run, so a branch that is separated by a small hole is missed | **Accepted.** The regression guard and the excess rule conflict in the prereg; the guard won. Lowers recall; one reason for the ride's 0.06. |
| 5 | OSDaR23 geometry assumed (ride's horizon and vanishing point, height 2.054 m); 38 of 40 frames flagged incl. all curve frames | **Accepted.** D1 already says so; HO is therefore also reported separately in `turnout_detect.md`, the pooled TD marks are dominated by HR for P and S frames. A wrong horizon / width model is the likely reason for the HO S frames (a sharp curve of sequence 19 is a second). |
| 6 | no reset of the model after a gap | **Accepted** (the prereg says "after a reset"; none is implemented; D7). |
| 7 | the robust fit is not re-solved after the last rejection | **Accepted**, low effect (3 passes, inlier count checked on the final mask). |
| 8 | basis scaling d/300, 30/d differs from the prereg's text | **Accepted**, documented here; the ridge weight acts on the scaled coefficients. |
| 9 | the follower uses the static horizon for its width test, the overlap uses the pitch-corrected one | **Accepted**; a few percent shift of the 0.6 / 1.3 ratios at far rows. |
| 10 | R1 / R5 compared with v16's value, not 0; no reproduction check | v16's values are 0 / 0 and were reproduced in this session (0 / 0 / 428.3 / 445.4); equivalent. |
| 11 | E1-E5 are not computed by the scripts; emission details differ | **Accepted.** E1, E2, E4 were computed by hand (see turnout_results.md), E3 not run, E5 holds by id format; the emitted range is the remembered zone's near edge. Emission is "not safe" on E4 alone. |
| 12 | F1 cannot see a model that stopped updating | **Accepted**; F1 counts frames without any model. |
| 13 | zone_hit counts a spurious far zone as a hit; SY4 recall is geometric | **Accepted and stated:** a 1:9 branch is contiguous with the own track for about 12 m, so 8 rows need Z <~ 126 m: no turnout beyond ~130 m can be recognised by this definition. A limit of the prereg design, not a bug. |
| 14 | the synthetic test is circular and generous (same band width, straight, own line from the v16 follower, SY1 tautological) | **Accepted.** SY1-SY3 are therefore weak evidence; SY2 / SY3 are 1.0 / 0.0 for v16 as well, so they show no difference between the two. |
| 15 | 150 constructions (prereg 300), hp up to 160 px (prereg 80) | **Accepted** (D8). |
| 16-20 | centre conventions (0.5 px), walk-up stop rule, Z_near 0, mixed memory conditions, v16 comparator counts rows | **Accepted**, low. |
| 21 | HR labels look scenario-level; the single T scenario flips T/S/T | **Accepted.** Only 6 T frames from one scenario (2 sites with OSDaR23); the recall rests on 16 frames. The flip (frame 283 labelled S) is a labelling judgement. |
| 22 | HV labels contradict the older README intervals in places | **Accepted.** HV is in-sample and not a pass mark; the interval table is reported separately and the two disagree. |
| 23-25 | HO has 20 U frames; TD / SY definitions faithful; S0 extra | noted. |

Added deviations: D5 zone merge tolerance +-5 m; D6 gap closing of 2 rows in `_zones`; D7 no model reset; D8 synthetic N = 150 and hp up to 160 px.
