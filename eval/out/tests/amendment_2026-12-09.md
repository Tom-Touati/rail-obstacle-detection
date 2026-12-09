# GPU batch: amendment of 2026-12-09 (before any test result)

Dated changes to the pre-registration of commit 279162e. **No pass mark, scene or threshold changes.** No package had been
segmented with real content and no solution output existed when this was written.

1. **Aborted first start (15:57 UTC).** The first B5 start on the server failed before generation: the generation command
   redirected its log into a `logs/` folder that did not exist yet, so the shell skipped it; the driver then "segmented"
   empty folders in 7-14 s and its runs had no packages. All of it was stopped and deleted (`eval/synth4`, `runs/tests`,
   `logs/tests`). No frame was generated, no solution produced a row, nothing was scored. The queue now creates `logs/`
   first. GPU time used: well under 1 min.
2. **Pinned solution versions (audit MA4).** v16 = `solution/` at `main` 7c259728 (tree 6e59717). v18 = `solution_v18/` at
   PR #106 head **51c7bf292e3504f977315df05b57b7e4612b28d5** (tree 36850350). v19 = `solution_v19/` at PR #167 head
   **5f637907d37ec72c42f4b8fc56ad1e9ffa782bba** (tree 29aca5e0; this head only changed a doc after 688320f, the solution
   trees are identical). The server copies (`sols/`, with the `_nomap` / `_fakemap` map variants) were checked file by file
   against `git archive` of these commits: identical. `eval/out/tests/solution_manifests.sha256` lists every file;
   `eval/gpu_batch_run.sh` now runs `sha256sum -c` on it before every run and stops on a mismatch.
3. **Scorer (audit MA5).** `eval/gpu_batch_score.py` now records the hashes of the actual solution folder each run used
   (local copies `<main>/runs/tests/_sols/<v>[_nomap|_fakemap]` made from the pinned commits; B12's `v16_map` maps to the
   shipped `v16`, `_nomap` / `_fakemap` to their own folders). An own_eval output is reused only if the hashes of the CSV,
   labels, frames.csv, own_eval.py and every solution file are identical; every decision is logged in `reuse_log.txt`.
   The server driver no longer skips an existing output silently (it refuses).
4. **Raw output hashes (audit MA3).** The driver writes `runs/tests/<key>/outputs.sha256` on the server; the scorer writes
   `scored_inputs.sha256` (every CSV, package file and server metric it scored). Both are copied to
   `eval/out/tests/<key>_outputs.sha256` / `<key>_scored_inputs.sha256` with the results.

`PREREG_FROZEN_GPU.txt` is re-hashed with this file, the manifest and the changed scripts.
