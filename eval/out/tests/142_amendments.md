# #142 amendments and deviations (dated; the pre-registration `142_prereg.md` stays byte-identical)

No pass mark is changed by anything here.

## A0 (2026-12-09, ~19:00 UTC; audit pass 119, CA1 and CA2). Written while part A (baseline segmentation) was running, before any scoring of the sequence data.

**CA1: data inputs added to the freeze.** The exclusion and ground-truth inputs were not hashed in the freeze commit
(0e5674e, 2026-12-09 20:52:01 +0200). Their SHA-256 are now listed in `PREREG_FROZEN_142.txt` under "Amendment A0".
They are git-ignored, so they appear there as comment lines with the path in the main checkout (check them by hand
there; the repo-root `sha256sum -c` check is unchanged).
- Sources (main checkout): `runs/q_vision_pilot/probes.json` (mtime 2026-12-09 12:34 +0200),
  `eval/external/railgoerl24/e2e.json` (2026-12-08 21:16), `eval/external/railgoerl24/truth.json` (2026-12-08
  19:53, used only to derive the scenario index), `eval/vision_compare/manifest/gt.json` (2026-12-09 14:01; its hash
  equals the one frozen in `eval/vision_compare/PREREG_FROZEN.txt`). **All four were last modified before the freeze
  commit; none changed after it.**
- Packaged copies as used on the server (`~/vc142/pkg/data/`): `pilot_probes.json` and `e2e.json` are byte-identical
  to the sources; `osdar_gt.json` (the `os_*` entries of the frozen `gt.json` plus their scenario name),
  `scen_index.json` (scenario -> stem prefix from `truth.json`) and `frozen_images.json` (the frozen `images.json`,
  re-serialised) were written by the frozen `package142.py` from those sources after the freeze commit
  (2026-12-09 ~18:50 UTC), without edits.

**CA2: the dry run touched OSDaR23 test sequences.** The pre-registration (section 10) called the dry run "not test
data". That is wrong: it used all 11 frozen OSDaR23 sequences, including the test sequences 13, 14, 16, 18 and 19,
with their cached Mask2Former labels and fake candidate outputs, and scored them with `--include-prev`. What was
displayed of test-split results, exactly:
- k3n5 and k1n1, section 4 (test false detections per 100 frames): only the first rows (fake RT-DETR / RT-DETR-R18
  cues). No Mask2Former row was displayed.
- k3n5, section 11: the P3 cells show ens/base pairs. The base values there are the **filtered (k3n5) Mask2Former
  false detections on the 10 OSDaR23 test scored frames: 0.00 per 100 frames, person and thing, in the 0-100,
  100-200 and 200-400 m bands.** This is a real baseline value on test data. All candidate values and the VLM and
  depth rows were from fake outputs.
- Nothing else of the test split was looked at. No threshold, rule or parameter was changed after the dry run (the
  scripts were frozen after it, unchanged).
- Consequence: those 10 frames are all "previously scored" (the first comparison scored every OSDaR23 test frame), so
  the primary report already excludes them. They enter only the secondary "include previous" reports, where this
  note applies.
