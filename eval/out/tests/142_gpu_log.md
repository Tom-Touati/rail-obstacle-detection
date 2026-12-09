# #142 GPU log (Tesla T4, server `~/vc142`)

Budget: 12 GPU h hard for this test (driver stops starting stages at 11 h of logged stage time). GPU time is counted
as wall time of GPU stages (`~/vc142/gpu_stages.txt`, written by `run_142.sh`); CPU-only steps (frame selection,
resizing, ground truth, scoring) are listed but not counted. One GPU job at a time; the server is not shut down.

Part A started 2026-12-09T18:52:33Z (CPU: select + prep, 18:52:33-18:54:13Z).

Free disk is given at the row's last update: server `~` (floor 15 GB) and local C: (laptop; floor 1.5 GB, audit FA2). Only small summaries (score.md/score.json/seq142.json/logs, a few MB) are copied back, after a free-space check; anything that would cross the local floor stays on the server and is noted in 142_results.md.

| job | start (UTC) | end (UTC) | GPU min | status | free disk server / local |
|---|---|---|---|---|---|
| m2f_baseline (segment_rails.py, 3,945 frames) | 2026-12-09T18:54:13Z | running | 23.5 so far (at 19:17:45Z, 3,051/3,945 frames) | running | 70 GB / 4 GB (19:17:45Z); at stage start 70 GB server |

Running total at 19:17:45Z: **23.5 GPU min** (0.39 h of 12 h).
