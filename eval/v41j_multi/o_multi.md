# o_multi: frozen v41j on a multi-object held-out test (humans / non-humans / switches)

Branch night_b `exp/v41j-multi` (from exp/v41j-held), server folder `~/night_multi`. evaluate.py not read or run. v41j frozen: harness form
`v41jh` (the m_metrics replay, identical to the live run on the ride), fixed threshold **0.48** (from the ride; every fold re-derived 0.48 and the
ride headline 461 / 425 m). Nothing was tuned or chosen on these numbers. Script `eval/harness/o_multi.py` (row labels exactly as `m_auc_dump.ext_rows`),
fold scripts `o_multi_fold.sh`, `o_multi_run_fold.sh`; results `eval/v41j_multi/` (o_multi.json with every labelled row, per-fold eval30.json, refit logs).

## 0. Which route, and what is held out

**Route 1 (fresh data) is not possible without a download.** On disk (both servers and locally): RailGoerl24 recordings 02-05, 11-15, 17-41,
43, 46-48, 54, 55, 57, 60 and 122 OSDaR23 pictures. RailGoerl24's only labelled non-human class is bicycle (recordings 09, 12, 13); every
non-human object recording (11 box + branch, 12 wheelchair + bicycle, 13 bicycle, 14 ladder, 57 gate) is DEV. The switch recording
'Weichenstellung' (59) is not downloaded. The unused recordings on disk (17-41 except 29/31/34/37) are standing-camera clips of persons, not
drives, so they give neither objects, switches nor empty track. rg57b is the same pictures as 57a. No download was made; no licence accepted.

**Route 2: leave-one-recording-out (LORO)** on the 9 DEV recordings with objects, lying persons, an empty switch or empty track: 11, 12, 13, 14,
57a, 46, 48, 54, 55 (17 packages: `_A` with radar, `~n` without; 55 has no `~n`). Per recording R:
* **Rebuilt without R** (exact same builder and settings: night_d `dino18.py store` / `dino18.py llr`, regions `r18c`): the k-NN store
  `store18_v3.npz` (3,304 entries -> 2,732-3,265) and the strip evidence fit `llr18_v3.json` (shipped w 8.08 / b -5.73; folds 4.60 / -2.74 (48)
  to 10.98 / -8.49 (57a)). **Check: the rebuild with every recording equals the shipped store bit for bit and the shipped LLR (8.0785 / -5.7344).**
* Then v41jh was played on R's packages only with those two files swapped in (a copy of the m_metrics repo per fold; the variant hash includes
  both files, so no cached row could be reused). Nothing else in v41j changed.
* **Not rebuilt**: `namemap_levels.json` (fitted on 54 / 55 clear-track and switch pictures: folds 54 and 55 are therefore NOT held out for it;
  it names no other recording); `far25.json` ("FAR set DEV half", provenance not re-checked here); `blob_llr.json` (its fit script names no
  external recording); the ride-only files (cue_llr, anchor, calibration, band widths); pretrained RailSem19 / Mapillary / DINOv3 / dino.txt
  weights. The `~n` / `_A` packages share their recording, so they leave together.
* **Not virgin**: v41j's design choices (switch words, sw_safe, foot sharing, hole-cuts-both-rails, the empty-switch handling) were made while
  looking at exactly these recordings (m_metrics section 1 / 3b lists them per thing). LORO removes the fitted artefacts' knowledge, not the
  designer's.
* Humans also include the **HELD** rows of n_held (rg02a, rg37, rg15, rgs34, rg43 + ghost / no-radar variants, rg47 empty track): no HELD
  recording is in any artefact.

**Effect of LORO**: almost none. The k-NN store / LLR only act on camera-only (strip-detector) tracks; radar-backed rows are unchanged. Of 18
package-things, 13 are identical to in-sample; 12 bicycle is named earlier (79 m vs 53 m), 12~n bicycle gets an alarm it lacked in-sample
(81 m vs never), 13 bicycle 67 vs 65 m, 12~n wheelchair 54 vs 57 m, 48~n lying 86 vs 91 m.

## 1. Group x band (held-out = LORO + HELD rows; fixed threshold 0.48)

AUC = Mann-Whitney of row confidence, positives = rows on a real thing of the group, negatives = rows on empty switch echoes, ghost echoes and
nothing (LORO + HELD). TPR = share of positive rows >= 0.48. Tracks = package x thing type with rows in the band; rows of one track are 5 per s
and strongly correlated, so the evidence is the track count.

| group | 0-150 m | 150-300 m | 300-700 m | 700+ m |
|---|---|---|---|---|
| **humans** AUC / TPR | 0.97 / 0.99 | 0.93 / 0.93 | 0.98 / 0.93 | no negatives / 0.11 |
| humans rows pos / neg; tracks (recordings) | 456 / 1321; 9 (5) | 528 / 326; 8 (6) | 1432 / 308; 8 (6) | 341 / 0; 6 (4) |
| of which LORO lying (46, 48) AUC / TPR | 0.94 / 0.97 (192 rows, 4 tr) | 0.66 / 0.81 (173, 2) | 0.88 / 0.82 (60, 1) | - |
| **non-humans** AUC / TPR | **0.84 / 0.55** | **0.70 / 0.62** | 0.95 / 0.72 | none |
| non-humans rows pos / neg; tracks (recordings) | 662 / 1321; 9 (5) | 168 / 326; 4 (4) | 199 / 308; 1 (1, the gate) | 0 |
| **switches**: empty switch echo rows >= 0.30 / >= 0.48 | 100 % / **97 %** | 99 % / **97 %** | 100 % / 11 % | none |
| switch rows; echoes (packages) | 116; 4 | 134; 2 | 159; 1 (rg54) | 0 |
| negatives by kind | nothing 1147, empty sw 116, ghost 58 | empty sw 134, ghost 120, nothing 72 | empty sw 159, ghost 149 | - |

All bands: humans AUC 0.92, TPR 0.84 (2,757 / 1,955 rows, 12 tracks, 7 recordings); non-humans AUC 0.81, TPR 0.59 (1,029 rows, 7 things
of 6 types - box, branch, wheelchair, upright bicycle, lying bicycle, ladder, gate - in 5 recordings). Same cells in-sample (shipped store):
non-humans 0.79 / 0.51, 0.52 / 0.62, 0.93 / 0.72 against LORO-only negatives; LORO-only: 0.81 / 0.55, 0.52 / 0.62, 0.93 / 0.72 (no change
beyond 150 m). Non-humans at 150-300 m are ranked below the empty switch echoes (their rows median ~0.40, the echoes ~0.6-0.9).

## 2. Per thing (LORO; eval30 at 0.48: first alarm / lasting detection / lasting name, m)

| thing | radar | no radar |
|---|---|---|
| 11 box (on the rail, at the turnout) | 118 / 53 / never ('object on switch' 23, 'empty switch' 7 rows at alarm) | 78 / 42 / never |
| 11 branch | never | never |
| 12 wheelchair | 100 / 100 / 83 | 54 / 54 / 50 |
| 12 bicycle (upright) | 179 / 84 / 79 ('empty switch' 44 rows) | 81 / 81 / 79 (in-sample: never) |
| 13 bicycle (lying) | 67 / 67 / 48 | 44 / never / never |
| 14 ladder | 45 / 45 / never | never |
| 57a gate | 634 / 514 / never ('person' 134 rows at alarm) | 48 / 48 / 48 |
| 46 lying person | 248 / 236 / 212 | never |
| 48 lying person | 384 / 384 / 339 | 86 / 86 / 86 |

Non-humans with radar: 6 of 7 alarm (median first alarm 109 m), lasting detection median 76 m, lasting correct name only 3 of 7; without radar
5 of 7 alarm, 4 lasting. The branch never alarms; the gate is 'person' at alarm level in 134 rows.

## 3. Switches

* **Empty switch echoes** (radar packages; pictures with the echo >= 28 m): rg54 340 pictures: >= 0.30 for **63.4 s** (573 -> 30 m), >= 0.48
  for **35.0 s**, named 'object'; rg11 126 pictures: 15.8 s / 15.2 s (228 -> 30 m), named 'person' in 71 rows (a lever / gate on the echo,
  labelled only as switch); rg13 181 pictures: 0 s / 0 s; rg43 (HELD) 13 pictures: 0 / 0. Together 132 s of echo in view: >= 0.30 for 79 s
  (60 %), >= 0.48 for 50 s (38 %). Without radar the same echoes give 0.2 s (rg11~n) and 0 s.
* **Real objects at a switch vs empty switch echoes** (object rows in a by-eye switch-zone picture or within 30 m of a switch echo):
  AUC **0.20** at 0-150 m (482 / 116 rows, 7 object tracks / 4 echo packages), **0.10** at 150-300 m (63 / 134), 0.33 at 300-700 m (3 / 159);
  all 0.44. TPR of those objects at 0.48: 0.58 / 0.27 / 0.0. v41j ranks empty switch echoes ABOVE real objects at switches.
* **Switch words** (LORO + HELD): 'empty switch' 402 rows, **right 9 (2 %)** - 301 on objects at a switch, 63 on the rg15 person, 28 on other
  objects, 1 on nothing; 'object on switch' 64 rows, **right 61 (95 %)** (54 on objects at a switch; 7 on the far rg15 person, not at a switch, counted right as in n_held), 3 on an
  empty echo; strictly (only objects at a switch) 54 of 64 (84 %).
  Overall 70 of 466 right (in-sample 78 of 411).

## 4. False alarms (eval30 alarm seconds on nothing at 0.48, all zones, whole package minutes)

| set | radar: min / s / events (s/min) | no radar: min / s / events (s/min) |
|---|---|---|
| LORO (17 packages) | 10.28 / 9.2 / 4 (**0.89**) | 9.53 / 7.8 / 1 (**0.82**) |
| HELD (10 packages) | 10.04 / 7.2 / 2 (0.72) | 1.77 / 0 / 0 (0.0) |
| **held-out together** | **20.3 / 16.4 / 6 (0.81)** | **11.3 / 7.8 / 1 (0.69)** |
| pure empty-track packages only (54, 54~n, 55, 47, 47~n) | 3.45 / 7.8 / 1 (2.3) | 2.70 / 7.8 / 1 (2.9) |

Wrong 'person' events: 4 (rg11 lever on the switch echo, rg57a gate, rg02a twice = the same event in B and B~g). The rg54 event (7.8 s) is the
same camera event in both radar conditions. The ride's fixed point is 0.30 s/min; held out, v41j runs at ~0.7-0.9 s/min with these few events.

**The >= 10 min empty-track request is NOT met.** Pure empty track available: 6.15 min (rg54 2 x 1.84 incl. its empty switch, rg55 0.75 radar
only, rg47 2 x 0.86), from only 3 recordings, and 54 / 55 are held out only for the k-NN store / LLR, not for namemap_levels. 10+ min per
condition is reached only by counting whole package minutes (20.3 radar / 11.3 no radar), most of which have a labelled thing ahead. Every other
drive on disk is in these sets; RailGoerl24's other recordings here are standing-camera person clips. Meeting it needs new drive data
(e.g. more OSDaR23 sequences or the remaining RailGoerl24 drives): a download, not made.

![multi-object held-out figure](o_multi.png)

Figure: (1) every held-out human row (LORO lying + HELD) and every negative, confidence vs range, 0.48 line; (2) the same for non-humans;
(3) empty switch echo rows vs real objects at a switch, 0.30 / 0.48 lines; (4) group x band: TPR at 0.48 per group with AUC and track /
recording counts, share of empty switch rows >= 0.48 with row / package counts.

## What it shows

Held out, v41j separates people well (AUC 0.93-0.98 to 700 m, TPR 0.93-0.99), non-humans only moderately (AUC 0.84 inside 150 m, 0.70 at
150-300 m; TPR 0.55-0.62) and empty switches not at all: an empty switch echo is above 0.48 in 97 % of its rows inside 300 m and scores higher
than a real object at a switch (AUC 0.10-0.20); 'empty switch' is right in 2 % of its rows, 'object on switch' in 95 %. LORO barely moves
anything because the refitted artefacts only touch camera-only tracks. Caveats: 7 non-human things in 5 recordings, 4 switch echoes, 6 min of
pure empty track; the object recordings shaped v41j's design; folds 54 / 55 keep namemap_levels fitted on them.

## Plan for the rest

1. Download (with the user's OK) more drive data with obstacles, switches and long empty stretches (OSDaR23 sequences with labelled switches /
   road vehicles / buffer stops; RailGoerl24 'Weichenstellung' 59); build packages with `simx.py build` (same lens, simulated radar, `_A` / `~n`)
   and run v41jh frozen: that is the first truly virgin non-human / switch / empty-track test.
2. Rebuild `namemap_levels.json` without 54 / 55 (namemap.py run + namemap_tables.py levels) and re-run folds 54 / 55.
3. Check `far25.json`'s FAR set for object recordings; if any, rebuild without them (v25_make_table.py).
4. Count tracks per labelled thing instead of package x type (needs the thing name in ext_rows).
