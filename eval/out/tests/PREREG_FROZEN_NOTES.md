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
