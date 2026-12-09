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

## Radar-variant links (audit SA4, added 2026-12-09T17:11Z)

The `__occnoradar` packages are made by `eval/inject_synth4.py make b5_d5 b5_d15 b5_h70` (function `make()`, radar variant
`occnoradar`): a new folder with **POSIX symlinks** (`os.symlink`, absolute targets) to the main package's `frames`, `seg`,
`frames.csv`, `ins.csv`, `labels.json` and `masks.npz`, plus its own `radar.json` and `truth.json`. All on the server only.
The main `~/gpubatch` folder also links to the shared ride data (last lines). No junctions or hard links; nothing on the
laptop links into the main folder (the copies in `<main>/runs/tests/b5/` were fetched with `tar -h`, i.e. as files).
Removal rule: `shutil.rmtree` on a package folder (as `inject_synth4.py make` does when it rebuilds `eval/synth4/<pkg>` or
`<pkg>__<variant>`) is safe: Python's `rmtree` unlinks symlinks inside the tree and never follows them, and these folders
hold no hard links or junctions. Not safe: `rm -r` with a trailing `/` on a link (`rm -r frames/` deletes the target's
contents) and any recursive delete run *through* a link. `rm -r ~/gpubatch` would not follow the links either, but as a
precaution the top-level data links to `~/suite` and `~/rail_explore` are removed only with `unlink` before any cleanup.

Timing: the listing below was made at 2026-12-09T17:11Z, after the B5 runs had finished (driver `done` 16:16:05Z); the links
were created by the generation at 16:02-16:03Z and not changed since (the same targets and the file hashes match the
copies scored).

```
b5_d5__occnoradar/frames -> /home/ubuntu/gpubatch/eval/synth4/b5_d5/frames (symlink, directory; content hash in b5_input_folders.sha256)
b5_d5__occnoradar/frames.csv -> /home/ubuntu/gpubatch/eval/synth4/b5_d5/frames.csv (symlink) sha256 ae13a43a8cf493ef6a1a785ab6b4d306375df5258f9af317a1338ad7b539585d
b5_d5__occnoradar/ins.csv -> /home/ubuntu/gpubatch/eval/synth4/b5_d5/ins.csv (symlink) sha256 ee57e12ab39cd770f15af369131c02d10c6fb40cc5ef0523ec0c90eb315d6a22
b5_d5__occnoradar/labels.json -> /home/ubuntu/gpubatch/eval/synth4/b5_d5/labels.json (symlink) sha256 45a812bc4c5d96a8b1853b98451f5adb130399f6b449dbeb62b7a7a90b0b691f
b5_d5__occnoradar/masks.npz -> /home/ubuntu/gpubatch/eval/synth4/b5_d5/masks.npz (symlink) sha256 cf2505dc8b1862a4de5ae7b61f9e550275e92bd066110e4db21e6c2edbb10645
b5_d5__occnoradar/radar.json regular file sha256 8c9d01c1557de3e1124c1664c35e1ef83f32964819aef02d60dcc1f81ace95f5
b5_d5__occnoradar/seg -> /home/ubuntu/gpubatch/eval/synth4/b5_d5/seg (symlink, directory; content hash in b5_input_folders.sha256)
b5_d5__occnoradar/truth.json regular file sha256 696f107894c2097cef06a31bc9eb7adba993edc17e550c4fd46ee548f7846c77
b5_d15__occnoradar/frames -> /home/ubuntu/gpubatch/eval/synth4/b5_d15/frames (symlink, directory; content hash in b5_input_folders.sha256)
b5_d15__occnoradar/frames.csv -> /home/ubuntu/gpubatch/eval/synth4/b5_d15/frames.csv (symlink) sha256 ae13a43a8cf493ef6a1a785ab6b4d306375df5258f9af317a1338ad7b539585d
b5_d15__occnoradar/ins.csv -> /home/ubuntu/gpubatch/eval/synth4/b5_d15/ins.csv (symlink) sha256 ee57e12ab39cd770f15af369131c02d10c6fb40cc5ef0523ec0c90eb315d6a22
b5_d15__occnoradar/labels.json -> /home/ubuntu/gpubatch/eval/synth4/b5_d15/labels.json (symlink) sha256 c62a40de33f0f3fc20386cc03666c23e8d0e15cb22da62f0ecb7f090efdaec8a
b5_d15__occnoradar/masks.npz -> /home/ubuntu/gpubatch/eval/synth4/b5_d15/masks.npz (symlink) sha256 67f3c9a7d3a63c3dbd2f03c8d0c09ab73140f05388c358a1456b532347c6aaba
b5_d15__occnoradar/radar.json regular file sha256 8c9d01c1557de3e1124c1664c35e1ef83f32964819aef02d60dcc1f81ace95f5
b5_d15__occnoradar/seg -> /home/ubuntu/gpubatch/eval/synth4/b5_d15/seg (symlink, directory; content hash in b5_input_folders.sha256)
b5_d15__occnoradar/truth.json regular file sha256 79cb5a05f55942a55ee884311cd0e98ba0baed441349b1cd318509d03aa1e955
b5_h70__occnoradar/frames -> /home/ubuntu/gpubatch/eval/synth4/b5_h70/frames (symlink, directory; content hash in b5_input_folders.sha256)
b5_h70__occnoradar/frames.csv -> /home/ubuntu/gpubatch/eval/synth4/b5_h70/frames.csv (symlink) sha256 ae13a43a8cf493ef6a1a785ab6b4d306375df5258f9af317a1338ad7b539585d
b5_h70__occnoradar/ins.csv -> /home/ubuntu/gpubatch/eval/synth4/b5_h70/ins.csv (symlink) sha256 ee57e12ab39cd770f15af369131c02d10c6fb40cc5ef0523ec0c90eb315d6a22
b5_h70__occnoradar/labels.json -> /home/ubuntu/gpubatch/eval/synth4/b5_h70/labels.json (symlink) sha256 c1a18f54bcf7ba706e9cb9f585a04c2a36fbee81db5a378f2f93726d85e442cf
b5_h70__occnoradar/masks.npz -> /home/ubuntu/gpubatch/eval/synth4/b5_h70/masks.npz (symlink) sha256 a4c97ed698e6c6f7d7c87e52708ca4073a3580e9758f78a056678c875e35b0b5
b5_h70__occnoradar/radar.json regular file sha256 8c9d01c1557de3e1124c1664c35e1ef83f32964819aef02d60dcc1f81ace95f5
b5_h70__occnoradar/seg -> /home/ubuntu/gpubatch/eval/synth4/b5_h70/seg (symlink, directory; content hash in b5_input_folders.sha256)
b5_h70__occnoradar/truth.json regular file sha256 ba80307ff30a0fa7814fd19fd7904064fd9f6b4f11d70eea9acbbcdd5820c3f5
~/gpubatch/frames -> /home/ubuntu/suite/frames
~/gpubatch/frames.csv -> /home/ubuntu/suite/frames.csv
~/gpubatch/ins.csv -> /home/ubuntu/suite/ins.csv
~/gpubatch/radar.json -> /home/ubuntu/suite/radar.json
~/gpubatch/inject.py -> /home/ubuntu/suite/inject.py
~/gpubatch/tools/rails/seg_m2f/labels -> /home/ubuntu/rail_explore/seg_m2f/labels
~/gpubatch/tools/rails/seg_m2f/rail -> /home/ubuntu/rail_explore/seg_m2f/rail
```

## Deviations (dated)

* 2026-12-09: the scorer's `hidden.json` lookup for the radar-variant packages was fixed after the outputs were copied, when the first scoring attempt crashed on the missing file (amendment 3). The full B5 score with the fixed scorer then existed at 16:29Z, before amendment 3 was committed at 16:30:34Z (`score.json` sha256 8f9b31dc4f238371037ab138d7c9b92b6ad6df7ee1066a6e505ffccb1eaa5f44). The later check after the commit reused all 18 own_eval outputs (inputs identical) and recomputed only the marks; the score file kept the same hash.
* Inputs (sha256 over the sorted per-file sha256 list; 450 files each): b5_d5 frames 32c162ed..., seg/labels c689e17f..., seg/rail bd273a80...; b5_d15 frames e3b16e18..., seg/labels a8b187f8..., seg/rail dc15c42b...; b5_h70 frames 91d5fc10..., seg/labels fb41e793..., seg/rail 40d71878... (full values in `b5_input_folders.sha256`). The `__occnoradar` variants use the same folders.
* 2026-12-09T15:57Z: an aborted first start generated nothing (amendment 1, `gpu_log.md`).
