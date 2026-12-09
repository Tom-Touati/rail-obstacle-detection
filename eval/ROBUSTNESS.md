# Robustness suite: different objects, clusters, lighting, weather, camera mount, sensor

Goal: check the algorithm on data unlike the one ride it was built on, to see what a deployment would face.
[Audit AS1 / AT1-AT4, checked (DECISIONS #53, eval/out/control_scenA_nopaste.md): with scenario A's radar but the original ride images, the real near person alarms as on the ride and scenario A's 41.6 s of false alarms fall to 0 s; scenario A's re-rendered images cause both; re-encoded rides without pastes show no false alarms, so the false alarms most likely come from the pastes, while the person result may be a small delay cut off by the scenario ending at 400 m (AU1-AU2).] No parameter of v13/v15 was set on these packages, except that the clean ride and scene A informed one change (#30; audit XX4). They are not fully independent, though: scenes C-G reuse ride frames 0-449 (also used for the confidence-table fit, #27) and the ride's radar tracks (audit AE2). v16 (camera-mount drift tracker, `DECISIONS.md` #41) was written after
seeing the ride's pitch condition; its intended held-out test is the pitch condition of scenes A, F, G, but those use frames 0-449, the same frames its drift reference (-3.63 px) was fitted on, so the test is only partly held out (audit AE1); there coverage falls 0.55 -> 0.42 and false alarms reach 42.2 s, the scenes' clean level being 41.6 s. The latch experiment
(v16L, #40) was written after seeing scenes C-E and was dropped.

## 1. What was built

**Objects and radar (scenes C-G, `eval/synth_objects.py`, `eval/inject_synth2.py`).** Each object is pasted at the
position of a radar track that is a *transplant of a real radar track* of a comparable object: at every radar report
the real track's entry at the nearest range gives measured or stale, RCS and range residual, so detection range, gaps,
staleness and noise are real. Appearance: real cut-outs (two people, an orange mesh barrier from frame 740) or drawn
objects whose look is estimated from the scene (surveying tripod, 0.6 m concrete block with ballast texture, 0.9 m
dark-blue drum). Placement follows the real track geometry (hindsight INS path, calibrated camera, body pitch).

| scene | content | radar source |
|---|---|---|
| C | block 0.6 m on the track; tripod; a radar track with nothing visible (ground feature) | T2, T0, T2 |
| D | orange barrier; drum; a person 3 m **beside** the track (non-hazard) | T4 (only < 109 m), T0, T3 |
| E | person and drum side by side at one position; small block 0.3 m | one T3; T2 |
| F | 4 random objects (kind, size x0.7-1.3, position 450-900 m, lateral +-0.7 m), seed 37 | per kind |
| G | clusters: 3 objects within 12 m; a block 10 m before two persons side by side; a person 4 m behind another | T3+T4; T3; T1 |

Objects in one cluster share one label at the nearest object (the range that matters for braking).

**Conditions (`eval/stress.py`).** Every frame of a package is re-rendered and re-segmented on the GPU; INS, radar
and labels are unchanged. dusk; night (headlight cone, noise, JPEG q75); overcast (low contrast); fog (visibility
800 m, haze by depth from the calibrated ground model); rain (V 4 km, streaks, blur); low-sun glare; camera pitch
+0.25 deg, roll 1.5 deg, yaw 0.5 deg (an uncorrected mount drift); blur + JPEG q50. Applied to the **real ride** (the
real people and labels) and to scenes F, G (A if time allowed). Example frame per condition: `eval/out/stress_conditions.png`.

**Driver.** `eval/run_suite.py` (segmentation on the GPU, scoring with `eval/own_eval.py`), summary
`eval/suite_table.py` -> `eval/out/suite_table.md`. Crops per object and range: `eval/show_synth.py --scene <scen>`.

## 2. Results

All 48 packages (ride, scenes A-G, ride / F / G / A under 10 conditions) x v13, v15 (submitted until 2026-12-09), v16 (submitted since, DECISIONS #54); tables in
`eval/out/suite_table.md` (per package and object) and `eval/out/suite_by_condition.md`.

[Note added 2026-12-09, audit VV1: the "ride cov 0-400" column averages the two people and the tripod. Overcast,
glare and roll look better than clean only because the tripod's coverage rises (0.49 clean; 0.87 / 0.73 / 0.68); under
overcast the far person falls to 0.88 (`eval/out/prod_table.md`, per-object cov3).]

**By condition** (person m = mean first sustained person range of the person labels; cov = share of 0-400 m frames
alarmed at >= 0.3, all hazard labels; FA = seconds with an alarm on a non-hazard or on nothing; scenes = F, G, A,
whose FA is mostly scene A's phantom radar track):

| condition | ride person m (v15 / v16) | ride cov 0-400 | ride FA s | scenes person m | scenes cov 0-400 | scenes FA s (sum) | scenes |
|---|---|---|---|---|---|---|---|
| clean | 434 / 434 | 0.83 / 0.83 | 0 / 0 | 185 / 185 | 0.40 / 0.40 | 41.6 / 41.6 | scenF, scenG, scenA |
| overcast | 428 / 428 | 0.92 / 0.92 | 0 / 0 | 272 / 272 | 0.46 / 0.46 | 16.8 / 16.8 | scenF, scenG, scenA |
| glare | 403 / 403 | 0.91 / 0.91 | 0 / 0 | 182 / 182 | 0.42 / 0.42 | 40.4 / 40.4 | scenF, scenG, scenA |
| rain | 335 / 335 | 0.78 / 0.78 | 0 / 0 | 322 / 322 | 0.48 / 0.48 | 27.6 / 27.6 | scenF, scenG, scenA |
| dusk | 295 / 295 | 0.52 / 0.52 | 0 / 0 | 250 / 250 | 0.38 / 0.38 | 25.8 / 25.8 | scenF, scenG, scenA |
| blur_jpeg | 277 / 277 | 0.56 / 0.56 | 0 / 0 | 248 / 248 | 0.41 / 0.41 | 0.0 / 0.0 | scenF, scenG, scenA |
| night | 201 / 201 | 0.36 / 0.36 | 0 / 0 | 118 / 118 | 0.22 / 0.22 | 13.6 / 13.6 | scenF, scenG, scenA |
| fog | 155 / 155 | 0.30 / 0.30 | 0 / 0 | 93 / 93 | 0.20 / 0.20 | 6.8 / 6.8 | scenF, scenG, scenA |
| roll | 396 / 396 | 0.89 / 0.89 | 0 / 0 | 194 / 194 | 0.41 / 0.41 | 33.2 / 33.2 | scenF, scenG, scenA |
| yaw | 405 / 405 | 0.83 / 0.83 | 0 / 0 | 208 / 208 | 0.43 / 0.43 | 46.8 / 46.8 | scenF, scenG, scenA |
| pitch | 95 / 430 | 0.82 / 0.69 | 40 / 1 | 126 / 278 | 0.55 / 0.42 | 45.0 / 42.2 | scenF, scenG, scenA |

[Note, audit AG1: the scenes' 278 m under pitch with v16 exceeds the clean 185 m because v16 gives person labels that clean never gives (scene A's P2 (lower body cropped, no occluder) from 485 m, scene G's G2 pair from 385 m instead of 161 m; suite_table.md): the pasted people are real, but their image support at 485 / 385 m is doubtful, and the mean counts misses as 0 m: scene A's P2 going from a miss to 485 m (while P1 falls 310 -> 250 m) accounts for about 71 of the 93 m excess (audit AH1). Scene A's clean false-alarm level is 41.6 s.]

v16 equals v15 everywhere except under pitch drift (by construction: the tracker does not act on the clean ride, whose
output is byte-identical to the submitted file). Under pitch, v15's higher *coverage* is false support: wrong rows
match unrelated blobs (the ride's tripod 0.49 -> 0.77, scene A's cropped P2 (no occluder) 0.07 -> 0.76); v16 removes these, but
overshoots for the tripod (0.20, clean 0.49) and leaves scene A's P1 below clean (audit AG2).

**New scenes, clean conditions (v15)** (hazards alarmed / mean first sustained alarm m / mean person m / cov 0-400 /
FA s / AUC):

| package | sol | alarmed | alarm m | person m | cov 0-400 | FA s | AUC |
|---|---|---|---|---|---|---|---|
| scenC | v15 | 0/2 | 0 | - | 0.00 | 0.0 | 0.704 |
| scenD | v15 | 2/2 | 288 | - | 0.46 | 0.0 | 0.916 |
| scenE | v15 | 2/2 | 455 | 278 | 0.66 | 0.0 | None |
| scenF | v15 | 4/4 | 307 | 272 | 0.48 | 0.0 | None |
| scenG | v15 | 3/7 | 185 | 129 | 0.31 | 0.0 | None |

Scene C: block and tripod never alarmed (camera blind to them, radar alone stays a caution). Scene D: barrier only
from ~90 m (radar from 109 m), drum from ~480 m. Scene E: the person + drum pair from ~430 m (person from ~290 m); the
0.3 m block only through a neighbour's blob. Scene G: each cluster reported once at the radar range; members a few
metres behind are not reported separately (3 of 7 labels), the block 10 m in front of two persons is missed.
Crops: `eval/out/synth_sheet_scenC.png`, `_scenD.png`, `_scenE.png`, `_scenG.png`.

## 3. Findings that matter for deployment

Ordered by how much they matter for a deployment. "person m" = first sustained range classed person at
confidence >= 0.3; numbers are v15 (submitted until 2026-12-09; v16 since, same ride output) unless marked; full tables in section 2.

1. **Closed-vocabulary segmentation hides unknown obstacles.** Mask2Former (Mapillary Vistas) labels a drum
   "Traffic Sign" far away and **"Rail Track" from ~140 m**; a 0.6 m grey block and a thin tripod are "Rail Track" at
   every range (`eval/out/synth_sheet_scenC.png`, `_scenD.png`). The camera then sees nothing there, and its
   "nothing visible" evidence pushed a confirmed drum from 0.98 to the 0.16 caution at 100 m. Radar-tracked objects
   that the camera cannot see stay cautions (< 0.3) at every range (block, tripod: never alarmed). A latch that keeps a
   once-confirmed object at alarm level (v16L) fixes the drum (0-400 m coverage 0.69 -> 1.0) but also locks in the
   phantom radar track after unrelated blobs push it up once (+16 s false alarms in scene A under rain / dusk), so it
   was not kept: holding an alarm needs the camera to see the object, not just to have seen something there once.
   **Needed for deployment:** an open-set obstacle cue (anomaly score from the segmenter's per-class outputs, e.g.
   RbA, or a dedicated obstacle model), and a policy for persistent radar-only tracks inside braking distance.
2. **Camera-mount drift.** A 0.25 deg pitch change moves every ground row by 20 px: on the real ride the people are
   classed person only from **95 m** (434 m clean) and false alarms rise to **40 s**. v16's drift tracker (horizon from
   the rail-band width, gated by the radar, change against a clear-track reference) restores **430 m** and **1.4 s**,
   leaves the clean ride byte-identical, and under pitch takes scene G's false alarms 18 -> 0 s but makes scene A worse than v15 under pitch (false alarm 8.4 -> 42.2 s, coverage 0.76 -> 0.35; suite_table.md), i.e. back to about its clean level (41.6 s, 0.42; scenes' clean coverage 0.40; audit AH2); scene F's false alarms also fall 18.6 -> 0 s (audit AI4); scenes A/F/G share the drift-fit frames, so none is unseen. On the ride under pitch v16's mean coverage is 0.69 (v15 0.82, clean 0.83) (audits AF1, AF2); per object, near person / far person / tripod 1.00 / 0.87 / 0.20 (v15 0.88 / 0.80 / 0.77, clean 1.00 / 1.00 / 0.49): v16 covers the people better than v15 and, against v15, the whole drop is the tripod; against clean the far person also falls 1.00 -> 0.87 (audits FA2, GA1).
   Roll 1.5 deg and yaw 0.5 deg cost little (person 396 / 405 m): the track centre is followed in the mask.
3. **Lighting and weather shorten the camera's reach, not the radar's.** [Overcast 428 m is a mean: the near person is labelled earlier than clean (469 vs 437 m single-frame), the far one later (385 vs 427 m); audit VV2.] [Caveat added 2026-12-09, audits SS1-SS2, TT1-TT2: the "scenes person m" column averages with a missed person
counted as 0 m, so it mixes detection rate with range. On the synthetic scenes, overcast, rain, dusk and fog all make some person
labels appear earlier than clean and others later (single-frame first person label at conf >= 0.3, not the sustained
values of the table; dusk: scene A P2 never -> 426 m, G3 200 -> 337 m; fog: G1 152 -> 319 m, while F R2 347 -> 109 m; scene A P2, lower body cropped (no occluder), never -> 451 m under both;
scene G G2 159 -> 344 / 339 m, G3 200 -> 275 / 451 m; scene F R1 193 -> 457 m in rain), probably false person evidence,
as with the 128 tripod rows called person in rain on the ride. Scene G also gets false alarms under weather (clean 0 s;
overcast 3.2, rain 2.6, dusk 2.0, fog 0.4 s). "No condition produced false alarms" below holds for the ride only.] Person range on the real ride: overcast 428,
   glare 403, rain 335, dusk 295, blur + JPEG q50 277, night (headlight) 201, fog (V 800 m) 155 m, against 434 m
   clean. No condition produced false alarms with v15/v16 on the ride. The alarm itself comes from the radar track and
   needs camera support; with less camera evidence the share of 0-400 m covered at >= 0.3 falls to 0.30 (fog) and
   0.36 (night).
4. **The 0.3 alarm level sits 0.03 above the radar-only confidence (0.27).** Faint camera cues (band width) push
   radar-only objects across it, which is why first alarms at night appear at 900+ m: a margin effect, not detection.
   A deployment should separate "radar track, unconfirmed" from "alarm" with a real margin.
5. **Clusters are reported once, at the radar's range.** Three objects within 12 m, two people side by side and a
   person 4 m behind another each give one report at the radar range; fine when the nearest member is the radar
   target. When the nearest member is invisible to both (a grey block 10 m before two people), the report is 10 m
   too far. Radar range resolution and camera foot rows cannot separate members a few metres apart beyond ~300 m.
6. **Late radar.** A barrier the radar sees only below 109 m (signature of the real weak track T4) is not reported
   before ~90 m although it is visible from ~350 m: camera-only objects must be persons.
7. **Beside the track is handled.** A person 3 m beside the track with its own radar track stays a caution (0.16-0.25).

## 4. External data: OSDaR23 and RailGoerl24 (fetched 8 Dec)

Both come from data.fid-move.de, whose bot check refuses scripted downloads; the files were fetched in the browser
(the check runs there by itself; nothing was bypassed). Only camera-side tests are possible: neither dataset has a
range-only radar like ours (OSDaR23's radar is a bird's-eye image), and OSDaR23 clips are 1 s long.

**OSDaR23, camera geometry transplanted** (DECISIONS #43; `eval/external/`, summary `eval/out/osdar23_summary.md`,
overlays `eval/external/osdar23/<seq>/sheet.jpg`). Its centre RGB camera (f 4609 px, 2.05 m, level) is close to ours,
so frames are undistorted, rescaled to f = 4655 px and cropped to 1280x720 with the straight-ahead point at our
vanishing point; the solution's camera code runs unchanged with the new F = f h. Truth from lidar cuboids, 3D track
polylines and 2D boxes. 11 sequences: station platforms (Ruebenkamp, Ohlsdorf, signals station), a construction site,
a turnout (calibration), fire and smoke, a squirrel on the track, a curve under a bridge, a sharp curve, a switch,
an underground approach.

| check | result |
|---|---|
| ego band on single track (3 clips) | every frame within 0.75 m to 75-100 m |
| ego band where tracks run side by side / at a turnout (3 clips) | 0-2 of 10 frames within 0.75 m at 30-50 m: the segmenter merges adjacent tracks and ballast into one "Rail Track" run and the band follows its middle |
| sharp curves (R ~ 190 m, underground approach) | ego track leaves the 17 deg view beyond ~30-50 m |
| person segmentation, 339 boxes | recall 0.47 / 0.64 / 0.82 / 1.00 at 14-30 / 30-60 / 60-120 / >= 120 px |
| squirrel on the track, 31-36 m | never segmented |

A rail-head follower built to fix the multi-track case (#44) won on its development clips (117/148 vs 51/148
within 0.75 m) and lost on five fresh held-out clips (46/131 vs 80/131) where the route turns ahead of the train. It
is not adopted; the held-out split is what showed it.

**RailGoerl24** (DZSF / TU Dresden, staged scenes at a rail test site, 2024, CC0; 12,205 annotated Full-HD frames,
61 scenarios; every 2nd frame used: 5,993 frames, 16,490 person boxes). Nothing here was used to choose anything.
Its camera is a wide lens about 2.6 m up (f ~ 913 px at 1280x720, five times shorter than ours), so a person at
40 m is ~40 px tall, about what our camera sees at 200 m. Scripts: `eval/external/railgoerl_eval.py` (segmenter
person recall), `railgoerl_e2e.py` (the solution's camera stage, unchanged), `railgoerl_sheet.py` (contact sheets);
outputs `eval/out/railgoerl24_summary.md`, `eval/out/railgoerl24_e2e.md`.

*Segmenter person recall* (person pixels on >= 50 % of the box rows; lying: rows or columns):

| box height px (1280x720) | < 14 | 14-30 | 30-60 | 60-120 | >= 120 |
|---|---|---|---|---|---|
| n | 602 | 3723 | 7482 | 2451 | 1914 |
| recall | 0.11 | 0.58 | 0.77 | 0.99 | 1.00 |

Close to OSDaR23 (0.47 / 0.64 / 0.82 / 1.00). By scenario (boxes >= 14 px): backlight 0.91, hi-vis 0.96, costumes
0.93, crouching 0.84, children 0.75 (median 37 px), groups 0.79, **lying 0.61**, persons by the train passing 0.91.
0.32 unmatched person blobs per frame (the annotation is partial; how many are real bystanders was not counted).

*End-to-end camera stage.* Per scenario (one fixed camera setup each) the horizon, vanishing column and camera
height are measured from the segmented rail band alone; the lens is calibrated once, on the four NSZ10 scenarios
(person on the track at a nominal 10 m), and everything else is a test. On-track = annotated foot within 1.0 m of
the measured band; the solution then runs `FrameView.cues` at that range. 21 of 60 scenarios are excluded
because their band-derived camera height is > 0.3 m from the median: the band merges a second track or a switch
there (finding 8 again: Fuzzy/Kinder scenes, Weichenstellung, the curve where the lying-person scenes were shot).
On the 39 clean scenarios:

| on-track person, box height px | 14-30 | 30-60 | 60-120 | >= 120 |
|---|---|---|---|---|
| n | 599 | 629 | 232 | 226 |
| seen on the corridor as a person | 0.32 | 0.84 | 0.97 | 0.99 |

Backlight 0.95, hi-vis 0.90, groups 0.92, costumes 0.86, crouching 0.51, people crossing 0.58. **On all 60
scenarios** the same rates are 0.28 / 0.44 / 0.67 / 0.75 (>= 30 px: 0.54 vs 0.90 on the clean ones): the excluded
scenarios hold every children, group-on-track and lying scene, so the clean figures describe single-track scenes
only. Truth and cue use the same segmented band, so this measures detection given the right range and track, not
corridor localisation (OSDaR23, with lidar truth, is that test).

*Bystanders* (clean scenarios, >= 14 px; per-person records re-run by the audit, `reviews/eval_audit.md` E2):

| person beside the track | n | put on the corridor |
|---|---|---|
| 2.5-8 m off, nobody within 2.5 m of the track inside the cue's foot-row window ("isolated") | 965 | 0.009 |
| 2.5-8 m off, someone within 2.5 m of the track inside that window | 918 | 0.65 |
| 1.6-2.5 m off (just outside the 1.6 m corridor), all / isolated | 709 / 414 | 0.36 / 0.036 |

`cues(Z)` tests a range, not a person: whatever stands on or near the track inside the range window is credited. So
a lone bystander is rarely placed on the track, but a bystander near someone at the track edge usually is, and a
person just outside the corridor is placed inside it 4 % of the time when alone. The isolated-only rule was set after
the first run (all scenarios: 926/3863 = 0.24 put on the corridor before any exclusion); it defines what the 0.9 %
means and does not show that bystanders are handled. How wide the range window is, is itself a finding (11).

*Range from the foot row* against the nominal 10 / 40 / 80 m markings, static scenes (person standing at the mark;
the Crossing scenes are left out here because their on-track person is someone crossing near the camera): 10 m
correct (calibration scene type), 40 m -> 30.0-33.2 m (NSZ40, NSZ2_40, hockend_40), 80 m -> 46.9-57.1 m (NSZ80 53.5,
NSZ2_80 46.9, hockend_80 57.1 m). The cause is **unexplained**. The audit (E3) pointed out that the horizon here comes
from a band-width fit, the method rejected on our camera for a 10-20 px bias (#9). The deciding check it proposed,
a horizon from rail-line convergence (`eval/external/railgoerl_vp_check.py`, `eval/out/railgoerl24_vp_check.md`),
does not settle it: the two horizon estimates differ by 2-14 px on the same setup, 40 m stays at 31-33 m, 80 m moves
from 53.5 to 70.1 m on NSZ80 but not on NSZ2_80 (45.4 m). Candidates left: horizon estimation, lens distortion
(no intrinsics published), nominal markings not measured from the camera. What it does show is how fragile
foot-row range is on a short lens: a few pixels of horizon move the 80 m estimate by 20-30 % (finding 11).

*Objects on the track* (bicycles, the only annotated objects; `eval/out/railgoerl24_summary.md`): a bicycle standing
on the track is non-background on >= 50 % of its box rows in 77 % of 82 boxes; a bicycle lying flat between the rails
in 11 % of 65 (91 % of its box labelled 'Rail Track'): the closed-vocabulary absorption seen in our synthetic block
and drum (#38) and the OSDaR squirrel, on real footage. **Lying persons**: segmenter recall 0.61, and far lying
people are not segmented at all (contact sheet `eval/external/railgoerl24/sheet_Liegend_*`). The camera stage was
not tested end-to-end on them (all lying scenes fall in the excluded geometry); by design its person cue needs a
blob of >= 25 % of a standing 1.7 m height at that range, which a lying person often is not.

**New deployment findings** (add to section 3): (8) the ego-track band assumes the "Rail Track" region is one
track; in stations and at turnouts it is several, so the camera corridor is wrong by 1-2 m at 30-50 m and the
person/blob cues are read in the wrong place: a deployment needs rail-head-level track following with switch
awareness (route from the map or interlocking). (9) With a +-8.5 deg half view the track on a curve of radius R leaves the image at
about Z = 0.3 R (lateral Z^2 / 2R = 0.15 Z): ~57 m at R = 190 m, ~90 m at R = 300 m (seen at 30-50 m in the clips):
a second, wider camera (or pan) is needed on curves. (10) Lying people and flat objects: the person cue assumes a
standing height and the segmenter labels a flat object between the rails 'Rail Track', so both are radar-only
(RailGoerl24). (11) Pixel tolerances and foot-row range do not transfer between lenses: the horizon jitter allowance (2 x 3.7 px + 2 px)
is +-1.4 m of range at 40 m on our camera (F = 10,572 px m) but +-6.4 m (16 %) on RailGoerl24's lens (F ~ 2,370);
with the 5 m range gate the cue's window there is about +-11 m (28 %), and a few pixels of
horizon error move the 80 m range by 20-30 % there (two horizon methods disagree by that much on RailGoerl24; the
cause of its under-range is not resolved). A new vehicle needs its own lens model, undistortion and surveyed range
targets, and its tolerances set in metres.
