# Freeze log for `PREREG_FROZEN.txt`

`PREREG_FROZEN.txt` is in `sha256sum -c` format (`<hash> *<path>`, paths from the repository root). Check with
`sha256sum -c eval/out/tests/PREREG_FROZEN.txt`. Each entry is added in the same commit as the file, before the
test it belongs to is run, except where noted here.

- 2026-12-09 15:47Z: B1_prereg.md, B2_prereg.md frozen (originally in a free-text format).
- 2026-12-09 (after B1/B2 were scored): file rewritten in `sha256sum -c` format (audit pass 100, LA1); B1/B2 scripts,
  command files and the dated amendments added. Their hashes are of the files as used at run time (unchanged since
  the pre-registration commit 940ca51, except the B2 exploratory script, which was written after the results).
- 2026-12-09T15:58Z: B3, B4, B8, B9, C29, C30, C31 frozen before any of them was run (prereg, script, commands), with the shared eval/tests/ride_harness.py.
- 2026-12-09 (audit pass 101): input label/ground-truth/sensor files of all tests and the B1/B2 note added; added while B3/C29/C31 were running (read-only inputs).
- 2026-12-09T16:07Z: I170 prereg frozen before the suite was built; the suite and command hashes follow before the scored run.
- 2026-12-09 (audit pass 102 NA2): the 43 entries for git-ignored data files (ride INS/radar/frames.csv, scene
  labels/truth/radar, OSDaR23 / RailGoerl24 truth, night labels) were moved out of `PREREG_FROZEN.txt` into
  `DATA_HASHES.txt` (**post hoc**: added while/after runs started; check only where the data exist, with
  `sha256sum -c eval/out/tests/DATA_HASHES.txt` from the worktree, whose data are junctions/hard links to the main
  folder). `PREREG_FROZEN.txt` now holds only files in git and is checkable from a clean checkout. The segmentation
  caches the tests read are listed by folder hash in `SEG_DIR_HASHES.txt` (post hoc; method `eval/tests/dir_hash.py`).
- 2026-12-09T16:16Z: I170 suite (tests/*.py, reference csv) and commands frozen before the scored run. The suite was developed and dry-run against the current code before this (5/5 pass, 57 s; 4/4 mutations caught); that dry run is not the scored run. `tests/` added to the .gitignore whitelist.
- 2026-12-09 (PR #174 review): ride_harness.py and B3_run.log redacted (user name); new harness hash listed, old kept as a superseded comment; amendment file hashed.
- 2026-12-09 (audit pass 107 SA2): tests/link_data.py added (new file; frozen tests/*.py unchanged).
- 2026-12-09 (audit pass 108 TA2): tests/link_data.py changed (small files copied, not hard-linked; link manifest) and tests/unlink_data.py added; old link_data hash kept as a superseded comment. Not part of any scored run.
- 2026-12-09 (audit pass 109 UA3): tests/unlink_data.py rewritten (finds every junction/symlink in the checkout, exits 1 if any remains); tests/test_unlink_data.py added (run_all now 6 tests). Not part of any scored run.
- 2026-12-09 (audit pass 110 VA1/VA2): link_data.py records exactly its links with targets and never writes through a runs/ link; unlink_data.py removes only manifest links and refuses without a manifest or in the data folder; test_unlink_data.py has 4 cases on fake folders. Not part of any scored run.
