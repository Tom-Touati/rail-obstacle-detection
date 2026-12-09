# I170 (#170) results: known-answer tests for the scene builders and our own scoring

Pre-registration: `I170_prereg.md` (frozen before the suite was built); suite files, reference CSV and commands
frozen in `PREREG_FROZEN.txt` before this scored run. Scored run 2026-12-09 16:41 UTC, laptop CPU, no other test
running. Logs: `I170_run_all.log`, `I170_mutations.log` (force-added; copies of `<main>/runs/tests/I170/`).

## What was built (`tests/`, plain Python, no new dependency; `tests/` added to the .gitignore whitelist)
- `test_scene_builders.py`: radar_faults clutter tracks are still (range + odometer sd <= 1.5 m and drift < 0.3 m/s);
  moving_radar_check's copied track (v = 0) starts at the ride's first radar report and stays at S0.
- `test_own_eval.py`: a hand-made 12-frame case with known answers for first detection, first sustained (legacy
  and `--fixed-sustained`), the max(5 m, 3 %) gate on both sides, gaps > 1 s, ID switches, duplicates, false alarms.
- `test_posthoc.py`: P1 ok with P2/P3 failed must list P2 and P3; PASS / PROVISIONAL / VLM cases.
- `test_solution_window.py`: the CLAUDE.md 30 s window through `inject.py` (dev cache) equals the stored v16
  reference `tests/reference/v16_window.csv` (543 rows, made from v16 when the suite was built), and a run cut at
  the window's middle gives identical rows up to the cut.
- `run_all.py` (runner), `mutations.py` (puts each bug back in a temporary copy next to the original, then deletes it).

## Numbers and verdict per mark
| mark | result | verdict |
|---|---|---|
| (a) all tests pass on the current code | 5 of 5 | **PASS** |
| (b) each historical bug put back makes >= 1 test fail | 4 of 4 caught (M1 moving-copy start, M2 fixed 6.7 m/s clutter, M3 sustained at window start, M4 posthoc lists only P3) | **PASS** |
| (c) whole set under 5 min on the laptop CPU | 20.5 s wall clock (`run_all.py`); the mutation runner, not part of (c), 77.5 s | **PASS** |

**Overall: PASS.**

## Honest notes
- The suite was developed and dry-run against the current code before freezing (5/5, 57 s under load; 4/4 caught).
  The tests were written knowing the four bugs, as the issue intends, so (b) shows the tests cover those bugs, not
  that they would find unknown ones.
- M2 is caught by the drift check, not by the sd <= 1.5 m stillness check the issue names: with the old fixed
  6.7 m/s closing, clutter track 200 stays within 1.5 m sd over its short life. A stillness test by sd alone would
  have missed this bug.
- M1-M3 are hand reconstructions from the audit descriptions (the repository history is one squashed commit); M4 is
  the exact code before commit b58abb3.
- The suite needs the git-ignored ride data and segmentation cache (main folder); it does not run on a bare clone.
- The reference test fails on every intended change of the solution; update the reference on purpose with a
  DECISIONS.md note.

## In-sample vs held-out
Not applicable (tests of our own tooling); the window test uses the in-sample ride.

## Raw outputs (sha256)
```
1696cf38b489e4d7ae1a4b1de8552dc7738e60a142e9ce324f81e64a01917e5a *eval/out/tests/I170_run_all.log
023e89bbb3fc49ef2127ce022d3bf3ad88a49a7dc7ec06e4610d3b7b58a3db6a *eval/out/tests/I170_mutations.log
dd290f8599b766bef5b4a6658ee5fc4e52007d257b11758495975c61c622f50d *tests/reference/v16_window.csv
```
