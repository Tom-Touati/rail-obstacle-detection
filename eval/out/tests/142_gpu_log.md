# #142 GPU log (Tesla T4, server `~/vc142`)

Budget: 12 GPU h hard for this test (driver stops starting stages at 11 h of logged stage time). GPU time is counted
as wall time of GPU stages (`~/vc142/gpu_stages.txt`, written by `run_142.sh`); CPU-only steps (frame selection,
resizing, ground truth, scoring) are listed but not counted. One GPU job at a time; the server is not shut down.

Part A started 2026-12-09T18:52:33Z (CPU: select + prep, 18:52:33-18:54:13Z).

| job | start (UTC) | end (UTC) | GPU min | status |
|---|---|---|---|---|
| m2f_baseline (segment_rails.py, 3,945 frames) | 2026-12-09T18:54:13Z | running | 13.3 so far (at 19:07:33Z, 1,726/3,945 frames) | running |

Running total at 19:07:33Z: **13.3 GPU min** (0.22 h of 12 h).
