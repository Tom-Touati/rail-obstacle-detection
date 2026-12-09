# B2 amendment (2026-12-09): solution version and script hashes

Added because of audit pass 100 (LA1, LA2). **Timing, stated plainly:** this amendment was written *after* B2 had
been run and scored (results committed earlier the same day); the audit request arrived after that. It changes no
measurement, data or pass mark. It only records facts that were true at run time.

- Solution version: **v16**. `solution/` git tree `6e59717803f97c3fde43df2ee029cb964054fe59`, identical to
  `solution_v16/` and to `solution/` on `origin/main` (`7c25972`). Only its person classes (`camera._person_lut`)
  matter for B2; v18/v19 do not change them.
- Branch base: `origin/docs/public-repo-fixes` at `3481dae`.
- Script and command hashes: listed in `PREREG_FROZEN.txt` (check with `sha256sum -c eval/out/tests/PREREG_FROZEN.txt`).
- Path change after the run (audit LA3): the run outputs were moved from `runs/tests/b2` to `runs/tests/B2`.
