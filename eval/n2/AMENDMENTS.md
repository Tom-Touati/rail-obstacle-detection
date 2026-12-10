# N2 amendments

## A1, 2026-12-11, after the features, before any score was computed
The hourly look at RailGoerl24 (runs/night/LOOK.md, hour 2) found persons that the segmenter marks as animal, bicycle or sign. Two plain rules are added next to v25's rule, all read at the expected place
(box mean, placement error only, not v25's wider gate), thresholds set like v25's: 0b person classes only; 0c person + animal + bird + rider + bicycle + motorcycle ("looks alive"); 0d = 0c + traffic sign. They show what adding those classes gives by itself; option 1 (logistic regression on all 65 classes) can already use them.
Pair of interest: 0c against 0b. Choice rule unchanged (DEV).
SigLIP needed the `sentencepiece` package; installed into the experiment folder only.
