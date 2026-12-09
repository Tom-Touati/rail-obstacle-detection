# GPU log (T4 server, one GPU job at a time)

Disk floor: keep >= 15 GB free on the server. GPU minutes = wall time of the segmentation jobs (`logs/tests/<key>.seg.log`
on the server); solution runs and metrics are CPU. Times are UTC.

| test | start | end (seg) | GPU min | packages segmented | server free after | note |
|---|---|---|---|---|---|---|
| B5 first start (aborted) | 2026-12-09T15:57:05Z | ~15:59Z (stopped) | < 1 | 0 (empty folders) | 75 GB | generation skipped (log folder missing), nothing generated, run or scored; all deleted. See `amendment_2026-12-09.md` |
| B5 | 16:02:53Z | 16:12:20Z | 9.5 | 3 (189 s each) | 74 GB | 18 runs ok (v16, v18, v19 x 6 packages), driver `done` 16:16:05Z |
| B11 | queue 16:12:33Z; seg 16:15:55Z (solution check 16:16:00Z) | 17:06:42Z | 50.8 | 16 (189-198 s each) | 73 GB | 48 runs ok, driver `done` 17:16:18Z (`logs/tests/b11.seg.log`, `b11.run.log`); `pixels` and `cands` started by hand 17:16Z (deviation in `b11_results.md`) |
| B12 | queue 17:06:55Z; seg 17:07:39Z (solution check 17:07:42Z) | 17:21:29Z | 13.8 | 3 (304, 285, 241 s; CPU shared with B11 runs) | 73 GB | 54 runs ok, driver `done` 17:37:02Z |
| B6 | queue 17:21:39Z; seg 17:22:29Z (solution check 17:22:34Z) | 17:35:06Z | 12.6 | 2 (438, 320 s; CPU shared with B12 runs) | 73 GB | 12 runs ok, driver `done` 17:38:12Z |
| B7 | queue 17:35:09Z; seg 17:37:07Z (solution check in the log below) | 17:53:15Z | 16.1 | 5 (188-215 s) | 72 GB | 15 runs ok, driver `done` 17:56:11Z |
| B10 | queue 17:53:27Z; seg 17:56:14Z (solution check 17:56:17Z) | 18:21:29Z | 25.3 | 8 (189-190 s) | 71 GB | 12 runs ok (v16), driver `done` 18:23:30Z; G0 checks `b10_g0.txt` |
| queue end | | 18:30:05Z (`all done`) | | | 71 GB | B11 `pixels` / `cands` rerun by the queue 18:23-18:30Z, byte-identical to the scored copies |
| **total** | 15:57Z | 18:21:29Z | **128.1** (+ < 1 for the abort) | 37 | 71 GB (floor 15 GB never reached) | one GPU job at a time throughout |

## Solution-copy checks (pinned commits; `eval/out/tests/solution_manifests.sha256`, 108 files)

Pinned: v16 = `solution/` at main 7c259728 (tree 6e59717); v18 = PR #106 head 51c7bf29 (tree 36850350); v19 = PR #167
head 5f637907 (tree 29aca5e0); plus the `_nomap` / `_fakemap` variants (only `osm_infra.json` differs).

| time | what | result |
|---|---|---|
| ~16:01Z (before commit f1f9d21, 16:02:06Z) | manual: every server file hashed and compared with `git archive` of the pinned commits | identical, 108 files |
| 16:02:30Z | queue start: `sha256sum -c` of `PREREG_FROZEN_GPU.txt` and the manifest (printed `verified`) | OK |
| 16:02:53Z | B5 driver's built-in `sha256sum -c --quiet` (silent on success, stops on failure; not time-stamped) | OK (the driver went on) |
| 16:11:20Z | `gpu_batch_solcheck.sh`, first logged line. Its label "after b5 runs started" is wrong: B5 was still segmenting (runs began 16:12:20Z) | OK (108 files) |
| 16:11:20Z | watcher, "start of b5" (written late, at the watcher's start) | OK (108 files) |
| 16:15:55Z | B11 driver's built-in check (silent) | OK (the driver went on) |
| 16:16:00Z | watcher, "start of b11" | OK (108 files) |

### Verbatim lines of the server's `logs/solcheck.log` (copy `<main>/runs/tests/solcheck.log`, sha256 `d9705a565a30159e98093090a8c350a69489fc57d2a9ac089f56ff966af8e333`, copied 2026-12-09T18:35Z)

```
2026-12-09T16:11:20Z [after b5 runs started (b5 driver check passed at its start; b11 driver started)] v16 main 7c259728 tree 6e59717; v18 PR106 51c7bf29 tree 36850350; v19 PR167 5f637907 tree 29aca5e0 (+ _nomap/_fakemap): OK (108 files)
2026-12-09T16:11:20Z [start of b5] v16 main 7c259728 tree 6e59717; v18 PR106 51c7bf29 tree 36850350; v19 PR167 5f637907 tree 29aca5e0 (+ _nomap/_fakemap): OK (108 files)
2026-12-09T16:16:00Z [start of b11] v16 main 7c259728 tree 6e59717; v18 PR106 51c7bf29 tree 36850350; v19 PR167 5f637907 tree 29aca5e0 (+ _nomap/_fakemap): OK (108 files)
2026-12-09T17:07:42Z [start of b12] v16 main 7c259728 tree 6e59717; v18 PR106 51c7bf29 tree 36850350; v19 PR167 5f637907 tree 29aca5e0 (+ _nomap/_fakemap): OK (108 files)
2026-12-09T17:22:34Z [start of b6] v16 main 7c259728 tree 6e59717; v18 PR106 51c7bf29 tree 36850350; v19 PR167 5f637907 tree 29aca5e0 (+ _nomap/_fakemap): OK (108 files)
2026-12-09T17:37:15Z [start of b7] v16 main 7c259728 tree 6e59717; v18 PR106 51c7bf29 tree 36850350; v19 PR167 5f637907 tree 29aca5e0 (+ _nomap/_fakemap): OK (108 files)
2026-12-09T17:56:17Z [start of b10] v16 main 7c259728 tree 6e59717; v18 PR106 51c7bf29 tree 36850350; v19 PR167 5f637907 tree 29aca5e0 (+ _nomap/_fakemap): OK (108 files)
2026-12-09T18:30:09Z [queue end] v16 main 7c259728 tree 6e59717; v18 PR106 51c7bf29 tree 36850350; v19 PR167 5f637907 tree 29aca5e0 (+ _nomap/_fakemap): OK (108 files)
```

Every test start after B11 has a logged line (watcher). In addition each driver ran its own silent `sha256sum -c` before
its runs and went on, which it does only on success.

The rows of the table above that are not in this file (manual check, queue-start check, driver checks) were not
written to a time-stamped log; their times come from the commit and driver logs named there.
