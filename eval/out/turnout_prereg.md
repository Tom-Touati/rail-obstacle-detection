# Turnout-aware rail handling (v23): own-track overlap, turnout explanation, optional turnout row. Frozen pre-registration

Status: FROZEN 2026-12-10, before `solution_v23/` exists, before any v23 result, and before any detector output was
computed on a held-out frame. The SHA-256 of this file is in `eval/out/turnout_prereg.FROZEN.txt`. Later changes are
dated amendments in `eval/out/turnout_amendments.md`, each written before the scoring it affects; nothing in this file is
edited. `evaluate.py` is not read or run. `solution/`, `solution_v16/`, `results.csv` and the submission are not changed.
Issues: #145, #153, #139, #160. Follows PR #186 (v21: external cue table FAIL, turnout 2 raised 61 false-alarm frames) and
PR #187 (v22: noise-aware blob gate, FAIL; the gate does not rescue the external table: turnout 2 is raised by the real
workers 50 m behind it).

What I looked at before freezing (disclosure): the code of v16 (`camera.py`, `confidence.py`, `perception.py`,
`params.py`), PR #186 / #187 texts, `blob_study_prereg.md`, DECISIONS and magic numbers, `eval/labels/objects.json` and its
README (turnout_1 at odometer 932.9 m, turnout_2 at 1091.5 m, the only radar-tracked ones; "turnouts at frames 0-8,
~360-470, ~560-700"), eight ride frames with their rail mask drawn on them (indices 100, 350, 450, 500, 550, 600, 650,
720: mask widening is visible at 450, 600, 650, 720; a parallel track is a separate band on the left in most), and one
middle frame of each of the 39 clean RailGoerl24 scenarios (no detector output). I computed no excess statistic, no
overlap, no turnout flag on any frame. The ride and turnout 2 were used when v16 was tuned (map penalty, `UNMATCHED_COST`,
width table), so **the ride is in-sample for turnouts**; it cannot be a held-out turnout test.

## 1. Idea (user's) and what is built

A turnout widens the rail mask. v16 follows one run per image row (the run nearest the previous row's centre) and takes
that run, merged with the branch, as "the track": centre, width and corridor then include the branch.
**v23 does not treat the whole widened mask as the track.** It fits the own track from the well-seen rows, extrapolates
and interpolates it, and intersects it with the mask.

* **Own-track model** (`OwnTrack`, in `solution_v23/camera.py`): per frame, with d = row - v_h (v_h = the frame's horizon
  row passed to `FrameView`, i.e. pitch-corrected, before the drift tracker),
  centre `u(v) = U_VP + A d + B + C / d` (the perspective form of a track at lateral offset y0, heading theta and
  curvature kappa, with Z = F/d: lateral offset y(Z) = y0 + theta Z + kappa Z^2 / 2 gives u - U_VP = f y0 d / F + f theta
  + f kappa F / (2 d); three coefficients A, B, C, linear in the fit), expected width `w(v) = RAIL_BAND_W d / CAM_H` (the width v16's width cue already uses; no new fit).
* **Fit** to the rows of the v16 follower that are *well seen*: followed rows whose run width is between W_MIN_RATIO and
  W_MAX_RATIO times w(v). Robust least squares (3 iterations, rows with |residual| > max(3 px, 3 x MAD) rejected), with a
  ridge towards the previous frame's coefficients (the track geometry changes slowly; causal) of weight N_PRIOR rows per
  coefficient, N_PRIOR_FIRST (weak, prior (0,0,0) = the calibrated straight track) on the first frame and after a reset.
  If fewer than MIN_INLIERS rows are inliers, the previous coefficients are kept (no update); with no previous
  coefficients the v16 follower output is used unchanged (fallback, counted and reported).
* **Own-track overlap**: for every row, the rail-mask pixels inside the own band `u(v) +- (0.5 (1 + MARGIN) w(v) + EDGE_PX)`.
  A row is *own-track seen* if the overlap is at least F_MIN x w(v). The followed rows (`centre`, `width`) of
  `FrameView` become the overlap rows (centre = centroid of the overlap, width = overlap length), walked bottom to top
  with v16's stop rule (25 missed rows, only above row H - 200). Rows where v16's run is a single-track run on the model
  (width within the inlier range, centre within the own band) are kept exactly as v16 had them (regression guard).
  `centre_at` outside the followed rows uses the model instead of v16's straight-line fit to the 40 farthest rows.
* **Blob, gap and width cues use the overlap only**: blob lateral offsets are measured from the own centre line, the
  rail-gap (hole) rows are own-track rows, the width cell uses `(own overlap + contiguous excess) / w(v)` instead of
  the whole corridor (same bins 1.4 / 2.0 and same table values as v16, so the width bins are not re-fitted).
* **Excess** = rail-mask pixels within +-2.5 w(v) of the own centre line (v16's corridor) outside the own band.
  *Contiguous excess* = the part of it in runs that touch the own band or lie within CONTIG_GAP x w(v) of it (a branch
  merging into the own track); the rest (a separate band: a parallel track) is *parallel*, reported, not turnout.
* **Turnout row** = a row whose contiguous excess >= TURNOUT_EXCESS x w(v). **Turnout zone** = at least TURNOUT_MIN_ROWS
  consecutive turnout rows; its ground range interval [Z_near, Z_far] comes from its bottom and top rows
  (`range_of_row`). Zones are remembered in earth coordinates (odometer + range, causal, merged when overlapping) for
  TURNOUT_MEMORY_S seconds after the last frame that showed them.
* **Object identifier** (descriptive, not a decision input in the primary candidate): per zone, the histogram of the
  segmenter's class labels in a ring of 6 px around the excess region, and whether a non-background, non-rail blob
  (pole, cabinet, ...) lies within 2 m of it. Reported for turnout frames and non-turnout frames; if it separates them,
  it is a *proposal* for a later candidate (post-hoc), not part of the verdict.

## 2. Parameters, what each is set on (none from labelled person positions; none tuned on any result)

| name | value | set on |
|---|---|---|
| W_MIN_RATIO / W_MAX_RATIO | 0.6 / 1.3 | a priori: one track's mask is 1.0 w +- 30 %; a merged two-track run is >= 1.5 w. No data. |
| N_PRIOR / N_PRIOR_FIRST | 40 / 5 rows | a priori: 40 rows = one tenth of a typical followed band (400 rows); coefficients may change by a few px per frame only against a strong geometry change. No data. |
| reject k, min | 3 MAD, 3 px | a priori: usual robust-fit bound; mask edge jitter is 1-2 px. |
| MIN_INLIERS | 40 rows | the same number as v22's "valid rows" of the followed band (D1 of the blob prereg). |
| MARGIN / EDGE_PX | 0.25 / 3 px | a priori: the mask edge adds a constant ~8 px of width (`band_width.json` c_px; fitted label-free on frames 0-449 in v16) and the model has an error of a few px. |
| F_MIN | 0.5 | a priori: half of a track's mask seen. |
| CONTIG_GAP | 0.3 w | a priori: a branch separated from the own track by less than a third of a track width is one mask run in the image after segmenter noise. |
| TURNOUT_EXCESS | 0.5 w | a priori: midpoint between no second track (0) and a full second track (1.0 w) merged into the run. Sensitivity 0.35 / 0.7 reported post-hoc. |
| TURNOUT_MIN_ROWS | 8 rows | a priori: a run shorter than 8 rows is segmentation noise. |
| TURNOUT_MEMORY_S | 5 s | a priori: a turnout is seen over about 5 s of approach; the zone stays explained while the train closes on it. |
| explanation penalty | INFRA_LLR = 1.0, no radar floor, gate max(8 m, 3 % of range) | v15's map-penalty values (DECISIONS #35-36), reused unchanged; the penalty applies to a radar object inside a remembered turnout zone +- gate, exactly as for a mapped structure. The camera can still raise the object. |
| emission (variant) | class `turnout`, confidence 0.2, range = Z_near of the zone | a priori: below the 0.3 alarm level, above REPORT_MIN_P 0.15; Z_near is the part of the turnout the train reaches first. |

`F_MIN`, `MARGIN` and the inlier ratios are the "own-track overlap" constants; the width table, the joint table, kappa,
the gap bins and everything else of v16 are untouched. The map penalty stays (v23). The cue table is v16's.

## 3. Candidates

* **v23** (`solution_v23/`, judged): v16 + own-track overlap + turnout zones + turnout explanation (penalty as for a mapped
  structure; the map penalty is kept). No row for turnouts.
* **v23a** (reported, judged by the same criteria): v23 without the explanation penalty (overlap only).
* **v23m** (reported, not judged): v23 with the map penalty switched off (explanation only): how much of the map
  dependence the camera can replace.
* **v23x** (reported, judged by R1-R5 and S1-S4 as a separate candidate): v23 with the external cue table of PR #186
  (`solution_v21b/cue_llr.json`): does the overlap remove what made the external table fail at turnout 2?
* **v23r** (emission variant, section 6): v23 plus turnout rows.

## 4. Turnout test sets

Held-out (not used to build or set anything above): all labels are made by me **by eye, before any detector output is
computed on them**, from contact sheets (labeller is the same person who wrote the code: one labeller, no agreement
check; stated as a limit). Per frame one label: `T` a switch / a branch merging into or splitting from the own track
within about 200 m ahead; `P` the own track is single but a parallel track is visible; `S` single track only; `U`
unclear (excluded). Parallel tracks and station multi-track areas are `P` unless a branch visibly merges into the own
track.
* **HR (RailGoerl24)**: the 39 clean scenarios of `eval/out/cue_refit_geometry.json`; 8 evenly spaced native frames per
  scenario (indices `round(linspace(0, n - 1, 8))` of the sorted stems) = 312 frames, geometry of that file.
* **HO (OSDaR23)**: the four prepared sequences available on the GPU server (13_station_ohlsdorf, 14_signals_station,
  18_vegetation_switch, 19_vegetation_curve), all 40 frames (7 other sequences are not on disk, see section 9). OSDaR23's
  own `switch` annotations are not available (the label files were not kept); the labels are mine.
* **HS (synthetic)**: mask-level turnouts built on cached ride segmentations of frames the ride labels list as without
  turnout widening (frames 60-340 are used as the pool of clear-track frames, subject to `T`-free by the same by-eye
  check): a diverging branch (1:9) of the same band width is drawn into the rail mask from a switch point at range Z0
  (60-400 m, log-uniform, both sides), a person label (hp 16-80 px) is pasted (a) on the own track inside the zone,
  (b) on the branch, (c) beside the turnout 3 m off the own centre. 300 constructions, seed 23. Measures section 5.
* **HV (ride, in-sample)**: 40 evenly spaced frames (indices `round(linspace(0, 777, 40))`), labelled by eye in the same
  way as HR / HO, plus the radar-tracked turnouts 1 and 2 of `objects.json` (zone must cover their range within
  max(8 m, 3 %) when they are 30-200 m ahead). In-sample, reported separately, not used for a pass mark.

## 5. Turnout and overlap measures and pass marks (held-out sets only)

* **TD1** recall: share of `T` frames (HR + HO pooled) with a turnout zone within 250 m flagged. Pass >= 0.5.
* **TD2** precision: share of flagged frames (HR + HO pooled) that are labelled `T`. Pass >= 0.8.
* **TD3** parallel / single track not mistaken: share of `P` frames flagged <= 0.05, share of `S` frames flagged <= 0.05
  (HR + HO pooled, each).
* **TD4** v16 comparison, reported: the v16 width cell "wide" or "very wide" on the same frames (recall, precision, `P`
  rate) so the gain of the overlap over the corridor is visible. Not a pass mark.
* **SY1** overlap removes the widened part: on HS, the share of the branch's rail pixels (inside the +-2.5 w ring)
  that are outside the own overlap is >= 0.9 and the share of the own band's pixels inside the overlap is >= 0.9.
* **SY2** persons still found: person (a), hp >= 16 px, own track, inside the zone: share with a person blob assigned
  (`cues(Z)['person'] > 0`) and |lateral| <= 1.6 m is, for v23, >= v16's share and >= 0.9.
* **SY3** no false on-track person: persons (b) and (c) (not on the own track): share with `person > 0` and
  |lateral| <= 1.6 m at their own range, v23 <= v16.
* **SY4** turnout zone recall on HS >= 0.8 (a zone overlaps [Z0, Z0 + 40 m] in range), and 0 zones on the unmodified
  frames (precision check, same frames without the branch) <= 0.05 per frame.
* If a set is not complete on disk when the measure is made, the measure is made on what exists and the count is stated.

## 6. Emission (`v23r`): safe only if all hold (otherwise the default stays: no turnout rows)

* **E1** no emitted turnout row on the ride lies within max(5 m, 3 %) of a person's surveyed-like range (own labels
  `person_near` / `person_far`) at any frame: 0 rows. (A match gate hit would be a wrong pairing if the scorer ignores class.)
* **E2** ride: wrong person rows 0, own_eval duplicates and identity switches not above v16's, alarm false-alarm frames <= 0.
* **E3** suite: hazards alarmed >= v16 - 2, false-alarm seconds <= v16 + 10 s (turnout rows have confidence 0.2 < 0.3).
* **E4** precision of emitted rows on HR + HO: share of emitted rows on frames labelled `T` >= 0.8; at most 10 rows per frame.
* **E5** the emitted rows do not change the `object_id` set of v23's other rows (ids `tw<k>`; unique per frame).
Both variants (with and without emission) are reported whatever the outcome.

## 7. Ride and suite criteria (v16 must not get worse; same as the blob prereg, section 7)

Dev segmentation cache for every solution (`PERCEPTION_DEV=1 PERCEPTION_SEG=cache:tools/rails/seg_m2f`),
`eval/own_eval.py`, alarm = confidence >= 0.3, `eval/blob_study_score.py` for the table. v16 is re-measured in the same
session and must reproduce 0 / 0 / 428.3 / 445.4 / 328.8.
* **R1** ride alarm false-alarm frames <= 0 (v16 0). **R2** person_far / person_near first alarm each >= v16 - 25 m
  (428.3 / 445.4). **R3** first person-label range of both persons each >= v16 - 25 m. **R4** coverage >= 0.3 of
  person_near, person_far, tripod in 0-100, 100-200, 200-400 m each >= v16 - 0.05. **R5** wrong person rows <= 0.
* **S1** suite hazards alarmed (83 packages, of 289) >= v16 - 2 (178). **S2** suite seconds under false alarm <= v16 + 10 s
  (328.8). **S3** suite mean person range >= v16 - 25 m (219.3). **S4** suite coverage 0-400 m >= v16 - 0.03 (0.341).
* **C1** `eval/causality_check.py` PASSED (SOLUTION_DIR = solution_v23).
* **M1** median `on_frame` ms of v23 minus v16, same dev setting and same machine, <= 5 ms.
* **F1** the fallback (no model, v16 follower unchanged) is used on <= 2 % of the ride's frames.
* **Verdict v23:** PASS only if TD1-TD3, SY1-SY4, R1-R5, S1-S4, C1, M1 and F1 all hold. Otherwise FAIL with the failed
  ones listed. v23a and v23x are judged by R1-R5, S1-S4 (and for v23x the question is whether it passes them).
  v23m is reported. Either way every number is reported, post-hoc items marked as post-hoc.

## 8. Order of work

1. This file frozen (SHA-256, `.gitattributes -text`). 2. Labelling of HR, HO, HV sheets by eye (labels written to
`eval/labels/turnout_*.json` before any detector run on them). 3. `solution_v23/` and the scripts, committed; then the
detector on the held-out sets, then the ride, suite and causality runs. A bug found after a result is seen is a dated
amendment; the verdict stays the one of the first complete run and the fixed candidate is post-hoc.
4. Outputs: `eval/turnout_study.py`, `eval/out/turnout_results.md`, DECISIONS, magic numbers, PR, independent review (code
and this file, not the conclusions), plain-language comments on #145, #153, #139, #160.
5. GPU: none planned (cap 3 h); the suite runs on the server's CPU.

## 9. Data on disk (checked 2026-12-10 before freezing)

RailGoerl24: 5,993 native frames and segmentations present (local `eval/external/railgoerl24`). OSDaR23: the local
folder `eval/external/osdar23` is empty (restore pending); the server holds frames and segmentations of four sequences
only (no truth files). Synthetic suite packages: present locally and on the server. RailSem19: not on disk, registration
needed: not used. OSDaR23 sequences 1, 3, 7, 9, 15, 16, 20 are absent: the turnout test has no evidence from them.
