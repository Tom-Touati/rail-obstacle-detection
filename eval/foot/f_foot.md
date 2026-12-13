# f_foot: foot-gated camera evidence for radar echoes, plus a foot-based empty-switch word (v38g, 13 Dec 2026)

This is a study only. Nothing in `solution/`, `results.csv`, `results.csv.run.json` or `REPORT.md` was touched. evaluate.py was not read or run.
- Branch: night_b `exp/foot-gate`, from `exp/switch-word` 43db001; worktree `C:/Users/tomto/workspaces/night_foot`.
- Code: `eval/harness/variants/all30.py` gains the switches `foot`, `swword_foot`, `FOOT_HITONLY` and `FOOT_PI`, plus the side log `A30_FOOTLOG`. Variants `v38g` and `v38g2`.
- Comparison: `eval/foot/cmp_foot.py`. Picture: `eval/foot/plot_foot.py`.
- Data: harness on stored masks (server `~/night_foot`). Simulated radar outside the ride. v38f rows are `~/night_sw/rows_v38f`.

## The rule as implemented (v38g = v38f + foot + swword_foot)
1. **Foot range of each hit.** Every camera hit offered to a radar echo gets a foot range, computed with the pipeline's own foot conversion and horizon drift: `Z_foot = F_FOOT / (v_foot - beta - v_h)`.
   - Segmenter or far-crop body: `v` is the lowest row of the body, in full-frame coordinates.
   - Rail hole: its `z_foot`.
   - Strip-detector region: its foot range `z`.
   - A body cut by the picture's lower edge has no foot row and keeps w = 1. It only happens close in.
2. **Weight of each hit.** `w = exp(-0.5 (dZ / sigma)^2)` with `dZ = Z_foot - echo range`.
   - `sigma = max(5 m, Z^2 / F * 2 px)`. F is the calibration's f*h (10572 px*m on the ride; `F_TIMES_H` of the package outside).
   - Derivation: from `Z = F / (v - v_h)` we get `dZ/dv = -Z^2 / F`, so 2 rows of foot-row error (horizon shake plus foot localisation) give `2 Z^2 / F`. The floor is the 5 m scoring gate. Nothing was fitted.
   - Resulting sigma: 5 m up to 163 m, 7.6 m at 200 m, 30 m at 400 m, 37 m at 440 m, 68 m at 600 m.
3. **One echo per body.** Each body goes only to the echo it fits best (largest w). For every other echo its weight is 0.
   - An echo's body share `dp` and person share `pp` become `sum(PI x w)`. Its ownership share `pi` is also scaled by w.
   - A strip region or a hole is already bound to one track. Its positive score is scaled by its own w.
4. **Confidence.** The camera term uses the weighted evidence. The radar term and `sw_safe` are those of v38f, so a listed echo never falls below its radar-only level. In the picture, the r2, r4 and branch curves never go below the 0.40 shelf (checked only by eye).
5. **Word.** An echo whose word is 'object at switch' becomes 'switch (nothing seen)' when two things hold:
   - its best foot weight is below 0.5 on 4 of the last 5 pictures in which the camera resolves the place (in view, not occluded, sigma <= 25 m, i.e. Z <= ~364 m);
   - its current range has sigma <= 25 m.

   v38f's own 'switch (nothing seen)' rule stays as well. If foot-matched evidence (w >= 0.5) then appears on 3 of the last 5 pictures, the word moves forward to 'object on switch', or to a final name as before. It never moves back.

   The numbers 0.5, 4/5 and 25 m were given; 3/5 is the existing ONSW_K; 2 px and 5 m were reasoned. None was tuned.

## Do the workers' feet land beyond r2? (ride, per-picture body hits, share >= 0.05; `ride.jsonl` side log)
| echo, range band | n | dZ median (IQR) | w median | kept after best-echo (w >= 0.5) |
|---|---|---|---|---|
| r2 empty switch, 450-600 m | 30 | **+72 m** (+51..+80) | 0.39 | 3/30 |
| r2, 350-450 m | 38 | **+47 m** (+2..+55) | 0.34 | 14/38 |
| r2, 200-350 m | 18 | +25 m (+5..+50) | 0.33 | 9/18 |
| r1 far worker, 450-600 / 350-450 / 200-350 m | 71 / 79 / 101 | -20 / -3 / -5 m | 0.91 / 0.97 / 0.90 | 24/71, 54/79, 76/101 |
| r3 near worker, 450-600 / 350-450 / 200-350 m | 70 / 109 / 119 | +6 / +6 / +2 m | 0.93 / 0.94 / 0.97 | 28/70, 57/109, 101/119 |

**Yes.** The bodies r2 collected stand a median 47-72 m beyond it at 350-600 m. That is where the workers stand (50-75 m beyond the switch). The workers' own hits match their echoes to a few metres.

The foot is only coarse at that range: sigma is 30-68 m, so the single-body w is still 0.3-0.4. The best-echo assignment does most of the work.

The cost of that hard assignment is the same at long range: the echoes r1, r3 and r2 lie 25-75 m apart, with sigma 47-68 m beyond 450 m. As a result, a worker's own body often goes to the neighbouring echo there (r3 keeps only 28 of 70 at 450-600 m).

## Ride, v38f -> v38g (harness)
| | v38f | v38g |
|---|---|---|
| r2 (empty switch 2): peak | 0.707 at 440 m | **0.596** at 440 m |
| r2 s >= 0.30 / 0.5 / 0.68 | 101.0 / 24.0 / 1.0 s | 101.0 / **8.2 / 0** s |
| r2 'switch (nothing seen)' from | 46 m | **352 m** |
| r2 dips | 14 | 8 |
| r4 (empty switch): peak; s >= 0.30 / 0.5 | 0.55; 9.8 / 0.2 s | 0.40; 9.8 / 0 s |
| r4 'switch (nothing seen)' from | 43 m | **93 m** |
| far worker r1: alarm / 'person' / lasting 0.68 | 925 / 384 / 391 m | 925 / 379 / 390 m |
| near worker r3: alarm / 'person' / lasting 0.68 | 783 / 452 / 472 m | 783 / **403** / 445 m |
| workers s >= 0.5 (r1 / r3) | 79.6 / 79.6 s | 66.0 / 75.8 s |
| workers' dips (r1 / r3) | 5 / 4 | 3 / 2 |
| tripod r0: alarm, s >= 0.5 / 0.68, lasting 0.68, dips | 1154 m, 48.8 / 31.0 s, 241 m, 9 | 1154 m, 32.4 / 28.4 s, 221 m, 3 |

Every alarm range (0.30) is unchanged, because it comes from the radar shelf.

## External (harness, v38f -> v38g)
| thing | v38f | v38g |
|---|---|---|
| **x_rg11 branch** (the cost) | 'switch (nothing seen)' 43-1 m, peak 0.59 | **137-1 m**, peak 0.43 (s >= 0.30 14.4 s, unchanged) |
| x_rg11 box | object at switch 195-95 > object on switch 96-23 | **'switch (nothing seen)' 188-95 m** wrongly, then object on switch from 96 m; lasting 0.68 94 -> 92 m |
| x_rg12 bicycle | object at switch 195-97 > bicycle 94 | **'switch (nothing seen)' 188-150 m** wrongly, then object on switch 148-97 m; lasting 0.68 139 -> 121 m |
| x_rg12 wheelchair | object at switch 112-90 > wheelchair 88 | **'switch (nothing seen)' 106-100 m** wrongly; alarm 102 -> 99 m |
| x_rg13 lying bicycle | object at switch 201-67 > object on switch 65-55 | **'switch (nothing seen)' 194-67 m** wrongly |
| x_rg14 ladder | object at switch 137-38 > object on switch 37-14 | **'switch (nothing seen)' 130-69 m** wrongly, then object on switch from 68 m; lasting 0.68 56 -> 47 m |
| x_rg46 lying person | object at switch 295-76 > on switch 75-56 > person 54 | **'switch (nothing seen)' 288-231 m** wrongly; 'person' 54 m (same); **lasting 0.68 217 -> 75 m**, s >= 0.68 23.2 -> 13.8 s |
| x_rg13 empty switch sw0 | switch (nothing seen) 20-19 m | the same |
| x_rg54 empty switch | object at switch 73-1, s >= 0.5 / 0.68 26.0 / 5.4 s | **switch (nothing seen) 73-1 m**, 23.4 / 2.2 s |
| x_rg11 sw0 (lever) | 'person' from 215 m | 'person' from 202 m, then 'switch (nothing seen)' 28-1 m |

In short:
- No alarm was lost. Every first-0.30 range is unchanged except the wheelchair's (102 -> 99 m).
- No 'person' came later outside the ride.
- **Every real thing at a switch was worded 'switch (nothing seen)' for 6 to 120 m.**

The cause: at 100-300 m the detectors have no hit at all on these small things, and the rule as given counts a picture without any hit as "no foot-matched evidence". Those pictures are not looks that found nothing. Because the word only moves forward, the wrong word lasts until object evidence arrives.

## v38g2: the same weights, the word only on pictures with a hit (run after reading the external result above, so it is NOT held out)
- `FOOT_HITONLY`: only pictures in which some camera hit lies near the echo count toward the 4 of 5.
- `FOOT_PI=False`: a body with w >= 0.5 keeps its full ownership share.

Results:
- **Confidence is identical to v38g** in every package, so `FOOT_PI` has no effect: the lying person's loss comes from the weighted `dp` itself.
- **The words are identical to v38f.** On the ride r2 never collects 4 poorly matched hits in 5 pictures within 364 m.

So v38g2 = v38f words + v38g confidence.

## Time
The weighting is a few exp() per body and echo per picture. The track and evidence layer (all30 minus dino and imap) has a median of 6.5 ms for v38g vs 10.0 ms for v38f's earlier run; the CPU is shared and the loads were different, so this is no measurable change. No live run was made.

## eval30 of v38g (once, harness; `v38g_e30/ERRORS.md`, `v38g_e30/eval30.json`)
- **Findings: 2 blockers, 12 major, 9 minor.** v38e had 1 / 12 / 13.
- **B1 'not causal' is an artefact of how this run was set up.** I seeded eval30's row cache with my own rows, which were played with `A30_oevlog=true`. Those rows carry an extra side-data field `oev5` that the 470-picture run lacks. Ignoring `_ctx`, the two runs agree in all 470 pictures. Real count: **1 blocker** (B2).
- **B2 is v38e's blocker, slightly moved:** the box of 11 is lost at 59 m (v38e 56 m) and the bicycle of 12 at 91 m (v38e 86 m).
- **Headline (fixed false-alarm threshold).** Near / far worker classified from **403 / 380 m at threshold 0.56** (v38e 452 / 385 m at 0.68). The threshold drops because r2 is lower, but the workers' 1x classification gets worse.
- Other headline figures:
  - tripod 930 m;
  - external objects 8/9 at 84 m;
  - persons 680 / 630 / 206 m;
  - ride: 2 false-alarm events, 24.45 s per minute at 0.30.

## Recommendation
- **Do not adopt v38g's word rule.** It names every real thing at a switch outside the ride 'switch (nothing seen)' for long stretches, and it brings the branch's word forward from 43 m to 137 m. The ride gain (r2 'switch (nothing seen)' from 352 m) does not pay for that. With hits only (v38g2) the word adds nothing over v38f.
- **The foot weighting itself does what it was meant to do.** It cuts r2's borrowed evidence: peak 0.71 -> 0.60, s >= 0.5 24 -> 8 s, s >= 0.68 1 -> 0 s. It also halves the dips.
- **But the hard best-echo assignment costs the near worker's 'person' 49 m (452 -> 403 m)** and the lying person's lasting 0.68 (217 -> 75 m), because sigma beyond 400 m is larger than the spacing of neighbouring echoes.
- If the weighting is pursued, the next variant should share a body among echoes in proportion to w (`w_j / sum w`) instead of winner-takes-all, and leave `pp` (person evidence) unweighted. It needs a fresh external read before any decision.
