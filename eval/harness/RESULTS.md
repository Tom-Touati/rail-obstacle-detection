# Step 1: the frozen baseline and how far the harness can be trusted (2026-12-11)

Baseline v29 (`solution_v26`, commit cea854f, `V26_BLOB=1`, far crop off), reference v16. Frozen in `baseline/`: commit, switches, file hashes, every row of 31 packages (9,430 pictures). Numbers: `table.csv`, per sequence `out/v29_scores.json`.
The complete run gives exactly the published rows of v29 and v16 in the 17 packages both have (7,978 pictures).

## Subset: 30 sequences + 3 of the ride (report only)
| | tune 15 | held out, reused 6 | held out, clean 9 |
|---|---|---|---|
| persons / other objects | 5 / 10 | 3 / 3 | 3 / 6 |
| day / dusk / night / other (rain, fog, glare, dark) | 7 / 3 / 1 / 4 | 3 / 1 / 1 / 1 | 8 / 1 / 0 / 0 |
| straight / curve / switch | 10 / 2 / 3 | 6 / 0 / 0 | 8 / 0 / 1 |
| pasted / real pictures | 10 / 5 | 6 / 0 | 6 / 3 |

## Warm-up, measured on all 33 sequences (share of bursts that say the same as the complete run)
| pictures before the burst | 0 | 5 | 10 | 20 | 30 | 40 | 60 | **80** | 120 |
|---|---|---|---|---|---|---|---|---|---|
| v29 (373 bursts), detected | 75 % | 84 % | 91 % | 92 % | 92 % | 92.5 % | 96 % | **98.9 %** | 98.9 % |
| v16 (338 bursts), detected | 83 % | 86 % | 95 % | 96 % | 96 % | 96 % | 98.8 % | **99.4 %** | 99.7 % |

Half of the bursts lie around the point where detection starts, the hardest place. Chosen: the shortest warm-up with at least 98 % for both (the limit was not written down before the run). That is 80 pictures, 16 s.
The 6.6 s camera memory is not the longest one: blob places average up to 60 sightings and the mount-drift tracker needs 30-100 pictures. **A short warm-up is mostly too optimistic, not too strict:** with 10-40 pictures 24-29 bursts detect what the complete run does not.
Cold burst only (no warm-up at all): 7 of 30 found instead of 17, none with the right class.

## Quick search against every picture
33 of 33 sequences agree for v29 and v16, for detection and for the right class (both find nothing, or within 5 m or 10 %; every-picture distance = from there on 90 % of all bursts detect). Against "from there on ALL bursts detect" 32 of 33: `B_person_noradar` is found from 150 m, with a short gap that ends at 111 m; the samples jump over it.
Larger differences inside the limit: `ride_person_near` 452 against 440 m, `A_person` 305 m against 282 m by the strict rule.
Tried as a "new variant", v16 gets the same 33 answers with the short search.

## Pictures looked at (44 zoomed tiles, picture beside mask)
* The truth sits on the objects in every tile.
* `T2_box`, `T1_beam`, `H_beam`: a clear hole in the mask, found for a while, then lost again nearer than 60 m. The hole fades for a few pictures, v29 forgets the object and does not place it again in time. The published v26d run on T2 loses it at the same place (last row 61 m), so it is the baseline's, not the harness's.
  `T1_beam` is missing only from about 50 to 43 m and has just come back where the sequence ends; the strict rule still counts it as not found.
* `C_tripod`, `I_rock_dark`, `F_block_dusk`, `rg43_lying` (at 21 m; a faint hole at 11 m): the network paints rail over the object; there is no hole. `H_pole_dusk`: a thin hole; `H_branch_fog`: faint marks only.
* `rg57_gate`: the rail simply ends at the gate, which v29 takes for the end of the mask. `rg13_bicycle`, `rg14_ladder`: holes only in the last metres, in a switch.
* `A_hidden_rain` at 402 m and `ride_tripod` at 248-128 m are lucky hits: the radar echo is right, but the body that raised the score belongs to another person. The harness counts them as found.
* `B_person_noradar`: at 168 m the person is as clear as at 148 m; the distance estimate is restarted there.

## Baseline (m; gap between last miss and first lasting hit)
| type | v29 | v16 |
|---|---|---|
| person, pasted | 431-433, 305-307, 294-295 (night), 235-236 (night), 150-152 (no radar), 96-98 (child, glare), never (legs hidden, rain) | same, child 85-86 |
| person, real pictures (our lens) | 215-222, 182-191, 122-130 (dusk), lying: never | same |
| barrier | 113-115 (rain), 52-54 | 90-92, never |
| box | at least 110 (first sight), 67, one lost again | never |
| pole | 61-63, 50-51, never (dusk) | never |
| drum / gate | 59-61 / 59-61, real gate never | never |
| beam | twice found, then lost | never |
| tripod, block, rock, branch, bicycle, ladder | never | never |
| ride (report only) | persons 452-454 and 423-425, tripod found, then lost | same |

| | v29 | v16 |
|---|---|---|
| found, of 30 | 17 (persons 9 of 11, objects 8 of 19) | 10 (9, 1) |
| right class, of 30 | 8, all persons (8 of 11) | 8 |
| median person, found / right class | 182-191 m = 21 s at 31 km/h / 150-152 m | same |
| false alarms outside switches, 3.9 min | 0.26 per min, 1.3 s per min: one radar ghost planted in scene A | same |
| at switches, 0.5 min with one in view | 0 | 0 |
| alarms at the wrong distance | 1.1 s per min (beam J) | 0 |
| ride and its rain and night copies: outside (3.7 min) / at switches (2.9 min) | 0 / 0.7 alarms, 2.0 s per min, the motor cover of switch 2 | 0 / 0 |

v29 has only the words 'person' and 'obstacle', so the right class is impossible for the 19 other objects.

**Confidence** (bursts of the subset, share of rows on a real object; tune / held out): 15-30 % said: 95 / 99 % right; 30-50 %: 68 / 100 %; 50-70 %: 81 / 95 %; 70-90 %: 56 / 100 % (18 / 51 rows); over 90 %: 100 / 100 %.
The stated numbers are far too low here, because the subset is made of real hazards and has almost no empty radar echoes. Use this to compare variants, not as a calibration.

**Milliseconds per picture, p95** (ride, real network, quiet machine)
| | network | evidence | blobs | rest | total | pictures over 200 ms |
|---|---|---|---|---|---|---|
| T4, v29 (200 pictures) | 285 | 30 | 32 | 3 | **342** | all |
| T4, v16 (200) | 276 | 27 | - | 3 | **305** | all |
| CPU server, 8 threads, v29 (30) | 7,166 | 17 | 16 | 2 | **7,198** | all |
| CPU server, 8 threads, v16 (30) | 7,225 | 16 | - | 2 | **7,242** | all |
| CPU, one core, without the network, v29 (200) | - | 25 | 23 | 2 | 48 | - |

**Time per run** (8 cores, masks stored): quick search v29 297 s, v16 171 s; from cache about 1 s; every picture of all packages v29 101 s, the search on complete packages (`--whole`) 123 s.

## Weak points
1. The quick search is slower than playing everything for v16 and v29, because of the 16 s of warm-up. It pays only for variants with a slow part that needs no memory.
2. 30 objects, one each: a difference of one or two is chance. Only 3 real persons in the clean part, all standing upright, all from one data set.
3. No switch and no false-alarm minutes in the clean held-out part; held-out false alarms are 1.3 min of scenes with the ride's own background.
4. Distances are read at samples: a short gap can be jumped over. The gap given (about 2 m) is the step of the search, not the uncertainty; another sampling can land on the other side of such a gap (B: 150 or 185 m in a trial with different samples).
5. T1-T6 start at 175 m: the first 80 pictures there have less warm-up than asked for, like the complete run.
6. A hit only needs the right distance, so credit taken from another body counts as found (two cases above). `G_person_night` has a drum 4 m and a barrier 12 m behind it.
7. Changes made after seeing first results: near end 32 -> 40 m (below 33 m the foot leaves the picture; 40 m is the rule of earlier scoring), warm-up 60 -> 80, the switch zone widened to its blades and motor cover, first sight of the real gate set by eye.
8. The walks are played as drives: the background stands still, which a real approach does not.

# Step 2 and 3: judged on real data only (2026-12-11)

Judging set `real.json` (`HARNESS_SET=real`, `--whole`, every picture):
* RIDE: whole system, our ride (developed on).
* RailGoerl24: camera path only, no radar, distances as our lens's equivalent.
  * DEV (opened by earlier work): walks 05 (x3) and 60; drives 11-14, 46, 48, 57a, 54, 55; 14 standing clips.
  * HELD: walks 02 (x2), 15 and 37; lying persons 43 and 47; 6 standing clips; 4 children's clips.
  * There is no held-out real non-person object.
* OSDaR23: naming benchmark only.
* Synthetic scenes: not used in any decision.

| step | change | real DEV | HELD / RIDE | T4 p95 | decision |
|---|---|---|---|---|---|
| baseline | v29 | persons 5/6 (133-142 m), objects 3/7, right class 4/13 | HELD 4/5 (206-213 m); RIDE 432-433 m, switch 0.9 alarms/min | 345 ms | |
| 0 narrow | fp16, GPU resize, rows below the horizon, middle 768 columns | rg05a 139 -> 104 m | rg02a 206 -> 175, rg02b 215 -> 161, rg15 122 -> 114 m | 177 ms | dropped: persons lose confirmation within 200 m |
| 0 band | the same, all columns (v17d / v20 path) | rg60 +1 step | rg15 named 1 step later; RIDE far person 423 -> 386 m, +0.5 alarms/min outside switches | 259 ms | **kept** (faster, no loss within 200 m) |
| 1 track | Kalman + assignment along the rail; a steady track holds through brief misses | wheelchair 71 -> 82 m, bicycle 72 -> 104 m | RIDE outside switches back to 0; motor cover 1.26 -> 1.62 s/min | 259 ms | **kept** |
| 2 forks | skeleton forks = switch, label 'infrastructure' below the alarm | objects 3/7 -> 0/7, lying person lost | all switch alarms gone; HELD 0.31 -> 0 alarms/min | +1 ms (CPU) | dropped |
| 2b N9 | one body, two echoes, known switches last | no change | no change | same | dropped (no gain) |
| 3 CLIP | zero-shot naming, half-size crops, threshold 0.5 (DEV: 0.3 gives 12.6 % wrong names on the ride, 0.7 names nothing new) | right class 4/13 -> 6/13 (wheelchair 65-71, bicycle 104 m), 0 wrong | no change | 282 ms | dropped by the latency rule (+23 ms) |
| 4 full frame | crops from the full frame | 7/13 (lying person 53-60, wheelchair 82-87 m), bicycle 104 -> 59-66 m, 3.5 % wrong | no change | 280 ms | dropped (latency) |
| 5 multi-frame | mean embedding, ECC stack for small crops | 7/13, bicycle back to 104 m, 0 wrong | no change | 320 ms | dropped (latency) |
| 6 per track | summed log-probabilities, margin, 'unknown obstacle' | no change | no change | (as 5) | dropped (no gain) |
| 2+3 | forks alarm only on a CLIP-named thing | box lost, wheelchair 82 -> 65-71 m, lying person lost | HELD 0.31 -> 0 alarms/min; ride motor cover unchanged | (as 3) | dropped |

Naming benchmark (`bench_naming.py`, 1,987 real crops at known size; `out/bench_naming.json`):

| | DEV: 10-20 / 20-40 / 40-80 / 80+ px | HELD (RailGoerl24 + OSDaR23) | time per crop |
|---|---|---|---|
| CLIP ViT-B/16 | 68 / 81 / 97 / 91 % | 61 / 91 / 75 / 45 % | 31 ms (shared T4) |
| OWLv2-base | 68 / 74 / 93 / 84 % | 58 / 68 / 81 / 56 % | 792 ms |

The weak held-out 80+ px cell is mostly OSDaR23 catenary poles.
Weights: openai/clip-vit-base-patch16 (MIT) and google/owlv2-base-patch16-ensemble (Apache-2.0), from the Hugging Face hub on 2026-12-11; no training.

**Step 3, kept configuration (v29_s1 = band model + rail tracking), every picture:**

| | HELD | all RailGoerl24 | RIDE |
|---|---|---|---|
| persons found | 4/5, median 206-213 m | 9/11, median 139-148 m | 409-410 m |
| objects found | none in the split | 3/7 | |
| right class | 4/5 | 8/18 | 2/3 |
| false alarms per min | 0.31 (0.49 s/min) | 0.26 | 0 outside switches, 0.9 at switches (1.62 s/min) |
| standing persons found (about 50 / 200 / 400 m) | 27 / 14 / 0 % | 41 / 31 / 0 % | |

* The quick search and every picture agree on 21 of 21 sequences.
* T4 p95 259 ms: segmenter 200, evidence 26, blobs 32, rest 3. 200 ms is not reached.
* On the held-out split the kept configuration equals v29. Its gains (wheelchair, bicycle) are on DEV only.

**Braking at 31 km/h** (8.6 m/s):
* Assumed: 3 s from alarm to full brake force and a deceleration of 0.5 m/s². This is a typical service-brake value for heavy rail, an assumption **not taken from a verified source**.
* Stopping distance = 26 + 74 = 100 m; at 1.0 m/s² it is 63 m.
* Persons named before 100 m: HELD 4/5, DEV 4/6, ride 2/2. Missed: lying persons (rg43, rg46), the dusk walk rg15 (named from 114-122 m, just enough).
* No object other than persons is named; v29_s1 only says 'obstacle'. Objects found before 100 m: wheelchair 82 m and box 67 m are inside it; bicycle 104 m is just outside.

Remaining failures (`runs/harness/step3_grid.png`):
* The network paints rail over the branch, bicycle, ladder and gate in switch yards, so there is no hole.
* Lying persons and children are never found.
* Standing persons at 400 m are never found.
* The ride's tripod is found only through the persons' bodies.
* Note: crops on curves (lying persons 43 / 46) cannot be placed by the straight-track drawing and are left out of the picture.
