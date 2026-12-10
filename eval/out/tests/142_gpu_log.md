# #142 GPU log (Tesla T4, server `~/vc142`)

Budget: 12 GPU h hard for this test (driver stops starting stages at 11 h of logged stage time). GPU time is counted
as wall time of GPU stages (`~/vc142/gpu_stages.txt`, written by `run_142.sh`); CPU-only steps (frame selection,
resizing, ground truth, scoring) are listed but not counted. One GPU job at a time; the server is not shut down.

Part A started 2026-12-09T18:52:33Z (CPU: select + prep, 18:52:33-18:54:13Z).

Free disk is given at the row's last update: server `~` (floor 15 GB) and local C: (laptop; floor 1.5 GB, audit FA2). Only small summaries (score.md/score.json/seq142.json/logs, a few MB) are copied back, after a free-space check; anything that would cross the local floor stays on the server and is noted in 142_results.md.

| job | start (UTC) | end (UTC) | GPU min | status | free disk server / local |
|---|---|---|---|---|---|
| m2f_baseline (segment_rails.py, 3,945 frames) | 2026-12-09T18:54:13Z | 2026-12-09T19:24:16Z | 30.1 | done, rc 0 | 69 GB / 4 GB (19:41Z) |
| part B (candidate stages, frozen run_models.py); A1 committed 19:41:28Z, part B launched 19:41:49Z (A1's text says ~19:45 UTC; the commit time is the correct one) | 2026-12-09T19:41:49Z | | | running | 69 GB / 4 GB |
| rtdetr (R50, 640 + 1280x736) | 2026-12-09T19:41:45Z | 19:51:06Z | 9.4 | done, rc 0 | 69 GB / 4 GB |
| rtdetr18 | 2026-12-09T19:51:06Z | 19:58:45Z | 7.7 | done, rc 0 | 69 GB / 4 GB |
| depth | 2026-12-09T19:58:45Z | 20:12:50Z | 14.1 | done, rc 0 | 68 GB / 4 GB |
| owlv2 (full, no truncation) | 2026-12-09T20:12:50Z | 20:47:03Z | 34.2 | done, rc 0 | 68 GB / 4 GB |
| vlm_smol (678 probes, full) | 2026-12-09T20:47:03Z | 21:07:38Z | 20.6 | done, rc 0 | 68 GB / 4 GB |
| vlm_qwen25 (678 probes) | 2026-12-09T21:07:38Z | 21:14:38Z | 7.0 | done, rc 0 | 68 GB / 4 GB |
| oneformer | 2026-12-09T21:14:38Z | 21:42:23Z | 27.8 | done, rc 0 | 68 GB / 4 GB |
| gdino (fp32: frozen fallback after the same fp16 dtype error as before) | 2026-12-09T21:42:23Z | 22:18:33Z | 36.2 | done, rc 0 | 68 GB / 4 GB |
| vlm_qwen2 (678 probes) | 2026-12-09T22:18:33Z | 22:23:23Z | 4.8 | done, rc 0 | 68 GB / 4 GB |
| scoring, 9 reports (CPU only, not counted) | 2026-12-09T22:23:23Z | 2026-12-10T00:44:58Z | 0 | done | 68 GB / 3 GB |
| copy back of summaries (136 kB tgz -> runs/tests/142/, 1.1 MB unpacked) | 2026-12-10 ~00:47Z | | 0 | done; local stayed above the 1.5 GB floor | 68 GB / 3 GB |

**Final total: 11,501 GPU s = 191.7 GPU min = 3.19 GPU h of the 12 h budget** (sum of `gpu_stages.txt`, copied to `eval/out/tests/142/gpu_stages.txt`). No stage was truncated, skipped or stopped; no budget, disk-floor or GPU-busy stop fired. The server was left running.
