# o_swbar: does a lower bar for 'object on switch' (vs 'empty switch') help the frozen v41j?

Branch night_b `exp/v41j-swbar` (from exp/v41j-multi 084420b), server folder `~/night_swbar`. evaluate.py not read or run. Words only: the
confidence is untouched by construction (the bar only feeds the class word). Scripts `eval/harness/o_swbar.py` (exact re-wording + labels),
`o_swbar_sum.py` (pooled / nested choice), `o_swbar_fig.py`, `o_swbar_patch_swlog.py` + `o_swbar_run_job.sh` (the replays); results
`eval/v41j_swbar/` (o_swbar.json every labelled row with its word under every setting, o_swbar_sum.json, o_swbar.png).

## 1. The bars and the grid (fixed by reasoning before any result)

v41j words an echo at a switch 'object on switch' once, on **K of the last N** pictures, the best camera detection at the echo has a raw foot
weight `exp(-d^2 / 2 sigma^2)` >= **W**, where a far-crop detection only counts at peak >= **FAR**; otherwise 'empty switch' (kept once set).
Current: FAR 0.025, W 0.5 (1.18 sigma), K 3 of 5. Only lower bars, so every setting can only move rows from 'empty switch' to 'object on switch':

| | S0 (current) | S1 | S2 | S3 | S4 | S5 |
|---|---|---|---|---|---|---|
| change | - | 2 of 5 | W 0.3 (1.55 sigma) | FAR 0.01 | 2 of 5 + W 0.3 | S4 + FAR 0.01 |

## 2. How it was measured

* One replay per unit of v41jh (the m_metrics replay = the live run) with a **logging-only** patch (A30_SWLOG: per picture and echo track the
  rule's inputs - every owned body's raw foot weight, detector and far peak, the steady hole's and strip region's foot weights - and every
  picture in which the rule decides the word). rg11 / rg12 / rg13 / rg14 (`_A`, radar) use their o_multi LORO-rebuilt store / LLR (same fold
  repos); HELD rg15_B, rg43_A and the ride use the shipped artefacts. **Checks: the rows are identical to o_multi's fold rows (4 / 4) and to the
  m_metrics ride replay; recomputing the word from the log with S0 reproduces all 577 logged words.** `~n` packages, rg54, rg57a get no switch
  word in v41j at all (o_multi), so no setting can change them.
* Every setting's word then recomputed exactly from the log; rows labelled as o_multi (`m_auc_dump.ext_rows`, objects at a switch =
  non-human things within 30 m of a switch echo or in a by-eye switch zone).
* **Nested leave-one-recording-out**: per unit (rg11, rg12, rg13, rg14, rg15, rg43, ride) the setting is chosen on the OTHER units by balanced
  accuracy = mean(objects-at-switch rows worded 'object on switch', empty-switch rows worded 'empty switch'), over rows that carry a switch word,
  subject to the ride's switch-1 echo keeping its 'empty switch' rows (not applied when the ride is the held unit); ties -> nearer the current.

## 3. Pooled numbers per setting (all units, in-sample for the choice; rows with a switch word)

| | S0 | S1 | S2 | S3 | S4 | S5 |
|---|---|---|---|---|---|---|
| objects at switch -> 'object on switch' (of 355) | 54 | 58 | 57 | 54 | **88** | 88 |
| empty switch -> 'empty switch' (of 12) | **9** | 8 | 9 | 6 | 8 | 5 |
| balanced accuracy | 0.45 | 0.42 | 0.46 | 0.33 | 0.46 | 0.33 |

S4's +34 rows are almost all one track (rg12 bicycle, +31); FAR 0.01 only costs (an rg11 detector peak on the empty switch's lever).

## 4. Nested choice and held-out result

| held unit | chosen on the others | held: obj at switch -> 'object on switch' | held: empty switch -> 'empty switch' |
|---|---|---|---|
| rg11 | S4 | 35 / 141 (current 34) | **5 / 9 (current 6)** |
| rg12 | S0 | 0 / 70 (current 0) | - |
| rg13 | S2 | 9 / 77 (current 9) | 3 / 3 (current 3) |
| rg14 | S4 | 12 / 67 (current 11) | - |
| rg15 (HELD) | S4 | - (person, not at a switch: 'object on switch' 8 vs 7 of 70 worded rows) | - |
| rg43 (HELD) | S4 | - (no row on its echo gets a switch word) | - |
| ride | S4 | - | switch 1: 33 / 33 'empty switch' (current 33) |

**Held out together: objects at switches 56 of 355 worded rows 'object on switch' (current 54; +0.6 points), empty switches 8 of 12 'empty
switch' (current 9).** By band (objects at switches, 443 rows): 0-150 m 56 / 380 (current 54), 150-300 m 0 / 63 (current 0; all 63 stay 'empty
switch'); 88 rows (0-150 m) get no switch word in any setting - they are named wheelchair 36, bicycle 50, object 2. Empty switch rows: 75 of 87
get no switch word (rg11 echo named 'person', a lever / gate on it), unchanged by the bar.

**Ride: nothing changes in any setting.** Only the switch-1 echo (r4) enters the rule: 33 'empty switch' rows in S0-S5. The switch-2 echo (r2)
is plain 'object' (never at a switch in v41j, k_v41_rounds), workers and tripod never enter the rule; the ride's rows are identical in every
setting, and confidence is not touched anywhere.

![o_swbar](o_swbar.png)

Figure: (a) pooled share per setting; (b) nested choice per held recording vs current; (c) the rule's per-picture input (best foot weight at the
echo, any far level) for worded pictures: objects at switches 80 % of pictures have **no** camera detection at the echo at all, empty switches
47 %, and the empty-switch echoes have a strong match (0.8) in ~40 % (rg11's lever / gate); (d-i) pictures, yellow line = approximate row of the
echo's range: rg12 bicycle flipped by S4 only, rg12 / rg13 / rg14 objects 'empty switch' in every setting, rg11 box right in every setting,
rg11 empty switch lost by S4.

## What it shows / recommendation

Lowering the bar does not improve the switch words held out: +2 of 355 object rows, -1 of 12 empty-switch rows, the ride unchanged. The bar is not
the bottleneck; the evidence is: for objects at switches the camera has no detection at the echo in 80 % of the worded pictures (no bar can use
it), while the empty switch echoes that do get the word often carry a strong, well foot-matched detection (lever / gate), so the input does not
separate the two classes. **Keep v41j's current bar (S0).** Improving the word needs better camera evidence at switches (detection of small
objects between switch rails at 50-300 m), not a lower bar. Caveats: 4 recordings with objects at switches, 2 with empty-switch words (12 rows,
9 of them rg11); rows of one track are strongly correlated; the object recordings shaped v41j's design (o_multi section 0).
