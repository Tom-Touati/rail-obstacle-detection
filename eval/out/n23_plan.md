# N23 plan (frozen before any new horizon was scored, 2026-12-11)

**Question.** Is a steadier causal horizon possible, and does it put people's feet at the right distance and their bodies to the right echo?

**What was seen before freezing** (label-free, whole ride, no persons): the INS horizon's jumps are real camera pitching, seen larger and
0-1 s earlier by the images. The truth minus the chained image rotation is smooth (about 0.3-1 row) and grows slowly with the slope ahead.
Raw plots of truth minus INS horizon were seen for both halves; no candidate had been scored.

**Truth** (`eval/n23_truth.py`): the same stretch of track bed seen again later from 0.55-0.8 of the distance, matched by correlation; gives
g(t, Z), the horizon row for which row = g + F_FOOT / Z holds at a fixed place. Uses the odometer and pixels only: no INS pitch, no labels, no
pasted scenes. Sample used if correlation > 0.4, at least 0.08 above the second peak, not at the search edge, and within 3 rows of the median of the same
frame at the neighbouring distances. Stretches touching 1135-1230 m on the line (persons, tripod) are left out. Z = 100, 130, 170, 220, 290, 400 m.

**Parts, reported separately.** A: INS horizon of v25. B: image rotation frame to frame (align25, KLT + RANSAC) with the INS horizon only
as slow reference (time constant chosen). C: B with a fixed offset. D: rail-mask width as slow absolute reference. E: D with a slope-ahead term (reference read
at two distances). F: limited offset from sure radar-body pairs (one body, one echo, similar size).
Constants chosen on frames 0-449 only. At most 5 iterations.

**Deciding number.** Plain SD of the row error (one free constant per method) over all samples at 100-400 m, frames 450-777.
PASS: at least 30 % below A, **and** no drift: (a) a fault of +0.05 row per frame added to the image rotation moves the horizon by at most 1.5 rows after 300
frames; (b) the spread of 10 s block medians of the error within any 60 s is not larger than A's.
Also reported: RMS with the constant from frames 0-449, 1.48 x MAD, metres at each distance, SD within single places.

**Not testable:** OSDaR23 excerpts are 10 frames in 0.9 s each, too short for jumps within 2 s or drift. **Report-only at the end:** persons, tripod, switches on the ride;
replay of v25 with the new horizon (stored crop maps, shifted): switch 2 false-alarm frames, wrong person rows, alarm share 400-700 m, first steady alarms.
