# Causality check, submitted v42 (commit 5650a7d), 2026-12-14

Code: the project's `solution/` synced to the GPU server `~/night_causal42/sol` (no edits). Live entry
(`perception.Perception` through `inject.py --package ~/harness/pk/ride`), same environment as the submitted run and
`eval/clean_check.sh` (real RailSem19/Mapillary segmentation and DINOv3 switch word on the GPU, no dev caches,
PYTHONHASHSEED=0). Script: `~/night_causal42/run.sh`. All runs were sequential, with nothing else on the GPU.

Full run: 2583 rows, SHA-256 c2c1c13d144d8a2939413ef400e59675a1dd2813b73e6bd6f27ccc6d0f75ba4e. That is the
submitted `results.csv`, byte for byte. on_frame median 351.5 ms, p95 411.9 ms.

Prefix runs used `inject.py --end-ms T`. For each one, every row with time_ms <= T was compared field by field, in
order, with the full run's rows up to T. Ride start is t0 = 1791375164981 (first frame).

| cut T (ms)    | t0 + s | frames <= T | rows full | rows prefix | differing rows | switch-word rows <= T |
|---------------|--------|-------------|-----------|-------------|----------------|-----------------------|
| 1791375205000 | 40.0   | 173         | 244       | 244         | 0              | 0                     |
| 1791375240000 | 75.0   | 348         | 932       | 932         | 0              | 0                     |
| 1791375280000 | 115.0 (inside the switch-1 approach) | 548 | 1824 | 1824 | 0          | 17                    |
| 1791375300000 | 135.0  | 648         | 2240      | 2240        | 0              | 33                    |

Total: 5240 rows compared, 0 differences. **PASS.** No switch-word difference appeared, so no timing re-run was needed.
