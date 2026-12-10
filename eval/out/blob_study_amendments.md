# Amendments to the blob-study pre-registration (`eval/out/blob_study_prereg.md`)

Dated, appended only, each written before the scoring it affects. Hashes of this file at each amendment are comment
lines in `eval/out/blob_study_prereg.FROZEN.txt`.

**A1, 2026-12-10, after the Part A and persistence tables were computed, before any result of the detector code was read
(the T1-T3 collection runs had been started on the committed code `ddc73ca` but their output was not yet opened; no ride,
suite or causality run of v22 existed).**
(a) Clarification of section 3, "Types, in this order: T > S > C". The unknown-width state `T?` only excludes a frame from
C; a frame with a mapped structure (S) needs no band. The code therefore assigns T (known width, wide_frac >= 0.25),
then S, then `T?`, then C. The first version of the Part A code let `T?` win over S; it was corrected before the
final tables (affects only OSDaR23 and the ride's S counts).
(b) Two extra groups are reported next to the pre-registered ones: `notTS` (C or T?) and `notTS*` (the same without a
recognisable object near). OSDaR23's band rarely reaches the 100-500 m window, so it has no frame of type C; the
agreement rule of section 3 cannot be evaluated for OSDaR23 on C*, and `notTS*` is the substitute (stated, not
pre-registered).
(c) Post-hoc diagnostics (not judged, they use the labelled hazard positions only to explain a rate, never to define a
segment or a constant): distance of ride H0 hits to the nearest labelled hazard; the ride rate when queries whose
window overlaps a hazard (|ln(Z / Z_hazard)| < 0.25 and < 0.5, the external rule and the real gate half-width) are
removed as well. Reason: the ride's pre-registered exclusion (30 m) is narrower than the foot-row gate window at far
range, so a labelled person's own blob is read by neighbouring queries; the external sets used the 0.25 rule.
(d) The Part A tables are written to `eval/out/blob_study_partA_tables.md` (generated); `eval/out/blob_study_partA.md`
is the written answer.
(e) Observation, no change: the visual check of 12 ride T frames showed 7 with a parallel track far to the left inside the
corridor window and 5 with a real turnout or merging points; the frozen T therefore means "wide corridor in the
window", not "turnout" alone. The definition is not changed.
(f) Observation, no change: with the frozen constants, T1 can hardly fail (the ungated ride rate at judged tiers is already
1.5 %). It is kept as pre-registered; the informative rates are in the S frames and are reported beside it.
