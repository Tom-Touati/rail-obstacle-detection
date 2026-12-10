# Turnout study: amendments and deviations (dated; the frozen `turnout_prereg.md` is not edited)

Everything below was written after the first ride result of the frozen candidate had been seen (tripod coverage 100-200 m
0.79 vs 1.00, R4) and is therefore **post-hoc** unless stated. The pre-registered verdict is the one of the first
complete run of `solution_v23/` as frozen (flag `OT_FAR_MODEL` = True).

* **A1 (2026-12-10, after the first ride result, before any suite result): post-hoc candidate `solution_v23b/`.** Looking at
  the overlay of ride frame 620 (`eval/draw_frame.py`) showed that the fitted centre line curls away (the `C / d` term) above the
  followed band, so `centre_at` for rows beyond the band (used by `occluded()` and blob laterals) moved 25 px from where v16's
  line through the 40 farthest followed rows put it. A worker standing in front of the tripod then blocked the tripod's view,
  where v16 had given the tripod the workers' blob. v23b = v23 with `OT_FAR_MODEL = False` (v16's far-row rule). Nothing else differs.
  Reported next to v23, never in place of it.
* **A2: optimisation, no change of results.** The per-row loop over the rows that are not single-track runs was vectorised in
  `solution_v23/camera.py` and `solution_v23b/camera.py` after the first runs. The arrays (centre, width, corridor, excess, zones) are
  identical on 87 ride frames and the ride CSV is byte-identical to the first run's. The GPU server's suite ran the loop version
  (same results).
* **A3: tooling.** `eval/causality_check.py` got `PACKAGE_DIR` (the clone has no `frames/`); `eval/time_pair.py` times two solutions
  interleaved (the machine's median `on_frame` time varies by +-12 ms between identical runs).
* **D1 deviation: OSDaR23 constants.** The four server sequences came without their `truth.json`; the crop's constants are used as in
  `osdar_prep.py` (f 4655 px, camera height 2.054 m, vanishing point (670.3, 355.3)); the per-sequence height of the real files may
  differ by a few centimetres (it only scales the width model).
* **D2 deviation: the static detection study (`eval/turnout_study.py detect`) runs the ride with the static horizon (no INS pitch)** and one
  persistent `OwnTrack`; the full runs use the pitch-corrected horizon, so the zones differ slightly between the two.
* **D3: HO labels.** 13_station and 14_signals are station throats with trains; I could not say which is the own track and labelled
  them `U` (excluded). Only 10 T frames (18_vegetation_switch) and 10 S frames (19_vegetation_curve) remain, plus 6 T frames in
  RailGoerl24 (one scenario). The recall numbers rest on 16 frames from two sites.
* **D4: SY2 pastes the person at Z0 + 8 m whether or not a zone was found there; SY1 is judged on the means.**
* **P1 (post-hoc, reported only):** `TURNOUT_EXCESS` 0.25 / 0.35 / 0.7 (`turnout_detect_ex*.md`); `v23m`, `v23x`, `v23r`, `v16x`
  ride runs; shape analysis of the false flags.
* **D5-D8 (from the independent review, `turnout_review_response.md`):** zone merging uses a +-5 m tolerance and keeps the union; `_zones` closes gaps of up to 2 rows; no model reset; the synthetic study used 150 constructions and persons up to 160 px.
* **H1: history.** The local commit history was rewritten once before pushing to remove an absolute local path from the label manifest; the prereg and label files are byte-identical to the frozen/first versions (SHA-256 unchanged).
