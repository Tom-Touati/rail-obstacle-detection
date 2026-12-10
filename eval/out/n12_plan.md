# N12 plan: several frames and shape for tiny objects (frozen before any detector score of these methods)

**Question.** Does a higher-resolution image built from 5-9 frames, or an averaged silhouette with shape numbers, find or name far objects better than one x4 crop?

**Seen before freezing:** the physics check (camera edges and frame-to-frame agreement, no detector) and 12 DEV windows as pictures (methods one, wie, vsr, vsrc, gan). No detector score.
Prediction from the physics: the ride pictures contain no measurable aliasing, so several frames can only remove noise, not add resolution. Expected result: no gain.

**Data.** (1) v25's FAR set: 60 persons + 15 objects + 150 clear windows per half; persons count beyond 250 m (48 per half). (2) N6's set, 3 frames per window: 100 real persons (68 DEV, 32 CHECK) at 300-750 m and the
new clear places with 3 frames (750 per half). (3) N2's labelled crops at person heights 30, 20, 14, 10 px (its TRAIN / DEV / CHECK split by place) for the silhouettes.
The ride's own persons are report-only.

**Methods, all read by the same unchanged segmenter (v25's) on a 384 x 384 crop.**
- one = v25's single x4 crop; e3 = v25's winner (mean of 3 aligned person maps).
- wie5 = burst merge: 5 aligned frames, kernel-weighted on the x4 grid, robust weights, then sharpening with the gain that follows from the measured edge response and noise. wie1 = the same sharpening on one frame (control).
- vsr5 = BasicVSR++ (public weights, pixel loss, no GAN), 5 frames. vsrc5 = the same network with the newest frame given five times (control: learned upscaling without new information).
- gan = Real-ESRGAN on one frame, only to count invented people. It cannot win.
- sil = silhouette: mean over 5 aligned frames of the soft object map, then shape numbers in metres (height, width, width at 5 heights, two legs, filled share, distance to the foot point) into a logistic classifier person / pole-like / box-like (low objects and
  vehicles) / nothing. Trained on N2 TRAIN, strength chosen on N2 DEV. Two versions: shape only; shape + the segmenter's own class shares. Compared with 1 and 3 frames. For the FAR set the training leaves out RailGoerl24 scenarios used as CHECK cut-outs.

**The one number that decides.** Persons beyond 250 m found at 5 % false alarms on the clear windows of the same half (v25's scorer).
**Pass rule.** At least 3 persons of 48 more than `one` in DEV and again in CHECK, and not fewer than e3. A 5-frame method must also beat its own one-frame control, otherwise the gain is not from the extra frames.
The best passing method (else the best in DEV) is then read on set (2) at 1 false alarm per 100 clear places, next to `one` and e3. No tuning after the first table; at most one bug fix, logged.
**Silhouette rule.** On N2 CHECK at 10-20 px: balanced accuracy over the 4 classes at least 5 points above its own one-frame version, and persons found at 5 % false alarms on the other three classes not below the segmenter's person score.
Small numbers: differences of 1-2 persons are noise; intervals and win / loss pairs are reported.

**Budget.** GPU under 1 h and 4 GB, one CPU worker.
