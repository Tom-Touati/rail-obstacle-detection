# Record of evaluate.py runs

`evaluate.py` has never been read. It has been run only on the results listed below, each a finished version.

| When | On what | Output | Status of that result |
|---|---|---|---|
| earlier | v11/v13 `results.csv` (full live run) | `eval/out/evaluate_py_final.txt` | then the final result |
| 2026-12-12 | v29_s10bh, live full-ride `inject.py` run on the GPU server (`runs/harness/live_s10bh/results.csv`, 2124 rows, 0 rejected) | `eval/out/evaluate_py_s10bh.txt` | **development candidate, not the submission** |

The second run was made at the user's explicit request, knowing that the assignment restricts `evaluate.py` to final results.
Its output was shown to the user only. It was not passed to the development agents and nothing was tuned on it.
The earlier v16 result was never scored with `evaluate.py`; the submission is now v38e (entry below).

- 2026-12-13: run once on the v38e submission (`results.csv` SHA-256 6007ba62..., solution/perception.py 2572e851...), at the user's request after finalising. Output: `eval/out/evaluate_py_v38e.txt`, pasted unchanged into REPORT.md section 3. Nothing was tuned on it.
- 2026-12-14: run once on the final v41j submission (`results.csv` SHA-256 16b07e51..., solution/perception.py 3141bfd1...), after the user locked in v41j. Output: `eval/out/evaluate_py_v41j.txt`, pasted unchanged into REPORT.md section 3. Nothing was tuned on it. The v38e run of 13 Dec stays in the record (`evaluate_py_v38e.txt`).
- 2026-12-14: run once on the final v42 submission (cleaned code + masked-DINOv3 switch word; `results.csv` SHA-256 c2c1c13d..., solution/perception.py 69dd48bf...), after the user chose non-blocking v42. Output: `eval/out/evaluate_py_v42.txt`, pasted unchanged into REPORT.md section 3. Identical to the v41j output except the solution fingerprint (v42 changes only switch words). Nothing was tuned on it.
