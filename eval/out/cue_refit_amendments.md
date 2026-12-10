# Amendments to the cue-refit pre-registration (`eval/out/cue_refit_prereg.md`)

The pre-registration says amendments are appended in its section 9. To keep the frozen file's SHA-256 valid, they
are kept here instead, dated and appended only, each written before the scoring it affects. Hashes of this file at
each amendment are recorded in `eval/out/cue_refit_prereg.FROZEN.txt` as comment lines.

**A1, 2026-12-10, before the fit script was run (no table, no result exists).**
(a) OSDaR23 H0 queries: 60 per frame instead of 6 (there are only 111 OSDaR23 frames against 3,614 RailGoerl24
frames plus their tiles; 6 per frame would leave about 600 OSDaR23 samples, too few to check the ride-scale H0).
(b) Section 4 "mean(llr | hypothesis, tier)" for the κ residual is taken over the pair data of that hypothesis
itself (the OSDaR23 sequences for H0, the RailGoerl24 person pairs for H1), not over the table-fit samples, so that a
domain offset between the pooled fit data and one data set does not add tier structure to the correlation.
(c) The fit code imports the v16 solution files from `solution_v16/` (identical to `solution/`).

**A2, 2026-12-10, after the table was fitted and before κ or any ride / suite result was computed.**
Three of the 11 prepared OSDaR23 sequences (1_calibration_1.1, 7_approach_underground_station_7.1,
15_construction_vehicle_15.1) were prepared before `ins_speed` was added to their `truth.json`, so fixed earth places
cannot be followed in them. ρ_H0 uses the other 8 sequences; the three still give H0 samples for the table.
(The first fit run stopped with a KeyError at this step; the table part is deterministic and is recomputed unchanged.)

**A3, 2026-12-10, AFTER the v21 ride result was seen** (ride R1 and R5 failed; the suite was still running).
An independent code review (subagent, given the code, not the results) found a bug in the fit: `camera.py` blanks
every row above `int(V_H) - 40` (a fixed 40 px) as sky. In 1/3 and 1/4 mosaic tiles the scaled horizon is 33-62 px,
so the index is negative and wraps, and almost the whole tile is blanked: "thing" blobs vanish there under both
hypotheses, and all person blobs share one parent id. These tiles are the main source of tiers 0-3.
Correction (no change to `camera.py`): each mosaic tile gets 48 rows of Sky labels (rail score 0) on top; V_H and
the boxes move down by 48, so the geometry is unchanged. Also corrected: the H1 "other objects" are other annotated
persons only (prereg section 3; the code passed every annotated box). Noted, no effect on the chosen setting: the
grid value m = 0 behaves as m = 1 (an empty cell gets 0).
Because this correction is made after a ride result of the first table was seen, the **pre-registered candidate
and verdict stay v21** (`solution_v21/`). The corrected fit is a second candidate, `solution_v21b/`, fitted with the
same frozen method, settings grid and κ rule, and scored with exactly the same criteria; its result is reported as
post-hoc (it was not frozen before a ride result existed). Nothing else changes.
