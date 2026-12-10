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

## A1 (2026-12-09, ~19:45 UTC). Part A done: manifest and baseline numbers. Written before any candidate model ran on the sequence manifest (part B not started).

Part A: frame selection and resizing (CPU, 18:52:33-18:54:13Z), baseline segmentation of 3,945 frames (GPU, 18:54:13-19:24:16Z, 1,803 s, rc 0), ground truth and baseline-only reports (CPU, done 19:39:28Z).

**Pipeline checks.** The 3,794 RailGoerl24 frames cut from the raw folders are byte-identical to the cached frames
wherever both exist (200 of 200 checked). The fresh Mask2Former labels are identical to the cached labels on every
frame checked (241 frames, pixel agreement 1.000). Same model load report as the run that made the cache.

**Manifest SHA-256**: the six files of `~/vc142/pkg/manifest/` (frames, windows, images, probes, gt, corr) are
hashed in `PREREG_FROZEN_142.txt` under "Amendment A1" (copied from `MANIFEST.sha256` on the server).

**Counts as built.** Frames: RailGoerl24 fit 1,923 / test 1,871; OSDaR23 61 / 50; ride 40 (latency only). Scored
frames: RailGoerl24 fit 1,135, test 1,127 of which 858 new (primary) and 269 previously scored; OSDaR23 fit 13, test
10 (all previously scored). Expected in the prereg: ~2,290 scored; built 2,285. RailGoerl24 test persons 14-30 px:
408 on primary frames (+44 previously scored). Probes: RailGoerl24 hazard 180 / 180, clear 120 / 120 (fit / test);
OSDaR23 structure 27 / 23, clear 12 / 12, hazard 4 / 0.

**Filtered baseline on test (Mask2Former, k3n5, primary: 858 RailGoerl24 frames).** These fix the numbers the
frozen rules in prereg section 7 compare against; the rules and margins are unchanged.
- P1: persons 14-30 px **0.56** (Wilson 0.52-0.61, n = 408) → a pass needs ens ≥ **0.71** (plus CI and n rules).
- P2: obstacles on the corridor **0.68** (0.55-0.79, n = 53) → a pass needs ens ≥ **0.83**.
- P3: false detections per 100 frames, person / thing: 0-100 m **6.64 / 34.50**; 100-200 and 200-400 m **0.00 /
  0.00** → ens may add at most 0.5 in each band.
- Fit split (thresholds): 0-100 m 8.89 / 35.48; 100-200 m 0.00 / 0.09.
- Context, not deciding: include-previous 0.55 (n = 452), 0.66 (n = 105), FD 9.32 / 43.98; k2n3 primary 0.62, 0.68,
  FD 7.11 / 38.23; k1n1 (no filter) primary 0.68, 0.72, FD 9.09 / 47.44. The filter costs the baseline 0.12 small-
  person recall and removes about 27 % of its person and thing false detections at 0-100 m.
