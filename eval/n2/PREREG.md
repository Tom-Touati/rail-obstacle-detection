# N2 plan: what is the object on the far crop? (written before any score; frozen in PREREG_FROZEN.txt)

**Question.** Given the place where radar or the track model looks, is it a person, an upright thin thing (pole), a low or bulky object, a vehicle or nothing?

**Data.** Real crops of RailGoerl24 (CC0) and OSDaR23, shrunk to person-equivalent heights (1.7 m) of 45, 30, 20, 14, 10 px by area averaging, then sub-pixel shift, blur 0.5 px, noise 1.5 levels,
JPEG 95 (v25's method). Only objects whose own scale is at least 1.05 x the target and at most 200 px. The place handed to the classifier has an error of sd 1 px (column) and 2 px (row).
Persons: data set boxes. Poles, objects, vehicles: OSDaR23 boxes plus hand labels (`labels_n2.py`, one reader); RailGoerl24 annotates only persons and bicycles. Nothing: ego track (70 %) and ground beside it (30 %), no label within reach.
Lying and crouching persons are report-only (tag), because v25's score is defined for a standing person.

Set after two eye checks (before any score): persons, smoke and hidden feet next to labelled objects removed, clear places with a far person just above them removed (`filter_set.py`). About 66 persons, 36 objects and 100 clear places in CHECK.

**Split by recording and place** (RailGoerl24 was filmed at one site, so recordings with the same view stay together):
| split | RailGoerl24 | OSDaR23 |
|---|---|---|
| TRAIN | yard, three views (06-16, 38-42, 49-52, 56, 58, 59), with the "Gegenstaende auf Gleis" recordings | 3, 14, 16 |
| DEV | crossing (00-05, 17-20, 31-37, 53), moving ride (54) | 7, 18 |
| CHECK | container track (21-30, 55 end, 60), curve (43-48) | 1, 9, 13, 15, 19, 20 |
The same few actors may appear in several RailGoerl24 recordings. Scoring weights: every physical object counts equally within its class.
Second view, because CHECK is small: leave one place out over TRAIN + DEV (8 places, pooled answers) with the settings chosen on DEV.
Poles and low objects each have about 20 physical objects in CHECK, so the deciding number merges them ("thing" = an object, not a person); the split between them is only a look.

**Options** (same crops): (1) the segmenter's 65 class probabilities in the box + logistic regression; (2) zero-shot CLIP ViT-B/16 and SigLIP-B/16 with 3 prompt sets and 2 context sizes; (3) frozen DINOv2-small or CLIP features + logistic regression;
(4) the better of 1 and 3 plus shape numbers from the mask. Averaging several frames (option 5 of the request) is not run: v25 showed that extra frames add almost nothing. Training: class-balanced, object-balanced; regularisation and context chosen on DEV; temperature fitted on DEV.

**Deciding number.** Balanced accuracy person / thing (pole + low object) / nothing at 10-20 px (10, 14, 20) on CHECK. Second: share of CHECK persons (10-20 px) found when 5 % of the non-person crops (pole, low object, nothing in equal parts) pass,
against v25's person score (box mean of the person probability, best place in v25's gate, one crop) on the same crops.
**Pass rule:** an identity step is recommended if on CHECK its balanced accuracy is at least 10 points above the best rule using v25's score alone AND it finds at least as many persons at the same 5 %, with a paired bootstrap over objects that excludes 0 for at least one of the two. "Stops working" = the largest size at which balanced accuracy
(3 classes, chance 33 %) has a 95 % interval reaching below 60 %.
Choice among options: DEV only, best balanced accuracy at 10-20 px; ties within 3 points go to the cheaper one. At most 6 iterations after the first table, logged in ITERATIONS.md. CHECK is scored once per option for the table; nothing is chosen on it.

**Look first** (NIGHT.md rule 6): at least 20 zoomed errors are sorted into causes by eye before an iteration is chosen (TRAIN out-of-fold and DEV errors only) and again before reporting (CHECK errors), in `runs/night/LOOK.md`.

**Report-only:** the ride's persons, tripod and turnout 2; v25's pasted windows on ride background.
**Images for the grid:** per class and size the CHECK case with the median probability of the true class; mistakes: the wrong answer with the highest confidence per true class (one per physical object).
