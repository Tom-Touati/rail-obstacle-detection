# C31 (#165) results: object entering the track late (radar-only part of test 2)

Pre-registration: `C31_prereg.md` (frozen in `PREREG_FROZEN.txt` before the run). Run 2026-12-09, CPU, v16, cached
segmentation, harness `eval/tests/ride_harness.py`. Numbers: `<main>/runs/tests/C31/c31_numbers.json`, `c31_report.md`.

## Setup
Added radar track r95 (pattern of the near-person track T3 from its first report) for a still object on the track
from te = 60.5 s after the first radar report, at D = 150 / 60 / 30 m ahead (train ~8.4 m/s). Images unchanged.

## Numbers

| D m | first row (s after te / true range m / conf) | first alarm (>= 0.3) | max conf of r95 | mark |
|---|---|---|---|---|
| 150 | 1.62 s / 136.4 m / 0.16 | never | 0.16 | **FAIL** |
| 60 | 1.62 s / 46.4 m / 0.16 | never | 0.16 | **FAIL** |
| 30 | 1.62 s / 16.4 m / 0.16 | never | 0.16 | **FAIL** |

## Verdict
**FAIL** on all three entry ranges, as expected beforehand. The radar confirms the new object quickly (a row after
3 measured reports, 1.6 s, well inside the 2.4 s budget), but a radar-only object never reaches the alarm level:
its confidence sits at the 0.16 floor (radar evidence alone tops out below 0.3). At D = 30 m the first row comes
when the object is already 16 m ahead, below the 20 m bar, even if it had alarmed.

## In-sample vs held-out
In-sample ride; synthetic radar track (pattern copied from a real track).

## Limits
- Radar-only lower bound. For D = 150 / 60 m a real person would also be in the camera's view and could raise the
  confidence; that image part (a pasted person stepping in) needs the GPU and is left to the GPU run.
- One entry time, one speed (8.4 m/s), one noise pattern (T3's first reports were measured back to back).

## Raw outputs scored (sha256, `<main>/runs/tests/C31/`)
```
7f57887623c5e3a7f9d34877937c9bb8f5270fd6114d9d78828910515ffd8643 *v16_D150.csv
efe911c27f369b91cff39e0c6f081b5a6ad6f4306f237931fecf19dd6feef3d3 *v16_D30.csv
64833691ce9d4be1fc07101099f2d4b7055cf7299fb3bededfbda29a80f40908 *v16_D60.csv
236548d3fdba008c829da9f1bdcb2526db4b8af79368656061fa625bded4b7fc *c31_numbers.json
```
