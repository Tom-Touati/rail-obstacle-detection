# Proposed fixes and open problems (from the user's questions, 2026-12-09)

Tracked as GitHub issues (numbers in brackets). Collected from the six research notes and the map-penalty test. Nothing here is built into the submitted v16.
GPU = needs the GPU server (off). Rows are not in priority order; the builder's suggested first two are A1 (silent miss at bridges, cheap) and A2 (main cause of phantom alarms).

## A. Proposed fixes

| # | Fix | Problem it addresses | GPU? | Source |
|---|---|---|---|---|
| A1 (#68) | Keep the 0.16 floor at mapped structures (keep the −1.0 penalty) | A radar-only obstacle at a bridge never alarms and drops out over the last ~240 m | no to build; camera case GPU | map_penalty_side_effect.md, DECISIONS #55 |
| A2 (#70) | Re-estimate P(blob given empty track) on more frames and scenes (currently clipped near 0; measured 10-26 % later in the ride); tier-0 width cue to 0 | One blob frame outweighs 7-11 empty ones, so fake radar objects reach 0.98 | partly (ride frames no; re-encoded rides need re-segmentation) | q_camera.md §4 |
| A3 (#72) | Corridor-overlap test at the object's own range against a measured track centre (not the blob centre against an extrapolated one) | A signal mast confirmed fake radar objects; wide objects judged by their centre | no | q_camera.md §4, q_objects.md §3 |
| A4 (#74) | "Corridor blocker" candidate: any blob overlapping the track, no upper height or 6 m width limit, vetoed only if its bottom is above the rail row | Trucks, buses, rail vehicles, beams, fallen trees are dropped or never candidates | yes to test | q_objects.md §3 |
| A5 (#76) | Read vehicle / animal classes from the segmenter (`vehicle`, `rail_vehicle`, `animal`) | Only `person` / `obstacle` exist; a car is an `obstacle` at best | yes to test | q_objects.md §1-2 |
| A6 (#78) | Strong-return radar term (median RCS over ≥ 5 reports above a threshold set from external radar data, +1 log-odds, not at mapped structures); report 5/7/10/15 dBsm | Big objects first was never built; RCS stored but unused (tripod 21.6 dBsm) | no for radar part | q_objects.md §4 |
| A7 (#80) | Foot/head/width stability as a cue for the person class and camera-only path only | Unstable blobs confirm phantoms (AUC 0.75-0.78 in-sample) | yes to fit (new jittered pastes need segmentation) | q_camera.md §2 |
| A8 (#82) | Scenery memory: blobs seen far off-band before a radar track exists get a low prior of confirming it (OSM signals could help) | Masts and sign boards confirm phantoms | no | q_camera.md §4 |
| A9 (#84) | `RANGE_REF_OFFSET_M` (default 0), set only from the vehicle drawing or an orthophoto survey of the turnouts | Antenna-radar offset is the largest known range bias (likely 1-4 m, assumption) | no | q_sync_geometry.md §3 |
| A10 (#86) | Arc-length object position on a track map | Range + odometer breaks on curves (~5 m at 500 m on a 1000 m radius) | no | q_sync_geometry.md §2 |
| A11 (#88) | Second vision model in parallel: RT-DETR on a corridor crop + depth-plane anomaly; fitted jointly with the current cues | Unknown objects labelled "Rail Track"; small far people | yes | q_vision_models.md; run 2026-12-09 with the frozen protocol: no candidate passed (vision_compare_results.md) |
| A12 (#90) | Vision-language model as an asynchronous yes/no verifier on candidates | Open-world recognition (car, animal, debris, tripod) | yes | q_vision_models.md addendum; CPU pilot finished (q_vision_pilot.md); GPU comparison run 2026-12-09: no VLM passed (vision_compare_results.md) |
| A13 (#92) | Small sync tweaks: least-squares radar offset online; exposure time from the frame grid | Gains < 0.1-0.3 m; not needed for the submission | no | q_sync_geometry.md §1 |
| A14 (#94) | Justify or replace the 49 flagged constants (12 tuned on the ride), first: alarm 0.3 vs radar cap 0.27; κ 0.15 vs data 0.013; cue-table recalibration on the two people; map gate and penalty | Numbers without evidence outside the ride | partly | magic_numbers.md |

## B. Tests proposed (pass marks to be fixed before running)

| # | Test | GPU? | Source |
|---|---|---|---|
| B1 (#96) | OSDaR23 recall stratified by occlusion level (data exists, never written out) | no | q_eval_honesty.md R1 |
| B2 (#98) | RailGoerl24 person-behind-person recall | no | R2 |
| B3 (#100) | Measure how often the "can't see" (occluded) rule fires | no | R3 |
| B4 (#102) | Fake radar object 15-150 m behind each real person / the tripod | no | R4 |
| B5 (#104) | Real occluder in front of a full person with stale radar (replaces P2). **Result 2026-12-09 (GPU batch, PR #180): FAIL** (hidden person takes the occluder's evidence; `eval/out/tests/b5_results.md`). | yes | R5 |
| B6 (#107) | Person emerging from behind a mast. **Result 2026-12-09 (PR #180): FAIL**, 3 of 4 alarmed by 100 m (`eval/out/tests/b6_results.md`). | yes | R6 |
| B7 (#109) | Semi-transparent occluder (foliage, mesh). **Result 2026-12-09 (PR #180): FAIL**, never alarmed behind mesh (`eval/out/tests/b7_results.md`). | yes | R7 |
| B8 (#111) | Occluded person at a mapped structure | no | R8 |
| B9 (#113) | Radar outage while the camera is degraded (both sensors blind) | no | R9 |
| B10 (#115) | Pastes at opacity 1.0 / 0.8 / 0.6 × 3 render modes (36 packages), plus 0.4 in one mode (4) and 3 fit-set packages: 43 packages, ~2 GPU h. **Run 2026-12-09 in reduced form (owner: v16 only, opacity 0.8 and 0.6, 8 packages, 25 GPU min; PR #180): FAIL, G6 restatement trigger fired**; REPORT.md qualified on #141 (f86b639, c507eae) (`eval/out/tests/b10_results.md`). | yes | q_eval_honesty.md §3 |
| B11 (#117) | Car / van / truck and tree / beam scenes (pre-registered earlier, never run). **Result 2026-12-09 (PR #180): FAIL**, trucks never alarm (`eval/out/tests/b11_results.md`). | yes | q_objects.md, PRODUCTION_CONDITIONS test 4 |
| B12 (#119) | Camera-visible obstacle at a mapped bridge. **Result 2026-12-09 (PR #180): FAIL**; v18/v19 keep the rows, the alarm is delayed (`eval/out/tests/b12_results.md`). | yes | map_penalty_side_effect.md |
| B13 (#121) | Full vision-model and VLM comparison on held-out OSDaR23 / RailGoerl24 (planned ~3.5-4.5 GPU h; the run used 85 of its 150 budgeted GPU min, audit FB2) | yes | q_vision_models.md; run 2026-12-09 with the frozen protocol: no candidate passed (vision_compare_results.md) |

## C. Open problems (no fix designed yet, or known limits)

GitHub issues C1-C9: C1 #123, C2 #125, C3 #127, C4 #129, C5 #131, C6 #133, C7 #135, C8 #137, C9 #139.

- Moving objects are dropped within seconds (stillness test); needs a constant-velocity tracker.
- A stale object is kept as a caution for 60 s and then silently dropped; untested.
- Occlusion was evaluated much less than the docs suggested: P2 has no occluder; `occluded()` never measured.
- Camera-only range is poor beyond ~150 m (foot row, grade, pitch); fixed confidence 0.6 carries no range uncertainty.
- Frame latency is not pinned down (candidate peaks 80-185 ms); harmless for `range_m`, matters for camera association.
- Real time: v16 322 ms vs 200 ms frames; v17d 201 ms but 33 wrong `person` reports.
- Pastes look easier than real people at mid range (seen 0.38 vs 0.06), so synthetic results may be optimistic.
- Children, night, fog, motion blur, shake: weak; no real night or weather footage.
- Turnout handling depends on a coincidence (a mapped bridge 4.8 m from turnout 2); diverging routes not followed.
