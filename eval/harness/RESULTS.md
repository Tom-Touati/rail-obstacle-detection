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
| 2+3 | forks alarm only on a CLIP-named thing | box lost, wheelchair 82 -> 65-71 m, lying person lost | no false-alarm gain (an earlier 0.31 -> 0 came from fork cells leaking between recordings, fixed 2026-12-12) | (as 3) | dropped |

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

# Step 4 (2026-12-12): naming kept, made cheaper; switches

User decision: the kept configuration is **v29_s5** (CLIP naming, full-frame crops, embeddings averaged over pictures). A step may now cost time if it
adds distance or naming; the cost is reported.

**Cheaper naming (v29_s5f), measured on the T4 (ride, 200 pictures):**
* Changes: one batched fp16 CLIP call per picture, normalised on the GPU, batch padded to a multiple of 4; text embeddings computed once; a new
  embedding per object only every 3rd picture, objects taking turns, running average in between; nothing below 8 px named; ECC alignment at 64 px.
* Naming p95 60 -> 20 ms; total p95 316 -> 273 ms. On RailGoerl24 rg12, naming p95 is 19 ms.
* Real results identical to v29_s5 on every split.
* The largest single cost had been the ECC alignment (29 ms median on the CPU), not CLIP.

**What a suitable GPU might give: an ESTIMATE, nothing here was measured.**
* Measured on the T4: image model 200 ms (Mask2Former Swin-L, fp16, 512 x 1280 input), CPU stages 60 ms (evidence 27, blobs 33), naming 20 ms.
* Peak figures from NVIDIA's product datasheets, quoted from memory and not re-checked today:
  * FP16 tensor throughput (dense): T4 65, L4 121, A10 125, A100 312 TFLOPS.
  * Memory bandwidth: T4 320, L4 300, A10 600, A100 1,555-2,039 GB/s.
* Bounds for the image model (peak ratios only):
  * If compute-bound, it scales with the throughput ratio: L4 / A10 about 1.9x, A100 about 4.8x.
  * If memory-bound, with the bandwidth ratio: L4 1.0x, A10 1.9x, A100 4.9-6.4x.
* That gives roughly 105-200 ms on an L4, about 105 ms on an A10 and 30-40 ms on an A100.
* TensorRT and int8 might add more, but I have no measured factor for this model and use none.
* The 60 ms of CPU stages do not shrink with the GPU. v17d's exact CPU changes (DECISIONS #42 d) are a first step.
* So on an A10- or A100-class GPU, 200 ms per picture looks reachable (about 105 + 60 + 20 and 40 + 60 + 20 ms). On an L4 it is uncertain. A real run is needed before any claim.

**Switch recognition**:
* Truth is `switch_labels.json`, by eye from contact sheets: one labeller, frame ranges, about ±10 m.
* Results are in `out/switch_eval_*.json`; picture: `runs/harness/step4_switch_skeleton.jpg`.

| recogniser | ride (DEV): recall / precision | RailGoerl24 DEV | RailGoerl24 HELD | first recognised before the ride's switches |
|---|---|---|---|---|
| skeleton forks (step 2) | 1.00 / 0.45 | 0.85 / 0.37 | 0.67 / 0.45 | 133, 179, 102 m |
| our rail piece widens to 1.5 track widths | 0.16 / 1.00 | 0.89 / 0.60 | 0.40 / 0.59 | only the crossover, at 45 m |

* The skeleton detector fires on every parallel track and on converging tracks far away.
* The width rule misses where the segmenter merges both tracks into one piece, and fires on curves.

**Options at switches** (against v29_s5f, real data):

| row | change | DEV | HELD / RIDE | false alarms per min (outside / at switches) | T4 p95 | decision |
|---|---|---|---|---|---|---|
| v29_B | everywhere, only our anchored track's rails kept for the hole search | right class 7/13 -> 6/13 (lying person rg48 no longer named) | unchanged | unchanged (DEV 0.24 / 0, HELD 0.31 / 0, ride 0 / 0.9) | 281 ms (+7) | dropped: no gain |
| v29_A6 | A, crops for a 2 m thing, threshold 0.6 | bicycle rg13 49-57 m; box lost | | ride 61 / 38, HELD 9.0 / 31.9 | | dropped |
| v29_A6n | A, crops 1.3 track widths, threshold 0.6 | bicycle rg13 76-81 m, named; box lost; standing persons at 50 m 0-78 % -> 100 % | children 0-8 % -> 7-45 % | DEV 2.05 / 2.36, HELD 1.86 / 6.38, ride 11.0 / 20.7 | | dropped |
| v29_A8n | the same, threshold 0.8 | bicycle rg13 57-63 m, named; box lost | as above | DEV 0.84 / 1.57, HELD 0.62 / 6.38, ride 1.5 / 10.8 | 316 ms (scan 39) | dropped: an object lost, false alarms x5-12 |

* B+A was not run, because B changes nothing.
* B cannot remove the one remaining switch false alarm on the ride: the motor cover is a real thing between our own rails.
* A's false alarms are mostly CLIP calling a spot near ride switch A a "barrier" at about 115 m.
* Fixes found on the way:
  * fork cells were not cleared between recordings inside one worker;
  * latency.py did not pass the live mask to steps that read it after the picture;
  * the cache key did not include every switch of a step (A6 and A8 had shared a key; A8 was re-run as A8n).

# Step 5 (2026-12-12): live ride and switch false alarms

**Live run of v29_s5f, as a submission would be made:**
* inject.py, full ride, band segmenter and CLIP live, no stored masks, no cache, no time window. Entry point `live/perception_s5f.py`; files in `runs/harness/live/` of the main folder.
* 2,021 rows, 0 rejected, results SHA-256 1d25ed55...
* on_frame on the T4: median 249, p95 279, max 796 ms (the first picture).
* The rows are identical in all 778 pictures to the harness's run from stored band masks.
* Against v16's submitted results.csv: 836 rows unchanged and 1,199 changed (other image model plus rail tracking); 9 blob rows added.
* Names other than person / obstacle:
  * 60 rows of the turnout-1 radar echo named 'barrier'. They sit at the 16 % floor, below the alarm.
  * 9 alarm rows named 'barrier' on the motor cover of switch 2.
* Alarm rows at the three switches: 9 (the motor cover); v16 has none.

**Switch false alarms of v29_s5f on real data, looked at by eye** (`runs/harness/step5_false_alarm_causes.jpg`):
* ride frames 629-637: the cover of switch 2's point machine between our rails (low, flat);
* rg43 frames 37-44: a paved level crossing (flat, not a switch);
* rg54 frames 263-279: a real person at the end of the track whom the data set does not label (truth gap, not a false alarm).

| row | change | real DEV | HELD false alarm s/min | ride at switches s/min | T4 p95 | decision |
|---|---|---|---|---|---|---|
| v29_s5f | kept configuration | persons 5/6, objects 3/7, right class 7/13 | 0.49 | 1.62 | 273 ms | |
| v29_s5c | idea c: low hole (height < 0.5 m) whose naming crop's best prompt is switch furniture is held below the alarm | no change | 0.49 | 1.62 | | no effect |
| v29_s5a | idea a, height only: low hole inside a fork zone held below the alarm | box on rail lost (67 m -> never) | 0.49 | 0 | 275 ms | dropped (object lost) |
| v29_s5cn | idea c with its own crop only 1.3 track widths wide; held when its best prompt is background | no change | 0.19 | 0.54 | 275 ms | |
| v29_s5cm | v29_s5cn + memory: held once called background in 2 of its last 5 pictures | no change, no person lost | **0.12** | **0.54** | (as cn) | **kept** |

* Why c failed and cn works: the naming crop (sized for a 2 m tall thing) takes in the fence beside the track, so CLIP calls the motor cover a 'barrier' (0.89). The narrow crop shows rails and gravel (background 0.64). See `step5_veto.jpg`; its middle tile shows a row at the picture's edge, not the box.
* Heights do not separate the cases: the motor cover's hole is 0.45 m, the real box's only 0.33 m. That is why a, by height, loses the box.
* N24's standing-or-flat check was not ported (time).
* Idea b (fixed track furniture) was not run: every still object sits at one place on the line, the box too, and the motor cover is only seen from about 58 m. I saw no way to separate them by place within the time.
* The alarm counts per minute stay the same: what goes down is the time under false alarm.
* Latency caveat: the veto's extra CLIP call (one crop, about 10 ms when a low hole is present) runs after the timed part and is not in the 275 ms.

# Step 6 (2026-12-12): more switch attempts and the final live run

| row | change (on v29_s5cm) | real DEV | HELD false alarms / min (s / min) | ride at switches s / min | decision |
|---|---|---|---|---|---|
| v29_s5cm | narrow-crop CLIP veto for low holes, with memory | persons 5/6, objects 3/7, right class 7/13 | 0.31 (0.12) | 0.54 | |
| v29_s6x | + level-crossing rule: a low hole covering at least 80 % of the band and at least 1.5 m long is held below the alarm when the narrow crop is background; prompts 'a paved level crossing', 'a road crossing railway tracks' | no change | **0 (0)** | 0.54 | **kept (final)** |
| v29_s6n | + naming crops only as wide as our track inside skeleton fork zones | bicycle no longer named (104 m -> never), wheelchair named one step later, 12 % wrong names | 0.31 (0.12) | 0.54 | dropped |

* About v29_s6x:
  * The crossing rule was written after looking at the held-out level crossing (rg43), so that case is no longer a clean test.
  * Its numbers are set by reasoning, not fitted.
  * DEV recordings with level crossings (rg46, rg48) had no false alarm before and lose nothing.
* About v29_s6n:
  * It does remove the wrong 'barrier' names on the ride (turnout-1 echo, 60 rows) and on the motor cover.
  * The kept v29_s5cm / v29_s6x do not: their veto only touches hole rows, and the turnout echo is a radar row.
* N24's standing-or-flat check was not ported. Its decision layer (pair scheduling over travel ratios, per-band scales from its frozen.json, the combination in ana3/ana4) spans five modules, and could not be wired in safely before the shutdown.
  * N24's own published result says the ride's switch at 970-1075 m reads flat (1.1, line 2.6). That points to a possible veto for the motor cover, not tested here.
* **Live run of v29_s6x** (inject.py on the T4, full ride, real segmenter and CLIP, no cache; files in `runs/harness/live_s6x/`):
  * 2,021 rows, 0 rejected, SHA-256 077e0d08...
  * on_frame median 250, p95 283, max 785 ms.
  * Identical in all 778 pictures to the harness's run.
  * Names other than person / obstacle: turnout-1 echo 'barrier' (60 rows, below the alarm); motor cover 'barrier' 3 alarm rows, 'infrastructure' 6 rows held below the alarm.

# Step 7 (2026-12-12): calibration set, highlighted crops, clear-track subtraction, new confidence

**7.1 Calibration set** (`calib_set.py`, `out/calib_meta.json`; embeddings on the server only):
* 5,850 real crops. Each is the crop the system would cut: a square of side max(24, 2.8 s) around the foot point, s = pixels per metre at the object's distance.
* Size bins of s: 4-8, 8-12, 12-20, 20-40, 40-80, 80+ px per metre. For our lens that is 582-1164, 388-582, 233-388, 116-233, 58-116 and under 58 m; a person is 1.75 s tall.
* Positives: 781 DEV and 833 HELD. These are RailGoerl24 persons (walks and standing clips), OSDaR23 persons and bicycles (all OSDaR23 is HELD), and 31 RailGoerl24 objects. 1,573 of the positives are persons.
* Negatives (RailGoerl24 frames labelled in `switch_labels.json`):
  * clear track: 946 DEV, 212 HELD;
  * parallel track: 131 DEV;
  * switch centre: 308 DEV, 209 HELD;
  * switch side (2 m beside our track): 616 DEV, 418 HELD.
* Also: 373 OSDaR23 poles beside the track (HELD), and 1,023 unlabelled clear crops, used only for the same-recording memory.
* Our track's centre is followed up the band segmenter's rail mask. Frames with a person or object within max(8 m, 20 %) are left out.
* Not built: level crossings (no labelled frames). There are no positives below 8 px per metre (1 crop), so 7.3 has nothing to be judged on offline.
* Split: by recording, as in `real.json`.

**7.2 Highlighting the object for CLIP.** On DEV crops (`calib_eval.py`, `out/calib_eval_DEV_same.json`), share named right / clear-track crops given an object name:

| style | 8-12 px/m | 12-20 | 20-40 | 40-80 |
|---|---|---|---|---|
| plain (today) | 39 % / 2 % | 42 / 8 | 91 / 6 | 79 / 0 |
| ellipse | 58 / 13 | 48 / 15 | 95 / 4 | 89 / 0 |
| blur outside | 11 / 0 | 18 / 4 | 68 / 8 | 65 / 2 |
| both | 38 / 8 | 33 / 10 | 83 / 6 | 71 / 1 |

In the system (DEV, against v29_s6x's 7/13 right, 0 % wrong):

| row | change | DEV right class | wrong names | decision |
|---|---|---|---|---|
| v29_s7e | ellipse | 5/13: bicycle rg12 no longer named (was 104 m), lying person rg48 no longer named (53-60 m), wheelchair 82-87 -> 76-82 m | 10 % | dropped |
| v29_s7b | ellipse + blur | 4/13 | 10 % | dropped |

* Detection, false alarms, HELD and RIDE are unchanged for both.
* The ellipse makes CLIP name more of everything, real objects and empty track alike. In the system, the frame averaging then settles on wrong names.
* No latency was measured, since both were dropped. Example crops: `runs/harness/step7_styles.jpg`.

**7.3 Early averaging** (v29_s7f): the running mean of CLIP embeddings now starts at 4 px per metre instead of 8. A name below 8 px is shown only at p >= 0.8.
* Rows are identical to v29_s6x on every split: no row on the real set gets a name earlier.
* It cannot be judged offline: there is 1 real positive crop below 8 px per metre.
* Kept as a switch only (`min_px`); it is not in the kept configuration.

**7.4 Clear-track subtraction.** Offline, on DEV crops (`runs/harness/step7_subtraction.png`):

| px per metre | 8-12 | 12-20 | 20-40 |
|---|---|---|---|
| AUC, CLIP object score (object vs clear / parallel / switch crops) | 0.89 | 0.72 | 0.89 |
| AUC, unusual score, same-recording memory (what the system keeps) | 0.76 | 0.68 | 0.72 |
| AUC, unusual score, memory from other recordings | 0.86 | 0.75 | 0.88 |
| named right, raw crop (positives that have a same-recording memory) | 36 % | 38 % | 96 % |
| named right, residual | 23 % | 13 % | 62 % |
| named right, residual named only when unusual > 90 % of negatives | 2 % | 1 % | 12 % |

* The other-recordings memory looks better mostly because positives and negatives come from different recordings, so it partly tells recordings apart.
* Taking out the side-rail direction (switch_side memory) does not lower the switch crops' false names: 6-14 %, about as often as the raw crops.

In the system (memory = one crop per picture at our track's centre, size bins in turn, median of the last 40; side memory = mean of the last 3 crops 2 m beside):

| row | change | DEV right class | RIDE | decision |
|---|---|---|---|---|
| v29_s7u | named only when unusual, then the residual | 6/13: lying person rg48 no longer named (was 53-60 m) | turnout-echo 'barrier' rows below the alarm 63 -> 24; the motor cover's 3 alarm rows 'barrier' -> 'ladder' | dropped (a name lost) |
| v29_s7w | + side-rail memory projected out | 6/13 (same loss) | 70 alarm rows wrongly named 'branch' (wrong names 0 -> 5.9 %) | dropped |

Detection and false alarms are unchanged for both. The memory crops add 2 crops to the batched CLIP call; no latency was measured (dropped).

**7.5 New confidence** (`variants/conf7.py`, tables `out/llr_plain.json`; with the class curve `out/llr_plain_v2.json`, both from `calib_llr.py`):
* **Something is there** (the row's confidence):
  * log-odds = v29's own log-odds + 0.5 x (LLR_o[size bin] + LLR_u[size bin]).
  * v29's own log-odds = prior + radar + segmenter. The radar term is v26's: re-detection count, staleness decay and still-object consistency. Those weights are set by reasoning, not learned, because only the ride has radar.
  * o = CLIP's object-vs-background score, u = the unusual score. The factor 0.5 is there because both come from one embedding.
  * The tables come from DEV crops: 5 quantile cells per size bin, Laplace counts, clipped to +-2.5. They are shrunk by min(1, n/50) and set to 0 when the AUC is within 0.5 +- 0.05.
  * At 4-8 px per metre (1 positive) the weight is 0 both ways. The top o-cell gives +1.25 log-odds: a radar row at v29's 16 % floor then reaches 40 % (an alarm), while a hole row needs CLIP to agree more strongly.
  * CLIP cannot lower a row that v29 already holds at 0.6 or more; it can always raise one.
  * Person rows (body and hole are one joint cue cell in v26) are not touched, so they count once. Rows held by the switch / crossing veto keep its cap.
* **What it is**: the class, with its own confidence `class_conf` (harness rows and the live side file; inject.py has no column for it).
  * A CLIP name (p >= 0.5 on the frame-averaged embedding) gives that class.
  * Otherwise the row is 'unknown obstacle' and is always reported.
  * class_conf = CLIP's p mapped through a curve fitted on DEV crops. Persons from the segmenter: class_conf = the row confidence.

| row | change | real DEV | HELD | RIDE | decision |
|---|---|---|---|---|---|
| v29_s6x | kept so far | right class 7/13; conf. gap 0.41 | 4/5, gap 0.40 | persons 432-434 / 386-387 m; tripod found 248-128 m, then lost; gap 0.46; switch 0.54 s/min | |
| v29_s7c | new confidence | unchanged; gap **0.35** (131 rows 60 % -> 77 %, all on real objects) | unchanged | tripod **found from 93 m**; persons 429-430 / 385-386 m (1-3 m later, beyond 380 m); gap **0.35**; false alarms unchanged | **kept** |
| v29_s7cn | v29_s7c without the switch rules | unchanged | false alarms 0 -> **0.49 s/min** (rg43 level crossing) | switch 0.54 -> **1.62 s/min** (motor cover) | dropped: the switch rules are still needed |
| v29_s7k | v29_s7c + DEV class curve for class_conf | rows identical to v29_s7c (see below) | | | **kept (final)** |

* Calibration, HELD (`runs/harness/step7_confidence.png`):
  * Rows: 147 rows at 60 % and 6 at 29 %; v29_s7c changes no HELD row. On real objects: 100 % and 0 %, gap 0.40. HELD has no radar and no non-person object, so the new terms never act there.
  * Class confidence, HELD crops (RailGoerl24 + OSDaR23, 833): CLIP's raw p has a gap of 0.20 and states too little. Through the DEV curve the gap is 0.06: said 39 / 59 / 83 / 93 / 97 %, right 51 / 60 / 89 / 98 / 100 %.
* On the ride, alarm rows not named as a person: 'obstacle' 106 -> 'unknown obstacle' 63. Rows on nothing stay at 0 outside switches. The 13 rows that were wrong at 21 % (95 % right) now sit below 15 %.
* Not done: no row-confidence curve was fitted. The DEV rows are nearly all on real hazards and have no radar, so a curve fitted there would raise the ride's radar-floor rows (turnout echo) into alarms.

**7.6 Final: v29_s7k** (= v29_s6x + the step-7.5 confidence and class confidence).
* **HELD**, every picture (the `--whole` run):
  * persons 4/5, median 206-213 m, all 4 named;
  * lying person rg43 never found;
  * false alarms 0;
  * confidence gap 0.40, the same as v29_s6x.
  * This split has no radar and no non-person object, so the new terms do not act there.
* The decisions of step 7 were made on DEV and the ride. v29_s7cn's drop already follows from the ride (1.62 s/min); its HELD false alarms only confirm it.
* **Live run on the T4** (inject.py, full ride, real segmenter and CLIP, no cache; `live/perception_s7.py`, files in `runs/harness/live_s7/` of the main folder):
  * 2,021 rows, 0 rejected, SHA-256 6992c7fe...
  * Identical to the harness rows in all 601 ride pictures the harness plays (frames 60-399 and 440-700).
  * on_frame: median 261, **p95 285**, max 1,128 ms (the first picture). v29_s6x: p95 283 ms.
  * Per stage, p95 / median (side file, first picture left out): segmenter 198 / 196, evidence 27 / 26, blobs 48 / 22, naming (CLIP, memory crops, confidence) 23 / 14, rest 3 / 2 ms.
  * The naming p95 was 20 ms in step 4.
* Names on the ride: 'unknown obstacle' 1,274 rows (85 alarms), 'barrier' 63 rows below the alarm (turnout-1 echo) and 3 alarm rows (motor cover). Persons: 678 rows.

**Remaining failures** (`runs/harness/step7_failures.jpg`):
* The motor cover of ride switch 2 still raises 3 alarm rows named 'barrier'. Its v29 confidence is exactly 0.6, so CLIP may not lower it (CLIP's evidence there is -0.17 log-odds).
* The 63 turnout-echo rows below the alarm are still named 'barrier', with class_conf 0.93. The class curve is fitted on mostly persons and does not know this case.
* In switch yards the segmenter paints rail over the bicycle (rg13), ladder (rg14) and branch (rg11): there is no hole, and no radar on RailGoerl24.
* Not found: lying persons (rg43, rg46), the gate where the rail ends (rg57a), standing persons at 400 m.
* The ride's persons are confirmed 1-3 m later than with v29_s6x (beyond 380 m).
* Not run: a calibration-set check of level crossings (none labelled); averaging below 8 px judged on real crops (only 1 crop).

# Step 8 (2026-12-12): fair re-test of the highlight and of the clear-track baseline

A review found steps 7.2 and 7.4 unfair: one fixed ring in every crop, a memory taken from anywhere on the line, a residual named without background prompts, and "clear" negatives that were partly off the track. Everything below is new code behind switches that are off by default. v29_s7k re-run with the new code gives identical rows (44 run files, 0 differ).

**8.1 Clean negatives** (`calib8_clean.py`, `calib8_set.py`, `variants/region.py`).
* The rail mask is one filled band per track. A negative is kept only if the mask shows one track-wide run centred on the crop's point at its foot row and at four rows around it (at a switch: at least 0.35 band widths of mask on each side).
* Applied to the step-7 set, the check drops almost everything: DEV clear 945 of 946, parallel 128 of 131, switch 300 of 308; HELD clear 212 of 212, switch 196 of 209 (`runs/harness/step8_1_old_negatives_dropped.jpg`).
  * The old centre line looked for a gap between two rails, which a filled band does not have, so it sat off the band.
  * A 2.8 m crop with its foot on the ground reaches the horizon (the camera is 2.3-2.8 m up). It therefore shows everything standing farther along the track, and many "clear" crops showed the walking person.
* The new set has 4,253 crops. Our track's centre is the middle of the mask's band, and no labelled person or object may lie inside the widest crop.
  * DEV negatives: 457 clear, 133 parallel, 502 switch, 273 branch (the diverging rail's band found in the mask; replaces the fixed 2 m offset). HELD: 76 clear, 104 switch, 49 branch.
  * DEV positives: 637 on our band (620 persons, 17 objects), 144 beside it. HELD: 283 on our band, all persons.
  * There is no clean negative below 12 px per metre: the mask does not reach that far on RailGoerl24.
  * A lying person's scale is now its length / 1.75 (it was its height, which made the crop far too tight).
* LLR tables refitted on this set (`calib8_llr.py`, `out/llr_clean8.json`), against `out/llr_plain_v2.json`:

| px per metre | 8-12 | 12-20 | 20-40 | 40-80 | 80+ |
|---|---|---|---|---|---|
| AUC of CLIP's object score, old -> clean | 0.89 -> no negatives | 0.72 -> 0.80 | 0.89 -> 0.94 | 0.91 -> 0.94 | 0.89 -> 0.96 |
| object-score LLR cells, old | -2.5 ... +2.5 | -0.9 ... +1.5 | -2.2 ... +2.5 | -2.0 ... +1.9 | -0.7 ... +1.0 |
| object-score LLR cells, clean | 0 (weight off) | -1.9 ... +2.0 | -2.5 ... +2.5 | -1.9 ... +1.9 | -2.4 ... +2.5 |
| AUC of the unusual score, old -> clean | 0.76 -> no negatives | 0.68 -> 1.0 (7 positives: shrunk to +-0.3) | 0.72 -> 0.92 | 1.0 (7) -> 0.97 | none -> 0.94 |

* In the system (v29_s8n = v29_s7k with these tables):
  * RIDE: the tripod is found from **331 m** (was 93 m; `runs/harness/step8_1_clean_tables_tripod.png`). Persons 432-434 / 386-387 m (were 429-430 / 385-386). False alarms unchanged: 0 outside switches, 0.54 s and 0.90 alarms per minute at switches.
  * The cause: the old 8-12 px per metre table, fitted against tree and person crops, pushed far radar rows down by up to 2.5 log-odds.
  * Alarm rows called 'unknown obstacle' on the ride: 85 -> 188, all on real things. Confidence gap on the ride 0.35 -> 0.44: 250 rows say 22 % and all are right (too modest).
  * DEV: detection and names unchanged (7 of 13), no person lost, confidence gap 0.35 -> 0.33. HELD unchanged (no radar and no non-person object there).
  * Unchanged: the motor cover's 3 alarm rows 'barrier', the 63 turnout-echo rows 'barrier' below the alarm.
  * **Kept as the new base.**

**8.2 Highlight directed by the rail mask** (`variants/highlight.py`, `calib8_eval.py`; crops in `runs/harness/step8_crops_views.jpg`, chart `step8_offline_views.png`).
* The region comes from the mask: the hole's rows and columns for a hole row, the band's stretch at that distance for a radar row. Offline: the labelled box cut to our band for positives, the band's stretch for negatives.
* Offline, DEV, share named right, persons at 8-12 / 12-20 / 20-40 / 40-80 / 80+ px per metre (n = 138 / 96 / 218 / 49 / 120), non-person objects at 40-80 / 80+ (n = 5 / 12):

| crop | persons | objects | switch + branch crops named |
|---|---|---|---|
| plain (today) | 36 / 42 / 87 / 82 / 91 | 60 / 50 | 4 / 2 / 6 / 3 |
| thin ring fitted to the region, today's crop | **72 / 76 / 95 / 94 / 92** | **80 / 75** | 5 / 2 / 7 / 5 |
| the same ring on the band's stretch (control: what the system can draw without knowing the thing) | 43 / 38 / 86 / 90 / 89 | 40 / 33 | 5 / 2 / 7 / 5 |
| ring, 2 x context | 78 / 74 / 89 / 80 / 80 | 60 / 33 | 2 / 3 / 6 / 12 |
| 2 x context, plain | 62 / 50 / 70 / 51 / 82 | 60 / 25 | 2 / 3 / 4 / 3 |
| class-token attention on the region, 2 x context | 68 / 52 / 78 / 73 / 93 | 60 / 25 | 4 / 2 / 0 / 5 |
| blur outside band + region, 2 x | 27 / 35 / 60 / 59 / 91 | 60 / 17 | 9 / 1 / 3 / 3 |
| narrow band crop | 12 / 18 / 73 / 82 / 87 | 60 / 33 | 6 / 3 / 9 / 4 |
| long along the track 2 x (letterboxed) | 67 / 56 / 78 / 55 / 77 | 60 / 25 | 7 / 2 / 5 / 3 |
| long 2 x, straightened, attention on the region | 75 / 58 / 81 / 55 / 90 | 60 / 25 | 13 / 3 / 0 / 3 |
| long 3 x, attention | 80 / 61 / 78 / 49 / 83 | 20 / 17 | 1 / 2 / 2 / 6 |
| three tiles along the track (2 : 1 : 1) | 20 / 39 / 87 / 69 / 91 | 60 / 25 | 1 / 1 / 3 / 0 |

* Names on clear track are 0-1 % for every view.
* The ring's gain is an upper bound: it is drawn from the labelled box. The control row (ring on the band's stretch) is no better than plain.
* More context helps the far bins (8-20 px per metre) and hurts from 20 px per metre on. The long crop mostly adds sky above and ballast below: in the picture the track ends at the horizon.
* Normalised scores (each prompt's mean over clear crops of the size bin subtracted, as in the red-circle paper) lower the right names in every view (plain: 0 / 16 / 44 / 39 / 74) and are not used.
* HELD offline (persons only) was printed for the main views before a DEV winner was fixed. It shows the same order; nothing was chosen on it.

In the system, against v29_s8n. Where a ring can come from (`hole8.py`): a hole row exists on DEV objects only from 40 px per metre on (box rg11 in 61 % of the pictures at 40-80 and 100 % at 80+, wheelchair 70 / 100 %, bicycle rg12 81 / 100 %) and never on the branch rg11, bicycle rg13, ladder rg14 or gate rg57a. Persons get their row from the segmenter's person label and CLIP is not run on them. On the ride CLIP only sees radar rows, which have no hole.

| row | change | DEV right class | RIDE | decision |
|---|---|---|---|---|
| v29_s8e | ring on every row: from the hole's extent, or on the band's stretch for a radar row; own LLR tables | 8/13: box rg11 named 'box' at 43-47 m | tripod 331 -> **113 m**, person_far 1 m later | dropped: the ring on the empty stretch of a far radar row lowers CLIP's evidence |
| v29_s8p | v29_s8e + region proposal for radar rows (the least-rail pixels of the stretch) | 8/13 | tripod 113 m | dropped (same loss) |
| v29_s8r | ring only to NAME rows that have a hole; confidence from the plain crop | **8/13** (box rg11 named, 12 rows; bicycle rg12 rows named 86 -> 89) | tripod 331 m kept; person_far 386-387 -> 385-386 m (one picture); false alarms unchanged | **kept** |
| v29_s8m | class-token attention on the region, 2 x context | wheelchair 82-87 -> 76-82 m, lying person rg48 53-60 -> 41-47 m | tripod 240 m | dropped |
| v29_s8b | blur outside band + region, 2 x | 6/13 | tripod 144 m | dropped |
| v29_s8l | long 2 x, straightened, attention on the region | 6/13 (lying person rg48 no longer named) | tripod 113 m | dropped |

* v29_s8r on HELD (read only for this winner): unchanged, persons 4/5, median 206-213 m, lying person rg43 not found, confidence gap 0.40.
* The crops that name the rows in v29_s8r: `runs/harness/step8_2_ring_from_hole.jpg`. The ring sits on the box and on the motor cover. On the wheelchair and bicycle of rg12 the hole's extent is rough (ring partly beside the thing); their names are kept.
* v29_s8r's confidences differ from v29_s8n's in a few far rows (person_far one picture later at 386 m): the step-8 code path refreshes the unusual score only when a row is re-embedded (every third picture).

**8.3 Baseline to ignore** (`calib8_eval.py`, bank = clear crops of the size bin from the same recording's other pictures, or from the other recordings).
* A same-frame reference "just before / just beyond" cannot be built with today's crop: a crop with its foot on the ground reaches the horizon, so a nearer reference on a straight track always shows the thing itself. A farther one is free only for low things (factor above 2.67 / (2.27 - height)). `region.refs` takes the nearest farther crop that shows nothing of the region; the thing's own crop is then compared at that reference's pixel size.
* Offline, DEV, AUC against the clean negatives (persons at 20-40 / 40-80 / 80+ px per metre; objects at 40-80 / 80+ with n = 2-12):

| score | persons | objects |
|---|---|---|
| CLIP object score o | 0.94 / 0.95 / 0.99 | 0.80 / 0.69 |
| unusual, median of the bank (step 7.4) | 0.92 / 0.99 / 0.99 | 0.69 / 0.86 |
| unusual, nearest neighbour in the bank | **0.97 / 0.99 / 0.99** | 0.73 / 0.84 |
| the same, bank from the other recordings (12-20 px per metre: 0.87 against 0.61 for the median) | 0.93 / 1.00 / 0.99 | 0.84 / 0.88 |
| same-frame farther reference | 0.78 / 0.92 / 0.96 | 0.78 / 0.66 |
| o + nearest neighbour | 0.99 / 0.99 / 1.00 | 0.69 / 0.86 |
| logit difference T.crop - mean(T.refs), background kept | 0.89 / 0.94 / 0.96 | 0.75 / 0.62 |
| nearest-patch residual on CLIP patch tokens, same crop's band as reference | 0.74 / 0.73 / 0.70 | 0.21 / 0.22 |
| the same + bank patches | 0.99 / 1.00 / 0.99 | 0.43 / 0.58 |

* Naming from the logit difference: names on switch crops fall (2 % against 2-6 %), but right names fall from 91 to 41 % (20-40 px per metre).
* In the system: nearest-neighbour bank (v29_s8u, bank crops only where the mask shows our whole track, branch crops from the mask): rows as v29_s8n, no gain and no loss. Logit difference (v29_s8d): no 'barrier' name is left on the ride, but the tripod is not found at all, and compare.py showed a HELD person named 8 m later. Both dropped.
* Band scan for things without a hole (`scan8.py`: 12 crop sizes along our band in every picture, causal bank): the nearest-neighbour score does not separate them. AUC unusual / object score: bicycle rg13 0.57 / 0.61 (never named), ladder rg14 0.23 / 0.42, box rg11 0.27 / 0.86; the branch rg11 is never at a scan place. In rg12's yard 28 % of clear scan crops get an object name. The 0.92-0.99 above is for persons on plain track.

**8.4 Other models.**
* No new weights were downloaded. Alpha-CLIP (Google Drive, research-only licence) and DINOv2 need a download that the user has not approved in person; `highlight.ENCODERS` is the place to register a mask-input model.
* RbA-style score on the Mask2Former outputs we already compute (`rba8.py`, same model, band path; per row of our band the 90th percentile across the band):
  * RbA proper (minus the sum of tanh of the pixel-class logits) does not see the things: row AUC 0.12-0.70 (wheelchair 0.84).
  * 1 - the largest class probability does: row AUC bicycle rg13 0.75-0.93, bicycle rg12 0.90-0.97, box 0.62-0.88, ladder rg14 0.83-0.89, branch rg11 0.83, gate rg57a 0.59-0.75.
  * As a detector (3 rows in a run above the level that 99.5 % of the other recordings' clear rows stay under) it is not enough: bicycle rg13 found in 7 of 100 pictures, box 4 of 32, ladder, branch and gate never; false blobs 0.6-57 per 100 pictures on clear track (rg46 57, rg48 42, rg57a 25).
  * Example maps: `runs/harness/step8_7_rba_rg13.jpg`. The bicycle of rg13 lies against the left rail, mostly outside our band.

**8.5 Small trained head** (`head8.py`, artefact `out/head8.json`).
* Logistic regression on the frozen CLIP ViT-B/16 embedding of the plain crop, thing against nothing. Data: the DEV crops of `calib8_set.py` (RailGoerl24 DEV recordings only: positives on our band, clean negatives); never HELD, never the ride. C = 0.5, class-balanced, standardised features, LBFGS (no seed). No pasted scenes were used.
* Leave one recording out, DEV, AUC against switch + branch crops: objects 40-80 px per metre 0.76 -> 0.85 (n = 5), 80+ 0.69 -> 0.90 (n = 12); persons 1.00 (persons and negatives come from different kinds of recordings, so this number says little).
* In the system (its score replaces o, LLR table from the leave-one-out scores):
  * v29_s8h: tripod 331 -> 383 m, but switch false alarms on the ride 0.90 -> 1.80 per minute (0.54 -> 0.72 s per minute). Dropped.
  * v29_s8g (+ a name only when the head says 'thing', + CLIP may lower camera-only hole rows): no 'barrier' name left on the ride, but wheelchair and bicycle rg12 lose their names (5/13) and the same false alarm. Dropped.
  * v29_s8c (CLIP may lower camera-only hole rows, clean tables, no head): the box rg11 is no longer found, the motor cover still alarms. Dropped.

**8.6 Motor cover and confidence checks.**
* Fork-zone furniture rule (v29_s8f: a low camera-only hole inside a fork zone of the skeleton detector is held below the alarm even when CLIP names it; veto mode `clipmf`): the motor cover's alarms are gone (ride switch false alarms 0.90 -> 0 per minute), but the box on rail rg11 is lost completely (67 m -> never: rg11 is a switch yard) and rg48's lying-person hole rows turn into 'infrastructure'. Dropped. With v29_s8r's naming (v29_s8rf): the same.
* The 250 right rows at 22 % on the ride are not CLIP's doing. Of the 1,152 non-person ride rows below 30 %, 92 % have CLIP evidence exactly 0 and equal v29's own radar confidence (median 0.209, v26's floor for a young radar track). CLIP lowers 61 rows: the turnout echo at 91-98 m, 0.16 -> 0.06-0.08.

**8.7 Marker from a contiguous unexpected area of our band** (the user's idea; `dino8.py`, picture `runs/harness/step8_dino_marker.jpg`: picture with label box | anomaly map | fitted ellipses).
* DINOv2 ViT-S/14 (`facebook/dinov2-small`, Hugging Face, Apache-2.0, 88 MB, no training), fp16, on the strip from 14 rows above the horizon to the bottom edge at native resolution: 31-37 ms per picture on the T4 for RailGoerl24's strip (about 600 rows), 19 ms for the ride's (350 rows).
* Anomaly of a band patch = 1 - the largest cosine to (a) a causal bank of earlier band patches of the same size and (b) the picture's own band patches at least 3 patch rows away. Region = connected band patches above a level, at least 2 patches, at the same place on the line in 2 of the previous 3 pictures; its box gives the ellipse. Level = what 99.5 % of the other recordings' clear band patches stay under, per size bin.
* Not built: the "candidate area inpainted by its surroundings" comparison.
* The labelled places of the RailGoerl24 objects are by eye and assume the track's centre. The pictures show the box against the right rail, both bicycles against or outside the left rail, the ladder about a metre beyond its label. A region therefore counts as on the thing when it lies at the thing's distance within 1.5 m along the line, anywhere across the band; the IoU with the label box is small for that reason and is not a fair measure here.
* Pictures with a steady region on the thing / pictures in view:

| thing | 20-40 px per metre | 40-80 | 80+ | the system today |
|---|---|---|---|---|
| box rg11 | - | 3/20 | 8/9 | hole row from 40 px per metre |
| wheelchair rg12 | - | 0/3 | 5/8 | hole row |
| bicycle rg12 | 0/17 | 0/53 | 2/7 | hole row |
| bicycle rg13 | 0/15 | 0/32 | 3/6 | never |
| ladder rg14 | - | 0/6 | 4/8 | never |
| gate rg57a | 0/2 | 0/4 | 3/3 | never |
| branch rg11 | - | - | 0/4 | never |
| ride tripod | 3/88 | 11/60 | - | radar |
| ride motor cover | 0/83 | 0/38 | 8/40 | hole row (false alarm) |

* False steady regions per 100 pictures at 8-12 / 12-20 / 20-40 / 40-80 / 80+ px per metre: plain track 1.9 / 1.9 / 0.9 / 2.2 / 4.3; parallel tracks 0 / 0 / 0 / 0.4 / 18.8; switches 0 / 0 / 0 / 1.5 / 8.4. No level crossing is labelled on DEV.
* With a looser level (98 %): box 17/20 at 40-80, gate 4/4, tripod 27/60, motor cover 21/40; false regions 37-77 per 100 pictures at 80+.
* Reading: the marker appears only from 80 px per metre (under 58 m of our lens; one patch is 14 picture pixels, so a 0.5 m thing is under 3 patches before that). It reaches three things the system never finds (ladder, gate, bicycle rg13) in about half of their near pictures, and it also marks the motor cover. Its false regions at that size (4-19 per 100 pictures) are too many to alarm on alone: it is a candidate source that still needs CLIP's name and its own LLR.
* The same marker from the segmenter's own outputs (1 - the largest class probability per patch, no extra model; `SCORE=un python dino8.py`): box 0/20 and 6/9, wheelchair 5/8, bicycle rg12 2/7, ladder 4/8 at 80+ px per metre; bicycle rg13, gate and branch never; tripod 3/88; the motor cover is never marked (0/40). False regions per 100 pictures at 80+: plain 0.2, switches 8.1, parallel 29.4. It is cheaper and quieter on plain track than DINOv2, but misses the gate and the rg13 bicycle.
* Not done: the marker inside the system (candidate rows, CLIP naming with the fitted ring, its LLR, HELD). With DINOv2 the picture would cost 19-37 ms more; v29_s8r's on_frame is already above 200 ms because of the segmenter.
* Not started: the user's follow-up direction (a rectified track strip, "expected" from the rail's continuity along the track and from a memory of clear strips including switches, a masked predictor). The numbers above are the baseline it has to beat: nothing is marked before 80 px per metre, and 4-19 false regions per 100 near pictures. At 8 px per metre the gauge is about 12 picture pixels and a DINOv2 patch is 14, so a strip would have to be upsampled several times to say anything there.
* Not done: naming radar rows 'person'. 'person' is already one of CLIP's prompts for those rows; at 228-240 m (20 px per metre) the frame-averaged probability stays under 0.5, so they read 'unknown obstacle'. A lower bar for the person prompt alone was not tested.

**8.8 Kept: v29_s8r** (= v29_s7k + LLR tables refitted on negatives that are on the track + rows with a hole named from a crop with a thin red ellipse fitted to the hole).

| | v29_s7k | v29_s8r |
|---|---|---|
| DEV right class | 7/13 | **8/13** (box rg11) |
| DEV detection, false alarms | | unchanged, no person lost |
| DEV confidence gap | 0.35 | 0.33 |
| HELD (persons 4/5, median 206-213 m, false alarms 0) | | unchanged |
| RIDE tripod found from | 93 m | **331 m** |
| RIDE persons | 429-430 / 385-386 m | 432-434 / 385-386 m |
| RIDE false alarms (outside; switch) | 0; 0.54 s and 0.90 per min | unchanged |
| RIDE confidence gap | 0.35 | 0.44 (more right rows at v26's 21 % radar floor) |

Targets of the step:
* Not reached: the motor cover's 3 alarm rows and the turnout echo's 63 'barrier' rows below the alarm (every row that removes them loses a real object or a name: v29_s8f, v29_s8g, v29_s8d).
* Not reached: bicycle rg13, ladder rg14, branch rg11, gate rg57a. They leave no hole and have no radar; the band scan and RbA do not separate them; the DINOv2 marker sees ladder, gate and the rg13 bicycle only under 58 m and is not in the system.
* Reached in part: one more right name for a non-person object (box rg11), the tripod 238 m earlier, no new false alarm.

**Live run on the T4** (inject.py, full ride, real segmenter and CLIP, no cache; `live/perception_s8.py`; files in `runs/harness/live_s8/` of the main folder):
* 2,021 rows, 0 rejected, SHA-256 3352ced7...
* Identical to the harness rows of v29_s8r in all 778 pictures.
* on_frame: median 255, **p95 280**, max 944 ms (the first picture). v29_s7k: p95 285 ms.
* Per stage, p95 / median (side file, first picture left out): segmenter 192 / 191, evidence 27 / 26, blobs 47 / 22, naming (CLIP, ring crops, memory crops, confidence) 23 / 14, rest 3 / 2 ms.
* Names on the ride: 'unknown obstacle' 1,274 rows (187 alarms), 'barrier' 63 rows (3 alarms: the motor cover), 'infrastructure' 6, persons 678.

What could not be tested: level crossings (none labelled on DEV); anything below 12 px per metre against clean negatives (the rail mask does not reach there on RailGoerl24); Alpha-CLIP (not downloaded: Google Drive pickles under a research-only licence); HELD non-person objects (there are none on our band).

**8.9 More prompts for the name** (`prompts8.py`, `variants/words8.py`; v29_s8q).
* Person variants ("a person", "a railway worker in a high-visibility vest", "people standing on a railway track", "a person lying on a railway track", "a child"), probabilities summed into 'person'. Offline, DEV crops, plain crop, persons named right at 8-12 / 12-20 / 20-40 / 40-80 / 80+ px per metre:
  * today's single prompt 36 / 42 / 87 / 82 / 91 %;
  * wording A ("a photo of ...") 50 / 76 / 100 / 100 / 91 %, wrong 'person' on clear crops 0 %, on switch + branch crops 0.6-1 %;
  * wording B ("... on a railway track, seen from a train") 64 / 86 / 100 / 100 / 94 %, wrong 'person' on switch crops 1-2.4 %;
  * both wordings 70 / 86 / 100 / 100 / 94 %.
* Infrastructure as its own answer (11 prompts: switch motor, point machine, motor cover, switch points, frog, check rail, balise, rail joint, sleeper, axle counter, cable duct):
  * wording A almost never answers (0-2 % of switch crops);
  * wording B answers on 40-77 % of clear crops and 9-65 % of switch crops, i.e. it means "track". On the plain crop it also takes 8-20 % of the non-person objects; on the ring crop none.
  * With the extra prompts the objects' right names on the plain crop fall at 80+ px per metre (50 -> 25-33 %); on the ring crop they stay (80 / 75 with A, 60 / 67 with B).
* In the system (v29_s8q = v29_s8r + person prompts in both wordings for every CLIP row + infrastructure prompts, wording B, deciding only for rows with a hole on their ring crop; confidences keep the old prompts):
  * DEV right class 8/13 -> 7/13: the box rg11 is named only from picture 57 (was 51), the wheelchair 82-87 -> 76-82 m. The extra prompts take probability from the object classes.
  * RIDE: no radar row is named 'person'; the motor cover keeps its 3 'barrier' alarm rows (infrastructure never wins on it); turnout-echo 'barrier' rows 63 -> 48; detection and false alarms unchanged.
  * Dropped.

**8.10 Rectified track strip: what the rail's continuity and a memory of clear track cannot explain** (`rect8.py`; first detector table, not in the system; picture `runs/harness/step8_rectified_marker.jpg`: strip with the thing's distance marked | anomaly | fitted ellipses).
* Strip: our track warped so that it runs straight up with a constant gauge and the same magnification along and across at every distance (lateral +-2.5 m at 42 px per metre, 15 x 22-30 DINOv2 patches; far stretches are upsampled, at 8 px per metre five times). Warp + DINOv2 ViT-S: **10-11 ms** per picture on the T4.
* Continuity: a patch against the patches 2-8 patch rows before and beyond it, at the same lateral position or shifted along a diverging rail. Memory: a bank of clear strip patches of the other DEV recordings, switches included, by lateral column and scale, plus the same recording's earlier pictures. Level: what 99.5 % of the other recordings' clear patches stay under, per scale.
* Pictures with a steady region at the thing / pictures in view, at 40-80 and 80+ px per metre (nothing is found below 40 for any thing):

| thing | continuity alone | memory alone | both (minimum) | picture-frame DINOv2 (8.7) |
|---|---|---|---|---|
| box rg11 | **20/20, 8/8** | 2/20, 0/8 | 4/20, 1/8 | 3/20, 8/9 |
| lying person rg46 | 4/4, 26/31 | 2/4, 5/31 | 2/4, 13/31 | not measured |
| lying person rg48 | 7/7, 7/7 | 5/7, 7/7 | 7/7, 7/7 | not measured |
| wheelchair rg12 | 2/3, 4/8 | 0/3, 4/8 | 0/3, 2/8 | 0/3, 5/8 |
| bicycle rg12 | 0/52, 0/6 | 0/52, 6/6 | 0/52, 1/6 | 0/53, 2/7 |
| bicycle rg13 | 0/32, 0/6 | 0/32, 1/6 | 0/32, 4/6 | 0/32, 3/6 |
| ladder rg14 | 0/6, 0/7 | 0/6, 0/7 | 0/6, 0/7 | 0/6, 4/8 |
| gate rg57a | 0/4, 0/3 | 0/4, 2/3 | 0/4, 2/3 | 0/4, 3/3 |
| ride tripod (40-80) | 0/60 | 1/60 | 0/60 | 11/60 |
| ride persons (80+) | far 17/57, near 0/24 | 0 | 0 | 52/57, 68/78 |
| ride motor cover (80+) | 0/20 | 0/20 | 0/20 | 8/40 |

* False steady regions per 100 pictures at 12-20 / 20-40 / 40-80 / 80+ px per metre, continuity alone: plain 0.3 / 11.9 / 1.9 / 2.2, parallel 0 / 3.5 / 0.8 / 0.4, switches 0.4 / 0.9 / 3.6 / 2.4. Both: plain 3.0 / 3.8 / 3.5 / 4.9, parallel 0 / 0 / 0 / 11.8, switches 1.2 / 1.4 / 0.8 / 1.8.
* Reading:
  * Continuity along the rail doubles the reach for things that lie flat or are compact: the box and the lying persons are marked in every picture from 40 px per metre (about 115 m of our lens), where the picture-frame marker starts at 80.
  * It cannot see what stands upright or lies along the rails: a standing person, the tripod, the gate and the ladder are themselves continuous along the track in this view, so their neighbours "explain" them. The motor cover is not marked either.
  * The cross-recording memory is weak on its own (the yards look alike only in parts); on the ride it marks nothing, because its level comes from another camera.
  * Nothing is marked below 40 px per metre yet. A second, finer strip scale for the far part was not run.
* Not started: the layered model in track coordinates (ground and rails accumulated over pictures as the expected layer, residual layer, object layer persisting at one track position, the height cue from the smear of a standing thing), the two-pass coarse-to-fine segmenter, a masked predictor, RailSem19 as an extra bank, and any of these markers inside the system.

# Step 9 (2026-12-12): the workers' classification distance, the second look, bodies handed to echoes by order; track layer study

**9.0 Headline metric** (`ride_person_metric.py`, `step9_table.py`, quick form `quick9.py`). From how far is each of the ride's two workers lastingly classified 'person', at a fixed false-alarm rate.
* Lasting = at least 90 % of all later pictures AND no run of misses longer than 1 s after the start. The 90 % alone passed an intermittent far stretch (7 of 24 pictures named at 620-660 m), because the certain near pictures carry the share.
* Fixed point = v29_s8r at 0.30: 0.30 false-alarm seconds per minute on the ride's scored 2.00 min (0.50 events per minute = ONE event). Every version is read at its lowest threshold that stays at or under it; on the board also at 0.5x and 2x.
* Matching checked per picture: one radar row per worker, 0.2-0.9 m from the worker, no row credited twice.
* The ride is development data (two workers, one ride): a target metric, not a held-out proof.
* `quick9.py` plays the ride only, from stored masks and cached far-crop outputs and CLIP embeddings (by crop content): 30-70 s per variant on one CPU core. Checked: v16, v29_s8r, v29_s9og equal the full-run figures; 778 / 778 pictures identical rows for two variants on the GPU server.

Full harness runs (thr = threshold at the fixed point, events-matched; m, first hit - last miss):

| version | thr | near classified | far classified | ride switch FA ev, s per switch minute | motor cover alarm rows | 'barrier' rows (alarms) | DEV FA s, ev /min | yard things found / named of 6 | wrong 'person' /min ride, DEV | DEV named right | tripod from |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v16 (submitted) | 0.24 | 437-439 | 427-428 | not in the harness | | | | | 0.00, 0.24 | | |
| v25 (existing ride csv) | 0.35 | 440-442 | 422-423 | not in the harness | | | | | | | |
| v29_s8r (band pass) | 0.30 | 432-434 | 386-387 | 0.90, 0.54 | 3 | 63 (3) | 0.10, 0.24 | 3 / 3 | 1.00, 0.24 | 8/13 | 331 m |
| v29_s9o: own whole-frame masks | 0.30 | 437-439 | 427-428 | 0.90, 0.36 | 2 | 59 (2) | 0.07, 0.24 | 3 / 2 | 0.00, 0.24 | 7/13 | 351 m |
| v29_s9og: + far-crop second look (adopted by the user) | 0.60 | 444-445 | 395-396 | 3.60, 1.26 | 2 | 59 (2) | 0.07, 0.24 | 3 / 2 | 1.00, 0.24 | 7/13 | 351 m |
| v29_s9ogb: + bodies handed to echoes by order (idea B) | 0.30 | 551-553 | 453-455 | 0.90, 0.36 | 2 | 59 (2) | 0.07, 0.24 | 3 / 2 | 1.00, 0.24 | 7/13 | 351 m |
| **v29_s9ogbh: + hold** | 0.30 | **649-651** | **453-455** | 0.90, 0.36 | 2 | 59 (2) | 0.07, 0.24 | 3 / 2 | 1.00, 0.24 | 7/13 | 351 m |

Matched on false-alarm seconds, near / far at 0.5x, 1x, 2x: v16 437 / 437 / 437 and 427 / 427 / 427; v25 440 / 440 / 444 and 410 / 422 / 427; v29_s8r 390 / 432 / 432 and 371 / 386 / 386; v29_s9o 393 / 437 / 437 and 344 / 427 / 427; v29_s9og 393 / 444 / 444 and 344 / 409 / 427; v29_s9ogb 434 / 551 / 551 and 420 / 453 / 453; v29_s9ogbh 434 / 649 / 649 and 420 / 453 / 453. Files: `out/step9/`.

**9.1 What limited the distance** (`ride_person_cues.py`).
* The threshold never moved classification: 'person' came only from the segmenter's label, 14 rows high or more.
* The band pass labels the workers later than the solution's own whole-frame pass: 14 rows from 376 / 401 m against 403 / 412 m; any person pixel from 437 / 462 m against 479 / 504 m. Swapping the masks (v29_s9o) gives the 41 m on the far worker back. Cost: 276 ms against 190 ms on the T4, the box rg11 loses its name (8/13 -> 7/13), rg60's person 8 m later, switch false-alarm seconds 0.54 -> 0.36. 246 pictures of the clear DEV recordings rg54 / rg55 have no own-pass mask and use the band mask.
* CLIP names nothing on the workers' radar rows between 385 and 600 m (person-prompt ensemble 0.42-0.51).

**9.2 The second look** (v25's far crop: the same Mask2Former on 4x enlarged 384 x 384 crops of the corridor of each radar track 200-700 m ahead; in the harness the crops are segmented live, `variants/compose.py`).
* It finds the workers' body far out, but at the fixed rate it is no gain by itself (444 / 395 m): its names are intermittent (12-16 of 24 pictures per 40 m between 420 and 540 m) and it names the radar echo of switch 2 'person' (5 alarm pictures, 3 events).
* Cause, from a log of the crop's answers: all four echoes ahead (switch 2, both workers, tripod) find the SAME body with scores 0.5-0.9. v25 gives it to the echo whose expected row fits best. The echoes' rows are 3-7 apart, one picture's horizon is off by up to 5 rows (the same for all echoes of the picture), so the switch echo 50 m in front of the workers wins in some pictures, and the far worker only by chance. A wider same-person test (v29_s9ogx) changes nothing.

**9.3 Bodies handed to echoes by order** (idea B of `runs/harness/IDEAS.md`; `variants/order9.py`, CPU, under 1 ms).
* Up to 3 bodies per crop map; bodies sorted by foot row, echoes by range; the k-th body goes to the k-th eligible echo. An echo is out while the body nearest to its row lies more than 2 rows above it in the median of the last 15 pictures (evidence that starts beyond an echo is not its own). Causal, no labels; the crop's threshold and table are v25's.
* Hold (v29_s9ogbh): an eligible echo that had its body in 40 % of the recent pictures (running mean, about 1 s) keeps the crop term in a missed picture.
* Result: the switch-2 echo's false 'person' rows are gone; near worker 551 m, with hold 649 m; far worker 453 m. The near worker's names are still patchy between 540 and 660 m (10 / 24, 15 / 23, 17 / 24 pictures per 40 m) and solid from 540 m. The far worker gains nothing over the order rule alone: the two workers are mostly one body in the crop map.
* Upper bound with the labelled switch echoes out (v29_s9ogbo, uses the labels): 684 / 576 m. A working switch class is worth about 120 m on the far worker.
* DEV and HELD cannot change (no radar there): DEV as v29_s9o; HELD read once for v29_s9ogbh: persons 4/5, median 206-213 m, as v29_s8r. No real person lost within 200 m.
* Still wrong: the tripod is named 'person' from 354 m by the whole-frame label (1.0 wrong name per minute, as v29_s8r from 334 m); the motor cover keeps 2 alarm rows.

**9.4 Tried and not kept.**
* One sum per echo over pictures (crop soft score + vest cue, name earned at 2.0 and kept to 0.5; v29_s9ogbs): 461 / 448 m. Until the switch echo's 2-row gap can be measured it is the nearest eligible echo, takes the body, and a sum keeps what it took (34 false pictures; 11 with a reset when the echo is ruled out).
* Vest route alone (idea A, `variants/vest9.py`, v29_s9oa): the crude colour score of IDEAS.md separates (workers' z 5.2 at 600-700 m, 7-11 under 400 m; the tripod's place 1.4-3), a sized vest-over-legs template did not (2.0-2.5 against 1.4-2.0). As a route of its own the switch-2 echo collects it: 397 / 373 m.
* Person evidence fused from any segmenter person pixels of a consistent height (`variants/person9.py`): on the band pass the far worker 386 -> 420 m, near unchanged; on the own masks the workers' pixels are credited to the switch-2 echo (397 / 387 m). CLIP's person prompts as a further term: no gain.
* Everything on the previous picture's mask (v29_s9ogl): 439 / 428 m at 1x; far crop placed by the previous picture's view (v29_s9ogv): 397 / 373 m. Both measured on v29_s9og, not on the order rule.
* Not run: ideas F, N, P, G, D, E, I-K; O and M belong to the switch branch.

**9.5 Time on the T4** (`latency.py`, live networks, one process, ride pictures 330-530 with 4 echoes in the crop's range; `bench9.py`).

| step | needs | median / p95 ms |
|---|---|---|
| whole-frame segmenter | the picture | 274 / 288 |
| evidence at the radar rows (view, cues) | this picture's mask, radar | 30 / 38 |
| far-crop second look (4 echoes) | the picture, radar, the view (this picture's as run) | 134 / 137 |
| holes | this picture's mask | 21 / 24 |
| CLIP naming | the rows (hole rows need the holes) | 15 / 26 |
| order rule, confidence, rest | all of the above | 3 / 3 |

* Summed on the single T4, as measured: 482 median, 499 p95 (v29_s8r: 263 / 274).
* Critical path as run (the crop is placed by this picture's view): segmenter -> view -> far crop -> fusion = about 441 ms; segmenter -> evidence -> holes -> naming -> fusion = 343 ms.
* With the crop placed by the previous picture's view it runs beside the segmenter and the path is 343 ms; measured cost on v29_s9og 444 / 409 -> 397 / 373 m. With every mask-reading step on the previous picture's mask the path is one network pass (274 ms + fusion); measured on v29_s9og 439 / 428 m. Neither was measured on top of the order rule.
* One T4 overlaps almost nothing: whole-frame pass 233 ms and one crop 59 ms forward only; one after the other 293 ms, started together in two threads 276 ms; with two crops 308 against 304 ms; one batched call with the crops in a frame-sized second canvas 426 ms.

**9.6 Track layer study** (`layer9.py`, CPU, causal, axis from the previous picture's mask; picture `runs/harness/step9_layers.jpg`). Not in the system.
* Ground strip in track coordinates (0.1 m x 0.04 m cells, up to where one picture row covers 1.5 m of track: 128 m on the ride, 58 m on RailGoerl24), expected = median of up to 5 earlier pictures from other places, pitch and lateral registration, residual, object layer as a running mean per place. RailGoerl24 things are read from a run that starts at their first picture: several are placed while the train watches, which a memory would mark trivially.
* Residual against the expectation, steady regions at the thing / pictures inside the strip at 40-80 and 80+ px per metre: motor cover 0/38, 0/20 (flat, as wanted); far worker 0/46, 31/57; near worker 0/43, 0/24; tripod 9/60; every RailGoerl24 thing 0 (rg48 2/7). A flat thing is part of the expectation from its first sight, so the layer cannot mark box, ladder or lying persons; rect8's continuity does.
* Height test (does the stretch beyond a foot place match the earlier picture as ground or as a thing standing at the foot; heights 0.4 / 1.0 / 1.8 m): strict level, exact ground: tripod 28/60, far worker 8/46 and 38/57, near worker 8/24, wheelchair 4/8, motor cover 6/20 (wrong), false regions per 100 pictures at switches 2.9 / 15.7. With a shift-tolerant ground the workers are marked near (57/57, 20/24, height 1.8 m) and the tripod is lost (1/60). Files `out/step9/table_pk*.txt`.
* A standing thing does smear into a streak from its foot (plain for the workers in the picture), but a uniform streak that runs past the strip's end changes little between pictures.
* Time: warp 1 ms, expected 109 ms, height test 64 ms per picture on one core, unoptimised.
* Not done: DINOv2 features per cell, switch-rail fitting, finer far scales, two-pass segmenter, a bank of clear strips.

# Step 10 (2026-12-12, branch exp/switch-class): a radar echo is a 'switch' when the rail mask shows one and no object stands in line

The user's idea, built in `variants/switch10.py` on the adopted form v29_s9og (own whole-frame masks + far-crop second look); rows `v29_s10`
(whole rule) and `v29_s10f` (only the foot-in-line test). The ride is development data: every number below was set or read on it.
Not on a GPU: the runs were played on the CPU server from stored network outputs (`variants/cache10.py`, `step10_play.py`): the far crop's
person map and the CLIP embeddings are the T4's own (the quick evaluator's store, by crop content), only the far crop's rail map was computed
on the CPU. Played this way, v29_s9og gives the T4 run's figures exactly (546-548 / 482-484 m, 2.00 events and 0.70 s per minute).

**Headline** (`out/step10_metric.txt`; workers classified 'person', lasting; m; fixed point = v29_s8r at 0.30):

| | v29_s9og | v29_s10f (foot test only) | v29_s10 (+ 'switch' class) |
|---|---|---|---|
| scored segments, events and seconds fixed: threshold; near / far | 0.60; 466-467 / 409-410 | 0.60; 466-467 / 409-410 | **0.30; 546-548 / 482-484** |
| scored segments, seconds only | 0.44; 494-496 / 452-453 | 0.35; 535-536 / 482-484 | **0.30; 546-548 / 482-484** |
| every ride picture (also 400-439, which the harness does not score), events and seconds | 0.60; 466-467 / 409-410 | 0.60; 466-467 / 409-410 | 0.35; 535-536 / 482-484 |
| every ride picture, seconds only | 0.44; 494-496 / 452-453 | 0.35; 535-536 / 482-484 | 0.34; 535-536 / 482-484 |
| false alarms at 0.30, scored segments: events, s per minute | 2.00, 0.70 | 1.50, 0.40 | 0.50, 0.20 (the motor cover) |
| wrong 'person' names per minute, scored segments | 3.0 | 2.5 | 1.5 |

* The target is reached on the scored segments. With every picture counted, 5 alarm rows 'person' are left on the switch-2 echo (pictures
  418-423, 398-406 m): the switch is first counted when the echo is 391 m away, and at that range the crop holds only faint person probability,
  no piece to pair.
* The foot test alone removes little (switch-2 'person' alarm rows 5 -> 2 in the scored segments, 14 -> 10 in all pictures). The class rule does the rest.

**Switches on the ride** (`out/step10_table.txt`, picture `runs/harness/step10_switch_class.jpg`):

| | v29_s9og | v29_s10 |
|---|---|---|
| false alarms at switches, scored segments: events, s per minute | 2.00, 0.70 | 0.50, 0.20 |
| switch-2 echo (line 1091 m), all pictures | 'person' 14 rows, all alarms | 'switch' 27 rows, lasting from 391-398 m; 'person' 5 alarm rows before that; 16 'unknown obstacle' |
| turnout echo (line 933 m) | 'barrier' 58 of 61 rows | 'switch' 61 of 61, from first sight (98 m) |
| motor cover (hole rows, 1031 m) | 2 alarm rows 'barrier', 7 'infrastructure' | the same: hole rows are not touched |
| rows named 'switch' on the workers or the tripod | 0 | 0 |

* Without the zoomed crop's rail map (`SW_ZOOM=0`, all pictures): the switch-2 echo is never named 'switch' and the turnout echo only from 59 m;
  the threshold at the fixed rate stays 0.60. The whole-frame mask alone recognises the ride's switch zones only from 54-140 m.
* What the switch map really says: at the end of the ride 80 of the 86 cells between line 700 and 1130 m are 'switch' (the labelled zones cover
  about 170 m of those 430 m), none between 75 and 720 m and one beyond 1130 m (1140 m). It marks the yard, not single switches. The near
  worker (1142 m) stands inside the BEYOND window of the cells at 1130 / 1140 m and is kept only by the in-line object test.
* Tried and dropped on the ride: rows up to 25 m long (`SW_ROWM=25`) name the switch-2 echo from first sight (454 m), but 42 rows of the near
  worker become 'switch'; person pieces from probability 0.2 (`SW_PP=0.2`) lose the far worker at the fixed rate when every picture is counted (422-423 m).
* Pairing of person pieces and echoes: nearest row failed (the picture jumps 3-8 rows; the workers' lowest row sits 3.4 rows below the formula,
  p10 0.5, p90 7.0), so pieces and echoes are paired together with one row offset and their order kept. The switch-2 echo then owns a piece in 3
  of about 300 pictures. OFF = 3.4 rows was measured on the two workers themselves.

**Switch recogniser alone** (multi-crop + accumulation, whole-frame masks, `switch10_eval.py`, against `switch_labels.json`; recall / precision per picture):

| | ride (DEV) | RailGoerl24 DEV | RailGoerl24 HELD (read once) |
|---|---|---|---|
| skeleton forks (step 4) | 1.00 / 0.45 | 0.85 / 0.37 | 0.67 / 0.45 |
| widening to 1.5 track widths (step 4) | 0.16 / 1.00 | 0.89 / 0.60 | 0.40 / 0.59 |
| step 10, whole-frame mask | 0.46 / 0.92 | 0.97 / 0.41 | 0.90 / 0.35 |

* On RailGoerl24 it fires on plain and parallel track in most pictures (rg54, rg55, rg57a; HELD rg43, rg47, rg02a, rg37). Two attempts to fix
  that on DEV (one-sided widening against the picture's own track width; rows at least 12 px wide) did not help and were dropped. RailGoerl24
  has no radar, so the class rule itself cannot act there and v29_s10's rows equal v29_s9og's by construction (not run).
* Ride zones first recognised (3 pictures in a row, whole-frame mask): 135, 54 and 140 m before their start.

**Latency.** The switch map needs the rail mask, the odometer and the radar rows; it writes to cells on the line, so the previous picture's mask
serves as well (not run with a lagged mask). Its zoom source and the pairing read the far crop's output, so they sit after the second look.
Measured on the CPU server (Python, shared machine, 778 pictures): stage `switch10` (row analysis of the whole frame and of up to 4 crops,
9 crops each, and the rule) median 17.6, p95 25.1 ms. The pairing is inside the far-crop call and was not timed apart. Nothing was timed on the T4.

Not built or not run: the upright streak and the frog / point-gap pattern; scenes with pole or drum echoes (the ride has none); RailGoerl24
and HELD rows of v29_s10; a GPU or inject.py run.

## Step 10, second round: strict lasting rule, and the switch class on the step-9 candidate

The tables above were read with the old lasting rule (90 % of the later pictures only) and with ROW_M = 15 m, OBJ_WIN = 10. From here on:
the strict rule of step 9 (90 % AND no miss run over 1 s; thresholds matched on false-alarm seconds at 0.5 x / 1 x / 2 x, `step10_board.py`,
`out/step10_board.txt`), feat/eval-harness merged, and the defaults ROW_M = 20 m, OBJ_WIN = 20 pictures (set on the ride, see the sweep).
Combined rows: `v29_s10b`, `v29_s10bh`, `v29_s10bs`, `v29_s10bha` = the step-9 rows v29_s9ogb / bh / bs / bha + `switch10.py`; the far crop's
bodies stay with the order rule (`order9.py`), and an echo that the switch rule explained is out of that rule's eligible echoes from the next
picture on (one added line in `order9.py`). Played on the CPU server from the T4's stored outputs, as before. The ride is development data.

**Strict rule, 1 x column (threshold; near / far worker, m). Scored segments | every ride picture:**

| version | scored segments | every picture | false alarms at 0.30, all pictures (events, s per min) | switch-2 echo, all pictures | 'switch' on workers / tripod |
|---|---|---|---|---|---|
| v29_s8r (fixed point) | 0.30; 432-434 / 386-387 | 0.30; 432-434 / 386-387 | 0.39, 0.23 | no row | 0 |
| v29_s9og (adopted) | 0.44; 444-445 / 409-410 | 0.44; 444-445 / 409-410 | 1.93, 1.23 | 14 'person' alarm rows | 0 |
| v29_s9ogbh (candidate: order + hold) | 0.30; 649-651 / 453-455 | 0.36; 649-651 / 453-455 | 0.77, 1.47 | 17 'person' alarm rows | 0 |
| v29_s9ogbs (one sum + vest) | 0.67; 461-462 / 448-450 | 0.76; 444-445 / 423-425 | 0.77, 3.70 | 46 'person' alarm rows | 0 |
| v29_s9ogbha (hold + vest) | 0.67; 459-461 / 448-450 | 0.72; 459-461 / 448-450 | 1.16, 4.86 | 60 'person' alarm rows | 0 |
| v29_s10f (foot test only, on s9og) | 0.35; 439-440 / 422-423 | 0.35; 439-440 / 422-423 | 1.54, 0.93 | 10 'person' alarm rows | 0 |
| v29_s10 (switch class on s9og) | 0.30; 444-445 / 427-428 | 0.30; 444-445 / 427-428 | 0.39, 0.15 | 'switch' 47 of 48 rows, from 452-454 m | 0 |
| v29_s10b (on order rule) | 0.30; 551-553 / 563-564 | 0.30; 551-553 / 563-564 | 0.39, 0.15 | 'switch' 45 of 47, from 452-454 m | 0 |
| **v29_s10bh (on the candidate)** | **0.30; 649-651 / 576-578** | **0.30; 649-651 / 576-578** | 0.39, 0.15 | 'switch' 45 of 47, from 452-454 m | 0 |
| v29_s10bs (one sum + vest) | 0.58; 469-471 / 546-548 | 0.58; 469-471 / 546-548 | 0.77, 0.31 | 'switch' 45 of 47; 2 'person' alarm rows | 0 |
| v29_s10bha (hold + vest) | 0.30; 649-651 / 576-578 | 0.30; 649-651 / 576-578 | 0.39, 0.15 | 'switch' 45 of 47, from 452-454 m | 0 |

* The 0.5 x column is the same for all rows with the far crop (0.79; 434-435 / 420-422, s9og-based rows 393-395 / 344-346): the motor
  cover's alarm row at 0.78 sets it. At 2 x: v29_s10bs 649-651 / 576-578 at 0.30.
* v29_s10bh: the far worker goes from 453-455 to 576-578 m, the bound the oracle run gave (labelled switch echoes out); the near worker
  stays 649-651 m (bound 684). The remaining false alarm is the motor cover (2 rows). Wrong 'person' names 1.0 per minute in the scored
  segments (as the candidate), 0.77 in all pictures (candidate 1.16).
* Near worker, share of pictures classified per 40 m at the 1 x threshold: every 40 m holds 90 % up to 520 m for v29_s9ogbh and
  v29_s10bh (520-560 m: 21 of 24; 560-600: 14 of 23), up to 560 m for v29_s10bha. Solid beyond 540 m is reached only by v29_s10bha, and
  that row is good only at ROW_M = 20 (see below), so it is not kept.
* Far worker per 40 m, v29_s9ogbh -> v29_s10bh (first trial with these settings): 440-480 m 6 -> 21 of 24, 480-520 m 2 -> 19, 520-560 m 17 -> 18, 560-600 m 5 -> 5.
* The retried ideas: one sum per echo with hysteresis + vest (bs) no longer collects on the switch echo once it is explained (46 -> 2 alarm
  rows), but its threshold at the fixed rate is still 0.58; hold + vest (bha) equals bh in distance and adds the 520-560 m stretch.

**How early the switch-2 echo is explained, and what it costs** (v29_s10bh; all pictures unless said; rows named 'switch' on workers / tripod must be 0):

| ROW_M (m), OBJ_WIN | far worker (1 x) | switch-2 named 'switch' lasting from | its 'person' alarm rows | 'switch' on workers / tripod (scored / all) | near worker |
|---|---|---|---|---|---|
| 15, 10 (first round) | 469-470 | 395-396 m | 7 | 0 / 0 | 649-651 |
| 18, 10 | 475-477 | 401-403 m | 3 | 0 / 0 | 649-651 |
| 19, 10 | 479-480 | 405-406 m | 1 | near worker 1 / 3 | 649-651, solid only to 400 m |
| 20, 10 | 576-578 | 452-454 m | 0 | near worker 1 / 3 (pictures 436-440, 420-427 m) | 649-651, solid only to 400 m |
| 19, 20 | 479-480 | 405-406 m | 1 | 0 / 0 | 649-651 |
| **20, 20** (and 20, 30) | **576-578** | 452-454 m | 0 | **0 / 0** | 649-651 |
| 22, 20 | 576-578 | 330-331 m (patchy before) | 0 | 0 / 0 | 649-651 |
| 25, 20 | 576-578 | first sight | 0 | near worker 13 / 38 | 444-445 |

* The window is narrow: 20-22 m works, 19 m does not reach the far worker's gain, 25 m puts 'switch' on the near worker. v29_s10bha is
  good only at 20 m (at 15, 18, 19 and 22 m its threshold at the fixed rate is 0.50-0.71). One ride, two workers: this is a fit, not a proof.
* Tried for an earlier explanation from the echo's own crop, both without effect: `SW_ECHO=1` (plain before the echo, widening beyond it)
  never fires, because around the switch-2 echo our piece of the zoomed rail map is 1.5-1.7 track widths wide on BOTH sides at every range;
  `SW_ECHO=2` (wide around the echo and not cut beyond it) changes no row.
* Tried to protect the workers with the order rule's own body (`SW_BODY=1`, or only under 450 m, `SW_BODY=2`): the switch-2 echo collects
  bodies before it is explained and then counts as an object; it is named 'switch' only from 344 m and the gain is gone. Dropped.
* The switch map still marks the yard: 80 of the 86 cells between line 700 and 1130 m, and 1130, 1140 and 1145 m around the near worker
  (1142 m), who is kept only by the in-line object test (now 2 pictures of the last 20).
* Recogniser alone with ROW_M = 20: ride 0.46 / 0.92, RailGoerl24 DEV 0.97 / 0.41 (unchanged); HELD was not read again.
* Stage `switch10` on the CPU server: median 18.5, p95 27.3 ms. Pictures: `runs/harness/step10_combined.jpg` (timeline of both workers and
  the switch-2 echo for v29_s9ogbh and v29_s10bh, then the echo tiles), `runs/harness/step10_switch_class.jpg` (first round).

Not run: RailGoerl24 and HELD rows of the combined rows (no radar there; the switch rule and the order rule's hook cannot act), a GPU or
inject.py run, the pole / drum scenes.

# Step 11 (2026-12-12, branch exp/switch-class): where v29_s10bh's gain comes from, and a transfer check

Two new rules from the user: nothing may be fitted to this one ride video (a cue from the colour of clothing is banned), and nothing may be
tailored to persons. So every part is taken apart here, every number is swept, and every gain is then looked for on other recordings (11.5).
Tools: `explain11.py` (ladder, leave-one-out, sweeps; plays the ride from stored network outputs, 60-120 s per run on one core),
`explain11_picture.py`, `simx.py` + `quickx.py` (transfer check). Files: `out/step11/`. The ride is development data: two workers, one ride.
**No kept part reads the colour of clothing**: `vest9` is off in v29_s10bh (and was never part of it); the segmenter and CLIP see the picture as it
is; the only colour drawn is the red ring that step 8 paints around a hole for CLIP's second crop.

## 11.1 Ladder and leave-one-out (workers classified 'person', lasting rule; near / far worker, m, at 0.5 x / 1 x / 2 x the fixed false-alarm seconds)

| rung | near | far | thresholds | FA events, s per min at 0.30 | wrong 'person' per min | alarm rows on nothing at switches |
|---|---|---|---|---|---|---|
| v16 (submitted) | 437 / 437 / 437 | 427 / 427 / 427 | 0.27 / 0.24 / 0.22 | 0.00, 0.00 | 0.00 | none |
| v29_s8r (band pass; the fixed point) | 393 / 432 / 432 | 371 / 386 / 386 | 0.76 / 0.30 / 0.30 | 0.50, 0.30 | 1.00 | motor cover 3 |
| own whole-frame masks (v29_s9o) | 393 / 437 / 437 | 344 / 427 / 427 | 0.79 / 0.30 / 0.30 | 0.50, 0.20 | 0.00 | motor cover 2 |
| + far crop (v29_s9og) | 393 / 444 / 444 | 344 / 409 / 427 | 0.79 / 0.44 / 0.32 | 2.00, 0.70 | 3.00 | motor cover 2, switch-2 echo 5 |
| + order rule (v29_s9ogb) | 434 / 551 / 551 | 420 / 453 / 453 | 0.79 / 0.30 / 0.30 | 0.50, 0.20 | 1.00 | motor cover 2 |
| + hold (v29_s9ogbh) | 434 / 649 / 649 | 420 / 453 / 453 | 0.79 / 0.30 / 0.30 | 0.50, 0.20 | 1.00 | motor cover 2 |
| + switch class (v29_s10bh) | 434 / 649 / 649 | 420 / 576 / 576 | 0.79 / 0.30 / 0.30 | 0.50, 0.20 | 1.00 | motor cover 2 |

Leave one part out of v29_s10bh (1 x; 0.5 x and 2 x as v29_s10bh unless given):

| removed | near / far at 1 x | what it shows |
|---|---|---|
| far crop | 437 / 427 | everything beyond 440 m comes from the far crop; order, hold and the zoomed switch map have nothing to act on without it |
| order rule (the hold lives in it and goes too) | 444 / 427 | the switch class alone, on v25's 'best row' hand-out, gains nothing |
| hold | 551 / 563 | the hold is worth 98 m on the near worker and 13 m on the far one |
| switch class | 649 / 453 | the switch class is worth 123 m on the far worker, nothing on the near one |
| the zoomed crop's rail map as a source of the switch map | 649 / 453 | the whole-frame mask alone never explains the switch-2 echo in time |
| own masks (band masks instead) | not run | needs 1300 far crops at other places; no GPU time was left for it |

Parts inherited from v29_s8r, each removed alone from v29_s10bh:

| removed | near / far at 0.5 x / 1 x / 2 x | for the workers |
|---|---|---|
| ring around a hole for CLIP's name | 434 / 649 / 649, 420 / 576 / 576 | nothing |
| clean confidence tables (step 7's table instead) | 467 / 649 / 649, 472 / 576 / 576 | nothing at 1 x; 0.5 x 33-52 m better with the OLD table (the motor cover's row is less confident, threshold 0.61 not 0.79) |
| two-part confidence | 467 / 649 / 649, 472 / 576 / 576 | the same as the line above |
| switch / crossing veto on low holes | 434 / 434 / 444, 420 / 420 / 425 | needed: without it the motor cover alarms in 9 pictures and sets the threshold to 0.79 at 1 x |
| rail tracking (step 3) | 649 / 649 / 649, 576 / 576 / 576, no false alarm at all | the motor-cover alarm comes from the tracked rail: without it the ride is better at every rate. It was kept for RailGoerl24 things (step 3), not for the ride |
| CLIP altogether (naming, veto, confidence) | 398 / 398 / 398, 388 / 388 / 388 | worse only through the veto; CLIP names no worker in any picture |

Picture `runs/harness/step11_explain.jpg`: per rung and worker, which part supplies the name in each picture. Beyond 440 m every 'person' comes from a
far-crop body (the hold fills single pictures); from 440 m inwards the whole-frame label (14 rows) and the memory of it take over; CLIP never.
The order rule turns the far crop's patchy names (12-16 of 24 pictures per 40 m) into a run; the switch class fills the far worker's 453-576 m.

## 11.2 The parts: what they do, what they read, what is person-only, what is from this ride

| part | in plain words | reads | only for persons? | from this ride? |
|---|---|---|---|---|
| own masks | the segmenter's whole-frame pass instead of the cheaper band pass | picture | no (all labels) | no |
| far crop (v25) | the same segmenter on a 4 x enlarged cut-out at each radar echo 200-700 m ahead; a person-shaped box of person probability near the echo's foot row adds confidence and person evidence | picture, radar range, rail axis, horizon | **yes**: the person probability map, a box 0.35 x 0.9 of 1.7 m, the table of person crops | table from v25's far set (outside recordings + pasted persons + ride background), not from the workers |
| order rule | bodies found in the crops are sorted by foot row, echoes by range, and handed out in order; an echo whose nearest body sits above its row over 15 pictures gets none | far crop maps, radar ranges, foot-row formula | **yes** as built (bodies = person boxes); the hand-out itself is class-free | REL, HIST, MIN_N, ABOVE set on the ride |
| hold | an echo that had its body in 40 % of the last second keeps the term in a picture where the body is missed | the order rule's result | no (holds whatever the term is) | 0.4 set on the ride |
| switch class | rail-mask rows that widen or leave are counted per 5 m of line; an echo at such a place with no object standing in line is 'switch' (no alarm) and takes no body | rail mask (whole frame + zoomed crop), odometer, radar, person pieces, holes | half: the 'object in line' test knows person pieces (not taller than 1.5 x 1.75 m) and holes; holes are class-free | ROW_M, OBJ_WIN set on the ride; OFF, ROW_TOL measured on the workers; the rest on the ride + RailGoerl24 DEV |

Person-only numbers elsewhere in the chain: `MIN_PERSON_PX_FOR_ID` = 14 rows (v16), person evidence bar 2.0 (v16), body height 1.7 m (`HK`).

## 11.3 Every number, swept (default v29_s10bh = 649 / 576 m at 1 x; 'holds' = both workers at least as far and no 'switch' on a worker or the tripod)

Marks: **P** principled (follows from geometry, the assignment or another part), **D** tuned on outside DEV data, **R** tuned on the ride.
Full table with every value: `out/step11/sweep_report.md` (164 runs). Numbers not listed there were not swept (v16's radar and camera terms).

| part | number | default | mark | holds over (tried range) | outside it |
|---|---|---|---|---|---|
| far crop | Z_MAX | 700 m | P | 700 (490-700; 840 not run: new crops) | 560: 536 / 479; 490: 477 / 465 |
| far crop | Z_MIN | 200 m | P | 140-260 | - |
| far crop | score threshold | 0.0029 | D | 0.0021-0.0038 (0.0021: 671 / 580) | 0.0088: 541 / 538; 0.029: 556 / 502 |
| far crop | term | table x 1 | D | 0.8-1.3 (0.8: 646 / 573) | x 0.7: 499 / 492 |
| far crop | body box height HK | 1.7 m | P, person-only | 0.7-1.0 x (1.19 m: 677 / 635; 1.36 m: 677 / 576) | 2.04 m: 551 / 448; 2.21 m: 509 / 430 |
| far crop | label trusted from | 14 rows | R (v16) | 14-18 | 10-11: 646 / 571 |
| order | REL | 0.3 | R | 0.2-0.3 (0.2: 666 / 576) | 0.36: 617 / 576; 0.4: 575 / 571 |
| order | PEAKS | 3 | P | 2-4 | 1: 551 / 427 |
| order | CLUSTER | 0.35 | D (v25) | 0.25-0.46 | - |
| order | HIST | 15 pictures | R | 10-15 (10: 659 / 576) | 18: 647 / 571; 20: 647 / 563 |
| order | MIN_N | 5 pictures | R | 3-7 | - |
| order | ABOVE | 2 rows | R | 1.4-2.4 (1.4: 657 / 637) | 1.0: 607 / 643; 3.0: 647 / 526 |
| order | GATE_K | 2 | P | 1.4-2.6 | - |
| hold | far_hold | 0.4 | R | 0.1-0.52 (0.1-0.2: 667 / 576, wrong 'person' 1.5-3.0 per min) | 0.6: 649 / 573; 0.7: 551 / 563 |
| hold | EMA | 0.8 | P | 0.7-0.9 | - |
| switch | ROW_M | 20 m | **R** | **20-22** | 5-14: 649 / 453; 16-19: 649 / 475-479; 23-30: 444 / 576-489 with 'switch' on the near worker |
| switch | NEAR | 15 m | R + D | 15-19.5 | 10.5-12: 649 / 459 |
| switch | CELL | 5 m | D (step 4) | 5-6 | 3.5, 4, 6.5: 649 / 479 |
| switch | NEED | 3 pictures | D (step 4) | 2-3 | 4: 649 / 479 |
| switch | WIDE | 1.35 widths | R + D | 0.95-1.35 | 1.62: 649 / 475; 1.76: 649 / 453 |
| switch | PIECE_P | 0.5 | P | 0.35-0.5 | 0.6: 'switch' on a worker; 0.65: 410 / 576 |
| switch | OFF | 3.4 rows | **R (the workers)** | 0-4.4 | 5.1: 'switch' on a worker; 6: 397 / 576 |
| switch | OBJ_WIN, OBJ_N, OBJ_KEEP, ROW_TOL, SIG_R, SIG_D, FREE, CORR, BEYOND, GROW, GAP_NEAR, GAP_GROW, KV, MIN_BAND_PX | see file | R / R + D | the whole tried range (+-20-30 %) | - |

Reading:
* The far worker's 123 m from the switch class stand on a narrow setting: ROW_M 20-22 m, NEAR at least 15 m, CELL 5-6 m, NEED at most 3, WIDE at most
  1.35. Five numbers each lose most of it within +-30 %. Everything else is flat.
* The near worker's 649 m are robust to every number of the order rule and the hold within +-20 %, but they need the far crop's table as it is
  (term x 0.7 or a 3 x higher threshold lose 100-150 m) and a body box of at most 1.7 m: with a 2.0 m box 98-128 m are lost. A smaller box is
  better on the ride (677 / 635 at 1.19 m). The box is the one place where the size of a person decides.
* Some numbers would be better elsewhere on the ride (ABOVE 1.4: far 637; threshold x 0.7: 671 / 580; hold 0.1-0.2: near 667). They were not
  changed: that would be fitting the ride once more.

## 11.4 Ride-fitted numbers replaced by principled ones, and the cost

| number | ride-fitted | principled | ride result | cost |
|---|---|---|---|---|
| OFF, the foot-row offset of a person piece | 3.4 rows, measured on the two workers 150-450 m | 0: the calibration's own foot row (F for the ballast between the rails is already in the formula) | 649 / 576 | none: adopted as `v29_s11p` |
| ROW_M, the longest row that may place a switch | 20 m, from the ride sweep | from turnout geometry: a wedge of our rail piece between 1.35 and 2 track widths is 10 m long for a 190 m 1:9 turnout, 17 m for 500 m 1:12, 26 m for 1200 m 1:18.5; two rows must fall into it: at most 5, 8 and 13 m | 649 / 453 for 5, 8, 10, 13 m | the whole 123 m of the far worker |
| both | | OFF 0 and ROW_M 13 m | 649 / 453 | the same |

So the switch class as built explains the ride's switch-2 echo in time only with rows longer than turnout geometry allows (at 460 m one row is 20 m of
track): with honest rows it is first explained at about 400 m and the far worker stays at 453 m. Its far-worker gain is a fit to this ride.
Not done: a foot offset measured on RailGoerl24's person boxes; a frog-angle estimate per switch.

## 11.5 Transfer check: the same parts on other recordings, with things at the ride's far sizes (`simx.py`, `quickx.py`)

**What exists at far size, really.** A 1.75 m person is 8-22 px high between 1000 and 370 m of our lens.
* RailGoerl24 (1280 px wide, f = 913 px): person boxes on our own track by height: 8-12 px 109, 12-16 px 111, 16-22 px 380. All of the 8-16 px boxes
  but 7 are in recordings the harness cannot play (06-09: groups on a crossing, no usable rail geometry; 51: crouching; 58). In the playable
  recordings there are about 250 boxes of 16-22 px (walk starts 02-05, 37, 60; standing clips 29, 30, 34-36) and none smaller.
* OSDaR23 (the stored 11 clips of 10 pictures at our focal length): 352 person boxes, 9 of them 12-16 px (one clip, passengers at a platform), none
  at 8-12 or 16-22 px. Ten pictures are shorter than any warm-up. Not used.
* So beyond about 510 m of our lens there is no real person to play; those pictures are SIMULATED by downscaling and are marked so.

**How a far package is made** (details in `simx.py`; numbers in `out/step11/sim_model.json`).
* Geometry: a RailGoerl24 picture is, as it stands, a picture by our lens of the same track 5.1 times as far (4655 / 913). 'A' packages keep the
  source's pixels (scale 1.0-1.1, real size: a walker from 447 m inwards); 'B' packages shrink the whole picture about the rail's vanishing point
  (area resampling) so that the person starts at about 900 m; the frame around is filled with the same picture at 2.2 x that scale.
* Look: the ride's far strip (pictures 100-450, around the track's end) has an edge-width index of 0.224 px and a noise index of 1.43; area-resampled
  RailGoerl24 is sharper (0.14-0.20) and already as noisy, so a Gaussian blur of 0.4-0.5 px is added, no noise, then JPEG quality 95 (the ride's).
* Time: 1.72 m per picture as on the ride; each source picture (one per second) serves 5-10 pictures while the scale grows so that the nearest
  thing comes 1.72 m nearer per picture. A walker's pose therefore changes once per second (real time at real size).
* Radar: SIMULATED from the truth with the ride radar's measured figures: a report every 785 ms (775-800), range noise sd 0.29 m, 5 % of the
  reports miss a thing (it is then listed with its last range), first echo of a person at 816 m and of a switch at 805 m, no echo without a thing
  (the ride's radar had none in 160 s). Radar conditions: echoes on persons, things and labelled switches; `~g` = one more lasting echo 50 m in front
  of the person (the ride's situation, without a visible switch); `~n` = no radar. Switch places for the echoes: by eye, `switch_x.json` (4 drives).
* Not simulated: a second person behind the first, the ride's yard, a switch echo in front of a walker (a walk's camera stands still).
* Thresholds: each version is read at its threshold at the ride's fixed false-alarm rate (0.24 for v16, 0.44 for the plain far crop, 0.30 else).
* Synthetic scenes (drums, poles, barriers pasted into the ride) were NOT run: their stored masks share the ride's file names in this store.

## 11.6 Transfer of the ladder (external DEV; tables `out/step11/ladder_DEV.md`, `ladder_DEV_noradar.md`; picture `runs/harness/step14_transfer.jpg`)

DEV here = 5 person sequences (walks 05a, 05c, 60 and the standing clip 29 downscaled to start at 898 m; walk 05a at real size from 447 m), each
also with the extra echo (~g), a bicycle and a wheelchair + bicycle lying on a switch (drives 13, 12 at half size), and drive 54 at real size
(clear, switch, parallel track; one labelled switch echo). 11.1 min with radar. Lasting distance as on the ride; 'named' = mean share of the pictures
of a range band in which the person carries the name at the threshold (the lasting rule is one number and breaks on a single gap: the dark-clothed
walker of 05a is swallowed by the rail label for 3 s at 300-330 m in every version).

| rung | persons: median lasting m; classified | named at 550-700 / 450-550 / 300-450 m | with the extra echo (~g) | wrong 'person' per min, plain / ~g | things (3) | 'switch' on a real thing |
|---|---|---|---|---|---|---|
| v16 | 243; 4 of 5 | 0.00 / 0.20 / 0.36 | the same | 0 / 0 | never alarmed | 0 |
| v29_s9o | 243; 4 of 5 | 0.00 / 0.20 / 0.36 | the same | 0 / 0.73 | from 63-70 m, named | 0 |
| + far crop (v29_s9og) | 262; 5 of 5 | 0.65 / 0.72 / 0.81 | 0.55 / 0.69 / 0.79 | 0 / 0.59 | 63-70 m | 0 |
| + order rule | 260; 5 of 5 | 0.21 / 0.51 / 0.64 | 0.15 / 0.37 / 0.62 | 0.63 / 1.46 | 63-70 m | 0 |
| + hold | 260; 5 of 5 | 0.21 / 0.51 / 0.64 | 0.16 / 0.38 / 0.64 | 0.63 / 1.32 | 63-70 m | 0 |
| + switch class (v29_s10bh) | 260; 5 of 5 | 0.21 / 0.51 / 0.64 | 0.16 / 0.38 / 0.64 | 0.54 / 0.88 | 63-70 m | **247 rows** |

* The far crop is what carries over: it names far persons in most pictures where v16 names none, with no false name. The ride alone did not show it
  (444 / 409 m), because there the switch-2 echo takes the body in 5 alarm pictures and the threshold has to rise to 0.44.
* The order rule does harm outside. Its test 'the nearest body sits more than 2 rows above my row over 15 pictures: not mine' rules out the true echo
  wherever the other camera's horizon is 3-4 rows off (measured: the body's foot sits 3-4 rows above the echo's row on walks 05 and 60, 1 row on
  the ride). With that test off (v29_s11n) the same rule gives 0.66 / 0.82 / 0.90 on plain radar but 0.00 / 0.30 / 0.57 with the extra echo.
* The hold changes nothing outside. The switch class names the radar echo of the bicycle (147 rows) and of the wheelchair / bicycle (100) 'switch';
  105 and 56 of these rows are beyond 150 m, where the camera shows nothing of a flat thing. The things still alarm from 63-70 m by their hole
  rows. The labelled switch echo of drive 54 is named 'switch' only under 100 m (33 rows) and 'person' in 36 alarm rows at 300-600 m.
* No rung alarms the bicycle or the wheelchair beyond 70 m. Without radar every version classifies 2 of 5 persons, from 105-130 m.
* The real-size and the downscaled copy of the same walk agree (237 and 243 m; named 0.58 and 0.89 at 300-450 m with the far crop).
* No person or thing lost within 200 m; no 'switch' on a person.

## 11.7 What was built from that (ride and DEV used together; HELD read once at the end)

**The honest baseline: far crop alone** (v29_s9og). Ride 393 / 444 / 444 and 344 / 409 / 427 m at 0.5 x / 1 x / 2 x (threshold 0.44 at 1 x; 2.0 false-alarm
events and 0.70 s per min at 0.30). What limits it on the ride: the switch-2 echo is named 'person' (5 alarm rows, 3 events). Outside: the table above.

**Ownership in metres** (`variants/order11.py`, v29_s11q). Which echo owns a body is decided through the camera of the recording: the body's foot
row gives a range by that camera's calibration; its uncertainty is the recording's own horizon shake (robust SD of the picture-to-picture change of
its horizon; where the horizon is not re-estimated per picture, the calibration's 3.7 px) plus 1 row for the foot in a 96 px map; over 15 pictures
the shake averages out (1.25 sigma / sqrt(n)). An echo owns a body only if the body's 2-sigma range interval contains the echo's range; bodies go to
echoes by likelihood, one each; an echo with no body in its interval gets none. No 'above my row' test, no row count.
* Settings tried, on the ride and DEV together (5): default; shake never below the calibration's 3.7 px; foot uncertainty 0.5 / 1.5 rows; both.
  Kept: the default (the first one run). Ride 598 / 453; DEV 0.65 / 0.82 / 0.82 plain and 0.69 / 0.82 / 0.82 with the extra echo.
  Foot uncertainty 0.5: ride 474 / 448, DEV 0.45 / 0.63 / 0.80. 1.5: ride 598 / 448, DEV 0.66 / 0.82 / 0.83. 3.7 px and 0.5 together: ride 598 / 448, DEV 0.45 / 0.63 / 0.80.
* **Weak point, plainly:** on the ride the horizon is modelled from the pitch and changes by 0.16 rows between pictures, so the interval there is
  +-2.1 rows; with the calibration's measured 3.7 px instead, the switch-2 echo falls inside the interval and the ride drops to 467 / 448 (12 alarm
  rows 'person' on it). The ride figure rests on trusting the modelled horizon.
* Hold on top: nothing on the ride (598 / 453 with and without) and nothing on DEV (0.65 / 0.82 / 0.82 both). Dropped.
* The foot offset: body foot minus echo row is +1.0 row on the ride and -1 to -4 rows on DEV (other horizons): no common offset; BIAS = 0.

**Switch class with a strict object test** (v29_s11s: a piece of ANY non-background label at the echo, whole frame or zoomed crop, keeps the echo).
'switch' on the bicycle stays 147 rows and on the wheelchair / bicycle 100: beyond 150 m no label of any kind marks a flat thing. On the ride the
strict test gives 649 / 453, the far worker's gain is gone. **The switch class is dropped**: no version of it passes the check, and nothing is
left of its ride gain when it is made careful.

**Bodies of any kind, class-free name** (v29_s11a = v29_s11q with bodies from the any-object map of the crop, 1 - background labels, level 0.25;
the name stays 'unknown obstacle' unless the whole-frame person label is on the echo or the person map lies under the body in 40 % of the recent
pictures). Ownership, hold and (earlier, `SW_ANY=1` on v29_s10bh: 536 / 564 m) the switch class run unchanged on such bodies.
* Ride: workers named 'person' from 445 / 427 m (level 0.5: 489 / 392); wrong 'person' 3.5 per min (cause not looked into).
* DEV: persons named 0.52 / 0.73 / 0.71 (person map: 0.65 / 0.82 / 0.82); bicycle and wheelchair still only from 63-70 m: a thing lying flat makes no
  any-object body at 100-400 m. So the any-object body costs persons and gains nothing for the things that were available. Not kept.

## 11.8 HELD, read once (walks 02a, 37, 15 and the standing clip 34 downscaled to 898 m, each also ~g; drive 43 with a lying person; 7.3 min; `out/step11/ladder_HELD.md`)

| | v16 | far crop alone (v29_s9og) | ownership in metres (v29_s11q) | any-object, class-free (v29_s11a) |
|---|---|---|---|---|
| persons: median lasting classification m (4 of 4 in every column) | 371 | 409 | 403 | 387 |
| named at 550-700 / 450-550 / 300-450 m, plain radar | 0.00 / 0.17 / 0.50 | 0.74 / 0.81 / 0.74 | 0.58 / 0.79 / 0.67 | 0.45 / 0.66 / 0.69 |
| the same with the extra echo | 0.00 / 0.17 / 0.50 | 0.60 / 0.79 / 0.72 | 0.64 / 0.80 / 0.72 | 0.47 / 0.70 / 0.75 |
| classified beyond 550 m | 0 of 4 | 1 of 4 | 1 of 4 | 0 of 4 |
| wrong 'person' per min, plain / ~g | 0.14 / 0 | 0.41 / 0.74 | 0.41 / 0.92 | 0.41 / 0.92 |
| false-alarm s per min, plain | 0.19 | 0.47 | 0.47 | 0.47 |
| lying person (drive 43) alarmed from | never | 57 m | 57 m | 57 m |
| lost within 200 m; 'switch' on a person or thing | 0; 0 | 0; 0 | 0; 0 | 0; 0 |

* The far crop's gain holds on HELD (0.00 -> 0.74 at 550-700 m); wrong 'person' events rise from 0.14 to 0.41 per min and false-alarm seconds from
  0.19 to 0.47 against v16 (the v29 family's hole rows, not the crop: v29_s9o was not read on HELD).
* Ownership in metres does not beat the plain far crop on HELD: on plain radar it is lower (0.58 against 0.74; walk 37: 0.65 -> 0.21), with the
  extra echo slightly higher (0.64 against 0.60), wrong 'person' a little higher with the extra echo. Its ride gain (+154 / +44 m over the plain far
  crop) is not confirmed outside.

## 11.9 Not run
The band-mask leave-one-out; Z_MAX 840 and Z_MIN below 200 m (new crops); 26 of the 38 built packages (walk 02b, 05b, the real-size 'A' copies but
05a, tripod-free things: box, ladder, branch, gate, lying persons of 46 / 48, clear drives 55, 47): the T4 was shared by three agents; the synthetic
scenes; a switch echo in front of an external person; v29_s9o, the order rule, hold and switch class on HELD (dropped on DEV, HELD not spent on
them); a clean timing of any version; evaluate.py (never read or run).

# Step 16 (2026-12-12, branch exp/dino-detector): a class-agnostic DINO detector on the straightened track, its region as the ring for CLIP, and other namers

The user's wiring: (1) DINO on the straightened track finds a contiguous region that breaks the rail's continuity -> a new candidate row
'unknown obstacle' with its own evidence term, no radar echo, hole or segmenter label needed; (2) the region becomes an ellipse (the ring) on the
crop CLIP names; (3) a parallel branch that needs the frame, the calibration and the previous picture's track axis only. Base: the core that
transfers (step 11) = v29_s9og (v16's radar and camera on own masks + holes + CLIP names + far crop; no order rule, no hold, no switch class).
Code: `variants/dino16.py` (detector, tracks, ellipse, store, the branch), `dino16.py` (study), `dinotxt16.py` (DINO with text),
`variants/v29_s16.py` (DINOv3) and `variants/v29_s16v2.py` (DINOv2). Tables and artefacts: `out/step16/`. Pictures: `runs/harness/step16_dino_ellipse.jpg`,
`step16_dinotxt.jpg` (both looked at). evaluate.py was never read or run. Nothing reads a class, a person's size or a colour in the detector.
Recordings: the far packages of 11.5 (`x_*_A` = RailGoerl24's own pixels read as our lens, REAL; `x_*_B` = the same shrunk to half size, SIMULATED;
walks and the standing clip are simulated approaches of a standing camera) and the ride. Distances are our-lens metres. No radar is used by the detector.

**16.1 The detector** (all in track coordinates; numbers and where they were set)
* Strip: rect8.py's (our track straight up the middle, +-2.5 m, locally isotropic), cut along the centre line of the PREVIOUS picture's rail mask.
  One patch = a third of a metre for both models: DINOv2 ViT-S/14 at 42 px per metre, DINOv3 ViT-S/16 at 48.
* Anomaly: continuity along the rail (rect8's best column): 1 - the largest cosine to the patches 2-8 rows before and beyond, same lateral place
  or along a diverging rail.
* Place mean: every patch's value is the mean over the last 5 pictures, each read at the rows where the same place of the line stood (the train's
  motion is known). What stays on its place adds up; what flickers does not. On DEV at equal false rate this marks the lying persons in 17/17
  and 7-19/23 pictures (30-60 / 60-100 m) against 0-6/17 and 0-3/23 without it.
* Level: per recording, running, causal: per patch cell (row +-1, column) median and robust spread of the last 100 strips, one per 0.5 m
  travelled; Z = (value - median) / spread; hot at Z >= 3 (chosen on DEV as the sensitive end of the curve below; the second stage decides).
* Region: connected hot patches, at least 2 (0.22 m2), not one patch wide and more than three long (a rail), centre within 1.7 m of our axis.
* Track: place on the line = odometer + range of the region's foot, lateral metres. A region joins a track within max(3 m, 15 %) along (one patch
  row is 14.5 % of the range) and 1 m across. Confirmed = in 6 of its last 8 pictures AND the train has moved by more than that tolerance while
  the track stayed on its place (a thing fixed in the picture cannot), or 10 pictures in a row with a standing train. Coasts 2 pictures.
* Range: the foot is taken 0.75 patch heights down the lowest hot row for DINOv2 (reasoned: a patch turns hot when the thing fills a good part
  of it; the middle gave +3.8 % on DEV, 0.75 gives +0.2 %) and 1.2 for DINOv3 (it marks the body and leaves the foot row cold: +6.3 % with 0.75;
  a constant set on the DEV labels, which are by eye). After that: median +0.2 %, half of the tracks within 4.4 % (v2) / 3.7 % (v3) of the label.
* Ellipse: the region's patches mapped back into the picture, centre / axes / orientation from their second moments (x 1.22: circumscribes a
  rectangle of that shape). The ring CLIP gets is 15 % + 2 crop pixels wider and 2 px thin.

**16.2 Detector table and false regions** (DEV; confirmed track at the thing / pictures in view at 30-60 | 60-100 | 100-150 | 150-200 m; appears / lasting m;
'at the thing' = range within max(5 m, 15 %); `out/step16/table_v2.txt`, `table_v3.txt`)

| thing | pixels | DINOv2 ViT-S/14 | DINOv3 ViT-S/16 |
|---|---|---|---|
| box rg11 | real | 10/22, 9/22, 10/27, 0/29; 121 / 39 | 14/22, 21/22, 1/27, 0/29; 103 / 51 |
| branch rg11 | real | 18/18, 23/23, 3/29; 105 / 105 | never |
| lying person rg46 | real | 17/17, 12/23, 0, 0; 80 / 80 | 17/17, 12/23, 0, 0; 80 / 80 |
| lying person rg48 | real | 17/17, 23/23, 6/30, 0; 109 / 109 | 17/17, 17/23, 0, 0; 88 / 88 |
| wheelchair rg12 | real | 11/17, 4/23, 0; 66 / never (the region is on the rail BESIDE it) | 0/17, 1/23, 0; 62 / never |
| bicycle rg12 (upright against the rail) | real | 11/17, 0, 0, 0; 48 / 48 | never |
| bicycle rg13 (lying flat) | real | 18/18, 23/23, 1/29, 0; 101 / 101 | 18/18, 5/23, 0, 0; 69 / 69 |
| ladder rg14 | real | 17/17, 12/23, 0, 0; 80 / 80 | 7/17, 0, 0, 0; 42 / 42 |
| gate rg57a | real | 3/18, 0/23, 16/29, 0; 148 / never (a small region at its foot) | 18/18, 4/23, 0, 0; 67 / 67 |
| ride tripod | real | never | never |
| ride motor cover (harmless infrastructure, not special-cased) | real | 4/21, 0, 0, 0; from 36 m | never |
| ride standing workers | real | near: 7/37 at 100-150 only; far: never | far: 10/59 at 30-60 only; near: never |
| walking person rg05a / rg60 | real | 113 / 113; 253 / 216 | 92 / 92; 115 / 115 |
| standing clip rgs29 (200-450 m in view) | real, simulated | never | never |
| box rg11 | simulated | 12/12, 24/26, 19/35, 27/27, 19/54 at 200-300; 241 / 108 | 2/12, 24/26, 6/35, 0; 110 / never |
| branch rg11 | simulated | 0/14, 11/23, 29/29, 29/29; 202 / never | never |
| lying person rg46 / rg48 | simulated | 82 / never; 276 / 276 | 96 / never; 160 / never |
| wheelchair / bicycle rg12 | simulated | 143 / never; 66 / never | 104 / never; 63 / never |
| bicycle rg13 | simulated | 254 / 254 | 118 / never |
| ladder rg14 | simulated | 173 / never | never |

False confirmed tracks (candidates, not alarms; on no labelled thing, person or bystander; nothing nearer than a downscaled picture's lower edge
is counted), events per minute | seconds per minute:

| kind of track (minutes) | DINOv2 | DINOv3 |
|---|---|---|
| external drives, plain (3.8) | 7.5, 10.5 | 0.3, 0.05 |
| external drives, switch (11.1) | 8.0, 16.0 | 1.3, 3.6 |
| external drives, parallel (1.6) | 7.5, 18.7 | 0, 0 |
| external drives, a paved level crossing in view (1.0; rg46 source pictures 21-38, rg48 21-26, by eye) | 20.7, 42.8 | 12.4, 43.7 |
| all external drives (17.4) | 8.6, 16.5 | 1.6, 4.7 |
| ride, parallel track beside (2.1) | 2.9, 14.2 | 0, 0 |
| ride, switch zones (0.5) | 8.1, 18.7 | 0, 0 |
| walks (camera stands, approach simulated; 7.8; not a fair measure) | 24.7, 30.6 | 0.3, 0.2 |

* By distance (DINOv2, external drives, seconds per minute at 30-60 / 60-100 / 100-150 / 150-200 / 200-300 m): plain 5.7 / 2.1 / 0 / 0 / 0,
  switch 5.9 / 5.1 / 2.5 / 0.6 / 0.7, parallel 11.7 / 3.1 / 0, crossing 12.8 / 17.8 / 6.2. Nothing false beyond 300 m: nothing at all is marked there.
* What the false tracks are (pictures looked at): switch blades, frogs, check rails, switch rods and the motor cover on the ride; in RailGoerl24's
  yards grass tufts in the ballast, the edge of the loco's own shadow (30-60 m), the edge of a paved crossing. Frogs / points / check rails /
  motor covers are not labelled apart on any recording, so they are counted together as 'switch'.
* Operating points at matched false rates (events per minute on external drives; ride): DINOv3 at Z 2.5: 2.2; 0.3. DINOv2 at Z 5: 2.5; 0.7.
  There DINOv3 marks more pictures of the box (14/22, 16/22 against 15/22, 11/22), bicycle rg13 (18/18, 5/23 against 4/18, 0), ladder (11/17
  against 7/17), lying persons (17/17, 11/23 and 17/17, 23/23 against 17/17, 5/23 and 17/17, 12/23); DINOv2 keeps the branch (18/18, 3/23), which
  DINOv3 never marks. DINOv3 at Z 2: 3.7; 1.1 with box 18/22, 22/22 (lasting 103 m), wheelchair 17/17, 9/23. DINOv2 at Z 4: 4.1; 1.9.
  (`out/step16/sweep_*.txt`; the two DINOv3 sweep runs were made before its foot constant was set, so their ranges are 6 % long.)
* The ellipse against the label box (the labels are by eye and sit on the track's centre): centre inside the box in 0.83 (branch), 0.85 / 1.0
  (gate v2 / v3), 0.51 / 0.61 (bicycle rg13), 0.52 / 0.25 (lying rg46), 0.39 / 0.62 (lying rg48), 1.0 (motor cover), 0.0 for box and ladder,
  which lie beside their label (in the picture the ellipse is on them); median IoU of the ellipse's bounding box with the label 0.04-0.38 (v2),
  0.05-0.42 (v3). The IoU is low because a region is made of third-of-a-metre patches and the labels are nominal sizes on the centre line.
* Both detectors see what lies flat or is compact and low; neither sees a standing person beyond about 115 m, the tripod, or an upright bicycle.

**16.3 Second stage: is a confirmed track a thing?** (DEV, leave one recording out: a source recording and its half-size copy leave together)
* Store (`dino16.py emb`, `store`; files `out/step16/store_v2.npz`, `store_v3.npz`): region-mean patch embeddings of external DEV regions with a
  class: things from the detector's tracks (every 3rd picture) and from the patches under the label boxes (every 5th picture; so that things the
  detector does not mark are in the store), false tracks as 'track furniture' (switch zones) or 'clear track' (elsewhere). 1,994 entries for
  DINOv2; for DINOv3 the tracks of both detectors, 2,302 entries. Never the ride, never HELD. In a run the played recording's own entries are left out.
* k-NN (k = 10, cosine, similarity-weighted votes): the share of the votes for any thing class = 'something is there'.
* AUC, things against the false tracks of drives, on the SAME regions (DINOv2's tracks; 395 thing pictures, 371 false):

| score | all | persons (205) | non-person objects (190) |
|---|---|---|---|
| k-NN 'a thing' share, DINOv3 features | **0.92** | 0.95 | 0.89 |
| k-NN 'a thing' share, DINOv2 features | 0.87 | 0.90 | 0.84 |
| CLIP's object score on the plain crop (what conf7 uses) | 0.70 | 0.85 | 0.53 |
| the track's mean Z | 0.70 | | |
| pictures seen | 0.81 | | |

* Things the k-NN calls clear / furniture (DINOv2 | DINOv3 features): bicycle 3 % | 3 %, box 15 % | 4 %, branch 67 % | 5 %, ladder 15 % | 4 %, person 2 % | 4 %,
  wheelchair 20 % | 0 %. False tracks it calls clear / furniture: DINOv2 73 % in switch zones, 95 % elsewhere.
* Evidence term (`dino16.py llr`; a logistic fit with equal class weights, so its output is a log-likelihood ratio; a number whose weight comes
  out negative is left out; capped at +-2.5):
  * DINOv2: 0.17 x mean Z (capped 15) + 1.47 x ln(pictures seen, capped 100) + 4.75 x k-NN share - 8.60; leave-one-recording-out AUC 0.92
    (0.81 without the k-NN share); 395 / 371 pictures.
  * DINOv3 (its own tracks: 183 thing pictures, 123 false): 0.03 x ln(pictures seen) + 5.19 x k-NN share - 3.01; AUC 0.87 (k-NN alone 0.91; Z's
    weight came out negative and is left out: with so few false tracks Z carries nothing more).
  * A row's confidence = the solution's prior (-2.0 log-odds) + this term. CLIP's plain-crop term is NOT added to the new rows: on these regions
    it does not separate non-person things from clear track (0.53).

**16.4 Names for a confirmed track** (DEV, DINOv2's tracks, every 3rd picture; right class, % of track-pictures; k-NN leave-one-recording-out;
`out/step16/names_table.txt`, `knn_v2.txt`, `knn_v3.txt`, `dinotxt_table.txt`)

| namer | persons 20-40 / 40-80 / 80+ px per m (n 92 / 78 / 32) | non-person objects 20-40 / 40-80 / 80+ (n 72 / 66 / 44) | false tracks given a thing name: switch zones (232), elsewhere (406) | ride: false tracks in switch zones (14), elsewhere (41), motor cover (2) |
|---|---|---|---|---|
| CLIP, plain crop (track mean, tau 0.5) | 43 / 68 / 62 | 4 / 21 / 41 | 11 %, 22 % | 86 %, 56 %, 100 % ('barrier') |
| CLIP, ring from the DINO region | 55 / 71 / 62 | 4 / 11 / 36 | 9 %, 28 % | 93 %, 56 %, 100 % |
| CLIP, ring from the label box (upper bound) | 71 / 70 / 64 | 0 / 9 / 37 | - | - |
| dino.txt, whole crop (class token + patch average) | 58 / 87 / 72 | 17 / 38 / 52 | 13 %, 27 % | 0 %, 0 %, 0 % ('gravel between rails') |
| dino.txt, patches inside the ring | 41 / 77 / 69 | 18 / 48 / 64 | 10 %, 5 % | 0 %, 0 %, 0 % |
| k-NN, DINOv2 region mean | 64 / 82 / 75 | 0 / 14 / 18 | 27 %, 5 % | 43 %, 61 %, 100 % |
| k-NN, DINOv3 region mean | 99 / 92 / 88 | 22 / 24 / 27 | 34 %, 3 % | 29 %, 63 %, 50 % |

* The ring fitted to the DINO region does not repeat the offline gain of 8.2 (72 / 76 / 95 / 94 / 92 %): persons +12 points at 20-40 px per
  metre, nothing at 40+, objects 10 points WORSE at 40-80. Even the ring from the label box gives no gain for objects here. The offline gain sat at
  8-20 px per metre, where this detector confirms almost nothing (3 person pictures), and for the objects on label-box crops that hold the thing
  in the middle; a track's crop is cut around the region's foot.
* Per class, CLIP plain | CLIP ring | dino.txt crop | dino.txt region | k-NN v2 | k-NN v3: bicycle (63) 37 | 25 | 56 | 65 | 27 | 79; box (46) 2 | 2 | 0 | 0 | 0 | 0;
  branch (39) 0 | 0 | 0 | 10 | 0 | 0; ladder (26) 0 | 0 | 35 | 81 | 0 | 0; gate (6) 17 | 0 | 100 | 50 | 0 | 0; wheelchair (10) 100 | 90 | 100 | 40 | 0 | 0;
  person (205) 55 | 61 | 70 | 59 | 72 | 95.
* k-NN on the non-person objects is bounded by the data, not by the features: box, ladder, branch, gate and wheelchair each exist in ONE
  recording, so with that recording left out their class is not in the store (0 % by construction; they are still called 'a thing', 16.3). The
  bicycle is in two recordings: 27 % / 79 % on tracks, 59 % / 72 % on label boxes (DINOv2 / DINOv3). Persons on label boxes 92 % / 98 %.
  One prototype per class is worse than k-NN everywhere (persons 9-66 %). Region mean + class token: persons +3-8 points with DINOv2, the
  ride's switch regions then come out 'person' / 'ladder' (79 % thing names): not used.
* False names: on the ride CLIP calls 86-100 % of the switch regions and the motor cover 'barrier'; dino.txt calls none of them a thing; the
  k-NN calls 29-63 % a thing (the ride's furniture is not like RailGoerl24's, and 23 of the 41 'elsewhere' regions lie on the standing workers
  at a wrong range, where 'person' is right).
* The ride at its labelled places (plain crops at the truth every 5th picture; what a far crop would show), right class, CLIP at tau 0.5 |
  CLIP's best prompt | dino.txt crop | dino.txt region: workers at 35-150 m 0 | 0 | 12-20 | 88-100 %; 150-385 m 0 | 3 | 0 | 35-62 %; 385-500 m 0 | 20-29 |
  0-7 | 21-40 %; 500-700 m 0 | 46 | 0-8 | 4-8 %; 700-950 m 0 | 21-66 | 3 | 0 %. Tripod: only dino.txt's crop names it, 65 % at 35-150 m, 9 % at 150-385 m,
  never beyond. A thing name on the motor cover / the two switch echoes: CLIP's best prompt 43-100 % at every range (so its 21-66 % 'person' on
  the far workers is not a sign of a person), dino.txt crop 0-17 %, dino.txt region 0-36 % near, 66-88 % at 150-385 m, 0-29 % beyond. No namer
  separates a worker from a switch echo beyond 385 m on a plain crop.
* dino.txt = 'DINOv2 Meets Text' (arXiv 2412.16334), ViT-L/14 with registers + text tower, 868 M parameters, 33.8 ms per 224 px crop on the
  T4 (fp16, batch 1; p95 42.5): too heavy for every picture's strip, possible on the crops of candidates only (1-2 crops every third picture),
  as a parallel branch. Its patch-level text map (best class prompt minus best background prompt per patch) lights up on the bicycle, the
  wheelchair, the lying person and the gate and stays dark on the ride's switch blades and motor cover (`step16_dinotxt.jpg`); as a detector it
  was only looked at, not measured.

**16.5 Step 15's zoomed-tile pieces as a second source** (offline, read-only from the zoom agent's store; DEV; `out/step16/tiles_dev.txt`)
* Its confirmed any-object pieces of the tiles: 4,643 candidate pictures; at a labelled thing or person 831 person, 113 bicycle, 10 gate, 3
  wheelchair, 1 ladder pictures put through the second stage (every 3rd; ring = the piece's box; k-NN on the strip patches under the box).
* On the true candidates: k-NN says 'a thing' 100 %, CLIP's object score is positive 96-100 % (gate 80 %); right name: k-NN person 99 %, bicycle
  63 %; CLIP with the ring person 56 %, bicycle 45 %.
* False candidates per minute before -> left when the event's mean k-NN share is at least 0.5 -> left when CLIP's object score is positive too:
  plain 5.6 -> 5.6 -> 5.6; switch 6.4 -> 6.3 -> 5.9; parallel 5.0 -> 5.0 -> 5.0. The second stage removes almost nothing, because these are things:
  of the 106 false events on drives the segmenter labels 50 Person, 18 Car, 7 Wheeled Slow, 6 Bicyclist, 5 Bicycle, 4 Truck; median range 255 m.
  People and vehicles far along or beside the line that are not in the truth.
* The simplest 'on our track' test (the piece's foot within half a band + margin of the previous picture's axis): margin 0.4 m: 5.95 -> 3.76
  events per minute (6.4 -> 4.4 s) keeping 99 % of the bicycle pictures, 93 % of the person pictures, 94 % gate; margin 0: 2.08 per minute keeping
  82 / 85 / 36 %. If the previous mask must also SHOW our track at that row (not only carry the axis on): 1.23 per minute at 0.4 m, but only 10 %
  of the bicycle pictures and 61 % of the person pictures are left: the tiles' gain lies exactly where the whole-frame mask no longer shows the track.
* Not done: the tiles inside the system, the tiles on the ride and on HELD.

**16.6 In the system** (`variants/v29_s16.py` = core v29_s9og + the branch with DINOv3; `v29_s16v2.py` = with DINOv2; `quickx.py` rows read by `dino16.py system`)
* The branch: every confirmed track with no core row within max(5 m, 15 %) is a new row 'unknown obstacle', sources 'camera', confidence = prior +
  the evidence term of 16.3; a core person row at the place is left alone; a core row of a thing at the place gets the evidence term added when
  it is positive (never lowered) and takes the ring's name only if the core had none; CLIP names a new row from the crop with the ring (track
  mean, tau 0.5), else it stays 'unknown obstacle'. The detector reads the picture, the calibration and the previous picture's rail mask only.
* Chosen form. First wired form (CLIP's plain-crop term added to the new rows, core rows not touched), DINOv2, all 42 DEV packages: bicycle rg13
  58 -> 65 m and lying person rg48 85 -> 98 m without radar, nothing else; false-alarm seconds on drives 0.61 -> 1.02 per minute. The same form
  with DINOv3 on the real-pixel drives: bicycle 58 -> 69, lying rg48 85 -> 88, box unchanged. CLIP's plain term was then dropped for the new rows
  (16.3: 0.53 for non-person things) and the evidence is added to a core thing row at the same place. This was decided on DEV; HELD was read
  once, after it.
* External DEV (42 packages: 21 with the simulated radar, 21 without; 11.5 min switch, 3.8 plain, 1.6 parallel, 1.0 crossing, 7.8 walks), both
  versions read at 0.44, the core's threshold at the ride's fixed false-alarm point. Lasting detection (first alarm) m, core -> v29_s16:

| thing | pixels, radar | core v29_s9og | v29_s16 (DINOv3) | v29_s16v2 (DINOv2; things and clear drives only, 30 packages) |
|---|---|---|---|---|
| box rg11 | real, both | 46 (58) | **51 (103)**, alarmed in 16-25 % of its pictures (5 %) | 46 (58) |
| box rg11 | simulated, radar / none | 100 (399) / 100 (100) | 110 (399) / 110 (110) | 100 (399) / 100 (217) |
| bicycle rg13 (lying) | real, none | 58 (58) | 69 (69) | 62 (62) |
| bicycle rg13 | simulated, radar / none | 70 (314) / 70 (70) | 90 (314) / 97 (97) | 87 (314) / 113 (164) |
| lying person rg46 | real, none | 45 (45) | 56 (78) | 52 (52) |
| lying person rg48 | real, radar / none | 85 (403) / 85 (85) | 88 (403) / 88 (88) | 86 (403) / 85 (85) |
| lying person rg48 | simulated, radar / none | 83 (602) / 83 (102) | 102 (602) / 83 (160) | 112 (602) / 85 (227) |
| gate rg57a | real, radar | 118 (641) | 118 (641) | 123 (641) |
| branch rg11 | simulated, none | never | never | never lasting (first alarm 104) |
| ladder rg14, wheelchair and bicycle rg12, branch real | | 63; 56; 57; never | unchanged | unchanged |
| walking and standing persons (6 sequences x 2) | | 235-554 with radar, 105-148 or never without | unchanged in every sequence | not run |

* Classification (lasting, m): lying person rg48 without radar 66 -> 76 (v29_s16) / 85 (v29_s16v2); bicycle rg13 real without radar 58 -> 65 / 62;
  everything else unchanged. One wrong name on a real thing: the simulated rg13 bicycle is called 'wheelchair' in 12-16 of its alarm pictures (v29_s16).
* Nothing lost within 200 m: 0 of 46 things and persons for the core and for v29_s16; 0 of 34 for v29_s16v2.
* False-alarm seconds per minute at 0.44, core -> v29_s16 -> v29_s16v2 (nothing nearer than a downscaled picture's lower edge counted): switch
  zones 0.92 -> 1.70 -> 1.91 (2.09 without radar); plain 0.05 -> 0.05 -> 0.05; parallel 0 -> 0 -> 0; level crossing in view 0 -> 0 -> 0; all drives
  0.61 -> 1.11 -> 1.25 (1.36); walks 0 / 0.77 (with / without radar) -> 0.21 / 0.98 -> not run. All of the increase is rows of the branch at switches.
* At MATCHED false-alarm seconds (v29_s16 read at 0.60, where its drives figure is the core's 0.61): the new rows no longer alarm (their
  confidence ends at 0.55-0.59, for things and switch parts alike, because the k-NN share is 1.0 for both) and only the fused core row is left:
  box rg11 real 46 -> 51 m. At 0.70 (0.11 s per minute for both): box never -> 51 m, ladder never -> 42 m, wheelchair 52 -> 56 m without radar.
* The ride (every picture, `explain11.py`; workers classified 'person', near / far, at 0.5 x / 1 x / 2 x the fixed false-alarm seconds):

| version | near | far | thresholds | false alarms at 0.30: events, s per min | wrong 'person' per min | rows of the branch |
|---|---|---|---|---|---|---|
| core v29_s9og | 393 / 444 / 444 | 344 / 409 / 422 | 0.79 / 0.44 / 0.35 | 1.93, 1.23 | 3.47 | - |
| v29_s16 (DINOv3) | 393 / 444 / 444 | 344 / 409 / 422 | 0.79 / 0.44 / 0.35 | 1.93, 1.23 | 3.47 | none in 778 pictures |
| v29_s16v2 (DINOv2) | 393 / 444 / 444 | 344 / **395 / 395** | 0.79 / 0.63 / 0.63 | 2.31, **5.40** | 3.47 | 199 (127 named 'barrier'); one alarm event on the blades of the crossover, 62 pictures from 161 m, up to 0.62 |
| v29_s16v2 in the first wired form | 393 / 444 / 444 | 344 / 409 / 422 | 0.79 / 0.44 / 0.38 | 2.31, 1.39 | 3.47 | 199; the same event, 6 pictures at 0.30-0.37 |

  Over the scored segments only: core and v29_s16 393 / 444 / 444, 344 / 409 / 427 at 0.79 / 0.44 / 0.32, false alarms 2.00, 0.70; v29_s16v2 344 / 395 / 395 at
  0.79 / 0.60 / 0.58, false alarms 2.50, 3.99. The motor cover: DINOv3 never marks it; DINOv2 marks it in 4 pictures from 36 m, the core's own
  hole row is already there. The tripod and the workers get no row from either detector.
* So: with DINOv3 the workers' headline and the ride's false alarms are exactly the core's (the branch is silent there); with DINOv2 the
  ride gets worse (far worker -14 m at 1 x, false-alarm seconds 1.23 -> 5.40) and that row is dropped.

**16.7 HELD, read once for the chosen form** (v29_s16 against the core at 0.44; 16 sequences: walks 02a, 15, 37 and the standing clip 34 as far copies,
the lying person of drive 43 real and half size, each with the simulated radar and without; clear drive 47; `out/step16/sys_held.txt`)
* Walking and standing persons: identical to the core in all 12 sequences (detection 201-656 m with radar; 104-302 m or never without).
* Lying person rg43, lasting detection (first alarm) m, core -> v29_s16: real pixels with radar 58 (316) -> 58 (316), without radar 58 (58) ->
  **80 (80)**; half size with radar 57 (57) -> **112 (112)**, without radar 57 (57) -> 57 (140). Classified 'person' (lasting): real 56 -> 56 m (first name 56 -> 80 m without radar),
  half size with radar 57 -> 69 m.
* False-alarm seconds per minute: drives 3.56 -> 3.56 (plain 2.70, switch zones 5.06: the core's own rows; none from the branch); walks 0 -> 0.63
  with radar, 1.02 -> 1.65 without (rows of the branch). Nothing lost within 200 m (0 of 16 for both).
* The detector alone on HELD (16.2's table, `held_table_v2.txt`, `held_table_v3.txt`): lying person rg43 from 103 m (DINOv2) / 80 m (DINOv3), half
  size 193 / 140 m; walking persons 110 and 62 m (DINOv2), never (DINOv3). False tracks on the two drives (3.5 min; the paved crossing of rg43 is
  in view and counted as plain): DINOv2 6.3 events per minute, DINOv3 4.3 (DEV: 8.6 and 1.6), so DINOv3's low false rate on DEV does not hold
  in full on HELD. Range of a track against the label: +4.7 % (DINOv2), +1.6 % (DINOv3): the foot constants set on DEV carry over within a patch row.
* Names on HELD tracks (persons only; 40-80 / 80+ px per metre, n 42 / 24): CLIP plain 76 / 92 %, CLIP ring 76 / 96 %, dino.txt crop 86 / 100 %,
  dino.txt ring patches 90 / 96 %, k-NN DINOv2 93 / 92 %, k-NN DINOv3 100 / 100 %; false tracks given a thing name: CLIP 25-27 %, dino.txt crop
  41 % ('a person': the walker is in the crop), ring patches 6 %, k-NN 1 %.

**Transfer verdict (the format of `runs/harness/TRANSFER.md`)**

| part | ride | external DEV | external HELD | verdict |
|---|---|---|---|---|
| DINOv3 strip detector as a branch, k-NN evidence, fused with a core thing row (v29_s16) | 0 / 0 against the core (444 / 409 at 1 x); no row of the branch, no new false alarm | flat and low things alarmed earlier at the core's threshold: box 46 (58) -> 51 (103) m, lying bicycle 58 -> 69, lying person 45 -> 56 and 85 -> 88, half-size copies +10-58 m; persons unchanged; false-alarm seconds at switches 0.92 -> 1.70 per min, elsewhere unchanged; at matched false-alarm seconds only box 46 -> 51 m | lying person 58 -> 80 m without radar, half size 57 -> 112 m; persons unchanged; drives' false alarms unchanged, walks +0.63 s per min | **transfers as a candidate source for things lying on the track** (same sign on DEV and HELD, nothing lost, the ride untouched); **not yet as an alarm source**: at switches its rows are not ranked below real things |
| the same with DINOv2 (v29_s16v2) | **worse**: far worker 409 -> 395 m at 1 x, false-alarm seconds 1.23 -> 5.40 per min (crossover blades) | box (half size) and bicycle earlier, false-alarm seconds at switches 0.92 -> 1.91-2.09 | not read | **dropped** |
| ring from the DINO region for CLIP's name | no row to name with DINOv3; with DINOv2 'barrier' on 127 switch rows | persons +12 points at 20-40 px per m, objects 0 to -10 | persons 0 to +4 | **does not transfer** from the offline label-box result (8.2) |
| k-NN 'a thing' share of the region's embedding as evidence | - | AUC 0.87 (DINOv2) / 0.92-0.94 (DINOv3) against 0.70 for CLIP's object score, leave one recording out | false tracks called a thing in 1 % | holds on DEV and HELD; the ride's furniture is called a thing in 29-63 % of its regions (other railway) |

**16.8 dino.txt as the 'is this a thing' evidence, with smoothing over the track** (the question for the next candidate; offline, on the strip detector's
tracks, every third picture = one sample per 0.6 s; `dinotxt16.py roll`, `out/step16/roll_DEV.txt`, `roll_HELD.txt`, `veto17.txt`)
* Log-odds 'any class prompt against any background prompt' with the model's own temperature. AUC, things against the false tracks of drives
  (390 / 371 pictures; non-person things alone; against false tracks in switch zones only):
  whole crop, this picture 0.740 (0.791; 0.727); rolling mean 1.2 / 1.8 / 3.0 s: 0.738 / 0.735 / 0.728; rolling mean of the upper envelope
  1.2 / 1.8 / 3.0 s: 0.741 / 0.738 / 0.732 (switch zones 0.736); sum so far 0.682. Patches inside the ring: 0.657, rolling 0.66, envelope 0.68.
  HELD (persons only, 69 / 43 pictures): 0.988 this picture, 0.99 rolling, 0.996 envelope.
* So smoothing does not lift it: the two groups overlap in every picture, not only in single ones (median +0.06 for things, -0.06 for false
  tracks). The k-NN share on the same pictures: 0.937 with DINOv3 features; k-NN and dino.txt together in a logistic fit, leave one recording
  out: 0.901. dino.txt adds nothing to the k-NN as evidence.
* As a veto ('the rolling mean says background -> hold the row below the alarm'): it would hold 76 % of the false track-pictures in switch
  zones, 73 % elsewhere and 91 % of the ride's switch regions and motor cover, but also 57 % of the box pictures, 69 % of the branch, 35 % of the
  persons (lying and walking), 23 % of the ladder, 16 % of the bicycle (gate and wheelchair 0 %). With the patches inside the ring: 90-100 % of
  the false ones and 100 % of the box, 92 % branch, 79 % persons.
* The ride's switch regions and motor cover lie above the things' median in 2 % of their pictures: on the ride dino.txt is quiet where CLIP says
  'barrier'. As a NAMER it is the best of the three for non-person things (16.4).
* NOT built: the candidate rows v29_s17 (dino.txt as namer and evidence for every candidate row) and v29_s17m (crop + dino.txt + rolling mean
  only), their ride / DEV / HELD tables, the latency graph with dino.txt, the live run and the two pictures asked for. What the numbers above
  say they would do: name ladder, gate, bicycle, wheelchair and lying persons better than CLIP; keep the ride's switch parts quiet; lose the box
  and the branch if a background answer may hold a row; not separate a far worker from a switch echo (16.4: under 10 % 'person' beyond 500 m on
  plain crops; enlarged far crops were not tried).

**16.9 Prepared artefacts, models and licences** (what a run loads beside the solution's own)
* `out/step16/store_v2.npz` (1,994 entries), `store_v3.npz` (2,302): region-mean embeddings (384 numbers, float16), class index and source
  recording; from the external DEV far packages (RailGoerl24 recordings 05a, 05c, 11, 12, 13, 14, 46, 48, 54, 55, 57a, 60, s29: own pixels and
  half-size copies), made by `dino16.py feat`, `table`, `emb`, `store`. No ride picture, no HELD picture.
* `out/step16/llr_dino16.json`, `llr_dino16_v3.json`: the evidence fits of 16.3 (three weights and an offset each), same data, `dino16.py llr`.
* Constants set on DEV and marked so in the code: Z >= 3, 6 of 8 pictures, mean of 5, the foot constants 0.75 / 1.2. Reasoned, not tuned: a
  third of a metre per patch, 2 patches, 1.7 m clearance, the place tolerance max(3 m, 15 %) = one patch row.
* Models: DINOv2 ViT-S/14 `facebook/dinov2-small` (Apache-2.0, 88 MB). DINOv3 ViT-S/16 `facebook/dinov3-vits16-pretrain-lvd1689m` (83 MB;
  **DINOv3 License**, Meta, last updated 19 August 2025: gated, custom; use and redistribution only under that agreement, subject to trade
  controls, not for ITAR-covered activities or military / warfare, nuclear, espionage or weapons uses), copied from the user's other project
  on the server into the step's own folder and loaded by path. dino.txt: official torch.hub entry `dinov2_vitl14_reg4_dinotxt_tet1280d20h24l` of
  facebookresearch/dinov2 (code and weights Apache-2.0; backbone 1.13 GB, vision head 101 MB, text encoder 2.0 GB; its BPE vocabulary has its own
  licence file). The DINOv3 dino.txt is given out only through Meta's e-mailed download links (not on Hugging Face): not fetched. Talk2DINO
  (lorebianchi98/Talk2DINO, Apache-2.0, needs the authors' model code): held, not run.

**16.10 How to rebuild, and what lies where on the GPU server** (folder `~/harness_dino`; read-only for others; no address or key is written here)
* Environment: `. ~/harness_dino/env.sh` (it sources step 11's `~/harness_sw/env.sh` and sets `HARNESS_DATA=~/harness_dino/data`, `SW_CACHE=~/harness_dino/nn`,
  `SW_CACHE_RO=~/harness_sw/nn`, `X11_OUT=~/harness_dino/x11`, `D16=~/harness_dino/out`, python `$PY`, and changes into `~/harness_dino/repo/eval/harness`).
  To reuse the stores read-only from another folder: keep `HARNESS_DATA=~/harness_dino/data`, set `SW_CACHE=<own folder>` and
  `SW_CACHE_RO=~/harness_dino/nn`, `X11_OUT=<own folder>`; for dino.txt add `TORCH_HOME=~/harness_dino/dinotxt PYTHONPATH=~/harness_dino/pylib`; for
  DINOv3 `D16_V3=~/harness_dino/dinov3_vits16` (the default).
* `~/harness_dino/data`: `packages/` (the far packages of 11.5 with their paths pointing into this folder, the ride, and the lists of the real set
  for the ride metric), `simx/` (their pictures, 5 GB), `masks/own/` (whole-frame masks of all of them and of the ride).
* `~/harness_dino/out` (DINOv2) and `~/harness_dino/out_v3` (DINOv3): `a_<package>.npz` anomaly maps and the axis used, `tr_<package>.json` tracks,
  `emb_<model>_<split>.npz` region embeddings, `names_*.json`, `dinotxt_*.json`, `tiles_DEV.json`. `~/harness_dino/nn`: far-crop and CLIP memo.
  `~/harness_dino/x11`: ride runs (`<variant>.json`) and `x/<variant>/<package>.json` rows of the quickx runs; `old/` = superseded forms.
* Weights left in place: `~/harness_dino/dinov3_vits16` (DINOv3 ViT-S/16, a copy), `~/harness_dino/dinotxt` (torch.hub folder of dino.txt, 3.3 GB),
  `~/harness_dino/pylib` (ftfy for its tokenizer). DINOv2-small and CLIP come from the shared `~/harness/hf`.
* Rebuild the k-NN store and the evidence fit (GPU for `feat` and `emb`, about 15 minutes in all; DEV = the 21 DEV far packages, list in `~/harness_dino/dev.txt`):
```
. ~/harness_dino/env.sh
$PY dino16.py feat $D16 $(cat ~/harness_dino/dev.txt)                 # DINOv2 maps; D16_MODEL=v3 ... ~/harness_dino/out_v3 for DINOv3
$PY dino16.py table $D16                                               # tracks -> tr_*.json (D16_MODEL=v3 ... out_v3)
$PY dino16.py emb $D16                                                 # DINOv2 embeddings of DINOv2's tracks and of the label boxes
$PY dino16.py store $D16 out/step16/store_v2.npz; $PY dino16.py llr $D16 out/step16/llr_dino16.json
D16_MODEL=v3 $PY dino16.py emb ~/harness_dino/out_v3; D16_MODEL=v3 $PY dino16.py emb $D16      # DINOv3 embeddings of both detectors' tracks
$PY dino16.py store $D16 out/step16/store_v3.npz model=v3 from=$HOME/harness_dino/out_v3,$HOME/harness_dino/out
D16_MODEL=v3 $PY dino16.py llr ~/harness_dino/out_v3 out/step16/llr_dino16_v3.json model=v3 store=out/step16/store_v3.npz
```
* **What the store holds: external data only.** `dino16.py store` keeps an entry only if its source is not the ride (`r['src'] != 'ride'`), and it is
  called with the DEV split, so both committed stores hold regions of RailGoerl24 DEV recordings (own pixels and half-size copies) and nothing
  of the ride or of HELD. That holds today for `store_v2.npz` and `store_v3.npz`. The evidence fits use the same DEV packages. The ride's
  regions are embedded too (`emb_*_DEV.npz` contains them, for the ride tables), but they are never written into a store. In a run the entries
  of the recording being played are left out as well (`Store(leave=...)`).

**16.11 Time on the T4 and the dependency graph** (`dino16.py timing`; median / p95 ms per picture)
* Measured alone on the T4 during the `feat` passes: strip warp 0.8-1.2 ms; DINO + continuity DINOv2 9.1 / 9.3 ms, DINOv3 13.0-14.2 / 13.4-16.9 ms.
* Measured per stage while one other job of mine used the GPU and all four cores (so these are upper figures, NOT a free T4): axis from the
  previous picture's mask 18-31 / 20-37 ms (a Python loop over the rows, on the CPU; it uses the previous mask, so it can run before the picture
  arrives); strip warp 1.0-1.4; DINO + continuity 10.5 / 11.1 (DINOv2), 19 / 22 (DINOv3); level, regions, tracks 5-6 / 6-7; ellipse + k-NN 0-1.4 / 4;
  CLIP on the two crops of a named track 0 / 3-13 (0.5-2 crops per picture at p95); whole branch 35 / 50 (DINOv2), 47-57 / 54-66 (DINOv3).
  dino.txt: 22-34 ms per 224 px crop (batch 1, fp16; p95 37-43), 868 M parameters.
* Graph: [previous picture's rail mask -> axis] and [this picture + calibration] -> strip -> DINO -> anomaly -> level / regions / tracks -> rows;
  per confirmed track: region -> k-NN share (same features, no further network) and ellipse -> two crops -> CLIP (or dino.txt) -> name.
  The branch needs nothing of this picture's segmenter pass, radar or holes, so it runs beside the segmenter (the core's 190 ms); only the
  merge with the core's rows (which row is at the track's place) waits for the core. Not measured: the branch inside a live inject.py run.

**16.12 Not run or not finished in step 16**
* A live inject.py run with the branch; the robustness suite; a larger DINOv3 backbone; the tiles inside the system; the patch-level text map
  of dino.txt as a detector; the 'memory' column of rect8 with the new level; a second, finer strip scale for the far part (nothing is confirmed
  beyond 300 m); the ablation of the first wired form with DINOv3 on all packages (real-pixel drives only); DINOv2's final form on the person
  packages and on HELD; frogs / points / check rails / motor covers counted apart (not labelled); evaluate.py (never read or run).
* Known weak points: the labels of the RailGoerl24 things are by eye on the track centre (ellipse IoU and the foot constants rest on them); the
  'on the thing' gate of the detector table is 15 % of the range, the system rows use the assignment's max(5 m, 3 %); the k-NN store has one
  recording per object class, so its class names for things are untested outside that recording; DINOv3's false tracks rise on HELD drives.

# Step 17 (2026-12-13, branch exp/dino-detector; HALF DONE): dino.txt as the namer in the system

Decided after 16.8: dino.txt may not hold a row and is not an evidence term; it only gives the class WORD. Rows: `variants/v29_s17n.py` = the core
v29_s9og with dino.txt naming every non-person row in place of CLIP's word (`variants/dinotxt17.py`: plain crop, mean of the last 6 pictures' text
scores per row; a class if the log-odds things against backgrounds are positive and the best prompt is a class; a background answer gives the word
'infrastructure' to a camera row and 'unknown obstacle' to a radar row; confidence and alarm untouched); `variants/v29_s17k.py` = the same on
v29_s16 (the DINOv3 strip candidates with the k-NN evidence; their rows are named from the patches inside the ring). Run with
`TORCH_HOME=~/harness_dino/dinotxt PYTHONPATH=~/harness_dino/pylib`.

**17.1 Ride** (every picture; `out/step16/ride_names17.txt`)
* Workers' headline, thresholds and false alarms are the core's for both rows: 393 / 444 / 444 and 344 / 409 / 422 at 0.79 / 0.44 / 0.35; false alarms
  1.93 events and 1.23 s per minute at 0.30. Wrong 'person' events 3.47 -> 3.86 per minute (one more; not looked at). v29_s17k's rows equal
  v29_s17n's in all 778 pictures (DINOv3 confirms nothing on the ride).
* Class words, core -> v29_s17n: the tripod's rows 'unknown obstacle' 738 -> 'tripod' 79 (all 79 are alarm rows), 'barrier' 17, 'pole' 1, unknown 640;
  the motor cover's 2 'barrier' alarm rows and 7 'infrastructure' rows -> 9 'infrastructure' (the 2 still alarm: the word changes, not the alarm);
  the turnout echo at 933 m: 'barrier' 42 -> 39 rows (dino.txt's own answer on that crop; below the alarm in both); the echo at 1091 m: 'unknown
  obstacle' 79 -> 79; the workers' radar rows before they are classified: unknown 240 / 293 -> 240 / 291 (+ 'gate' 1, 'barrier' 1). Alarm rows named
  'barrier' on the whole ride: 2 -> 0.

**17.2 External DEV, with the simulated radar** (21 packages, threshold 0.44; `out/step16/sys17_radar.txt`; lasting classification m, core -> v29_s17n -> v29_s17k)
* Better: lying person rg48 66 -> 85 -> 88 (half size 71 -> 83 -> 102); lying person rg46 half size 72 -> 79 -> 79; gate rg57a never -> 118 -> 118 ('gate' in
  46 alarm pictures); bicycle rg13 half size 70 -> 70 -> 90; the 'wheelchair' picture on the rg12 bicycle is gone.
* Worse: **box rg11 46 -> never -> never** (CLIP's 5 'box' pictures become 'unknown obstacle'; on the half-size box 69 -> never, with 18 alarm
  pictures called 'infrastructure'); ladder rg14 is called 'gate' in 9 (real) and 21 (half size) alarm pictures where CLIP said 'unknown obstacle'
  (never right in any version); walking person rg60 488 -> 481 (one picture).
* Unchanged: the other five walking / standing persons, wheelchair 56, bicycle rg12 57, bicycle rg13 real 58, branch never.
* Detection and false alarms: v29_s17n = the core (0.61 s per minute on drives); v29_s17k = v29_s16 (box 46 (58) -> 51 (103) m etc.; 1.11 s per minute, all
  of the difference at switches). Nothing lost within 200 m (0 of 23 in the three versions).

**17.3 The name in two steps** (the coordinator's refinement; OFFLINE on the strip detector's tracks, not in the system; `dinotxt16.py two`, `out/step16/two_DEV.txt`)
Step 1 'a thing or not' = the k-NN share (DINOv3 features, own recording left out) >= 0.5; step 2a a thing: dino.txt among the 14 thing prompts only
(patches inside the ring); step 2b not a thing: dino.txt among infrastructure names only (rail switch points, switch blade, switch frog, switch
motor, point machine, check rail, level crossing paving, clear railway track) -> 'infrastructure: <name>'.

| region (track-pictures) | one softmax, ring patches / whole crop | two steps |
|---|---|---|
| ladder at a switch (26) | 81 / 35 % right | **96 %** |
| lying / walking person (200) | 60 / 72 % | **92 %** |
| box at a switch (46) | 0 / 0 % | 15 % (else 'rock', 'ladder', 'person') |
| branch at a switch (39) | 10 / 0 % | 13 % (else 'ladder') |
| bicycle at a switch (63) | 65 / 56 % | 65 % |
| gate (6) | 50 / 100 % | 83 % |
| wheelchair (10; the region lies beside it) | 40 / 100 % | 40 % |
| false regions in switch zones (232): given a THING name | 10 / 13 % | **41 %** ('ladder' 57, 'wheelchair' 20; the rest 'infrastructure: clear railway track' 76, 'rail switch points' 51) |
| false regions elsewhere (406) | 5 / 27 % | 3 % ('infrastructure: clear railway track' 236, 'rail switch points' 126, 'a check rail' 24) |
| ride: false regions in switch zones (14) / elsewhere (41) | 0 / 0 % | 64 % / 71 % ('person' 7 and 27: most of these regions lie on the standing workers) |
| ride: motor cover (2) | 0 / 0 % | 1 'person', 1 'infrastructure: a check rail' |

* Two steps name the real things at switches better (the true 'rail switch points' answer no longer competes), but every false region the k-NN
  calls a thing then gets a thing name: 41 % at DEV switches against 10-13 %. The name is then only as good as step 1.
* The scene answer ('a railway switch' against 'a plain railway track', whole crop) says 'switch' for 98-100 % of the regions in switch zones,
  but also for 63-70 % on plain track and 100 % on the ride: as worded it is not a usable 'at a switch' flag.

* Without radar (things and clear drives only, 15 packages; `out/step16/sys17_n.txt`), lasting classification m, core -> v29_s17n -> v29_s17k: lying
  person rg48 66 -> 85 -> 85 (half size 71 -> 83 -> 83, first name 102 -> 102 -> 160), rg46 45 -> 45 -> 56 (half size 72 -> 79 -> 79); gate never -> 118 -> 118;
  bicycle rg13 58 -> 58 -> 69 (half size 70 -> 70 -> 97); box 46 -> never -> never (18-20 alarm pictures called 'infrastructure'); nothing lost within 200 m.
  The walking / standing persons without radar were not played for these two rows.

**17.4 Not done** (the time box ended): HELD for step 17, the two-step name inside the system, v29_s17m (crop + dino.txt only), enlarged far crops for dino.txt, the latency
with dino.txt in the loop (measured apart: 22-34 ms per 224 px crop on a shared T4, batch 1, fp16), the live inject.py run, the two step-17
pictures, the tiles inside the system. dino.txt in four processes beside the other networks filled the T4's memory once (one study run failed
and was repeated): its 868 M parameters need fp16 and one process.

# Step 39 (2026-12-13, branch exp/name-verify): 'name verify' - a track's name checked against dino.txt's patch-level map of that name

The idea (the user's): once a track has a name, ask dino.txt WHERE that name is in a crop around the track and check (a) location: a region whose foot
stands at the track's place, (b) shape / size: its height and width in metres at that range are plausible for the name, (c) count: how many
regions of the name are in the crop. Wanted for: the switch-2 echo sharing the workers' bodies beyond 450 m, the echo in front owning the bodies in
fog, a gate and a switch lever named 'person', the 'ghost' echo 50 m in front of a walker named 'person', a lying bicycle and a box named 'tripod'.
Code: `namemap.py` (crops and patch scores, GPU), `namemap_tables.py` + `namemap_report.py` (tables, picture), `variants/nmap39.py` + option `nmap`
of `variants/all30.py` (the switch), `variants/v39b.py` / `v39c.py`, `namemap_sys.py` (two row stores side by side). `evaluate.py` was not read or run.

**39.1 The map.** Per patch: cosine of the patch token (vision head output) with the patch-aligned half of the name's prompt minus the best cosine
with one of the 13 background / switch / crossing prompts (the prepared `out/step30/dtxt_text.npz`; nothing new is encoded), 3 x 3 patch mean.
'Any thing' = the best of the 14 thing prompts. Level: the 95th percentile of the map's maximum around the place over EXTERNAL pictures of places
with nothing on them (clear track of recordings 54 and 55, the empty switch echo of 54: 1,555 place-pictures), the tested place left out; the
ride never sets it. Region: inside a connected set above the level, each part above half of the set's own peak (the map of a clear body is above
the level in the whole crop). Located: the region's columns come within 0.6 m of the place and its foot within 1.5 patches + 2 picture rows of the
place's foot row. Shape: reasoned real sizes per name (`namemap_tables.SHAPE`), each bound widened by one patch. No clothing colour anywhere.
Crop forms: n28 = the namer's own crop (2.8 m across, 224 px; its patch tokens come out of the forward pass the namer makes anyway), w56 = 5.6 m at
224 px, h56 = 5.6 m at 448 px, x4 = the far crop's 4x enlargement (56 px of the picture) for places under 20 px per metre.
Data: 5,989 place-pictures = every 3rd picture of the ride (1,197) and of 13 external DEV packages, crops at the labelled places (objects, switch
echoes, the competing 'ghost' echoes of the ~g packages, the motor cover, places every 150 m of line in the two recordings with nothing on the
track); v36b's rows (eval30's store) are attached to each place. External pictures beyond about 510 m are downscaled (simx.py), and the far
walkers of the B packages are downscaled near pictures: sharper than real far pixels.

**39.2 Offline tables** (`runs/night2/v_namemap_tables.md` in the main folder; picture `runs/night2/v_namemap.jpg`; % of place-pictures; size bins in
px per metre: 12-20 = 233-388 m, 20-40 = 116-233 m, 40-80 = 58-116 m, 80+ = nearer than 58 m).

| question | result |
|---|---|
| wrong names (should fail) | a 'person' region located at the gate 0 % (185 pictures), at the switch lever of 11 0 % (42), clear track 0-2 %, empty switch echo of 54 0 %, yard switch echoes 0 %; 'tripod' confirmed on the lying bicycle, the box, the ladder, a lying person: 0 % |
| right names, compact things (n28, located and plausible size; foot range 2-5 % off) | wheelchair 100 / 75 / 100 % (20-40 / 40-80 / 80+), upright bicycle 89 / 75 / 80 %, lying bicycle 0 / 55 / 100 %, box 0 / 0 / 80 % (n 5), lying person located 26 / 95 / 90 % (shape plausible in 7 / 23 / 20 %: the region is the torso, shorter than a body), ladder located 5 / 36 / 0 %, branch 0 %, gate located 83-100 % from 20 px per m (its 4 m do not fit the 2.8 m crop: shape never plausible) |
| the real tripod as 'tripod' | 0 % confirmed at every size (a region at its place in 7-50 % of pictures from 8 px per m, never tripod-shaped; at 300 m the workers stand in the line of sight) |
| persons, external | one dark walker on plain track (05a): a clean body-shaped region, about 1.7 x 1.1 m, at every size; walkers confirmed 38-61 % (n28; 0 of 6 nearer than 58 m), 58-77 % (w56; 2 of 6); the two walkers of 60: the map stays dark on them; standing person of 29: 21-38 % (n28), 52-81 % (w56) |
| persons, the ride's two workers | no body region: the map is darker on them than around them at 300-600 m and lukewarm on the torso only inside about 60 m. Of the pictures in which v36b calls them 'person' the map confirms 1 % (near worker) and 16 % (far worker) with n28, 30 / 11 % with w56, 1 / 7 % with h56 |
| ownership: the echo in front | a 'person' region is located at the ride's switch-2 echo in 60 % of pictures at 233-388 m and 21 % at 388-582 m (x4: 80 / 76 %), at the motor cover in 43 % (233-388 m), at the ghost echo in 49 % (388-582 m) and 82 % (beyond 582 m), against 26-89 % at the workers and 56-74 % at the walkers themselves. The range read from the region's foot row is 6-15 % off for the workers (x4: 5-13 %; walkers 3-5 %): at 300-600 m as much as the 50 m between echo and body. At 58-233 m the ghost echo falls to 0 % (n28) |
| count (5.6 m crop, 'person' map) | near worker's crop: 2+ regions in 56 / 95 / 88 % (388-582 / 233-388 / 116-233 m) at 224 px, but one walker has 2+ in 31-72 %, clear track in 21 % at 116-233 m; 'a region at the near worker AND a separate one at the far worker': 28 / 41 / 15 % at 224 px, 0-3 % at 448 px. Not usable |
| from what range for persons; map against the crop-level name | crop-level dino.txt names the ride's workers 'person' in 0-3 % of pictures beyond 233 m (walkers 49-73 %). The x4 map has a region at the workers' place in 72-78 % at 233-582 m and 21-29 % beyond (clear track 2-3 %), but it is a diffuse glow around them, not their outline (located and person-shaped in 41-62 % at 233-582 m), and it is at the switch-2 echo in 76-80 % |
| fog copy of the ride (offline map on the fog pictures, not a system run) | beyond 388 m the map shows nothing (workers 0-5 %); at 233-388 m a 'person' region at the workers in 21-67 %, at the switch-2 echo in 35-68 % |
| fewer background prompts (diagnostic, `tables_bg.md`) | dropping 'track furniture' and the switch-part prompts changes no line by more than a few points |

Why the ride's workers stay dark (looked at: `runs/night2/v_namemap_workers.jpg`, the workers at 180 / 100 / 50 m): on their body patches the best prompt is 'track furniture' (30 %), 'tripod' (6-16 %) or
'rail switch points' at 233-582 m and 'person' in only 9-13 % of patches; at 58-233 m 'person' wins 29-48 % of the body patches. The 'person'
direction of the patch tokens is spread over the whole crop (it is not higher on a body than beside it; the contrast comes from the background
prompts falling on the body), so a body in front of a busy background (turnout, fence, trees) gives no outline.

**39.3 What that means for the three uses.** (i) 'a name is confirmed only if the map agrees': safe for thing names of compact things from about
20 px per metre; NOT for 'person' (it would take the class from the ride's workers in 70-99 % of their pictures and from external walkers in a
third to a half) and not for the real tripod. (ii) 'a body is credited to an echo only if a region of that name has its foot at the echo's
range': no separation where it is needed (beyond 233 m), in clear weather or fog. (iii) count: no separation. Built: (i) for thing names only.

**39.4 The switch** (`variants/all30.py`, option `nmap`, off by default; `variants/nmap39.py`). In the name step, for a vote that is a thing name other
than 'person', at 20 px per metre and larger (NM_MIN_S; X: 39.2), the patch scores of the namer's own crop are read: the vote counts only if the
name's map has a region at the track's foot point with a plausible height and width. Otherwise the vote goes to the thing name whose map does
agree there, if there is one; if there is none, `strict` (v39b) drops the vote (the row stays 'object', confidence unchanged) and `swap` (v39c) keeps
it. The person class, body ownership and the number of tracks are v36b's. Prepared file: `out/step39/namemap_levels.json` (per name, under / over
20 px per metre: the 95th percentile over the 1,555 external nothing-there place-pictures; recording 54 or 55 is left out when it is played).
`nmap` off: see 39.5; v39b's rows are identical to v36b's in the 18 packages in which no vote was dropped (5,990 pictures).

**39.5 In the system** (eval30 of branch exp/eval30 on the CPU server, ride + the 25 external DEV packages, 13.4 min with 7 processes; v36b = its
stored rows scored with the same script; `namemap_sys.py` for the rows side by side).

| | v36b | v39b (strict) | v39c (swap) |
|---|---|---|---|
| ride workers 'person' at 0.5 x / 1 x / 2 x, near; far | 452 / 452 / 452; 385 / 385 / 385 | the same | the same rows |
| ride: pictures with identical rows | | 740 of 778 (the 38 are the tripod's class) | 778 of 778 |
| ride tripod named 'tripod' | 38 pictures (99-92 m) | 0 (11 votes refused, no other name agreed) | 38 pictures (11 votes not confirmed, no other name agreed: kept) |
| ride switch echoes, motor cover, workers: classes, class changes, confidence | | identical (largest confidence difference 0.000) | identical |
| ride false alarm s per minute at 0.30 / at its 1 x threshold | 36.4 / 0.39 | 36.4 / 0.39 | 36.4 / 0.39 |
| box of 11 named 'tripod' (radar / no radar) | 21 / 41 pictures (inside 36 m) | 0 / 0; 'box' 0 / 20 pictures | 15 / 21 pictures; 'box' 0 / 20 pictures |
| lying bicycle of 13 named 'tripod' | 25 pictures (inside 43 m) | 0 (stays 'object') | 25 pictures (unchanged) |
| gate of 57a named 'gate' (radar / no radar) | 9 / 49 pictures | 0 / 0 | 9 / 49 pictures (kept) |
| gate of 57a named 'person' | 133 pictures | 133 | 133 |
| switch lever of 11 named 'person' | 70 pictures | 70 | 70 |
| ghost echo of 60 named 'person' | 136 pictures | 136 | 136 |
| wheelchair / upright bicycle of 12 rightly named (radar; no radar) | 52 + 78; 26 + 49 pictures | 52 + 77; 26 + 49 | identical rows |
| external objects rightly named, radar / no radar (eval30) | 4 of 9 / 5 of 9 | 3 of 9 / 4 of 9 (the gate) | 4 of 9 / 5 of 9 |
| external things with a wrong name at alarm level (eval30; it does not score rows nearer than 41 m, where most 'tripod' rows are) | 2 (bicycle 'tripod', gate 'person') | 1 (gate 'person') | 2 |
| external persons classified, radar / competing echo / no radar | 4/4 680 m; 2/2 630 m; 2/2 201 m | the same | the same |
| external objects detected, radar / no radar | 8/9 84 m; 5/9 41 m | the same | the same |
| eval30 findings | 1 blocker, 11 major, 12 minor | 1 blocker, 11 major, 12 minor | 1 blocker, 11 major, 12 minor (every scored line of the report equals v36b's) |

All other packages of v39b: every picture identical to v36b (05a, 60, 29, 54, 55, 46, 48, 14, 13 without radar).
v39c: the ride and the 12 packages in which v39b refused a vote or a thing name exists (11, 12, 13, 14, 46, 57a, each with and without radar)
were played first, the rest by its own eval30 run (7.0 min for the rest).
Option off: v36b replayed in this clone on recordings 11 and 13 with radar (the two with the 'tripod' rows): 337 of 337 pictures identical to
the stored v36b rows.

**39.6 Time and place in the pipeline.** One 224 px crop through the vision half (fp16, batch 1): 12.7 ms median on the quiet T4, 26-29 ms while
another job used it; 448 px: 44.5 ms quiet, 88-91 ms shared. The patch scores come out of the namer's own forward pass (`get_visual_class_and_patch_tokens`
returns both): measured side by side on the shared T4, 28.8 ms with the patch scores against 26.4 ms for the namer's call of today. Reading the map
for one name takes 0.12 ms on the CPU, searching the other names 0.7 ms. It sits in the name step of the track layer (candidates only: tracks with
camera evidence of their own, every 3rd picture, from 8 px per metre): 46 crops in 45 of the ride's 778 pictures, at most 2 per picture; over the
whole evaluation the map was read for 225 crops. The 5.6 m / 448 px form would be a second forward pass (44.5 ms) and is not used.

**39.7 Verdict.**
- Body ownership beyond 450 m (switch-2 echo), fog, ghost echo: the map does NOT help. It has no person region on the ride's workers, and where it
  has one (external walkers) the region is located at the echo in front as often as at the body beyond 233 m.
- Gate and switch lever named 'person': the map shows no person there (0 % of 185 + 42 pictures), but it shows none on the ride's real workers
  either, so it cannot be used as a veto on 'person' (it would cost the headline). Not built; both stay 'person' in v39b / v39c.
- 'tripod' on the lying bicycle and the box close up: helps in part. v39b (strict) removes all 87 pictures and names the box 'box' in 20; its cost is the
  real tripod's name (38 pictures) and the gate's name (58 pictures: a 4 m gate does not fit the 2.8 m crop). v39c (swap) costs nothing (ride
  778 of 778 pictures identical) and gains less: the box is 'tripod' in 36 instead of 62 pictures and 'box' in 20; the bicycle's 25 stay.
- Count: does not help.

**39.8 Not run / limits.** No HELD read. No live `inject.py` run and no latency measurement of v39b / v39c in the loop. The fog copy was read
offline only (the map on the fog pictures); no system run in fog (the switch does not touch persons or ownership, so the fog rows of the
person tracks would be v36b's). The 448 px and 4x forms were studied offline only. The shape bounds are reasoned, not fitted; the level's 95 % and
the 20 px per metre were read from the external tables of 39.2 (the same recordings the switch is then scored on: the yard of 11-14 and the
crossing of 57a hold every external non-person thing, one recording each). Labels: the far worker's lateral label is up to a metre off inside
100 m (he moves), so 'located at the label' is pessimistic for him there; the map itself is weak there too (same picture).
The x_rg12 wheelchair is partly unlabelled (eval30's note).

**39.9 Rebuild.** GPU: `NM_ROWS=<eval30 rows of v36b> NM_AXES=<dino16.py's a_<package>.npz folder> python namemap.py run OUT` (TORCH_HOME with the dino.txt
hub folder; 14 packages in about 12 min on the T4), `python namemap.py table OUT`, `python namemap.py picture OUT v_namemap.jpg`,
`python namemap.py levels OUT` (writes `out/step39/namemap_levels.json`), `NM_IMG_DIR=<fog frames> python namemap.py run OUT_FOG ride` and
`python namemap.py fog OUT OUT_FOG`, `python namemap.py bg OUT`. System: `python eval30.py v39b --jobs 7 --no-latency` (E30_HARNESS = this folder),
`python namemap_sys.py <rows of v36b> <rows of v39b>`. Kept here: `out/step39/` (tables, levels, eval30's reports of v36b, v39b and v39c, the two row
comparisons).
