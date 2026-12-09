# GPU test batch: common protocol (pre-registered 2026-12-09)

Applies to the tests B5 (#104), B6 (#107), B7 (#109), B10 (#115), B11 (#117), B12 (#119). Each test has its own
`<key>_prereg.md` with the scenes and pass marks. All files are hashed in `PREREG_FROZEN_GPU.txt` (check with
`sha256sum -c eval/out/tests/PREREG_FROZEN_GPU.txt` from the repo root) and committed **before any package is generated**.
No pass mark changes after results; deviations go in a dated section of `<key>_results.md`.

## Solution versions (LA2)

| name | folder | git tree of the folder | where |
|---|---|---|---|
| v16 (submitted) | `solution/` | `6e59717803f97c3fde43df2ee029cb964054fe59` | `main` at `7c259728acf33eb217903f75af90994812e9d462` (same tree as `solution_v16/` and as this branch) |
| v18 (candidate, A1 floor fix) | `solution_v18/` | `36850350b93da98bb0cbc713aa1b40dd4c189065` | PR #106 head `51c7bf292e3504f977315df05b57b7e4612b28d5` (identical tree in PR #167) |
| v19 (candidate, defaults) | `solution_v19/` | `29aca5e08fa7c58234da539e4099b79b1770e2af` | PR #167 head `688320f26b1ec857d7ab113212406ce38c5ebddb`, default switches as committed |

v18 and v19 are copied to the server with `git archive origin/feat/v19-static-target-fixes solution_v18 solution_v19`; they are
not added to this branch. Map variants for B12 (`_nomap`, `_fakemap`) are made by `eval/gpu_batch_server.py solvariants`
(only `osm_infra.json` changes).

## Data and generation

* Real ride frames, `ins.csv`, `radar.json` (sha256 prefixes 65833a37 / dfc2ac89 / 2c8df965 / 43813bc2 for inject.py / ins.csv /
  radar.json / frames.csv, identical locally and on the server).
* Packages: `eval/inject_synth4.py` (this branch). Paste at the hindsight-INS foot point (`inject_synth.place`), paste blur
  sigma 0.6 px, JPEG q90; radar transplanted from the real tracks T0-T4 (`inject_synth2.source_tracks`). Frames 0-449 unless
  stated. Labels: the pasted hazard objects plus the two real persons (`eval/labels/objects.json`).
* Segmentation: Mask2Former Swin-L Mapillary (`~/rail_explore/segment_rails.py`, unchanged venv) on the T4 GPU, one job at a
  time, via `eval/run_suite.py seg`. Each solution then runs through `inject.py` with `PERCEPTION_DEV=1
  PERCEPTION_SEG=cache:<package>/seg` (`eval/gpu_batch_run.sh`). Synthetic data on the real ride: **not real objects**.

## Scoring

`eval/gpu_batch_score.py <key> <root>` locally on small copies (`<main folder>/runs/tests/<key>/`). It runs
`eval/own_eval.py` (conf 0 / 0.16 / 0.3 / 0.5) and the marks. Definitions used by every test:

* truth range Z = s_label - odometer(frame time) (own_eval); a row matches the nearest labelled object within
  max(5 m, 3 % of Z) (own_eval);
* **alarm** = a matched row with confidence >= 0.3; **first alarm range** = own_eval `conf>=0.3 / any_class /
  first_detection_range_m` (None = never);
* **first row** = the same at conf >= 0; **first as person** = own_eval `conf>=0 / as_person / first_detection_range_m`;
* coverage in a range band = share of frames with Z in the band that have a matched row at the stated confidence.

`evaluate.py` is not read or run.
