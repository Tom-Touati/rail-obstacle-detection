# Obstacle reporting ahead of the locomotive

From about 2.5 minutes of a locomotive ride (camera frames, GNSS/INS, a range-only radar), report at every frame what is on
the track ahead, its range along the track, and a confidence. The radar finds things; the camera says what they are.

- **Report:** [`REPORT.md`](REPORT.md) / `REPORT.pdf` (3 pages): approach, choices, the `evaluate.py` output, checks, limits.
- **Code:** [`solution/`](solution/) with its own [`README.md`](solution/README.md): how to run, models, every prepared file.
- **Submitted output:** `results.csv` + `results.csv.run.json`, from one full `inject.py` run of `solution/` on a Tesla T4
  (2,583 rows, 0 rejected, median 353 ms per frame, `results.csv` SHA-256 `c2c1c13d…`).
- **`evaluate.py`:** never read; run once on the final file. Output: `eval/out/evaluate_py_v42.txt` (also in the report);
  every run is logged in `eval/out/evaluate_py_usage.md`.
- **Causality:** replaying the ride cut off at 4 points gives the same rows up to each cut (`eval/out/causality_v42.md`).

## Run

From the assignment package folder (ride data and `inject.py` next to this code), with the models set up as in
`solution/README.md` (a GPU is needed):

```
python inject.py --solution solution/perception.py --out results.csv
```

## What this repository contains

Code, documentation and evaluation outputs only. Not included: the ride data, the files provided with the assignment
(brief, `inject.py`, scorer, example solution) and the external datasets (RailGoerl24, OSDaR23; download them from their
publishers). `DECISIONS.md` records decisions and where each parameter came from; `eval/` and `tools/` hold the evaluation,
calibration (`tools/calib/`) and exploration scripts used during development, several of them written for earlier
versions of the solution. Paths under `runs/` cited in the docs are local working files, not part of this repository.

The two segmentation networks' weights are for non-commercial use only (details in `solution/README.md`).
