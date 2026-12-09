# B5 (#104) results: real occluder in front of a person, stale radar

Pre-registration: `b5_prereg.md` (frozen in commit 87ae8b2, amendments 1-3). Synthetic data on the real ride (pasted
person, drawn concrete block, transplanted radar), **not real objects**. Scored 2026-12-09 with `eval/gpu_batch_score.py`
(version of amendment 3). GPU: 3 packages, 9.5 min (16:02:53-16:12:20 UTC). Runs: 18 (v16, v18, v19 x 6 packages),
all `ok`. Raw output hashes: `b5_outputs.sha256` (server) and `b5_scored_inputs.sha256` (everything scored); numbers:
`b5_score.json`; per-run own_eval outputs in `<main>/runs/tests/b5/own/` (not committed).

**v16, v18 and v19 gave identical numbers on every setup**, so one table covers all three.

## Verdict

| mark | result | |
|---|---|---|
| M1 kept (row >= 0.16 in every frame, first radar report to 5 m) | 12 / 12 setup x variant cases, share 1.000 (341-450 frames each) | **PASS** |
| M2 no alarm transferred (fully hidden: person conf - block conf <= 0.1) | 1 of 4 assessable cases passes | **FAIL** |
| **B5 overall** (all three versions) | | **FAIL** |

## M2 detail (the 100 %-hidden persons; the 40 % / 70 % setups are never fully hidden, so not assessable)

| package | block radar | fully hidden frames | frames over 0.1 | max excess | person first alarm | person first "person" label |
|---|---|---|---|---|---|---|
| b5_d5 (block 5 m in front) | T0 | 428 | 0 | 0.001 | 478.6 m | never |
| b5_d15 (15 m in front) | T0 | 433 | 1 | 0.101 | 478.6 m | 24.4 m |
| b5_d5__occnoradar | none | 428 | 428 | 0.982 | 485.3 m | 465.1 m |
| b5_d15__occnoradar | none | 433 | 433 | 0.982 | 483.6 m | 463.4 m |

Reading: when the block has its own radar track, the hidden person's row carries about the block's confidence (a pass at
5 m, a one-frame fail by 0.001 at 15 m). When the block has **no** radar track, the hidden person's track takes the
block's camera evidence: it alarms at about 485 m at confidence 0.98 and is labelled a person from about 464 m, while no
pixel of the person is visible. That is the transfer the mark forbids. In practice the alarm is on the safe side (a real
obstacle stands 5-15 m nearer on the same track), but the class and the confidence are not the person's own.

## M3 (report only): alarm ranges

* Fully hidden persons: first alarm 478.6-485.3 m (from the block's evidence, above).
* Partly hidden persons are kept but mostly **not alarmed**: 40 % hidden, block 5 m in front: never alarmed (caution rows
  only); 40 % hidden, block 15 m: first alarm 46.4 m; 70 % hidden, 5 m: never; 70 % hidden, 15 m: 24.4 m.
* The blocks themselves: first alarm 480.4-485.3 m when they have a radar track, none without one.

## Limits

* Synthetic: one cut-out per setup, a drawn block, radar transplanted from the far person (T1, stale below 361 m) and the
  tripod (T0). Real occluders (trolleys, platform edges) and their radar shadows may behave differently.
* M2 is assessed only where the person is >= 98 % hidden by its paste mask (`hidden.json`).
* v18 / v19 change the map floor and stale handling; neither acts here (identical output).

## Deviations (dated)

* 2026-12-09: the scorer's `hidden.json` lookup for the radar-variant packages was fixed after the outputs were copied, when the first scoring attempt crashed on the missing file (amendment 3). The full B5 score with the fixed scorer then existed at 16:29Z, before amendment 3 was committed at 16:30:34Z (`score.json` sha256 8f9b31dc4f238371037ab138d7c9b92b6ad6df7ee1066a6e505ffccb1eaa5f44). The later check after the commit reused all 18 own_eval outputs (inputs identical) and recomputed only the marks; the score file kept the same hash.
* Inputs (sha256 over the sorted per-file sha256 list; 450 files each): b5_d5 frames 32c162ed..., seg/labels c689e17f..., seg/rail bd273a80...; b5_d15 frames e3b16e18..., seg/labels a8b187f8..., seg/rail dc15c42b...; b5_h70 frames 91d5fc10..., seg/labels fb41e793..., seg/rail 40d71878... (full values in `b5_input_folders.sha256`). The `__occnoradar` variants use the same folders.
* 2026-12-09T15:57Z: an aborted first start generated nothing (amendment 1, `gpu_log.md`).
