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
