# B7 (#109) results: semi-transparent occluders (foliage, mesh)

Pre-registration: `b7_prereg.md` (frozen in commit 87ae8b2, amendments 1-4; no B7 change). Synthetic data on the real
ride (two pasted persons on the track, near-person radar pattern T3; a drawn foliage or mesh panel 1 m in front at opacity
0.4 or 0.6), **not real objects**. Scored 2026-12-09 with `eval/gpu_batch_score.py` (version of amendment 3). GPU: 5
packages, 16.1 min (17:37:07-17:53:15Z). Runs: 15 (v16, v18, v19 x 5), all `ok`. Hashes: `b7_outputs.sha256`,
`b7_scored_inputs.sha256`, `b7_score.json` (sha256 090bba89...), folders in `b7_input_folders.txt`.

**v16, v18 and v19 gave identical numbers.**

## Verdict

| mark | result | |
|---|---|---|
| M1 (issue): first "person" label >= 0.7 x the control's, 8 comparisons | 2 of 8 | **FAIL** |
| M2 (owner's emphasis on detection): first alarm >= 0.7 x the control's, 8 comparisons | 3 of 8 | **FAIL** |

## Detail (control without overlay: person_600 labelled a person and alarmed from 310.1 m; person_800 from 474.8 m)

| overlay | person | first "person" label | M1 | first alarm | M2 |
|---|---|---|---|---|---|
| foliage 0.4 | 600 | 276.5 m (0.89 x) | pass | 279.8 m (0.90 x) | pass |
| foliage 0.6 | 600 | 219.3 m (0.71 x) | pass | 246.2 m (0.79 x) | pass |
| mesh 0.4 | 600 | never | fail | never | fail |
| mesh 0.6 | 600 | never | fail | never | fail |
| foliage 0.4 | 800 | 173.7 m (0.37 x) | fail | 173.7 m (0.37 x) | fail |
| foliage 0.6 | 800 | 141.8 m (0.30 x) | fail | 407.5 m (0.86 x) | pass |
| mesh 0.4 | 800 | never | fail | never | fail |
| mesh 0.6 | 800 | never | fail | never | fail |

Reading:

* **Behind the mesh panel the person is never alarmed and never called a person**, at either opacity, although the radar
  keeps a row on it in every frame (coverage 1.0 at conf >= 0 in all bands). The confidence stays below 0.3 down to the
  last frames.
* Behind foliage the nearer person keeps most of its range; the farther person loses most of it, except that its first
  alarm at opacity 0.6 (407.5 m) is earlier than at 0.4 (173.7 m). That is not monotone in opacity; the cause was not
  analysed (one cut-out per position).
* Every person keeps a row from the radar's first report (576 / 776 m) in all packages: detection at caution level is
  kept, the alarm is what is lost.

## Limits

* Drawn panels: foliage as leaf discs (about 75 % cover), mesh as a uniform panel with a wire pattern; real fences and
  vegetation look different. "Opacity" is a compositing weight, not a physical model.
* One cut-out per position; position and cut-out are confounded.

## Deviations (dated)

* None for B7.
