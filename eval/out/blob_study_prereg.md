# Blob study: why clear-track blob rates differ between the ride and external data, and a noise-aware blob detector (v22). Frozen pre-registration

Status: FROZEN 2026-12-10, before the new detector (`solution_v22/`) exists and before any Part A table, any v22 ride /
synthetic / stress result has been computed. The SHA-256 of this file is in `eval/out/blob_study_prereg.FROZEN.txt`.
Later changes are dated amendments in `eval/out/blob_study_amendments.md`, each written before the scoring it affects;
nothing in this file is edited. `evaluate.py` is not read or run. `solution/`, `solution_v16/`, `results.csv` and the
submission are not changed. Issues: #70, #145, #160; follows PR #186 (cue refit v21: FAIL, because external clear track
shows a blob 0.2-2 % of the time and the ride 10-26 %).

What I looked at before freezing (disclosure): the PR #186 text and files, `camera.py` / `confidence.py` / `perception.py`
of v16, the ride's per-frame band reach (778 frames: median 428 m, 56 frames under 100 m, all in frames 704-753), a
histogram of the band-width cue on the ride (about half of the frames have more than 10 % wide rows) and one contact
sheet of nine ride frames. No blob rate per segment, no gated blob, no v22 result.

## 1. Questions

* **A.** Is the ride's high clear-track blob rate mostly turnout / infrastructure / recognisable objects near the track
  (real things), and do the ride and the external data agree on *truly* clear track?
* **B.** Can a noise-aware blob call (profile, local noise level, significance test, recognisable-object category) make the
  clear-track blob rate agree between datasets without hurting what v16 already does?

## 2. Data

All segmentation: Mask2Former Swin-L Mapillary Vistas, as the solution (`tools/rails/segment_rails.py`).
* **Ride:** the 778 frames (`tools/rails/seg_m2f`), the original run. INS for the odometer (`ins.csv`, as the solution's
  `Ego`). Labelled hazards (`eval/labels/objects.json`, `hazard: true`: two persons and the tripod) are used ONLY to skip
  H0 queries within 30 m of them (clear-track purity, as every earlier fit did) and in the scoring of section 7. They
  are not used in any segment definition, any threshold or any detector constant.
* **RailGoerl24** (CC0): the 39 clean scenarios of `eval/out/cue_refit_geometry.json`, native stride-30 frames (3,614)
  with the geometry of that file. Boxes only for H1 and for the H0 exclusion, as in PR #186.
* **OSDaR23:** the 11 prepared ten-frame sequences, already at the ride's pixel scale, ground constant per sequence.
* **RailSem19:** not on disk, not on the server, download needs registration: not used.
* Already segmented external data are reused (local `eval/external/*/seg`; the GPU server's `~/cue_refit` mosaics are not
  needed: Part A and the gate analysis use native frames, hp >= 8 px). No new GPU segmentation is planned; the budget
  cap is 3 GPU hours.

## 3. Part A: segment types (label-free) and the blob table

**Queries (H0).** Per frame, 40 queries; person height hp log-uniform in 8-160 px (Z = F_PX * 1.7 / hp); seed 22. A query is
skipped if a hazard lies within 30 m (ride; labelled hazards) or within |ln(Z_obj / Z)| < 0.25 (RailGoerl24 / OSDaR23
annotated hazards on or near the band, same rule as PR #186). The cues are those of `camera.py` unchanged
(`cues_as_runtime` of `eval/fit_cue_llr.py`); "blob" = `thing > 0` (person or other object blob fitting the query window),
"person blob" = `person > 0`; tier = `confidence.tier_of(hp)`; "far tiers" = hp < 16 px (tiers 0-2, no information in
any data set), **"judged tiers" = hp >= 16 px (tiers 3-7)**. Intervals are 95 % Wilson intervals; queries within a frame
and consecutive frames are strongly correlated, so a second interval clustered by 5-second blocks (ride, OSDaR23) or by
scenario (RailGoerl24) is reported (bootstrap over clusters, 2,000 draws).

**Frame types** (computed from the segmentation, the map and the sequence name; no labelled position):
* `wide_frac` = share of followed-band rows, among those whose ground range lies where a 1.7 m person would be
  16-80 px tall, with corridor width ratio (`corridor_px` / expected band width) >= 1.4 (the `confidence.cue_cells`
  "wide" threshold). A frame is **T (turnout / merging or parallel track)** if the median of `wide_frac` over the frames
  within +-0.5 s (RailGoerl24: the frame alone) is >= 0.25; frames with fewer than 40 band rows in that window are `T?`
  (unknown, reported separately, excluded from C).
* **S (mapped structure)**: ride: an OpenStreetMap bridge of `solution_v16/osm_infra.json` (`InfraMap.ahead`, fed with the
  INS as in the solution) lies 0-450 m ahead along the track. OSDaR23: the sequence is a station, signals-station,
  underground-approach or under-bridge sequence (`9_station_*`, `13_station_*`, `14_signals_*`, `7_approach_*`,
  `16_under_bridge_*`) or has a switch (`18_vegetation_switch_*`), by name. RailGoerl24: none (a test track).
* **R (recognisable object near the track)**: the frame has a connected component of person / rider (ids 19-22), animal
  (0, 1) or vehicle (52-62) labels whose foot lies within hp >= 8 px (above) and within 3 m lateral of the band centre.
* **Types, in this order:** `T` (T) > `S` (S, not T) > `C` (neither T nor S) with sub-type `C*` (C and not R, **"truly
  clear"**) and `C+R` (C and R). T and S frames are reported also split by R.
* Table: per dataset x type x tier group (tiers 3-4, 5-7, 3-7): queries, frames, blob rate, person-blob rate, intervals.
* **Visual check:** 12 random frames per type (ride) are looked at by eye (contact sheets, kept locally) and the
  text of Part A says whether the type matches what the eye sees; the types are not changed afterwards.
* **Decomposition of blob hits:** for each H0 blob hit the dominant label class of its component, grouped as person /
  pole-sign-light-structure (ids 32, 35, 37, 39, 44-50) / vehicle / animal / other small object (33, 34, 38, 40, 42, 51)
  / other.
* **Post-hoc check of the definition:** the share of T frames within 100 m ahead of the two labelled turnouts of
  `objects.json` (not used to define T; reported only).
* **Agreement rule (answer to A):** ride and external "agree on truly clear track" if, on C* at judged tiers pooled,
  the 95 % intervals of the blob rate overlap or the rates differ by at most 2 percentage points. The statement is made
  for the ride against RailGoerl24 and against OSDaR23 separately. A finer statement per tier group is added.

## 4. Part B: the detector (candidate `solution_v22/` = `solution_v16/` plus the changes below; cue table unchanged)

All constants are set a priori (reason in brackets) and NOT tuned on any run; the cue table `cue_llr.json` is v16's. No
refit (a refit needs the gate on mosaics, which have no time sequence; it is the follow-up if T1 and T2 pass).

* **D1 Mask for every frame** (`MaskKeeper`). A frame is *failed* if the segmenter returned nothing or raised, or the
  followed band has fewer than 40 valid rows. A failed frame reuses the band (centre, width, corridor) of the last good
  frame for geometry for up to 10 frames (2 s); in it the blob / gap / width cues give no evidence (camera llr 0), the
  class cue is unchanged. Not smoothed over time otherwise: filling a short band would erase the "hole behind a body"
  cue, and the band shows no frame-level jitter that needs it. Reported: failed frames on the ride (expected 0) and on
  the stress suite, and a unit test that drops 10 % of the ride's segmentations at random (seed 3) and checks that every
  frame still has a profile.
* **D2 Fixed-length rail profile** (`RailProfile`): N = 24 positions with hp_k = 8 * 20^(k/23) px, k = 0..23 (log-spaced
  8-160 px; position = pixel size, which is what compares across cameras: range does not, RailGoerl24's camera sees
  ~200 m, the ride's ~1000 m). For each position: Z_k = F_PX * 1.7 / hp_k; thing occupancy `occ_t[k]` = 1 if
  `candidates(Z_k)` is non-empty; person occupancy `occ_p[k]` = 1 if a candidate has person_frac >= 0.5; band-present
  share and gap share of the window as in `cues()`. Cost target: < 5 ms per frame.
* **D3 Noise level per position, spatial then EMA.** For category c in {t, p} and position k, the local clutter rate of
  the frame is n_c(k) = mean of occ_c[j] over positions j with 5 <= |j - k| <= 12 that exist (>= 4 needed) (positions
  within 4 are excluded because a gate window spans up to +-40 % of range at far ranges, so the query's own object
  would contaminate its neighbours), shrunk to a prior: pi~ = (J n + 4 pi0_t) / (J + 4), J the number of positions used,
  pi0_t the external clear-track blob rate of the tier of position k (artefact `blob_gate.json`). The noise level is an
  exponential moving statistic over time with time constant tau = 3 s (alpha = 1 - exp(-dt / tau), dt the frame
  interval, so it does not depend on the frame rate): mean mu and variance of pi~ (West's recursion), initialised at
  (pi0_t, 0). Upper noise level pi^ = clip(mu + sqrt(var_ema + pi~ (1 - pi~) / (J + 4)), 0, 1). Rationale of 3 s: 15
  ride frames, about 50 m of travel; a mast field or turnout lasts longer, a single flicker does not.
* **D4 Call a blob only when it exceeds the noise.** `blob_gate.json` holds p1_t,c, the share of external real persons
  (RailGoerl24 on-band persons, `eval/out/cue_refit_samples_v21b.json.gz`, H1, native and mosaic) with an any-blob
  (c = t) or person-blob (c = p) cell, per tier, and pi0_t,c, the same share of external H0 samples. For the query at
  position k (nearest position in ln hp) define pass_c = [ ln(p1_t,c / pi^_c(k)) >= 1.0 ] (a blob that is worth at
  least +1 nat; the cue table gives +2 to +3 for a blob, +1 is the level at which one frame cannot decide). The joint
  (blob/gap) cell of the frame is then:
  1. the assigned blob is person-labelled and pass_p: the v16 cell as it is (person);
  2. a blob is assigned and pass_t: the v16 cell with the blob category thing (a person blob that fails pass_p is
     looked up as thing);
  3. no blob is assigned and pass_t: the v16 no-blob cell;
  4. otherwise (a blob that is not above the local noise, or no blob where the noise is too high for an object to
     show): 0 (the segmentation cannot tell an object from the local clutter, so neither a blob nor its absence is
     evidence).
  The width cell is kept in every case. The person-versus-obstacle class step (`person_lo`) uses the raw blob category
  and is not gated (identity, not detection).
* **D5 Shape and time** are analysed (section 5), not used in the primary candidate.
* **Variant v22p (reported, not judged):** D1-D4 plus a persistence weight: the frame's joint llr is halved when no
  blob of the called category fits (ratio within 0.7-1.5 of the expected height growth) at the earth-consistent range of
  the previous frame (previous range + odometer difference).
* **Variant v22n (reported, not judged):** the D4 pass level of 1.0 replaced by 0.5 and 1.5.

`blob_gate.json` is a prepared artefact: what it is (per-tier external blob-seen shares), from which data (RailGoerl24
persons and clear track, OSDaR23 clear track; the external samples of PR #186, corrected fit v21b; no ride data), how it
was made (`eval/make_blob_gate.py`); documented in the report section on artefacts when adopted.

## 5. Part B analyses (not judged)

* **Time persistence.** Blob components are linked between consecutive frames by the earth-fixed prediction (range
  minus odometer step, foot row within the row tolerance, height ratio within 25 % of the expected 1/Z growth).
  Reported, ride and OSDaR23 (10 frames only), for blobs in the corridor at hp >= 16 px: run length distribution,
  share of one-frame blobs, and the growth error (observed minus predicted height ratio), split by category (person,
  pole/sign/structure, vehicle, other) and by frame type.
* **Shape.** Width in metres, height in metres, aspect, fill ratio (area / box), per category and dataset; the same table
  for H1 persons (RailGoerl24). Edge sharpness is not available from the label images and is not analysed (stated).
* **Noise-level diagnostics.** For ride and OSDaR23 sequences: the EMA noise level pi^ per frame type, and how often a
  radar-free clear-track query is called by D4.

## 6. Transfer criteria (single-frame gate: no EMA, spatial neighbours only, same code on every dataset)

Gated call rate of an H0 query = share of queries whose blob is called by D3-D4 with the EMA replaced by the frame's own
pi~ (var_ema = 0).
* **T1 (clear track)**: at judged tiers pooled, the gated call rate on **all clear-track queries** (every frame type) is
  <= 3 % on the ride, on RailGoerl24 and on OSDaR23 separately.
* **T2 (objects kept)**: on RailGoerl24 on-band persons (native frames, judged tiers pooled) the gated call rate is >= 0.8
  times the ungated blob-seen rate.
* **T3 (agreement)**: after the gate, the ride's and the external call rates at judged tiers pooled differ by <= 2
  percentage points or have overlapping 95 % intervals.
T1-T3 are computed once, after the detector code is frozen (section 8), with the constants of section 4.

## 7. Scoring of the candidate (held-out: the ride, synthetic scenes, stress suite; v16 is the baseline)

Dev segmentation cache, the same for v16 and v22 (`PERCEPTION_DEV=1 PERCEPTION_SEG=cache:...`), `eval/own_eval.py`,
alarm = confidence >= 0.3, sustained ranges as in PR #186's scoring (`eval/cue_refit_score.py` logic). v16 numbers are
re-measured in the same session (they must reproduce 0 / 0 / 428.3 / 445.4 / 328.8).

* **R1** ride alarm false-alarm frames: v22 <= 0 (v16: 0).
* **R2** person_far and person_near first alarm: each >= v16 - 25 m (v16: 428.3 / 445.4).
* **R3** first person-label range of both persons: each >= v16 - 25 m.
* **R4** coverage >= 0.3 of person_near, person_far, tripod in 0-100, 100-200, 200-400 m: each >= v16 - 0.05.
* **R5** wrong person rows on the ride: v22 <= 0 (v16: 0).
* **S1** suite hazards alarmed (83 packages, of 289): >= v16 - 2 (v16: 178).
* **S2** suite seconds under alarm false alarm: <= v16 + 10 s (v16: 328.8; stricter than PR #186's max(10 s, 10 %)).
* **S3** suite mean person range: >= v16 - 25 m (v16: 219.3). **S4** suite coverage 0-400 m: >= v16 - 0.03 (v16: 0.341).
* **C1** `eval/causality_check.py` prints PASSED (SOLUTION_DIR = solution_v22).
* **M1** timing: the median `on_frame` time of v22 minus v16 in the same dev setting <= 5 ms.
* **Verdict:** PASS only if T1, T2, T3, R1-R5, S1-S4, C1 and M1 all hold. Otherwise FAIL with the failed ones listed.
  Either way every number is reported, the variants of section 4 too, as post-hoc and not judged. `solution/` stays v16.

## 8. Order of work and freezing

1. This file, frozen with a SHA-256 (`eval/out/blob_study_prereg.FROZEN.txt`).
2. Part A and the section 5 analyses (they use the unchanged v16 code and the label-free definitions above).
3. `solution_v22/` and `eval/make_blob_gate.py`; the code and `blob_gate.json` are committed, then T1-T3, then the
   ride, suite and causality runs. If a bug is found after a result is seen, it is a dated amendment, the pre-registered
   verdict stays the one of the first complete run and the fixed candidate is post-hoc (as v21 / v21b).
4. Outputs: `eval/blob_study.py`, `eval/out/blob_study_partA.md`, `eval/out/blob_study_results.md`, DECISIONS, magic
   numbers, PR, independent review (code and this file, not the conclusions).
5. GPU: none planned (cap 3 h). Suite runs on the server's CPU.
