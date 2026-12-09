# #142 GPU log (Tesla T4, server `~/vc142`)

Budget: 12 GPU h hard for this test (driver stops starting stages at 11 h of logged stage time). GPU time is counted
as wall time of GPU stages (`~/vc142/gpu_stages.txt`, written by `run_142.sh`); CPU-only steps (frame selection,
resizing, ground truth, scoring) are listed but not counted. One GPU job at a time; the server is not shut down.

Part A started 2026-12-09T18:52:33Z (CPU: select + prep, 18:52:33-18:54:13Z).

Free disk is given at the row's last update: server `~` (floor 15 GB) and local C: (laptop; floor 1.5 GB, audit FA2). Only small summaries (score.md/score.json/seq142.json/logs, a few MB) are copied back, after a free-space check; anything that would cross the local floor stays on the server and is noted in 142_results.md.

| job | start (UTC) | end (UTC) | GPU min | status | free disk server / local |
|---|---|---|---|---|---|
| m2f_baseline (segment_rails.py, 3,945 frames) | 2026-12-09T18:54:13Z | 2026-12-09T19:24:16Z | 30.1 | done, rc 0 | 69 GB / 4 GB (19:41Z) |
| part B started (candidate stages, frozen run_models.py); A1 committed 19:41:28Z, part B launched 19:41:49Z (A1's text says ~19:45 UTC; the commit time is the correct one) | 2026-12-09T19:41:49Z | | | running | 69 GB / 4 GB |
| rtdetr (R50, 640 + 1280x736) | 2026-12-09T19:41:45Z | 19:51:06Z | 9.4 | done, rc 0 | 69 GB / 4 GB |
| rtdetr18 | 2026-12-09T19:51:06Z | 19:58:45Z | 7.7 | done, rc 0 | 69 GB / 4 GB |
| depth | 2026-12-09T19:58:45Z | 20:12:50Z | 14.1 | done, rc 0 | 68 GB / 4 GB |
| owlv2 (full, no truncation) | 2026-12-09T20:12:50Z | 20:47:03Z | 34.2 | done, rc 0 | 68 GB / 4 GB |

Running total at 20:47:03Z: **95.5 GPU min** (1.59 h of 12 h).
