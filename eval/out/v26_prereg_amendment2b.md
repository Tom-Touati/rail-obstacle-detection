# v26 amendment 2b (2026-12-11): two changes made after the first anchored-model run, before the DEV weight grid

The first run of the anchored model with the starting weights (DEV, `eval/out/v26/geomA1_DEV_default.json`, seen before this note) gave: carried S = 3.5 cm (F1: 3.4), P4 5.0 cm;
single mode (no history, no INS prior) S = 87 cm with P4 262 cm and P3 47 cm: with no reference curvature the score had nothing to hold it and followed the blade; the
carried mode cannot follow a *sudden* synthetic bend (MAX_DK is 1/60000 per frame, a spiral of 60 m changes k by about 1/50000 per 0.5 m, so a sudden bend needs ~150 frames).
Changes, both a priori, before the grid: (1) when neither a carried k0 nor an INS prior exists, the reference curvature is 0 (straight) with weight W_DK (same as a carried reference); K_MAX = 1/200 (tightest curve of a main line;
the old 1/150 was not justified). (2) The curve test in carried mode is done with a **gradual** bend: the applied curvature rises linearly to k_s over the 4 previous frames of the state (the previous frames are bent with k_s * j / 5, j = 1..4) so that the 1/60000 per frame limit
is what a real spiral allows; the single-mode bends stay sudden. No other change; the targets and the acceptance rule of amendment 2 are unchanged.
