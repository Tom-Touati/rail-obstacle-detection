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

# Step 15 (2026-12-12, branch exp/zoom-holes): zoomed tiles along our track, hole search and class-free pieces in the tiles

The user's hypothesis: things on the rails show as rail-mask holes only from 63-70 m (our-lens metres, 11.5) because the hole search reads the
whole-frame mask alone; with the segmenter run on zoomed crops along the far track they should show as holes from much farther.
Tool: `zoom15.py` (seg on the T4, scan / table / picture on CPU). Tables: `out/step15/`. Picture: `runs/harness/step15_zoom_holes.jpg`.
Not in the system; nothing of the solution changed. Never reads evaluate.py.

**15.0 The three starting facts, checked in the code.**
1. Right: the hole search (`railblob.BlobLayer.frame`, called from `perception.py`) gets the whole-frame labels and rail map only.
2. Right: the far crop (`crop25.FarCrop`) is cut only at confirmed radar tracks 200-700 m ahead (at most 4). No echo, no zoomed look; RailGoerl24 has no radar.
3. Half wrong. 40 px per metre is a 57 px gauge, yes. But the whole-frame pass is not downscaled (720 x 1280 goes in as 704 x 1280); what is
   coarse is the network's mask, 1/4 of the input (176 x 320, then bilinear). And 'Rail Track' is one filled band per track (1.70 m), never two
   rails, at any size. v29's rule also judges a row only where that band is at least 30 px wide (264 m) and asks for 0.10 m across and 3 rows.

**15.1 What was built.**
* Tiles: 3 per picture, zoom 2 x / 4 x / 8 x, each 384 x 384 after bilinear enlargement (source 192 / 96 / 48 px square), stacked along our
  track: rows 10-202, 6-102 and 0-48 below the horizon, centred on the track axis. Judged where the fitted band is 60-300 px wide in the tile
  (40-300 at 8 x): 2 x covers 53-264 m, 4 x 106-528 m, 8 x 211-1580 m of our lens; the band is 9-11 px wide in the picture at 700-900 m.
* Placement needs no radar and no mask of the same picture: the axis u = a + b d + c / d (offset, heading, curvature; d = rows below the horizon)
  is fitted to the clean band rows of the PREVIOUS picture's whole frame and tiles, the horizon is the previous pictures' (median of 5).
  So the tile pass can run beside the whole-frame pass.
* One rule for every view (the whole frame is zoom 1), sizes in metres:
  * band = the expected band moved by its two edges separately (start / end of a 'Rail Track' run near the expected edge; Huber fit with a ridge
    towards no correction). A tile without any rail keeps the expected band.
  * hole = connected not-rail pixels inside the band (outer 0.1 m left out), at least 0.3 m across and 0.3 m high at its foot row, and at
    least 6 x 4 px of the network's input; only below the top-most rows where half the band is seen. 'strict' hole = most of it is not a
    ground label either (the user's wording: not rail, not ground).
  * piece = connected pixels of any non-background label (the solution's BACKGROUND list; no class is named) whose foot stands inside the band
    or up to 0.4 m beside it; same sizes. Poles, signs and lights (labels 44-50) are left out as line-side furniture.
  * 'any' = strict hole or piece.
  * range = F / (foot row - horizon). External packages: nominal horizon. Ride: the row where the whole-frame band's width runs to zero + the
    solution's band-width constant (`band_width.json`).
  * confirmed = at the same place of the line (odometer + range) in 3 of the last 4 pictures. Rows nearer than 10 rows to the horizon are dropped.
* Scoring: 'on the thing' = within max(5 m, 10 %, 3 picture rows) of the labelled distance (a camera-only range cannot keep the assignment's 3 %;
  with the nominal horizon the foot rows of rg12 were 1-9 % off). 'appears' = first confirmed picture; 'lasting' = the headline's rule (90 % of
  all later pictures, no miss run over 1 s), down to 40 m. False = confirmed and farther than max(15 m, 20 %, 5 rows) from every labelled thing
  and person; an event ends after 1 s without it.
* Packages: the far packages of 11.5, rebuilt bit-identically on the GPU server (`simx.py build`; picture hashes and truth compared for
  x_rg12_B). '_A' = RailGoerl24's own pixels read as our lens (real), '_B' = the same recording shrunk to half size (SIMULATED, twice as far).
  Whole-frame masks: the stored ones of 11.5 where they existed, else made with the same pass. The radar is not used at all.

**15.2 How far the mask keeps a clean band** (rows with one rail run from edge to edge, both edges within 0.1 widths of the fit; all 19 DEV packages)

| view | 40-70 m | 70-100 | 100-150 | 150-200 | 200-300 | 300-450 | 450-700 | 700-1000 |
|---|---|---|---|---|---|---|---|---|
| whole frame | 77 % | 65 % | 45 % | 30 % | 22 % | 14 % | 7 % | 1 % |
| zoomed tiles | 13 % (not judged under 53 m) | 62 % | 53 % | 43 % | 34 % | 25 % | 16 % | 6 % |

The tiles keep a band about one distance band farther, not more. Looked at (`step15_zoom_holes.jpg` and tile sheets): in a yard the tile is
often painted 'Rail Track' from track to track (the ballast between the tracks included), and far 8 x tiles are often not painted rail at all.

**15.3 Detector table, DEV** (our-lens metres; appears / lasting; 'whole' = whole frame alone, '+ zoom' = whole frame and tiles together)

| thing | pixels | in view from | hole, any label: whole | + zoom | any (strict hole or piece): whole | + zoom |
|---|---|---|---|---|---|---|
| bicycle rg12 (upright against the rail) | real | 209 | 196 / 91 | 202 / 79 | 122 / 91 | **196 / 196** |
| bicycle rg12 | simulated | 420 | 195 / 115 | 253 / 195 | 103 / 103 | **234 / 227** |
| bicycle rg13 (lying flat) | real | 210 | 100 / 43 | 100 / 43 | 41 / 41 | 75 / 41 |
| bicycle rg13 | simulated | 421 | 195 / 66 | 245 / 82 | 72 / 72 | 89 / 89 |
| wheelchair rg12 | real | 126 | 116 / 66 | 117 / 66 | 97 / 49 | 97 / 61 |
| wheelchair rg12 | simulated | 254 | 159 / never | 231 / 159 | 102 / 64 | 231 / 71 |
| box rg11 | real | 209 | 47 / 47 | 47 / 47 | never | never |
| box rg11 | simulated | 419 | 58 / 58 | 88 / 83 | never | never |
| ladder rg14 | real | 228 | 217 / 52 | 219 / 52 | never | 216 / never |
| ladder rg14 | simulated | 457 | 433 / 72 | 453 / 73 | 58 / never | 63 / never |
| branch rg11 | real, simulated | 151, 303 | never; 186 / never | never; 245 / never | never | never |
| gate rg57a | real | 2036 | 203 / never | 280 / never | 447 / never | 548 / never |
| lying person rg46 | real | 386 | 90 / never | 135 / never | 319 / never | 374 / never |
| lying person rg46 | simulated | 773 | 103 / 82 | 266 / 82 | 591 / 63 | 691 / 72 |
| lying person rg48 | real | 489 | 66 / never | 105 / never | never | 442 / never |
| lying person rg48 | simulated | 979 | 93 / never | 167 / never | 762 / never | 766 / never |
| walking person rg05a | real | 447 | 242 / 242 | 433 / 330 | 318 / 242 | **435 / 328** |
| walking person rg05a | simulated | 898 | 439 / 255 | 890 / 577 | 532 / 252 | **725 / 725** |
| walking person rg60 | real | 504 | 210 / 177 | 492 / 215 | 483 / 483 | 500 / 500 |
| walking person rg60 | simulated | 898 | 420 / never | 871 / never | 847 / never | 864 / never |

Share of the pictures with a confirmed 'any' candidate on the thing, whole -> whole + zoom, per distance band: bicycle rg12 real 0.18 -> 1.00
at 100-150 m and 0.00 -> 0.79 at 150-200 m (simulated 0.07 -> 1.00, 0.00 -> 0.91, and 0.00 -> 0.30 at 200-300 m); bicycle rg13 real 0.06 -> 0.65
at 40-70 m and 0.00 -> 0.22 at 70-100 m, nothing beyond; wheelchair real 0.50 -> 0.72 at 40-70 m, 0.06 -> 0.06 at 70-100 m; box and branch 0
everywhere; ladder real 0 -> 0.24 at 200-300 m only. The far first sights of the lying persons, the gate and the ladder are short stretches
(shares 0.03-0.34) and were not checked picture by picture: a helper standing at the same distance would give the same row.

False confirmed candidates per minute of each kind of track, all distances, events (seconds), DEV, 22.8 minutes:

| detector | plain (7.0 min) | switch (11.5) | parallel (4.2) | labelled as a body, any zone (22.8) |
|---|---|---|---|---|
| hole, any label: whole | 14.8 (22.5 s) | 18.9 (30.3 s) | 6.0 (7.3 s) | 0.3 (0.1 s) |
| hole, any label: whole + zoom | 40.0 (46.1 s) | 61.5 (60.5 s) | 11.4 (11.4 s) | 1.1 (2.8 s) |
| strict hole: whole | 0.1 (0.1 s) | 0.1 (0.0 s) | 0.0 | 0.1 (0.0 s) |
| strict hole: whole + zoom | 1.1 (2.0 s) | 1.2 (0.3 s) | 0.2 (0.1 s) | 0.8 (2.5 s) |
| piece: whole | 0.4 (0.4 s) | 2.1 (2.5 s) | 0.0 | 1.3 (1.8 s) |
| piece: whole + zoom | 3.3 (2.5 s) | 5.0 (5.9 s) | 0.7 (2.0 s) | 5.7 (7.7 s) |
| any: whole | 0.6 (0.5 s) | 2.3 (2.5 s) | 0.0 | 1.3 (1.8 s) |
| any: whole + zoom | 4.3 (4.5 s) | 6.2 (6.4 s) | 1.0 (2.1 s) | 5.8 (8.0 s) |

By distance (`out/step15/table_dev.md`): most false 'any' candidates of the tiles lie at 200-400 m (plain 3.4, switch 3.7 per minute).
'Labelled as a body' are person / rider labels with no labelled person at that range: bystanders of the yards, and in the simulated packages
the copy of the walker in the picture's filled frame; they were not checked one by one. The zone is the label of the picture
(`switch_labels.json`), not of the candidate's place. No level crossing is labelled on DEV: not measured.

**15.4 Variations.**
* Five tiles (2 / 3 / 4 / 6 / 8 x) on rg12, rg13, rg11 real and rg12 simulated (`table_five_zooms.md`): bicycle rg12 real 205 / 191 (3 tiles
  196 / 196), simulated 234 / 227 (the same), wheelchair simulated 228 / 83 (231 / 71), bicycle rg13, box and branch unchanged; false 'any'
  events on these four packages: at switches 18.2 per minute against 14.7 with 3 tiles, labelled as a body 28.4 against 19.9. No gain, more false candidates.
* Minimum height 0.15 m instead of 0.3 m (`table_min_height_015.md`; box, ladder, lying persons, branch): no thing gains a lasting distance;
  box simulated gets one far first sight (217 m).

**15.5 The ride** (no radar used; tiles re-run with the corrected horizon; `out/step15/table_ride.md`).

| thing | hole, any label: whole | any: whole | any: whole + zoom | share of pictures with 'any' on it at 200-300 / 300-450 m, whole -> + zoom |
|---|---|---|---|---|
| near worker | 160 / 71 | 347 / 76 | 476 / 96 | 0.40 -> 0.73, 0.13 -> 0.31 |
| far worker | 128 / 42 | 395 / 49 | 501 / 49 | 0.19 -> 0.47, 0.10 -> 0.25 |
| tripod | 94 / never | 449 / never | 449 / never | 0.16 -> 0.30, 0.01 -> 0.05 (70-100 m: 0.00 -> 0.31) |

* The lasting figures are low for every detector: a camera-only range from the foot row is often more than 10 % off on the ride (grade and
  pitch), the two workers stand 25 m apart and hide each other, and the workers stand in front of the tripod (the bottom row of the picture).
  Read the shares, not the lasting distance. In the system these things have radar ranges.
* False confirmed 'any' candidates per minute (2.6 min): whole frame 0 not labelled as a body, 1.9 (1.2 s) labelled as a body; whole + zoom
  0.8 (0.2 s) away from switches, 0.4 (0.5 s) at the switches, 8.1 (4.5 s) labelled as a body (mostly the workers at a wrong range; not
  checked one by one). Strict holes: none in the whole frame, 0.8 (0.2 s) with the tiles. At the ride's switch places (motor cover included) the whole frame gives no confirmed strict hole or piece.
* Clean band rows on the ride: whole frame 72 % at 150-200 m, 54 % at 200-300, 24 % at 300-450, 5 % at 450-700; tiles 67 / 55 / 26 / 7 %.
  On the ride's plain single track the tiles do not carry the band farther than the whole frame.

**15.6 HELD, read once** (`out/step15/table_held.md`; 8.1 minutes; no non-person thing exists there).

| thing | pixels | any: whole | any: whole + zoom |
|---|---|---|---|
| lying person rg43 | real | 41 / 41 | 258 / 41 |
| lying person rg43 | simulated | 778 / 64 | 778 / 67 |
| walking person rg02a | real (from 447 m) | 444 / 282 | 444 / 344 |
| walking person rg02a | simulated (from 898 m) | 374 / never | 831 / never |
| walking person rg15 | real (from 226 m) | 222 / 222 | 222 / 222 |
| walking person rg15 | simulated | 353 / 293 | 895 / 797 |

False 'any' per minute: whole frame plain 0, switch 2.1 (3.2 s), body-labelled 1.0; whole + zoom plain 0.8 (0.7 s), switch 4.3 (5.5 s),
body-labelled 3.2 (9.7 s). The same picture as DEV: more reach for upright persons, about twice the false candidates.

**15.7 Time on the T4** (stored per picture in `meta.json`).
* One batch of 3 tiles (384 x 384, fp16, forward + upsampling + argmax): 108 ms median, 111 ms p95 on the ride and 109 / 113 ms on x_rg54_A
  while no other job used the card; 220-240 ms while two other agents' jobs shared it. Cutting the tiles: 0.4 ms. Five tiles: 205 ms at best.
* The whole-frame pass is 274 ms (9.5). The tile pass needs only the picture and the previous picture's axis and horizon, so it is a branch
  beside the whole-frame pass; on ONE T4 the two do not overlap (9.5), so it adds about 110 ms per picture. CPU part (band fits, components) in
  this unoptimised Python: 0.14-0.4 s per picture on one core for the whole frame and 3 tiles.

**15.8 Answer.**
* The hypothesis as stated is not confirmed. Holes do not come much earlier in zoomed tiles. With the hole rule kept strict (not rail, not
  ground) the lasting distance of the real things is unchanged or worse (bicycle rg12 91 -> 79 m, wheelchair 49 -> 61 m, bicycle rg13 41 m,
  box, ladder, branch never). With any not-rail pixel counted, zoom adds first sights but 40-60 false holes per minute.
  Cause seen in the pictures: in a tile the segmenter paints 'Rail Track' over low things (the wheelchair that leaves a hole in the whole frame
  at 74 m is painted over in the 2 x tile of the same picture) and over the ballast between tracks; a zoomed tile is not a nearer picture.
* What the tiles do give is the segmenter's own object labels earlier: the upright bicycle 91 -> 196 m lasting on real pixels (103 -> 227 m
  simulated), walking persons 242 -> 328 m and 282 -> 344 m real (252 -> 725 m simulated) without any radar, single far pictures of the gate,
  the ladder and the lying persons. Flat or low things (lying bicycle, box, branch, ladder, lying persons, wheelchair) do not gain a lasting
  distance. This is the far crop's effect (9.2) made class-free and radar-free, not a hole effect.
* Cost: false confirmed candidates rise from 0.6 / 2.3 per minute (plain / switch) to 4.3 / 6.2, plus 5.8 body-labelled ones (1.3 in the whole frame) that were not
  checked; the headline's fixed point is 0.5 events per minute. As a direct alarm source the tiles cannot hold that point.

**Not done.**
* Step 5 (tile candidates inside the system on v16 + far crop; the workers' headline at the fixed false-alarm seconds; quickx): not run. The
  candidate-level figures above say what it would start from; it needs a second stage (CLIP's name and an LLR for tile candidates, as for the
  hole rows) before it can be read at the fixed point.
* Level crossings (none labelled); the motor cover and check rails as their own lines (the ride's switch places gave 0.4 false 'any' per minute);
  the body-labelled false candidates one by one; the synthetic scenes; rg05b / rg05c / rgs clips; a tile placed by the SAME picture's mask.
* The ride's whole-frame masks are the stored own-pass masks; the external whole-frame masks were partly made in this step with the same pass.
