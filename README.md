# Obstacle reporting ahead of the locomotive: solution

Radar-cued, camera-confirmed, causal. Report: `REPORT.md`. Every decision and every parameter's source:
`DECISIONS.md`. Plan: `STRATEGY.md`. Literature: `research/literature_review.md`.

## What this repository contains

Code, documentation and evaluation outputs only. Not included: the ride data (camera frames, INS and radar logs), the
files provided with the assignment (brief, `inject.py` harness, scorer, example solution), the segmentation cache, run
outputs and the external datasets (OSDaR23, RailGoerl24; download them from their publishers). The commands below
assume those files sit next to this code. Open problems and proposed work are tracked as GitHub issues; the full list
is `eval/out/open_problems.md`. Paths under `runs/` (run outputs, frozen pre-registration hashes, logs) and `CLAUDE.md` (local agent notes) are cited in the docs but are local working files, not part of this repository.

## Run

Python 3.8+, `numpy`, `opencv-python-headless`, `pillow`; for the camera: `torch` + `transformers`
(Mask2Former, downloaded from Hugging Face on first use). A GPU is used if present.

```
python inject.py --solution solution/perception.py                  # full ride -> results.csv + results.csv.run.json
```

The submitted `results.csv` (sha256 `77488373…`, 2035 rows, 0 rejected) was produced this way on a Tesla T4 GPU
server, segmentation computed live in `on_frame` (median 322 ms per frame; `results.csv.run.json`,
`runs/submission_run_v16.log`, code hashes in `runs/frozen_manifest_v16.txt`). Submitted code: v16 (`solution/`, a copy
of `solution_v16/`: v15 plus the camera-mount drift tracker, `DECISIONS.md` #41 and #54). On this ride its live output
is byte-identical to v15's (same `results.csv`; v15's run file is kept in `runs/v15_submission_backup/`). Earlier
submissions: v15 (`solution_v15/`, the OpenStreetMap prior, #35-37) and v13 (`solution_v13/`,
`runs/results_v13_submitted.csv`, sha256 `d3ef3da2…`), whose output equals the v11 run that `evaluate.py` scored once
(`solution_v11/`, `runs/results_v11.csv`); `evaluate.py` has not been run on the v15 / v16 file. Without torch the solution runs radar-only and
says so on stderr.

Development only (fast, reads segmentation precomputed by `tools/rails/segment_rails.py` with the same model;
never used for the submission, and refused unless `PERCEPTION_DEV=1` is set):

```
PERCEPTION_DEV=1 PERCEPTION_SEG=cache:tools/rails/seg_m2f python inject.py --solution solution/perception.py --out runs/dev.csv
```

`PERCEPTION_SEG=none` runs radar-only. `PERCEPTION_OVERRIDE='{"PRIOR_LOGODDS": -1.5}'` overrides any value in
`solution/params.py` (sensitivity runs).

## Code

| file | role |
|---|---|
| `solution/perception.py` | the `Perception` class: per frame, radar objects -> camera cues -> confidence -> rows |
| `solution/tracking.py` | odometer from INS speed (causal), radar tracks as still objects, stale handling |
| `solution/camera.py` | segmenter backends; per-frame track-band following, blobs, cues at a queried range, occlusion |
| `solution/confidence.py` | log-odds evidence: radar + forgetting sum of camera log-likelihood ratios; class; camera-only objects |
| `solution/params.py` | every tunable value (provenance table in `DECISIONS.md`) |
| `solution/calibration.json` | camera calibration (artefact, from `tools/calib/`) |
| `solution/cue_llr.json` | cue likelihood-ratio table (artefact, from `eval/fit_cue_llr.py`) |
| `solution/pitch_row_model.json` | horizon shift per degree of INS pitch (artefact, see `DECISIONS.md` #19) |
| `solution/band_width.json` | rail-band width per row, used by v16's drift tracker (`eval/fit_band_width.py`, #41) |
| `solution/horizon_drift.json` | drift tracker's clear-track horizon offset, frames 0-449 without radar objects, no labels (`eval/fit_horizon_ref.py`, #41) |

## Evaluation (ours; `evaluate.py` is run once, on the final `results.csv`)

| command | what |
|---|---|
| `python eval/own_eval.py results.csv --tag final` | per-object metrics vs our hindsight labels (`eval/labels/`) |
| `python eval/causality_check.py` | outputs up to time t identical with and without later messages |
| `python eval/inject_synth.py` | synthetic persons pasted into the clear block + matching radar tracks (needs re-segmentation on GPU) |
| `python eval/fit_cue_llr.py` | fits `solution/cue_llr.json` from clear-track windows and the synthetic fit set |
| `python eval/eval_synth.py` | end-to-end synthetic scenarios (hidden object, phantom radar track, camera-only, late radar) |
| `python eval/sensitivity.py` | +-20 % on hand-set parameters, stale-drop and confirmation variants |
| `python eval/grade_effect.py` | how the track grade moves ground points vs the flat-ground model |
| `python eval/mark_frames.py out.png 600,700` | draws labelled objects' ground points on frames (visual checks) |
| `python eval/draw_results.py results.csv out.png 600,700` | draws a results file's rows on frames (visual checks) |
| `python eval/lopo.py` | leave-one-person-out check of the in-sample cue recalibration |
| `python eval/run_debug.py --tag x` | per-frame diagnostics (cues, evidence parts) to `runs/x.debug.json` |

Outputs go to `eval/out/`. Exploration tools: `tools/` (each folder has its own README or header; `CLAUDE.md` is local only).

Offline candidates not submitted: `solution_v14/` (probabilistic data association, a trade-off; `DECISIONS.md` #34);
`solution_v17d/` (v16 + real-time changes, #42): live median 200.7 ms per frame on a T4 with the same results within
noise (`runs/results_v17d_live.csv`); benchmarks in `tools/rails/bench_seg.py`, `bench_crop2.py`.

Robustness suite (`DECISIONS.md` #38-39): `eval/synth_objects.py` + `eval/inject_synth2.py` build scenes C-G with
different objects, sizes, clusters and transplanted real radar tracks; `eval/stress.py` re-renders packages under
lighting / weather / camera-mount / sensor conditions; `eval/run_suite.py` segments (GPU) and scores them;
`eval/suite_table.py` summarises (`eval/out/suite_table.md`). `eval/show_synth.py` draws scene crops.

External held-out data (`DECISIONS.md` #43-45, `eval/ROBUSTNESS.md` section 4; datasets are not in the package,
download them in a browser):
- OSDaR23: `python eval/external/osdar_prep.py <sequence dir>` (undistort/scale/crop to our camera + lidar truth),
  segment `eval/external/osdar23/<seq>/frames` with `tools/rails/segment_rails.py --out seg`, then
  `python eval/external/osdar_eval.py`, `osdar_summary.py` (-> `eval/out/osdar23_summary.md`), `osdar_sheet.py`.
- RailGoerl24: `python eval/external/railgoerl_eval.py prep <extracted root> eval/external/railgoerl24 2`, segment
  `frames` -> `seg`, then `railgoerl_eval.py eval eval/external/railgoerl24` (person recall),
  `railgoerl_e2e.py eval/external/railgoerl24` (the solution's camera stage), `railgoerl_sheet.py` (contact sheets).

Known-answer tests (#170, `tests/`, plain Python, no extra dependency; need the local ride data, the dev
segmentation cache and `inject.py` in the package folder):

| command | what it checks |
|---|---|
| `python tests/run_all.py` | all known-answer tests (scene builders, `own_eval.py`, post hoc verdict, v16 on the 30 s window vs `tests/reference/v16_window.csv`, causality); exit 0 if all pass, ~20 s |
| `python tests/mutations.py` | puts four historical bugs back one at a time and checks that a test fails each time (~80 s) |

When the solution changes on purpose, the window reference must be regenerated on purpose (with a `DECISIONS.md`
note). The CPU test batch scripts (`eval/tests/`, results in `eval/out/tests/`) read data from the folder in env
`TESTS_MAIN` (default: this checkout).

Running the tests from another checkout or worktree (the ride data is git-ignored and stays in one data folder):

1. Set up: `python tests/link_data.py <folder with the ride data>` (or env `TESTS_MAIN`). Small files (frames.csv,
   ins.csv, radar.json, inject.py) are copied; the large folders (frames/, tools/rails/seg_m2f/, eval/synth/,
   eval/external/osdar23/, eval/external/railgoerl24/, runs/pk/) become directory links (junctions on Windows).
2. Run: `python tests/run_all.py` (the `test_unlink_data.py` cases build fake data folders in the system temp folder).
3. Tear down: `TESTS_MAIN=<same data folder> python tests/unlink_data.py`. It removes only the links listed in
   the manifest `tests/.data_links.json` written by `link_data.py` (each checked against its recorded target; never
   a recursive delete). It refuses to run without that manifest or in the data folder itself (exit 2), refuses real
   folders and re-targeted links, reports any other link it finds without touching it, and exits non-zero if any
   link remains. Add `--copies` to delete the unchanged copies too. NEVER RUN IT IN THE MAIN DATA FOLDER.
4. Only then remove the worktree (`git worktree remove <path>`).

**WARNING: RUN `python tests/unlink_data.py` BEFORE REMOVING THE WORKTREE OR DELETING THE FOLDER. A RECURSIVE DELETE
(`rm -rf`, Explorer, `Remove-Item -Recurse`, some `git worktree remove --force` cases) CAN FOLLOW A DIRECTORY LINK AND
DELETE THE REAL RIDE DATA IN THE DATA FOLDER.**

Robustness findings: `eval/ROBUSTNESS.md`.
