# h_stable: stability smoother on the confidence (v38s) and soft foot sharing (v38h), 13 Dec 2026

This is a study only. Nothing in `solution/`, `results.csv`, `results.csv.run.json` or `REPORT.md` was touched. evaluate.py was not read or run.
- Branch: night_b `exp/stable-conf` (from `exp/foot-gate` 988c5ee); worktree `C:/Users/tomto/workspaces/night_stable`.
- Code: `eval/harness/variants/all30.py` gains `stab`, `STAB_N`, `STAB_BAND` and `foot='soft'` (all default off). Variants `v38s` and `v38h`.
- Comparison: `eval/stable/cmp_stable.py`. Picture: `eval/stable/plot_stable.py` -> `h_stable.jpg`.
- Data: harness on stored masks (server `~/night_stable`, private `X11_OUT` / `SW_CACHE`). Simulated radar outside the ride.
  - v38f rows: `~/night_sw/rows_v38f`. v38g rows: `~/night_foot/rows_v38g`.
  - The v38s / v38h rows were played without side logs (no `A30_oevlog`, no `A30_FOOTLOG`), so they carry no extra fields. Only v38h's own rows were seeded into its private eval30 cache.

## Method
1. **Smoother (`stab`, v38s).** This is an asymmetric slew filter on the log-odds Lp, with a fall rate that slows with stability. It is a standard "fast attack, slow decay" filter (as in AGC / peak meters), with an adaptive decay.
   - **Rises:** unchanged, at most UP = +0.6 per picture.
   - **Falls:** at most DOWN / (1 + n_stable / N) per picture. DOWN = 0.06 is the current fall rate (alpha0).
   - **n_stable:** the number of pictures the published confidence has stayed within +-0.05 of an anchor level. A larger change sets a new anchor and resets the count to 0.
   - **N = 10 pictures (2 s).** A person who steps off the track moves 1.5-2 m at walking pace, which takes 1-2 s. So after 2 s of steady confidence the fall halves, and after 4 s it is a third. A real departure that shows up as a change of more than 0.05 restores the full rate at once.
   - Nothing was fitted. I chose this filter over a 1-D Kalman filter because it changes only the existing UP/DOWN slew and adds no noise model to set.
2. **Soft foot sharing (`foot='soft'`, v38h = v38s + soft).** Each body's share PI for each visible echo is multiplied by w_j / sum_k w_k.
   - w = exp(-0.5 (dZ / sigma)^2), with dZ = Z_foot - echo range and sigma = max(5 m, 2 Z^2 / F). These are v38g's formula and numbers, reasoned and not fitted.
   - This scales `dp` (the body evidence) and the ownership share `pi`.
   - The person-naming evidence `pp` stays **unweighted**.
   - Holes and strip regions are bound to one track, so their share is 1 (unweighted).
   - Words are v38f's (`swword_foot` off).
   - **Note:** with a single visible echo the share is always 1, so the soft rule only acts where echoes compete. That is by design: it shares, it does not gate.

## Ride (harness rows; dips = falls of 0.05 or more, peak to trough; `cmp_stable.py`)
| | v38f | v38g | v38s (smoother) | v38h (smoother + soft) |
|---|---|---|---|---|
| dips: near r3 / far r1 / tripod r0 / switch-2 r2 | 4 / 5 / 9 / 14 | 2 / 3 / 3 / 8 | 4 / 5 / 9 / 13 | **0 / 1 / 2 / 6** |
| r2 peak | 0.707 at 440 m | 0.596 | 0.707 | **0.525** at 239 m |
| r2 s >= 0.30 / 0.5 / 0.68 | 101.0 / 24.0 / 1.0 | 101.0 / 8.2 / 0 | 101.0 / 24.2 / 1.2 | 101.0 / **2.2 / 0** |
| r4 (empty switch) peak | 0.55 | 0.40 | 0.55 | 0.43 |
| near worker r3: alarm / 'person' / lasting 0.68 | 783 / 452 / 472 m | 783 / 403 / 445 m | 783 / 452 / 472 m | 783 / **452** / 438 m |
| far worker r1: alarm / 'person' / lasting 0.68 | 925 / 384 / 391 m | 925 / 379 / 390 m | 925 / 384 / 391 m | 925 / 384 / 382 m |
| workers s >= 0.5 (r1 / r3) | 79.6 / 79.6 | 66.0 / 75.8 | 79.6 / 79.6 | 62.8 / 74.4 |
| tripod r0: alarm, s >= 0.5 / 0.68, lasting 0.68 | 1154 m, 48.8 / 31.0 s, 241 m | 1154 m, 32.4 / 28.4 s, 221 m | the same as v38f | 1154 m, 32.4 / 31.0 s, 241 m |
| **eval30 headline (ride part): threshold at 1x** | 0.68 (v38e code, d_dips) | 0.56 (full eval30) | 0.68 | **0.52** |
| workers classified at 1x (near / far) | 452 / 385 | 403 / 380 | 452 / 385 | **452 / 385** |
| workers detected at the 1x threshold | 472 / 392 | - | 472 / 392 | 469 / 392 |
| tripod lasting at the 1x threshold | 241 m | - | 241 m | 250 m |
| eval30 ride findings B / M / m | 0 / 4 / 13 (v38e) | - | 0 / 4 / 13 | 0 / 4 / **9** |

- The v38s and v38h columns come from `eval30.py --ride-only` at this branch: `~/night_stable/e30r_v38s`, `e30r_v38h`.
- The ride's alarm seconds at 0.30 are unchanged in all four (24.45 s per minute, 2 events): everything sits on the 0.40 radar shelf.

**Reading the table:**
- **The smoother alone does almost nothing** (r2 dips 14 -> 13, s >= 0.68 1.0 -> 1.2 s, everything else identical).
  - This follows from the specification, not from a bug. A dip of 0.05 or more leaves the +-0.05 band by definition, so n_stable resets and the full rate returns before the dip is complete.
  - The smoother only slows the first ~0.05 of each fall. The dips are fed by the camera term L itself falling 10 % per picture (d_dips), so the smoothed Lp follows it down.
  - Making it bite needs a wider band or a larger N. Either would be set on the ride's dips, so I did not tune it.
- **The soft foot sharing does the work.**
  - r2's borrowed evidence goes: peak 0.71 -> 0.53, s >= 0.5 24 -> 2.2 s.
  - The dips fall 32 -> 9.
  - The near worker's 'person' stays at **452 m** (v38g lost 49 m), because `pp` is unweighted and no body is taken away whole.
  - **Cost:** the workers' confidence rises more slowly at 450-550 m. Their own bodies are shared with r2 and with each other while sigma (37-68 m) exceeds the echo spacing. As a result, lasting 0.68 falls from 472 / 391 to 438 / 382 m.
  - But the empty switch falls further than the workers, so the fixed-false-alarm threshold drops 0.68 -> 0.52. At that threshold the workers are detected at 469 / 392 m (v38f 472 / 392) and classified at 452 / 385 m (unchanged). The tripod's lasting detection improves (241 -> 250 m).

## External (harness rows, v38f / v38g / v38s / v38h)
| thing | v38f | v38g | v38s | v38h |
|---|---|---|---|---|
| x_rg46 lying person: alarm, 'person', lasting 0.68, s >= 0.68 | 295, 54, **217 m**, 23.2 s | 295, 54, **75 m**, 13.8 s | = v38f | **= v38f (217 m, 23.2 s)** |
| x_rg11 box: alarm, lasting 0.68, words | 174, 94 m, at switch > on switch | 174, 92 m, wrong 'switch (nothing seen)' 188-95 m | = v38f | = v38f |
| x_rg11 sw0 (lever): 'person' from | 215 m | 202 m | 215 m | 215 m |
| x_rg11 branch echo: peak, s >= 0.30 / 0.5 | 0.59, 14.4 / 0.4 s | 0.43, 14.4 / 0 s | = v38f | **0.48**, 14.4 / 0 s |
| x_rg12 bicycle: alarm, lasting 0.68 | 181, 139 m | 181, 121 m | = v38f | = v38f |
| x_rg12 wheelchair: alarm, lasting 0.68 | 102, 92 m | 99, 87 m | = v38f | = v38f |
| x_rg13 lying bicycle: alarm, lasting 0.68, words | 182, 62 m, at switch > on switch > bicycle | 182, 60 m, wrong 'switch (nothing seen)' 194-67 m | = v38f | = v38f |
| x_rg14 ladder: alarm, lasting 0.68 | 137, 56 m | 137, 47 m | = v38f | = v38f |
| x_rg13 empty switch sw0: s >= 0.30, peak | 0.4 s, 0.52 | = | = | = |
| x_rg54 empty switch echo: s >= 0.30 / 0.5 / 0.68, peak | 66.8 / 26.0 / 5.4 s, 0.76 | 66.8 / 23.4 / 2.2 s | = v38f | = v38f |

- Over 11, 12, 13, 14, 46 and 54, no alarm was lost, no 'person' came later, and no lasting-0.68 range changed on any real thing. The lying person keeps 217 m.
- The only external change in these six is the branch echo of 11, which is lower (0.59 -> 0.48).
- With a single echo in view the soft share is 1, which is why most externals are untouched. That also means it does not help the single empty switch echo of 54 (26 s at 0.5, unchanged). The externals beyond these six were not compared row by row in the time.

## eval30 of v38h (full, once; private cache `~/night_stable/x11`, `~/night_stable/e30_v38h/ERRORS.md`)
- **Findings: 1 blocker, 12 major, 9 minor.** v38e had 1 / 12 / 13. v38g had 2 / 12 / 9, of which 1 was a seeding artefact.
- **No causality blocker.** The seeded rows carry no side fields.
- **B1 is v38e's blocker, at v38g's ranges:** the box of 11 is lost at 59 m (v38e 56 m) and the bicycle of 12 at 91 m (v38e 86 m). The ~n copies are lost at 52 / 69 m.
- **Headline:** the workers are classified from **452 / 385 m at threshold 0.52** (v38e 452 / 385 at 0.68; v38g 403 / 380 at 0.56).
- Other figures:
  - tripod 930 m;
  - external objects 8/9 at 84 m (radar), 7/9 at 43 m (no radar);
  - persons classified 680 / 615 / 206 m (v38g 680 / 630 / 206);
  - ride: 2 false-alarm events, 24.45 s per minute at 0.30;
  - external radar false alarms 0.66 s per minute (v38g 0.56); no radar 4.45 s per minute (v38g 4.33).
- I did not run a full eval30 of v38s: its ride part equals v38f's, and its six externals equal v38f's row for row on the labelled things.


## Time
- The smoother is a few comparisons per track per picture. The soft share is one sum per body.
- Harness stage medians, ride-only run (shared CPU): all30 minus dino and imap is 5.3 ms (v38h) / 5.5 ms (v38s), against 10.3 ms (v38g full run) and 7.5 ms (v38e). The loads differ, so this is no measurable change.
- The harness total was 116 ms per picture for both (stored masks, so not the live time). No live run was made. Expect v38f's live 464 ms median (+0 ms).

## Recommendation
- **Do not adopt the smoother (v38s) as specified.** It is neutral: by construction it cannot remove dips of 0.05 or more with a +-0.05 band. Widening the band or N would be tuning on the ride.
- **v38h's soft foot sharing is the useful part, and it is the first foot variant without an external cost** (11 / 12 / 46 and the ones below: unchanged on real things).
  - It removes the empty switch-2 echo's borrowed peak (0.71 -> 0.53) and most dips.
  - It keeps the near worker's 'person' at 452 m.
  - It lowers the fixed-false-alarm threshold to 0.52 with the workers' headline unchanged (452 / 385 m).
  - The cost is a slower climb to 0.68 for the workers (472 -> 438 m near).
- Suggested next step: v38h without the smoother (= v38f + `foot='soft'`) as the candidate. The smoother changes nothing measurable, so drop it for simplicity. Its full eval30 (above, with the smoother) shows no new finding against v38e / v38g. A live run is still needed before any decision.
