# n_held: v41j (locked submission) on the HELD external recordings only

Branch night_b `exp/v41j-held` (from exp/v41j-metrics), server folder `~/night_held`. evaluate.py not read or run. v41j frozen: same code
(harness form `v41jh`, the m_metrics replay), same k-NN store, same naming levels, the same fixed threshold **0.48** (set on the ride's empty
track; this eval30 run re-derived it from the ride: 0.48, ride headline 461 / 425 m as before). Nothing below was tuned or chosen on these numbers.
Script `eval/harness/n_held.py` (row labels exactly as `m_auc_dump.py`: same TOL / WIDE rules, same negatives); figure `runs/night2/n_held.png`.

## 0. What was run, and is it held out?

* **Packages**: eval30 HELD = x_rg02a_B, x_rg02a_B~g, x_rg37_B, x_rg37_B~g, x_rg15_B, x_rgs34_B, x_rg43_A, x_rg43_A~n, x_rg47_A, x_rg47_A~n
  (RailGoerl24 recordings rg02a, rg37, rg15, rgs34, rg43, rg47; '~g' = simulated competing echo 50 m in front, '~n' = no radar; B packages are
  downscaled beyond ~510 m). All 10 played, 2,165 distinct pictures.
* **Stored RailSem19 outputs** made for them first (`rs19_store.py`, same segmenter class and weights as m_metrics section 0; median 164 ms per
  picture on the T4). Replay check: in this setup the ride's rows are identical to the m_metrics v41jh ride rows in 778 of 778 pictures (and
  those equal the live round-2 run, m_metrics section 0).
* **No shared recording with anything prepared**: the k-NN stores the version loads (`store18_v3.npz`, `store_v3.npz`) hold samples only from
  rg05a rg05c rg11 rg12 rg13 rg14 rg46 rg48 rg54 rg55 rg57a rg60 rgs29 (checked from the files' `src` field; eval30's own rule check found no
  ride / HELD sample). The naming levels: `llr18_v3.json` note says "external DEV far packages ... no ride, no HELD"; `blob_llr.json` "DEV only";
  `far25.json` "FAR set DEV half only"; `cue_llr.json` ride frames + synthetic pastes; `anchor.json` ride frames. No file in `solution/` names a
  HELD recording. The 0.48 threshold is from the ride.
* **Caveat (not fully virgin)**: HELD packages were *looked at* during earlier development (night_b `eval/harness/RESULTS.md`, around v29: HELD
  person ranges and HELD false-alarm minutes appear next to keep / drop decisions). They never fed a fitted file, but they are not untouched.
* **Groups missing from HELD**: **no non-human objects** (no box, bicycle, ladder, wheelchair, branch or gate in any HELD package) and **only one
  empty switch echo** (rg43, with and without radar), on which v41j put **no row at all**. So the non-human group has no held-out numbers, and the
  switch group has only "never reported". DEV numbers for both are listed in section 4, labelled as not held out.

## 1. Held-out table (group x range band)

Rows labelled by what they are on (positives = rows on a real thing of the group; negatives = rows on empty switch echoes, ghost / competing
echoes and nothing). AUC = Mann-Whitney of row confidence; TPR = share of positive rows at or above 0.48. Counts: positive rows / negative rows,
tracks (package x thing) and recordings. Rows of one thing are 5 per second and strongly correlated: the evidence is the track count, not the rows.

| group | 0-150 m | 150-300 m | 300-700 m | 700+ m |
|---|---|---|---|---|
| **humans** AUC | 1.00 | 1.00 | 0.99 | no negatives |
| humans TPR at 0.48 | 0.99 | 0.99 | 0.93 | 0.11 |
| humans rows pos / neg | 264 / 408 | 355 / 192 | 1372 / 149 | 341 / 0 |
| humans tracks (recordings) | 5 (3) | 6 (4) | 7 (5) | 6 (4) |
| of which upright: AUC / TPR | 1.00 / 1.00 (162 rows) | 1.00 / 1.00 (268) | 0.99 / 0.95 (1357) | - / 0.11 (341) |
| of which lying (rg43): AUC / TPR | 0.995 / 0.98 (102 rows) | 0.997 / 0.94 (87) | 0.92 / 0.00 (15) | - |
| **non-humans** | none in HELD | none | none | none |
| **switches** (empty switch echo rows) | 0 rows | 0 rows | 0 rows | 0 rows |
| negatives by kind | nothing 350, ghost 58 | nothing 72, ghost 120 | ghost 149 | - |
| negatives >= 0.48 | nothing 8.6 %, ghost 0 % | nothing 8.3 %, ghost 0 % | ghost 0 % | - |

All bands together, humans: AUC 0.95 (2,332 / 749 rows; the 'all' figure mixes bands and is lower than every band), TPR 0.83; 8 human tracks
(6 upright: rg02a, rg02a~g, rg37, rg37~g, rg15, rgs34; 2 lying: rg43, rg43~n) from 5 recordings. Beyond 700 m the TPR is low (0.11) because rows
there start at 0.20-0.40 and only rise once the far crop confirms (figure, middle).

Negatives: the only negatives at or above 0.48 are 18 camera-only rows per 02a package (pictures 481-498, 154 -> 124 m, named 'person', the
real person then at ~42 m); ghost echoes stay at 0.40-0.47 (never >= 0.48).

## 2. Per human thing (eval30.xscore at 0.48; first alarm / lasting detection / lasting 'person', m)

| thing | first alarm | lasting detection | lasting 'person' | names at alarm level |
|---|---|---|---|---|
| rg02a_B person (walk) | 689 | 622 | 603 | person 327, object 31 |
| rg02a_B~g (competing echo) | 742 | 616 | 484 | person 258, object 115 |
| rg37_B person (seen 898-296 m) | 692 | 692 | 677 | person 222, object 9 |
| rg37_B~g | 730 | 730 | 680 | person 224, object 28 |
| rg15_B person (dusk walk) | 696 | 696 | 682 | person 346, **object on switch 7, empty switch 1** |
| rgs34_B person (seen 898-365 m) | 673 | 673 | 637 | person 159, object 21 |
| rg43_A lying person (seen 471-41 m) | 290 | 290 | 268 | person 133, object 13 |
| rg43_A~n lying person, no radar | 72 | 72 | 54 | object 10, person 9 |

With radar every held-out person is detected and named: upright persons named from 484-682 m (median 657 m; DEV median with radar 680 m),
the lying person from 268 m (DEV lying persons 212 / 339 m). Without radar the lying person is found only at 72 m (named 54 m).

## 3. Switch group and the switch words

* **Empty switch echo (rg43, rg43~n)**: 274 pictures each; v41j puts no row on it in any picture, so it is above 0.30 for **0 s** and above
  0.48 for **0 s**. One echo in one recording: this says nothing general about switch echoes.
* **Switch words**: 70 rows carry one: 'empty switch' 63 rows and 'object on switch' 7 rows, **all on the rg15_B person** at 802-684 m (far,
  downscaled pictures). Counted as right only when 'empty switch' is on an empty switch and 'object on switch' on a real thing: **7 of 70
  right** (the 7 'object on switch'; the 63 'empty switch' rows are on a person). No switch word on the rg43 switch echo (no rows there).

## 4. False alarms on held-out empty track (0.48)

eval30's alarm seconds on nothing (rows >= 0.48 not within the wide tolerance of any labelled thing, person or echo), all zones:

| package | minutes | alarm s | s per min | events | wrong 'person' events |
|---|---|---|---|---|---|
| **rg47_A (empty track)** | 0.86 | 0 | **0.0** | 0 | 0 |
| **rg47_A~n (empty, no radar)** | 0.86 | 0 | **0.0** | 0 | 0 |
| rg02a_B / rg02a_B~g | 1.66 each | 3.6 each | 2.16 | 1 each | 1 each |
| rg37_B, rg37_B~g, rg15_B, rgs34_B, rg43_A, rg43_A~n | 7.77 together | 0 | 0.0 | 0 | 0 |
| **all HELD** | 11.81 | 7.2 | **0.61** | 2 | 2 |

The ride's fixed point is 0.30 s per minute. The held-out empty track has none in 1.7 min (too short to tell 0.0 from 0.3); over all HELD
minutes the rate is 0.61 s/min, all from one camera-only 'person' event at 154-124 m in rg02a (the same pictures in B and B~g, so one event
counted twice). DEV externals for comparison (m_metrics section 1): 0.60 (radar) / 0.0 (competing echo) / 0.65 (no radar) s/min.

## 5. NOT held out: DEV numbers for the groups HELD lacks

From the m_metrics dump of the 25 DEV packages (`auc_rows_v41j_ext.json`, same row labels, same negatives), regrouped. These recordings
supplied the k-NN store and the naming levels: **not held out**, shown only because HELD has no non-humans and no reported switch echo.

| DEV (not held out) | 0-150 m | 150-300 m | 300-700 m | 700+ m |
|---|---|---|---|---|
| non-humans AUC / TPR at 0.48 | 0.77 / 0.51 | 0.62 / 0.62 | 0.92 / 0.72 | - |
| non-humans rows / tracks | 662 / 9 | 168 / 4 | 199 / 1 (gate) | - |
| empty switch rows >= 0.30 / >= 0.48 | 100 % / 97 % (116 rows, 4 tracks) | 99 % / 97 % (134, 2) | 100 % / 11 % (159, 1) | - |
| humans AUC / TPR (for comparison) | 0.96 / 1.00 | 0.93 / 0.95 | 0.99 / 0.98 | - / 0.22 |

## What it shows

On the held-out recordings v41j separates people from ghost echoes and empty-track rows as well as on DEV (AUC 0.99-1.00 in every band up to
700 m; TPR at 0.48 0.93-0.99), names every held-out person with radar (upright 484-682 m, lying 268 m), and has no alarm on the held-out
empty track. The evidence is thin: 8 human tracks from 5 recordings, 1.7 min of empty track, one switch echo that is never reported. HELD has
**no non-human objects and no reported switch**, so the weaker DEV results there (non-humans AUC 0.62-0.77 inside 300 m; empty switch
echoes >= 0.48 in 97 % of their rows inside 300 m) remain untested on held-out data. The one held-out switch-word result is negative: 63
'empty switch' rows on a far person (rg15).

![held-out figure](n_held.png)

Figure: left, every held-out row (range, confidence) by what it is on, with the 0.48 line; middle, confidence vs range per held-out human
track; right, humans' TPR at 0.48 per band (with AUC and track counts) and the share of empty-switch rows >= 0.48 (none in HELD).
