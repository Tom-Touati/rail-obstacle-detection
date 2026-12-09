# B7 (#109) pre-registration: semi-transparent occluders (foliage, mesh)

Pre-registered 2026-12-09, before any package was generated. Common protocol: `gpu_batch_common.md`.
Versions: v16 (submitted), v18, v19 defaults.

## Scenes (`eval/inject_synth4.py`, SCENES b7_*)

Two persons on the track: `B7_person_600` (person_a, s 600 m, lateral 0) and `B7_person_800` (person_b, s 800 m, lateral
+0.2), each with the near-person radar pattern T3. An overlay panel stands 1.0 m in front of each person, same lateral,
pasted at opacity alpha (unlabelled):

* **foliage**: 1.6 m x 2.2 m, leaf clusters covering about 75 % of the panel;
* **mesh**: 2.0 m x 2.0 m uniform fence panel with a 5 cm wire pattern (opacity = coverage).

Packages: `b7_ctrl` (no overlay), `b7_fol04`, `b7_fol06`, `b7_mesh04`, `b7_mesh06` (alpha 0.4 / 0.6). 5 GPU packages x 3
versions = 15 runs.

## Pass marks

* **M1 (issue):** for each person and overlay package, the first range at which it is labelled a person (any confidence)
  is >= 0.7 x that range in `b7_ctrl` (same version). Not assessable for a person never labelled a person in the control.
* **M2 (owner's comment on #109: emphasise detection over classification; added now, before running):** the first alarm
  range is >= 0.7 x the control's first alarm range.

A version passes a mark if all 8 comparisons (2 persons x 4 overlays) pass. First row range is reported as well.
