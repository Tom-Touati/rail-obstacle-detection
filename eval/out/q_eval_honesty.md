# Occlusion testing and paste realism: what exists, what is missing, and a GPU plan

Written 2026-12-09 by a review agent. Read-only review: no existing file was changed, `evaluate.py` was neither read
nor run, and nothing ran on the GPU. Each section separates **what exists** (with file:line and numbers) from
**proposals**. The companion table of constants is `eval/out/magic_numbers.md`.

---

## 1. Occlusion: was it tested honestly?

### 1.1 What exists: every occlusion-like case that was tested

| # | case | hidden from | data | how it was built | result (file:line) | honesty note |
|---|---|---|---|---|---|---|
| O1 | Far person radar-shadowed by the near person from 361 m (track T1 measured, then stale repeats) | radar only; the camera still sees the far person (the two stand 25 m apart) | real ride | real | Kept through the staleness: coverage 1.0, first alarm 427 m (REPORT.md:15, PRODUCTION_CONDITIONS.md:67). With STALE_DROP_S 10 s: continuity 0.772 and 96 FA frames; 30 s: 0.929 (sens.md) | **In-sample.** STALE_DROP_S = 60 s was chosen knowing that this track goes stale (DECISIONS.md:39, class L). PRODUCTION_CONDITIONS.md:67 lists the evidence as "R + S" without saying the R part tuned the parameter. |
| O2 | Scenario A **P2**: lower 60 % "hidden", radar stale below 350 m | camera partly, radar stale | synthetic | `keep_top=0.4` **crops** the paste and lifts it (inject_synth.py:80-86, 219, 221). **No occluding object is drawn**: the rail band and ballast stay visible where the legs would be, so a torso floats above the track. | First row 787 m, never a person, ≥ 0.3 in 13/119 frames at 200-400 m and 0/70 below 200 m. v11 dropped it once stale; v13 keeps it as a 0.16 caution (REPORT.md:88; suite_table.md:242-245: coverage 0.07) | Reported honestly as "a development result: v13 was made for this case" (REPORT.md:88). But calling it "hidden (as behind a low object)" (inject_synth.py:13) overstates the test: it is a truncated paste. The solution's `occluded()` rule (camera.py:277-286), which needs a **nearer blob** in front, can never fire on it. |
| O3 | Scenario B **P3**: no radar track at all | radar | synthetic | no track (inject_synth.py:223-226) | camera-only first at 199 m, 0-200 m coverage 43/119, 1 ID switch, range up to 25 % off (REPORT.md:90) | honest |
| O4 | Scenario B **P4**: radar starts at 250 m | radar (late) | synthetic | `start_Z=250` | first 236 m, as a person 155 m (REPORT.md:91) | honest |
| O5 | Scene D barrier on the weak T4 radar pattern (radar only below 109 m) | radar (weak return) | synthetic | T4 transplant (inject_synth2.py:147-150) | reported only from ~90 m although visible from ~350 m (ROBUSTNESS.md:125-126) | honest |
| O6 | Scene G: **G3 person 4 m behind another** (one track, the shadowed T1 pattern); **G2 block 10 m in front of two persons** | camera overlap + radar (one track per cluster) | synthetic | far-first paste order (inject_synth2.py:87), labels per position (:104-119) | G3_behind **never reported** in any of the 10+ conditions; G2_block never reported (suite_table.md:346-357). Cluster reported once at the radar range; report 10 m too far when the nearest member is invisible (ROBUSTNESS.md:84, 120-124) | Mostly honest. "Fine when the nearest member is the radar target" (ROBUSTNESS.md:122) is a framing choice: the person behind is never reported separately. |
| O7 | Radar faults on the real ride: half the reports dropped, an 8 s outage every 30 s, two ids swapped, clock ±500 ms, six still phantoms | radar | real ride + simulated faults | eval/radar_faults.py | Drop / outage / swap: first alarm moves ≤ 19 m, no new FA. Clutter: 14.0 s under alarm, 143 s of rows (radar_faults.md:3-12) | honest; the planned new-id / reused-id case is untested (PRODUCTION_CONDITIONS.md:348, 365) |
| O8 | **Image occlusion borrowing (found by accident):** a still phantom radar track 140-165 m behind the real people | none (nothing is there) | real ride + phantom track | moving_radar_check still control | 133 frames, 26.4 s under alarm at up to 0.98. The phantom's ground row lies on a nearer person's body in 133/133 frames: "consistent with occlusion", margin as small as 11.4 px (PRODUCTION_CONDITIONS.md:306-322; audit AA1, BB2, FF2, GG1) | Honest after several audit rounds, but it shows the opposite of REPORT.md:23-24 ("a nearer blob covering the spot means not observable"). `occluded` only applies when **no** blob is assigned (camera.py:316), so a nearer person's body assigned to the phantom counts as **positive** evidence. |
| O9 | Lens dirt: 6 blurred, 50 % opaque blotches (stress.py:25) | camera, partly, everything | ride + scenes | stress.py:95-100 | ride: far person 388 m first alarm, 301 m as a person, coverage 0.73 (prod_table.md:27-30) | honest |
| O10 | Night / weather on P2 | camera | synthetic | stress.py | night: P2 lost; dusk, fog, rain: P2 named a person at 424-453 m although clean never does (ROBUSTNESS.md:110; audit AH1) | honestly flagged as "probably false person evidence" |
| O11 | OSDaR23 persons with an **occlusion attribute** | camera | external | osdar_prep.py:125, 145 store `occlusion`; osdar_eval.py:128-131 **prints** recall by occlusion level | **Not reported.** The breakdown never reaches osdar23_summary.md, and `osdar23/persons2d_all.json` is an empty list. The 339-box recall (osdar23_summary.md:40-48) pools about 150 person annotations at ≥ 25 % occlusion (from the sequences' truth.json: seq 13 has 30 at 75-100 %; seq 14 has 96 at 25-99 %; seq 3 has 21) with unoccluded ones | Not optimistic: pooling lowers recall. But the one real occlusion dataset in hand was never stratified. "Misses are mostly people in a dense platform crowd" (DECISIONS.md:138) is the occlusion effect, unquantified. |
| O12 | RailGoerl24 | camera | external | only the `truncated` (image-border) flag is read (railgoerl_eval.py:53); 322 of 16,638 boxes are truncated and are excluded (railgoerl_eval.py:96, 101; railgoerl_e2e.py:78, 131) | No occlusion breakdown. Every group-on-track scene, where people hide each other, is **excluded** from the end-to-end test for band geometry (DECISIONS.md:140) | The headline "on-track persons ≥ 30 px seen 0.84-0.99" comes from clean scenarios; REPORT.md:132 also gives "all 0.44-0.75". Honest, but person-on-person occlusion is exactly what was excluded. |
| O13 | The `occluded()` rule itself (camera.py:277-286; confidence.py:63-64; DECISIONS #16) | – | – | – | **Never measured.** No script in eval/ or eval/out reads the `occluded` cue, so its firing rate, its correct and false firings, and its effect are unknown | REPORT.md:23-24 states the mechanism as part of the design without evidence. DECISIONS #16 still says "partly hidden objects (top fits, bottom hidden) still count", although #25 removed that rule (DECISIONS.md:23 vs :87): a stale entry. |

### 1.2 What was NOT tested

1. **Radar and camera occluded at the same time.** P2 combines a stale radar with a **truncated** paste, not with an
   occluder in the image. Nothing tests a person standing fully behind a nearer object while the radar is also
   shadowed, for 30-120 s. Weakness 2 in REPORT.md:123 states the expected outcome (caution only, never an alarm)
   without a direct test.
2. **A real occluder in the image.** No paste draws an occluder (block, platform edge, parked trolley, bush) in front
   of a hazard, except G2 (the block in front of the persons is shorter than they are) and G3 (person behind
   person). So `occluded()` has never had a case built for it.
3. **Occlusion by vegetation, a curve, a cutting or a platform.** Not tested. The ride is nearly straight. OSDaR23
   `19_vegetation_curve` shows the track leaving the 17° view beyond 30-50 m (DECISIONS #43), and
   `18_vegetation_switch` has vegetation, but neither has an annotated hazard on the corridor.
4. **Objects that emerge from behind an occluder** (a person stepping out from behind a mast, a bush or a parked
   vehicle). The radar track would start late and the camera would see part of the body first. Not tested. The
   nearest case is P4 (radar from 250 m), which is visible throughout.
5. **Semi-transparent occluders** (mesh fence, sparse foliage, rain or snow curtain). Not tested, apart from lens
   dirt (O9).
6. **Occluder with its own radar track in front of a hidden object with none**, the inverse of O8: does the hidden
   object borrow or lose evidence? Not tested.
7. **Occlusion stratified on external data** (O11, O12). The data is on disk and the segmentation exists.
8. **Phantom-behind-object as a systematic test.** O8 was found by accident in 1 of 9 placements. The false-alarm
   rate as a function of the gap behind a real object was never measured.
9. **A person hidden at a mapped structure**: the map prior removes 1 log-odds and the floor (perception.py:139-140).
   This was planned (PRODUCTION_CONDITIONS.md:205, test 10) but not run.

### 1.3 Verdict on honesty

Mostly honest, with **four framings that read better than the evidence**:

- **(a)** REPORT.md:23-24 and DECISIONS #16 present "a nearer blob covering the spot means not observable" as a
  working mechanism. It was never measured (O13). The one observed occlusion effect, O8, is the opposite: evidence
  borrowed from the occluder.
- **(b)** "Lower body hidden" (P2) is a truncated paste with no occluder (O2), so it does not test what its name says.
- **(c)** The ride's radar shadowing (O1) is used as robustness evidence ("R + S", PRODUCTION_CONDITIONS.md:67),
  although STALE_DROP_S was set with that track in view.
- **(d)** The external person numbers exclude truncated boxes and every group-on-track scene, and the OSDaR23
  occlusion attribute was computed and then dropped (O11, O12). This hides how occlusion affects recall rather than
  inflating a number.

What is reported plainly: P2's caution-only outcome, that v13 was built for P2, G3_behind never reported, clusters
reported once, and the phantom-behind-people alarm (after audits).

### 1.4 Recommended tests (proposals)

| id | test | GPU? | build | pre-registered pass mark |
|---|---|---|---|---|
| R1 | **Stratify OSDaR23 by occlusion** | no (segmentation exists) | rerun `osdar_eval.py` for all 11 sequences and write recall by `occlusion` (0-25 / 25-50 / 50-75 / 75-99 / 100 %) × height bin to a file; fix `persons2d_all.json` | report only; expect recall to fall with occlusion. State the 50-75 % recall in REPORT. |
| R2 | **RailGoerl24 person-on-person overlap** | no | from truth.json boxes: overlapped (IoU > 0 with a nearer box, judged by lower foot row) vs isolated, recall by height | report only |
| R3 | **Measure `occluded()`** | no | run `eval/run_debug.py` on the ride and the existing scenes; count frames where `cues['occluded']` is True, with the object behind and the occluder named | its firing rate must be reported. Pass: it fires on ≥ 50 % of G3_behind frames and on < 1 % of clear-track queries |
| R4 | **Phantom behind an object**, systematic | no (radar only; ride segmentation cache) | still phantom tracks 15 / 30 / 60 / 100 / 150 m behind each real person and the tripod, 4 noise patterns | ≤ 2 s under alarm per placement (the clutter bar); report the rate vs the gap |
| R5 | **Real occluder + stale radar** (replaces P2) | yes | new `eval/inject_synth4.py` (do not edit inject_synth*.py): a 1.0 m block or barrier drawn at s − 5 m and s − 15 m in front of a full person paste at s; radar: T1 pattern (stale below 361 m) for the person, T0 or none for the occluder; variants where the occluder hides 40 / 70 / 100 % of the person's height | Person row present in every frame until passed (≥ 0.16), range within max(5 m, 3 %). **No alarm transferred:** the hidden person's confidence must not exceed the occluder's by > 0.1 when it is fully hidden. Report the alarm range honestly (expected: none). |
| R6 | **Emergence** | yes | a person paste that is absent, then half visible beside a mast (lat 2.0 → 0.3 m over 3 s) at 150 / 300 m; radar transplanted from T4 (late start) | first alarm ≥ braking distance at line speed (about 100 m at 8.5 m/s with margin; state the figure) |
| R7 | **Semi-transparent occluder** | yes | foliage or mesh overlay at α 0.4 / 0.6 in front of a person (uses the opacity machinery of section 3) | first person range ≥ 0.7 × unoccluded |
| R8 | **Occluded at a mapped structure** | no | a scene A P1 copy within 5 m of the mapped crossing in `osm_infra.json` | person still alarmed by 200 m (the existing PRODUCTION_CONDITIONS test 10 bar) |
| R9 | **Simultaneous outage**: radar outage window (radar_faults) placed while the far person is shadowed and the camera is degraded (night) | no for the radar part; night packages exist | combine the existing packages | row kept, range error < 3 m after 30 s stale |

---

## 2. Magic numbers

See `eval/out/magic_numbers.md`: 88 numbers or number groups. **49 are flagged**: 12 tuned on the ride with labels
in view, 1 tuned on synthetic data, 36 hand-set without outside support. 6 are inert and 33 are supported.

---

## 3. Paste opacity and resolution

### 3.1 What exists

- **Compositing.** `paste()` (inject_synth.py:73-93) does straight alpha blending, `a·fg + (1 − a)·bg`. Alpha is the
  binary Mask2Former person mask, eroded 3×3 (inject_synth.py:58-59), or a hard 255 alpha for the drawn objects
  (synth_objects.py: drum :81, pole :119, beam :130, box :156; tripod and branch have anti-aliased edges via
  `LINE_AA`). The only softening is a Gaussian σ 0.6 px applied to the BGRA cut-out, alpha included, which feathers
  the edge by about a pixel. **Opacity is effectively 1.0 everywhere. There is no opacity parameter.**
- **Scaling.** `cv2.resize` with INTER_AREA when shrinking and INTER_LINEAR when enlarging (inject_synth.py:78), to
  height F·1.75/Z (:114) or F·height·scale/Z (inject_synth2.py:91). Placement is rounded to whole pixels (:84):
  no sub-pixel position.
- **Sources.** Person cut-outs come from frames 700-750, where the people are close and ≥ 60 px tall (min_h,
  inject_synth.py:50), so far pastes are crisp downsamples (audit M11, eval_audit.md:246-250). The drawn objects
  are rendered at 40-500 px.
- **Distance effects.** The blur is σ 0.6 px at every range. There is no atmospheric contrast loss, no noise matched
  to the frame, no shadow, no lighting match and no motion blur. One JPEG q90 re-encode (:37, 117-118).
- **Variety that exists.** Hue shift on half of the fit pastes (:132-134) and on P3. Size scale 0.7-1.3 in scene F
  (inject_synth2.py:137), ×0.5 and ×0.65 in scene I. Whole-frame stress conditions applied **after** pasting
  (stress.py: lowres, blur_jpeg, motion, fog with per-row depth, noise, JPEG 20). These degrade the paste with the
  scene, but only lowres, blur and noise change resolution, and not as a function of distance (fog does depend on
  depth).
- **Evidence that pastes are unrealistic.**
  - The cue table's realism block (`solution/cue_llr.json` "realism"): paste blob-seen rate vs real persons per
    tier: tier 3 **0.38 vs 0.06** (real 95 % CI 0.03-0.12), tier 4 **0.70 vs 0.33** (0.25-0.41). Pastes are seen
    too often at mid range and too rarely up close: tier 6 0.59 vs 0.83, tier 7 0.83 vs 0.93.
  - The fix was to recalibrate the table to the real persons (DECISIONS #18), not to fix the paste model (audit
    M11/M13 remain open).
  - Control `control_scenA_nopaste` (DECISIONS #53): scenario A's 41.6 s of false alarms vanish without the pastes.

### 3.2 GPU test plan (proposal; not run, the server is off)

**Goal.** Measure how the solution degrades as a pasted object becomes fainter (opacity) and less detailed
(distance-matched resolution), and check whether today's crisp, opaque pastes make the held-out scenario numbers
optimistic.

**New code (new files only).** `eval/inject_synth4.py` imports `inject_synth` and `inject_synth2` and adds
`paste_v2(img, cut, u, v, hp, opacity, render)`. It reuses `place()`, the transplanted radar and the labels
unchanged. A new `eval/fit_psf.py` (CPU) measures the image blur.

**Factor 1: opacity α ∈ {1.0, 0.8, 0.6}, plus 0.4 as a report-only stress level.** The effective alpha is
mask·α. α < 1 stands in for low-contrast clothing or material, a semi-transparent occluder, or haze. It is not a
physical model of a solid object; say so in the report.

**Factor 2: resolution render mode.**

- **R0 (today).** INTER_AREA plus σ 0.6. This is the control and must reproduce the existing scene packages byte
  for byte at α = 1.
- **R1 (distance-matched).**
  1. Render the cut-out at 4× the target height.
  2. Convolve with the camera PSF σ_psf(v), measured by `fit_psf.py` from the edge-spread width of the rail-head
     edges at known rows on clear frames 0-449 (CPU, no labels). Optionally add the far person's blob-edge width as
     a check (labels: in-sample, state it).
  3. Downsample by INTER_AREA to the target size, placed at its **sub-pixel** position (warpAffine).
  4. Apply atmospheric attenuation I = I_obj·t + A·(1 − t), with t = exp(−3.912·Z/V). Use V = 20 km for a clear day
     unless `fit_psf.py` measures the rail-band contrast falloff with range. A = the mean sky colour of the frame.
  5. Add sensor noise matched to the frame's flat-patch noise sd.
  6. JPEG q90.
- **R2 (soft sensor).** R1 with 2·σ_psf, the upper bound for defocus or vibration.

**Scenes** (positions and seeds are already pre-registered in the scripts):

- scene A (P1 only, plus the R5 occluder variant)
- scene F (4 random objects)
- scene G (clusters)
- scene I (child, box, rock)
- the fit set (`synth/fit`), for the realism gate only

**Matrix.**

- 3 α × 3 R × 4 scenes = 36 packages
- plus 4 packages at α 0.4 / R1
- plus 3 fit-set packages (R0 / R1 / R2 at α 1)
- = 43 packages × 450 frames = **19,350 frames**

**Solution versions.** Segmentation is per package and independent of the version for the full-frame versions,
so extra versions cost only CPU:

- v16 (submitted)
- v15 (control; same as v16 unless drift)
- v13 (before the map prior)
- v14 (PDA)
- v16L (latch)
- v17d: needs its own crop segmentation (or a live run). Run it on α 1.0 and 0.6 at R1 only: 8 packages.

**Pre-registered pass marks.** Write them into the script's docstring and hash them before the first segmentation.

| id | mark | why |
|---|---|---|
| G0 | R0 at α = 1 reproduces the existing scene results exactly (seg label agreement 1.0) | the new code changes nothing by itself |
| G1 | **Realism gate:** under R1, α = 1, the paste blob-seen rate per tier 3-7 falls inside the real persons' 95 % CI in cue_llr.json (tier 3 0.03-0.12, 4 0.25-0.41, 5 0.44-0.67, 6 0.75-0.89, 7 0.89-0.95), in at least 4 of 5 tiers | if R1 passes, R1 replaces R0 as the reference paste. This uses the labelled persons as a realism target, so say it is in-sample for the injector |
| G2 | **Monotone:** for every hazard, first sustained alarm range and person range at α 0.8 ≤ α 1.0 + 5 %, and at α 0.6 ≤ α 0.8 + 5 %; the same across R0 → R1 → R2 | a fainter or softer object being found earlier means the cue reacts to paste artefacts |
| G3 | **Graceful at α 0.8 (R1):** every adult that alarms at α 1.0 still alarms; first alarm ≥ 0.85 × its α 1.0 range; 0-400 m coverage ≥ 0.85 × the α 1.0 value | |
| G4 | **Floor at α 0.6 (R1):** adults on the track alarm by ≥ 150 m (about the braking distance at 30 km/h with margin; state the deceleration used); non-persons report only | |
| G5 | **False alarms:** time under alarm ≤ α 1.0 value + 2 s for every α and R; person rows on non-persons ≤ 2 × the α 1.0 count | |
| G6 | **Restatement trigger:** if R1 at α 1 cuts the mean first person range of scenes A/F/G by > 25 % vs R0, REPORT's held-out table (P1 308 m etc.) is restated with R1 numbers, and the ride / held-out gap is reported again | |

**Expected cost.**

- Segmentation on the T4: about 0.25 s per frame (DECISIONS #42: 254 ms per frame, 231 ms forward).
  19,350 frames ≈ 81 min, plus rendering and I/O ≈ **1.5-2 h**.
- v17d crop segmentation: 8 × 450 × 0.18 s ≈ 11 min.
- Total ≈ **2 h of GPU**: on the order of a dollar or two of on-demand T4 time (check the current instance price).
- CPU scoring: 43 packages × 6 versions × ~1-2 min ≈ 4-8 CPU-hours. It runs in parallel with the `run_suite.py`
  eval loop, so wall time is about the GPU time.
- Disk: about 43 × 450 JPEG + 2 PNG per frame ≈ 10-15 GB. Clear the frames after segmentation.

**Outputs.**

- `eval/out/opacity/<sol>__<scene>__a<α>_<R>/summary.json`
- one table `eval/out/opacity_table.md`, with α × R × version: first alarm m, person m, coverage 0-400 m, FA s,
  wrong person rows, realism-gate rates
- a sheet of crops per α and R, so a reader can see the pastes

**Order.**

1. `fit_psf.py` and G0 on CPU first (R0 with the cache).
2. Then the 3 fit-set packages, for the G1 realism gate.
3. Only then the 40 scene packages.

If G1 fails for R1, still run the matrix, but report the scenes as "paste realism not established".
