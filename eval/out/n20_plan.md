# N20: a small network for tiny people (plan, frozen before any score)

**Question.** Does a small network trained only on tiny people (8-25 px) at a place that the radar or the track model points to find more of them than v25's segmenter score, at equal false alarms?

**Data** (patches of 96 x 96 source px, the place at (48, 70); the place may be wrong by v25's whole search gate)
| | TRAIN | DEV | CHECK |
|---|---|---|---|
| RailGoerl24 (CC0) | yard clips without 07 and 09 (their persons are in v25's FAR CHECK) | crossing + moving clips | container track + curve clips |
| OSDaR23 (CC BY-SA 3.0 DE) | 3, 14, 16 | 7, 18 (no persons) | 1, 9, 13, 15, 19, 20 |
| COCO 2017 train (annotations CC BY 4.0; only pictures under CC BY, CC BY-SA, no known restrictions, US government) | 90 % of 7,500 pictures | 10 % (training monitor only) | - |
| ride, clear background only | frames 0-449, places up to 850 m along the track | frames 0-449, places 880-1150 m | frames from 450 on, places from 1180 m (1000 m below 450 m range) |
Ride: beside the track, and the whole view of the network must be free of both persons, the tripod and both switches at any distance. The ride's persons, tripod and switches never train or choose anything. Outside persons, outside objects and empty texture are also pasted on the TRAIN ride background,
so that "looks like the ride" is not a sign of "nothing". The far backdrop of the ride is the same in all its frames, so this split is weaker than the others: ride false alarms are reported on their own line.
Shortcut guards: persons, real object cut-outs and empty texture pastes go through one paste function, 60 % of them ON the track; clear places on and beside the track; N2's labelled objects. The deciding test has no pasted person.
Every picture is shrunk by area averaging, blurred to N12's measured sharpness, and gets noise, JPEG, haze / low contrast.

**Model.** One crop of 3.5 person heights, scaled by the known distance so that 1.7 m is always 32 px, network of at most a few million parameters, output map person / other object (nothing = the rest) with one cell per 4 px. Score of a place = highest person value inside v25's gate, the same gate as v25.
Iterations (at most 6, chosen on DEV only): 1 CNN from scratch; 2 the same size with ImageNet weights; 3 frozen DINOv2-small features with a small dense head, or DINOv2 fine-tuned / distilled into the CNN; 4-6 free, after looking at the DEV errors. Variant with 3 aligned crops (late fusion: mean of the log-odds maps); windows with more than 3 frames exist only for OSDaR23.

**Deciding number** (CHECK, read once, range 450-800 m): share of real unpasted persons (OSDaR23 + RailGoerl24) whose score is above the level that 1 in 1000 clear places exceeds, new network against v25's x4 crop score, one frame each. Clear places: about 2,500 at 450-800 m (RailGoerl24, OSDaR23, ride; half on the track outside the ride).
Level = the (n/1000 rounded down + 1)-th highest clear score. N6's curve is monotone in v25's score, so beyond 450 m it gives the same persons at the same false rate; it is used for the combination.
**Pass:** at least +10 points over v25 and a 95 % interval of the difference (bootstrap over persons / clips and over clear scenes, the level re-read each time) above 0. The same rule for the combination = mean of the two log-odds (N6 curve without limits, and the network's log-odds calibrated on DEV).
Second baseline, same rule of reading: N2's frozen DINOv2-small with its stored regression.
**Reported beside it, not deciding:** 5 and 10 in 1000; each source alone; 250-450 m; false alarms per source, ride alone; N2's real objects and pasted objects / empty pastes on the track at the same level; v25's FAR set; calibration; time per crop.
**Report only, after everything is fixed:** the ride's two persons from 900 to 300 m, and what fires on the ride's own clear track.

Clear RailGoerl24 places where the full-size picture shows person pixels are opened by eye before any score; real unlabelled persons are removed. Known weakness: few persons in CHECK (OSDaR23 8, RailGoerl24 about 10 clips at one site), so the interval is wide.
GPU at most 5 GB, 1.5 h.
