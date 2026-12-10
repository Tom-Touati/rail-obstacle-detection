# Camera questions: camera-only objects, stability cue, where to look, phantom confirmation

Written 2026-12-09 for the submitted code (`solution/` = v16). Nothing in `solution/`, `solution_v*/`, `results.csv`,
`REPORT.md` or `DECISIONS.md` was changed. `evaluate.py` was not read or run.

Each answer has three parts: **Exists** (code and earlier documents), **Measured now** (new runs, scripts in
`runs/q_camera/`), and **Proposal**. All new measurements are **in-sample**. The ride labels are the hindsight labels in
`eval/labels/objects.json`. The phantom runs put synthetic radar over the ride images. Scenario A uses pasted images.
None of these numbers can be used to pick a value without a held-out check (see the test plans).

How the new data was made: `runs/q_camera/trace.py` runs `solution/perception.py` with the dev segmentation cache. It
wraps `FrameView.cues`, `FrameView._components` and `ObjectBelief.update_camera` read-only, so it can log each frame's
corridor blobs and, for each radar object, the blobs it was given. On the ride it gives **the same 2035 rows as
`results.csv`** (checked row by row), so the traces describe the submitted behaviour. Traces were made for: ride,
scenario A, scenario B, the moving-object still controls `pk_t120_v+0.0` (phantom r90 appears at 120 s) and
`pk_v+0.0` (the "900 m" run), and the radar-fault `clutter` package (rebuilt with `eval/radar_faults.alter(...,
'clutter', rng 47)`; phantoms r200-r205).

---

## 1. Camera-only objects (no radar track): what we decided

### Exists
- **Input** (`solution/perception.py:154-163`): corridor blobs that the radar assignment did not take, with
  `person_frac >= 0.5`, and whose foot row is not at the image bottom (`v < H-2`, v12 rule, DECISIONS #31).
  Corridor blobs are kept by `camera.py:236-238`: the blob centroid is within ±1.6 m of the track centre at the
  blob's own foot row, and the blob is at most 6 m wide.
- **Rule** (`solution/confidence.py:116-165`, DECISIONS #17):
  - The blob is at least 20 px tall and within 1.5 m laterally.
  - Its along-track position is s = Z_foot + odo(exposure), where Z_foot = F_foot / (v − v_h) on the ballast plane
    (`camera.py:198-201`).
  - The blob is dropped if any confirmed radar object lies within g = max(10 m, 5 % Z, 2·3.7 px·Z²/F) of s. That is
    28 m at 200 m, **63 m at 300 m** and 112 m at 400 m.
  - Blobs are binned into candidates within max(6 m, g). s is the median of the last 15 values.
  - A candidate is **reported when it has a hit in 10 of the last 12 frames** (2.4 s). It is deleted after 6 frames
    with no hit.
- **Output:** class is always `person`, **confidence fixed at 0.6** (above the 0.3 alarm level). Range = median s −
  odo(now). Sources = `camera`. lateral_m comes from the last blob.
- **Range limit from the 20 px rule:** 4655·1.7/20 = 396 m for a 1.7 m adult, about 265 m for a 1.14 m child.
- **Results so far:**
  - Ride: 0 camera-only rows. The only near miss was the near person with feet cut off by the image edge, 9 of 10
    hits before v12 (`eval/out/camera_fp.md`).
  - Scenario P3 (no radar): first row 199 m, 0-200 m coverage 43/119, 1 ID switch, range up to 25 % off
    (`REPORT.md:90`).
  - No radar, synthetic objects (`eval/PRODUCTION_CONDITIONS.md:227-243`): child (person ×0.65) from 126 m; pole and
    beam never reported.
  - Scene J: 1.2 s camera-only alarm on no object, cause not checked (`PRODUCTION_CONDITIONS.md:244`).

### Measured now (scenario B, P3 at s = 650 m)
My trace gives 132 camera-only rows, identical to `runs/synth_v15_scenB.csv`. They come in two IDs:
- **c1**: frames 216-297, range 335.6 → 202.3 m, s median 670 (647-712).
- **c5**: frames 304-382, 154.7 → 27.2 m, s median 655.

The **first camera-only row is at 335.6 m with s = 681, which is 31 m (about 10 %) too far**. Only 43 of the 132 rows
are within the scoring gate max(5 m, 3 %); the first of those is at 198.3 m, which is the "199 m" in the report. So
**89 rows (67 %) report a person at a wrong range**: c1 has a median error of 8.9 % and a maximum of 25.7 %, c5 a
maximum of 9.4 %. At 300 m one pixel of horizon error is about 8.5 m, so foot-row ranging is the limiting factor.

### Known weaknesses
1. **Range comes from the foot row.** About 10 % error at 200-340 m, 25 % worst case. The ID switch happens when s
   jumps by more than the bin.
2. **Fixed confidence 0.6.** It does not grow with evidence and carries no range uncertainty. A wrong-range person is
   reported as a full alarm.
3. **Persons only.** Pole, beam, animals and vehicles without radar are never reported. The 20 px rule caps adults at
   about 400 m and children at about 265 m. In practice: adult 199 m, child 126 m.
4. **The "explained by radar" gate gets very wide with range** (63 m at 300 m). A person standing within that distance
   of *any* confirmed track (for example a turnout's) gets no camera-only row. Whether that person is still reported
   then depends on the radar object taking its blob.
5. **No near field.** Blobs touching the image bottom (closer than about 29 m) cannot start or feed a candidate.
6. **The 2.4 s confirmation** is about 80 m of travel at 120 km/h (`PRODUCTION_CONDITIONS.md:123`).

---

## 2. Can the stability of foot row / height / width over frames assess the camera's identification?

### Exists
Nothing like it. Every frame is scored on its own (`camera.py:260-275`). Matching cost is |dv|/tol + 2·|ln(h/hp)|
(`perception.py:107-109`). Evidence is a forgetting sum of per-frame LLRs. No feature looks at consistency across frames.

### Measured now
Scripts: `runs/q_camera/q2_stability.py`, `q2_phantom_auc.py`, `q2_by_object.py`. Outputs:
`runs/q_camera/q2_stability_ride.json`, `q2_phantom_auc.json`, `q2_by_object.txt`.

**Primary assigned blob per ride radar object** (foot row vs radar-predicted row, size vs a 1.7 m person at the radar
range):

| object | frames with blob | range | dv px median (sd) | h / h(1.7 m) | width m (IQR) | window-5 sd: dv/tol, ln h, ln w |
|---|---|---|---|---|---|---|
| person_far r1 | 239 | 37-505 m | +2.7 (3.0) | 0.99 | 0.65 (0.61-0.69) | 0.07, 0.033, 0.053 |
| person_near r3 | 249 | 25-470 m | +2.0 (9.4) | 0.95 | 0.63 (0.58-0.75) | 0.08, 0.034, 0.127 |
| tripod r0 | **50** of 758 | 93-528 m | +1.0 (3.7) | 1.44 | 0.32 (0.26-0.86) | 0.08, 0.100, 0.076 |
| turnout_2 r2 | 16 | 195-364 m | −0.4 (2.3) | 0.75 | 0.67 | 0.05, 0.096, 0.248 |
| turnout_1 r4 | 0 | | | | | |

Turnout_2's 16 blobs are the persons' blobs (`person_frac` median 0.93), the case DECISIONS #20 fixed for most frames.

**Frame AUCs** (causal window of the last W frames with a camera view):

| comparison | feature | AUC |
|---|---|---|
| real persons + tripod vs **phantom-confirming blobs** (t120, clutter, scenario A; W = 10) | hit rate (frames with a blob) | 0.75 (0-200 m 0.98, 200-400 m 0.81, 400-700 m 0.55) |
| same | sd dv/tol | 0.75 |
| same | sd ln h | **0.78** |
| same | sd ln w | 0.58 |
| same | sd lateral | 0.64 |
| radar objects vs **unexplained unmatched corridor blob tracks** (no radar, same self-predicted foot row for both, W = 5) | sd dv | 0.79 |
| same | sd ln h | 0.74 |
| same | sd ln w | 0.69 |
| same | equal-weight combination | 0.77 (0-150 m **0.44**, 150-300 m 0.72, > 300 m 0.76) |
| real vs 'turnout' | sd dv | 0.40 (n = 13 windows; these are the persons' blobs assigned to turnout_2, so this does not test turnouts, audit ZA1) |

**The catch is per object, at 200-400 m:**

| object | hit-rate median (mean) | sd dv/tol | sd ln h |
|---|---|---|---|
| persons | 0.4-0.8 | 0.08-0.09 | 0.10 |
| tripod | **0.0 (0.10)** | **0.42** | **0.19** |
| phantom t120 | 0.1 (0.21) | 0.25 | 0.21 |
| phantom clutter r201 | 0.5 (0.46) | 0.26 | 0.17 |

### Verdict
- **Yes for persons.** A stability / persistence cue separates real *persons* from phantom-confirming and unexplained
  blobs at 150-400 m, with AUC about 0.75-0.8 in-sample.
- **No for thin real objects.** The tripod is as sparse and as unstable as the phantoms, so this cue would demote the
  tripod as much as the phantoms.
- **Turnouts were not tested.** The 13 'turnout' windows are the persons' blobs assigned to turnout_2 (§1 table,
  audits YA2, ZA1), so neither the 0.40 nor the 0.79-0.81 says anything about turnouts.
- **It adds nothing under 150 m** (AUC 0.44).
- **Selection bias:** the assignment already picks blobs whose row and size fit, so the "real" windows are partly
  stable by construction.

### Proposal
- **Make it a person-path cue, not an existence cue.** In `ObjectBelief`, keep a ring buffer of the matched blob's
  (dv/tol, ln h, ln w, lateral) over the last 10 frames. Use it as:
  - (a) a multiplier on the *person* evidence (`person_lo`) and on camera-only hits (a camera-only candidate also needs
    sd ln h < x over its hits);
  - (b) **not** a penalty on `thing` evidence for radar objects, which would hurt the tripod and poles.
- **Fit**, with the method of `eval/fit_cue_llr.py`:
  - H1 = synthetic pastes (`eval/synth/fit`, moving the paste ±1-3 px per frame like the real jitter);
  - H0 = blobs matched at random empty query ranges (as in `q4_h0_rate.py`);
  - fit on frames 0-449, **test on frames ≥ 450**, which is a much denser scene (§4).
- **Held-out evaluation:**
  - scenes C-J and the object library (pole / child / adult pastes): first person label, pole/tripod coverage
    must not drop;
  - the 9 moving-object still controls and the clutter seeds: phantom FA s;
  - scenario B camera-only: wrong-range rows;
  - `eval/lopo.py`;
  - the ride only as an in-sample regression check.

---

## 3. "Where to look": what is cropped today, what context is lost, the focus-box idea

### Exists
- **v16 (submitted) segments the full frame.** `camera.py:55` resizes 720×1280 to 704×1280, so there is no crop and
  almost no downscale.
- After segmentation:
  - the *thing* mask is cleared above row `V_H − 40` = **315** before blob labelling (`camera.py:224`, the sky cut);
  - the rail band is followed from the bottom up to `V_H + 2` (`camera.py:127`);
  - cues are read only in a window around the predicted foot point (row tolerance, ±1.6 m corridor, size gate).
  So the "focus box" already exists **at the cue level**, as hard gates.
- **v17d (not submitted) crops the model input** to resized rows ≥ 192, about original row 196
  (`solution_v17d/camera.py:62-66`, DECISIONS #42).
  - Effect: rail mask agreement 99.6 %, person-region IoU 0.91, and 33 person-class rows not on a person (v15: 0).
  - Re-encoding and re-segmenting the ride without a crop already gives 14-179 such rows (audit PP1), so the 33 cannot
    be put on the crop alone.
- **Nothing in the solution uses raw-image contrast or texture.** Every cue comes from segmentation labels.

### Measured now
- **The sky cut** touches 133 of the ride's 1600 corridor blobs (8 %): their top is row 315, so their height is cut
  off. 4 assigned blobs touched it, 3 of them on the tripod: ratio 1.87-1.95 against the ≤ 2.0 gate, i.e. tall
  pole-like things that pass the height gate only because they were cut.
- The phantom-confirming mast blobs (§4) were not cut (tops at rows 336-376).
- So v16 loses no cue context to cropping. The one side effect is that a tall structure looks person-sized.
- v17d removes rows 0-195 from the *model's* view, which carries global context in Mask2Former's attention. No cue reads
  those rows directly. What the labels lose cannot be separated from re-segmentation noise with the data we have.

### The user's idea
**"Full frame plus a focus box / prior"** is already how v16 reads cues. The real change would be to *add* a
**pointed pass**: a zoomed segmentation of a region of interest around each radar object's predicted foot point
(u0, v0).
- Region size: about ±3 m laterally and 2.5·hp tall, upscaled so a person is at least 60 px tall.
- The full-frame pass keeps the context. The zoomed pass adds pixels where objects are small: 11-25 px at 300-700 m,
  which is exactly where first detections and the person label stall (about 430 m).

What it would change:
1. Possibly earlier person labels and fewer missed far frames.
2. **More risk of confirming phantoms.** A pointed pass looks only where the radar says something is, and every extra
   blob there is credited. The H0 match rate is already 14-26 % per query at 200-600 m in the busy part of the ride (§4).
3. Cost: one extra forward pass per object in camera range. Full pass is 231 ms on the T4. A 384² region is perhaps
   50-60 ms (estimate, not measured), so 2-3 objects would exceed the 200 ms budget without TensorRT or batching.

The **soft prior** variant (replace the hard row / corridor / size gates by a match likelihood) is the same change as
the Q4 fix below and costs nothing at run time.

### How to test (not tuned on the ride; needs the GPU server)
- **Four variants:** (a) v16 full; (b) v17d crop; (c) full + zoomed region; (d) zoomed region only. Segment the same
  packages with each.
- **Packages:**
  - H1: object-library pastes (adult, child, pole at 300-700 m) and scenario A/B people;
  - H0: the still controls of the 9 moving-object runs, clutter seeds, and *new* random phantom placements over the
    ride's radar.
- **Per variant:**
  - per-frame cue cells under H0 and H1, and the AUC of the frame LLR;
  - first alarm and first person label of pasted objects;
  - phantom FA seconds;
  - person rows on non-persons;
  - on_frame time.
- Decide (c) vs (a) by H0 FA s first, H1 range second. Use the ride only as a regression check.

---

## 4. How can a phantom radar track be confirmed by an unrelated blob?

### Exists (the mechanism, from the code)
1. **Lateral gate** (`camera.py:233-238`):
   - only the blob **centroid** is tested;
   - lateral is measured at the blob's **own** foot-row range, against the track centre `centre_at(v)`;
   - where the rail band is not followed at that row (beyond its reach, or hidden), `centre_at` **extrapolates a line
     through the 40 farthest followed rows** (`camera.py:203-213`);
   - the limit is |lat| ≤ 1.6 m, about 22 px at 330 m.
2. **Candidate test** (`camera.py:260-275`):
   - foot row within row_tol = 2·3.7 + 2 + F·max(5, 0.03Z)/Z² px. That is 10.5 px at 300 m, i.e. **±89 m of range
     at 300 m and ±154 m at 400 m**;
   - height ratio 0.25-2.0 (a factor of 8);
   - **no lateral term at the radar's range.**
3. **Cost and assignment:** cost |dv|/tol + 2|ln ratio|, unmatched cost 1.5 (`perception.py:104-117`). The blob goes
   to whichever radar object fits it best, real or phantom.
4. **Evidence asymmetry** (`solution/cue_llr.json`, kappa 0.15):
   - a blob frame (`thing|na` or `person|na`) gives **+2.87 to +3.0** (clipped) × 0.15 = **+0.43 to +0.45**;
   - an empty frame (`none|na`) gives −0.26 / −0.41 / −0.94 × 0.15 = **−0.04 / −0.06 / −0.14**, for tiers 4 / 5 / 6;
   - so one blob frame outweighs 7-11 empty frames, and forgetting of 0.97 keeps it for about 33 frames.
   - Cause: in `eval/out/cue_llr_fit.md` the **H0 share of any blob is 0.000 at tiers 3-6** (n = 128-250 queries, all
     in frames 0-449), so the LLR sits at the +3 clip.

### Measured now
Scripts: `runs/q_camera/q4_phantoms.py`, `q4_cells.py`, `q4_gates.py`, `q4_h0_rate.py`; outputs `q4_*.json`.

| run | phantom | frames with a blob | under alarm (≥ 0.3) | confirming blob | where |
|---|---|---|---|---|---|
| t120 still control | r90, s 1309 | 31 / 200 | 133 frames, 382 → 201 m, up to 0.98 | 30 `thing` (person_frac 0), 1 person | rows 373-397, own-row s 1256-1376. Centroid lateral median −0.19 m (p10 −1.0, p90 +0.5); overlap with the ±1.6 m corridor 1.0. **Centre extrapolated (on_mask False) in 30 of 31 frames.** Width 1.14 m, h ratio 0.77 |
| clutter | r201, s 1342 | 38 / 1509 (all r20x) | 70 | the **same blobs**, frames 583-644 | same |
| scenario A | r13, s 700 | 21 / 429 | 130 frames, 359 → 138 m, up to 0.71 | **pasted on-track person P1** (s 600, person_frac 0.8-1.0) | on the rail mask (21/21), lateral ±0.6-1.1 m. Its foot row is 7-21 px above P1's predicted row, outside r11's tolerance and inside r13's. Frame 280: v 414, r11 v0 435, r13 v0 405. Its height is ratio 0.68 at P1's range and 1.13 at the phantom's. Both row and size say "phantom range" |
| 900 m start (pk_v+0.0) | r90 | **0** | 100 frames, 874 → 748 m, up to 0.64 | none | the **width cue in tier 0** (hp < 10 px, > 791 m): `wide` = +0.50 → +0.075 per frame. The band is 1.4-2.0× its expected width at that range in 54 frames. The tier-0 H1 sample is n = 17 |

**What the t120 / clutter blob is.** It is the **signal mast with sign boards behind the people**, 1.06 to 1.35 km
along the track (crops in `runs/q_camera/thing_s1338.png`, frames 590/620/637). The segmenter labels it Pole (45),
Billboard (35) and Traffic Sign (49/50). None of these is in `BACKGROUND` (`camera.py:32-33`), so it is a "thing". On
the clean ride the same structure is an unmatched corridor blob track: s ≈ 1338, 45 frames, seen from 1091 to 301 m,
person_frac 0, lateral −0.63 m. The radar (gated to the track) never reports it. Any phantom near s 1300-1350
inherits it.

**Answer to "not on or at the edge of the rail".** By the code's own measure, every confirming blob **is on the
corridor**:
- **Mast:** it passes because the gate checks only the centroid, against a centre extrapolated where the band is not
  seen (68 of 69 mast frames beyond 200 m), and 1.6 m is only about 22 px there.
- **Scenario A:** the blob really is on the track. It is a range ambiguity, not a lateral one.
- **900 m case:** no blob is involved at all.

**Would tighter gates separate them?** Share of blob frames kept (in-sample, illustration only):

| gate | persons (≥ 200 m) | tripod (≥ 200 m) | mast (≥ 200 m) | scenario A blob |
|---|---|---|---|---|
| lateral \|lat\| ≤ 1.0 m | 0.91 (0.85) | 0.72 (1.00) | 0.77 (0.78) | 0.81 |
| centre measured on the rail mask | 0.71 (0.44) | 0.24 (**0.00**) | 0.01 (0.00) | 1.00 |
| width (median) | 0.64 m | 0.32 m | 1.10 m | 0.83 m |
| person_frac ≥ 0.5 | 1.00 | 0.08 | 0.07 | 0.90 |

Lateral tightening removes about 22 % of mast frames and costs 9-15 % of person frames. Requiring a measured centre
kills the tripod as well. Size cannot reject a 1.1 m-wide sign board at the right row.

**How often does an empty spot get a blob?** Query ranges 100-700 m away from labelled objects, with the solution's
candidate test on each frame's corridor blobs:
- frames 0-449 (the H0 set of the cue fit): **0-4 %** per query;
- frames ≥ 450: **10-26 %** (300-400 m: 25.5 %).

The busy end of the ride has masts, signs and people, whose blobs match ranges up to about 150 m away. The table's
P0 ≈ 0 is wrong for that scene. With P0 ≈ 0.1-0.25, a blob is worth about +0.8 to +1.7, not +3.

### Proposals (in order of expected value), and how to test without tuning on the ride
1. **Re-estimate the H0 side of the blob cells.**
   - Measure P(blob | empty query) on many more frames and scenes: all ride frames with time-based exclusion, plus
     re-encoded rides and OSDaR23 / RailGoerl24 clips.
   - Let the clip follow the measured P0, not 0.
   - This shrinks the 7-11:1 asymmetry that turns 15 % blob frames into 0.98.
   - Also set the tier-0 width cue to 0 (H1 n = 17), which removes the 900 m case.
2. **Test the lateral position at the object's range, against a measured corridor.**
   - Compute the blob's horizontal extent at the radar range Z.
   - Require it to overlap ±(0.72 + 0.3) m around a centre *measured* within k rows of v0.
   - Where the centre is extrapolated, use a geometric uncertainty (rail-curve and centre sd from the fit residual) and
     scale the LLR down instead of passing it. Keep the hard ±1.6 m gate only as an outer limit.
3. **Use the "explained scenery" memory that is already there.**
   - A non-person blob track seen consistently in s from far away, *before* the radar track appeared, with a large
     |lateral| or a measured off-band centre, is scenery (mast or sign).
   - Give it a low prior of confirming a later radar track. OSM `railway=signal` could provide this, but the current
     `osm_infra.json` has bridges only; signals were not queried.
   - Risk: the tripod is also seen early. Use it only for blobs whose lateral is outside the measured band.
4. **Range consistency by size, for person-labelled blobs only.** Narrow the height gate to the person-height spread
   (about 1.5-1.9 m → ratio 0.85-1.15 at the radar range) when `person_frac ≥ 0.5`. Non-person blobs have no known
   height. This would not help scenario A: there the size also fits the phantom.
5. **Persistence (§2) for the person class only.** As an existence cue it would cost the tripod (hit-rate median 0 at
   200-400 m).

**Held-out test protocol.**
- Fix rules and constants from geometry (gauge, body width, calibration sd) before any run.
- Generate *new* phantom placements: 20 random still tracks over the ride radar, using `eval/moving_radar_check.py`'s
  track copy, plus 5 new clutter seeds. The positions are spread along the ride, so some land in front of scenery and
  some in front of real objects.
- Also run: scenario A/B, scenes C-J, the object library (pole, child, adult), and the radar-fault set.
- Metrics, paired against v16:
  - phantom seconds under alarm and seconds with rows;
  - first alarm and first person label of real and pasted objects;
  - tripod / pole coverage 0-400 m (must not drop);
  - person rows on non-persons.
- Use the ride and its labels only as a regression check, and state the result as in-sample.
- For proposal 1, estimate P0 on frames 0-449 and test the phantoms placed in frames ≥ 450, and the reverse. The 0-4 %
  vs 10-26 % gap is the effect to check.

---

### Files
- Scripts: `runs/q_camera/trace.py`, `q2_stability.py`, `q2_phantom_auc.py`, `q2_by_object.py`, `q4_phantoms.py`,
  `q4_cells.py`, `q4_gates.py`, `q4_h0_rate.py`
- Data: `runs/q_camera/*.trace.json`, `q2_*.json`, `q2_by_object.txt`, `q4_*.json`, `thing_s1338.png`,
  `pk_clutter/` (rebuilt clutter package)
