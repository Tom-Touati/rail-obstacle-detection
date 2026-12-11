# N2 amendments

## A1, 2026-12-11, after the features, before any score was computed
The hourly look at RailGoerl24 (runs/night/LOOK.md, hour 2) found persons that the segmenter marks as animal, bicycle or sign. Two plain rules are added next to v25's rule, all read at the expected place
(box mean, placement error only, not v25's wider gate), thresholds set like v25's: 0b person classes only; 0c person + animal + bird + rider + bicycle + motorcycle ("looks alive"); 0d = 0c + traffic sign. They show what adding those classes gives by itself; option 1 (logistic regression on all 65 classes) can already use them.
Pair of interest: 0c against 0b. Choice rule unchanged (DEV).
SigLIP needed the `sentencepiece` package; installed into the experiment folder only.

## A2, 2026-12-11, after the first table, from the TRAIN + DEV errors (leave one place out); CHECK numbers had been printed but not used
46 zoomed TRAIN + DEV errors were opened (runs/night/LOOK.md, N2 section). Main finding: a **shortcut in the data**. Nearly all "nothing" crops lie on the track centre and nearly all objects beside the track, so a feature model learns
"track in the middle = nothing". The 7 real objects that stand or lie ON the track (bicycles, stroller, wheelchair, ladder, carton, signs) get the right answer in only 7 % of the crops with the best option (DINOv2, 3 person heights), although most are plain to the eye. The first table is therefore too good and is not the result.
Changes:
1. `build_extra.py`: real "nothing" crops BESIDE the track (every split), and real object cut-outs pasted ON the track (cut-outs and hosts of the same split only; none of the 7 real on-track objects is used as a cut-out). Some pasted persons in TRAIN, so that "pasted" is not a cue for "object".
2. Measure: within "nothing", track and beside count half each. Headline stays on real crops. Two more numbers decide whether the step is safe: real on-track objects (left out by recording) and pasted on-track objects of CHECK, both as share NOT called "nothing".
3. Choice on DEV + leave-one-place-out with the same balance. An option whose on-track objects are called "nothing" more often than v25's rule does is not recommended, whatever its balanced accuracy.

## A3, 2026-12-11, after iteration 2 (choice made on DEV and leave one place out; CHECK printed, not used)
Choice: `5 dino both, place only` (DEV 80, leave one place out 70): DINOv2-small, two crops of 3.0 and 1.8 person heights, only the vectors of the patches on the person-sized place, logistic regression. Adding six segmenter numbers gives 80 / 72, inside the 3-point tie, so the simpler one is taken.
Stop after iteration 2 of 6: what is left in the opened errors is not a question of the classifier (far dark crowds, objects of 2-4 px, grass beside the track that TRAIN does not contain).
Because on-track objects are called "nothing" more often than by v25's rule, the safety rule of A2 applies: the answer "nothing" must not be used. The extra question that matters for the planned use, person against object when something IS there, is reported next to the pre-registered numbers.
