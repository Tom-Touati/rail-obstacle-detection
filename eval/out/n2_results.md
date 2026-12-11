# N2: what is the object on the far crop?

Plan `eval/n2/PREREG.md` (frozen by hash before any score), changes `eval/n2/AMENDMENTS.md` (A1-A3), code `eval/n2/`. `evaluate.py` was not read or run. `solution/` is unchanged. The ride was never used for training or choosing.

**In short.** A small image model (DINOv2-small, 22 M parameters, plus a logistic regression) on the enlarged crop tells persons from objects and empty ground better than v25's person score on outside recordings: balanced accuracy **78 % (73-83) against 60 % (54-66)** at 10-20 px.
At equal false persons (5 %) it finds 79 % (55-92) of the persons against 61 % (46-77); that second gap is not certain (+18 points, 0 to +33).
Two things limit its use. It calls 22 % of the real and 62 % of the pasted objects standing ON the track "nothing", so this answer must never lower a confidence. And on v25's drawn poles and drums on the ride it is **not better**: 10 of 30 called person, the same as v25.

## 1. Options (CHECK, 10, 14 and 20 px)
Three answers: person / object, not a person / nothing. "Found" = persons found when 5 % of the other crops pass. Full tables with intervals: `n2_table1.md`, `n2_table2.md`.

| option | DEV | leave one place out | CHECK | found |
|---|---|---|---|---|
| v25 person score (+ its "not background" score) | 67 | 67 | 60 [54-66] | 61 |
| person classes read at the place | 71 | 70 | 60 [55-64] | 64 |
| the same + animal, rider, bicycle (hourly look, A1) | 72 | 70 | 62 [56-67] | 62 |
| 1 all 65 segmenter classes + regression | 66 | 59 | 60 [53-67] | 56 |
| 2 CLIP, text prompts only | 69 | 60 | 67 [61-72] | 36 |
| 2 SigLIP, text prompts only | 70 | 58 | 70 [64-75] | 48 |
| 3 DINOv2 + regression, whole crop, 3 heights | 79 | 66 | 77 [71-82] | 73 |
| 3 CLIP features + regression | 75 | 67 | 74 [68-79] | 80 |
| 3 SigLIP features + regression | 70 | 63 | 71 [65-78] | 76 |
| 4 segmenter + shape numbers | 65 | 59 | 61 [54-67] | 57 |
| 4 DINOv2 + shape numbers | 78 | 68 | 76 [71-82] | 75 |
| **chosen: DINOv2, only the patches at the place, crops of 3.0 and 1.8 heights** | 80 | 70 | **78 [73-83]** | **79** |
| chosen + six segmenter numbers | 80 | 72 | 78 [73-83] | 81 |

* Counting animal, rider and bicycle as support for a person gives +2 points (-1 to +6): no measurable gain alone. Adding traffic signs makes it worse (first table).
* Mask shape numbers add nothing at these sizes. Option 5 (several frames) was not run, as agreed.

## 2. The chosen option by size (CHECK; more in `n2_tables_chosen.md`)

| size px (about, m) | right in three answers, v25 in brackets | person scored above an object, v25 in brackets | persons found when 5 % of the objects pass, v25 in brackets |
|---|---|---|---|
| 45 (176) | 85 (84) | 100 (100) | 97 (97) |
| 30 (264) | 85 (80) | 99 (98) | 95 (93) |
| 20 (396) | 82 (71) | 98 (97) | 91 (88) |
| 14 (565) | 79 (64) | 92 (84) | 64 [33-87] (65) |
| 10 (791) | 75 [66-82] (46) | 88 (72) | 44 [12-83] (35) |

* By the plan's rule (interval below 60 %) it never stops working down to 10 px. As a label that can be trusted alone it ends **between 20 and 14 px**: below that, keeping object errors at 5 % costs a third to a half of the persons and the intervals are very wide.
* Confusion at 10 px: person 76 / 24 / 0 (person / object / nothing), object 14 / 73 / 13, nothing 0 / 25 / 75. At 20 px: 94 / 6 / 0, 12 / 79 / 9, 0 / 28 / 72.
* Pole against low object is weak (39 % of the low objects get "low", 43 % "pole"); only "object, not a person" is usable. Trains behind the place are often read as persons when "vehicle" is left out of the comparison.
* Calibration at 10-20 px: "70-80 % sure" is right in 81 %, "80-90 %" in 87 %, "90-100 %" in 95 %; mean gap 4 points. For person against object: 5 points.
* Lying persons (12, report only): 19 % person, 42 % object, 39 % nothing.

## 3. A shortcut that the numbers hid
The first table showed 85 % for DINOv2. Opening the errors showed why: nearly all "nothing" crops lay on the track and nearly all objects beside it, so the model had learned "track in the middle = nothing". Real objects on the track were right in 7 % of the crops. That table (`n2_table0_shortcut.md`) is void.
Added: clear ground beside the track, and real object cut-outs pasted on the track for training. After that the 7 real objects on the track (bicycles, stroller, wheelchair, ladder, carton, signs), judged by a model that never saw their recording, are called object in 70 %, person 8 %, nothing 22 %. Pasted ones in CHECK (mostly 0.3-0.7 m high, 2-8 px): 62 % "nothing"; v25's two scores miss 49 % of them.

## 4. On the ride (report only, `n2_ride_check.md`)
* Pasted persons 10-20 px: 74 % person (v25 71 %). The ride's two persons: 100 % at all sizes (v25 58-67 % at 10-20 px).
* Drawn pole, drum, tripod, block: called person 7 of 15 and 3 of 15 (v25 9 and 1). No gain on the case that started this.
* Clear places at 10-20 px: 20 % "person rather than object" (v25 8 %). So the term may only be used where radar or the blob already says that something is there.
* Tripod and turnout 2 are called person: the real persons stand behind them in the same pixels (runs/night/LOOK.md).

## 5. Cost
18 ms for one place, 9 ms each for four places at once on the T4 (two crops per place, CPU part included, GPU shared or free). 0.5 GB of GPU memory. v25's segmenter crop: 105-214 ms on the busy GPU (32 ms when free). GPU use of this study: about 0.6 h of the 2 h.

## 6. Recommendation
* Use it as a separate **label** term: `person_llr` of `eval/n2/identity.py` (ln person - ln object, vehicle counted as object), calibrated. Suggest a limit of about +-2 until it is fitted together with the radar and blob terms (N3). At 10-14 px it should move the label, not decide it.
* Never use its "nothing" against an object. A low value means "not a person", which is still a hazard.
* It does not yet justify replacing v25's crop score on the ride. Next step with the best chance: training crops from more places (objects on the track, grass, hedges), not another model.

## 7. Limits
* CHECK has 54 persons, 36 objects, 7 vehicles; non-person boxes are hand labels of one reader. RailGoerl24 is one site with a few actors, OSDaR23 one second per sequence.
* By the pre-registered pass rule (at least +10 points and not fewer persons at 5 %) the step passes; by the safety rule of A2 it passes only without its "nothing" answer.
* The regression uses TRAIN only. CHECK was printed in each table; the choice used DEV and leave one place out.
* In 9 of 45 opened CHECK errors the photo ended and its edge was mirrored; at least 1 "clear place" holds an unlabelled switch lantern. Both make "nothing" look worse than it is.
* v25's score searches a wide gate (made for radar placement errors); the identity step is read at the place (error sd 1 and 2 px). Reading v25's classes at the place does not close the gap (60 %).

## 8. Models and data
| name | version | licence | used for |
|---|---|---|---|
| facebook/dinov2-small | ed25f3a3 | Apache-2.0 | chosen |
| openai/clip-vit-base-patch16 | 57c21647 (text and config), 5ef227a7 (safetensors) | MIT (model card: deployed use out of scope) | compared |
| google/siglip-base-patch16-224 | 7fd15f06 | Apache-2.0 | compared |
| facebook/mask2former-swin-large-mapillary-vistas-semantic | as in v25 | as in v25 | baseline |

RailGoerl24: CC0. OSDaR23: images CC BY-SA 3.0 DE, labels CC0. Image grid: `runs/night/n2_grid.png` (not in git). `identity_model.json`: 5 x 769 weights from `eval/n2/final.py`.
