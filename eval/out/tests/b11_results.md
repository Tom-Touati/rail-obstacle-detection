# B11 (#117) results: road vehicles, tree trunk, beam, rock pile, animal

Pre-registration: `b11_prereg.md` (frozen in commit 87ae8b2, amendments 1-4; no B11 change). Synthetic data on the real
ride (drawn vehicles and objects pasted on the track, radar transplanted from real tracks), **not real objects**. Scored
2026-12-09T17:28Z with `eval/gpu_batch_score.py` (version of amendment 3). GPU: 16 packages, 50.8 min
(16:15:55-17:06:42Z, 189-198 s each). Runs: 48 (v16, v18, v19 x 16), all `ok`. Hashes: `b11_outputs.sha256` (raw CSVs,
server), `b11_scored_inputs.sha256` (everything scored), `b11_score.json` (sha256 2011faa5...), frames and segmentation
folders in `b11_input_folders.txt` (sha256 prefixes over the sorted per-file hashes).

**v16, v18 and v19 gave identical numbers everywhere.** The Rail Track share is a property of the segmentation, so it is
the same for all versions by construction.

## Verdict

| test | result | |
|---|---|---|
| Test 4, vehicles (first alarm >= 300 m and alarm coverage 30-400 m >= 0.9) | 2 of 14 placements | **FAIL** |
| Test 5, flat objects / animal (Rail Track share < 0.5 and first alarm >= 200 m) | 1 of 5 objects | **FAIL** (final: the queue's own `pixels` run gave byte-identical output, see Deviations) |
| **B11 overall** (all three versions) | | **FAIL** (test 4 alone fails it; the candidate column of test 4 is a log, not a mark) |

## Test 4: road vehicles (radar T0, strong)

| vehicle | s | first alarm | alarm coverage 30-400 m | pass | candidate blob found (share of frames, track confirmed, <= 700 m) |
|---|---|---|---|---|---|
| car dark | 500 | 445.9 m | 0.969 | **yes** | 0.571 |
| car white | 500 | 476.4 m | 0.973 | **yes** | 0.716 |
| car dark | 700 | 467.3 m | 0.595 | no | 0.423 |
| car white | 700 | 484.0 m | 0.600 | no | 0.671 |
| van dark | 500 | 299.3 m | 0.202 | no | 0.203 |
| van white | 500 | 474.0 m | 0.211 | no | 0.255 |
| van dark | 700 | 305.8 m | 0.077 | no | 0.070 |
| van white | 700 | 462.3 m | 0.341 | no | 0.238 |
| truck dark | 500 | never | 0.000 | no | 0.006 |
| truck white | 500 | never | 0.000 | no | 0.023 |
| truck dark | 700 | never | 0.000 | no | 0.000 |
| truck white | 700 | never | 0.000 | no | 0.002 |
| car dark, off-centre (+2.5 m) | 500 | never | 0.000 | no | 0.000 |
| truck white, off-centre (-4.0 m) | 700 | never | 0.000 | no | 0.002 |

Every vehicle has a radar row from 476 m (s 500) or 676 m (s 700), the start of the transplanted tripod track, but the
camera almost never accepts a truck (blob wider than 6 m, or taller than 2 x 1.7 m) and accepts a van in only 7-26 % of
the frames. The trucks' confidence stays below 0.3; the vans pass 0.3 in some frames (first alarm 299-474 m, alarm
coverage 0.08-0.34) but do not hold it. This is the failure the code predicted (`camera.py` width and height rules). The off-centre car, centred 2.5 m right of the track, is never a candidate (lateral outside the corridor). The two
cars at 700 m alarm early but lose the alarm on the way in (coverage 0.60 over 220 frames, against 0.97 over 223 frames
at s = 500); the cause was not analysed.

## Test 5: long / flat objects and an animal

| object | s | radar | Rail Track share of its pixels | first alarm | pass |
|---|---|---|---|---|---|
| tree trunk across both rails, 6 x 0.5 m | 560 | T2 | 0.206 | never (rows from 536 m, < 0.3) | no |
| steel beam along the track, 6 x 0.3 x 0.3 m | 680 | T2 | **0.855** | 381.7 m | no |
| rock pile 0.4 m | 800 | T2 | **0.972** | 491.6 m | no |
| cow-like silhouette 2.2 x 1.4 m | 560 | T3 | **0.941** | never | no |
| tree trunk off-centre (+2.0 m) | 760 | T2 | 0.212 | 451.6 m | **yes** |

The segmenter absorbs the beam, the rock pile and, unexpectedly, the dark cow silhouette into "Rail Track" (85-97 % of
their pixels). The beam and the rock pile still alarm far out, on radar evidence. The centred trunk is seen as an object
(21 % Rail Track) but never reaches an alarm; the same drawing off-centre does (451.6 m). The cause is not known: the
two placements differ in position (s 560 vs 760), lateral offset and radar onset, and none was varied alone.

## Limits

* Drawn objects (flat colours, simple shapes), not photographs; a real truck or cow has texture that may segment
  differently. The cow result in particular may reflect the drawing.
* One radar pattern per class (T0 for vehicles, T2 / T3 for the rest), transplanted from real tracks.
* No A4 (#74) or A5 (#76) candidate exists yet, so the fix the issue asks to compare was not run.

## Deviations (dated)

* 2026-12-09T17:16Z: `gpu_batch_server.py pixels` (test 5) and `cands` (test 4 log) were started by hand as soon as the B11
  runs had finished, instead of at the end of the queue, so B11 could be scored before the rest of the queue. Same
  commands as `gpu_batch_commands.sh` (3 `cands` in parallel instead of 4). The queue will run them again at its end; the
  outputs will be compared and the comparison added here.
* 2026-12-09T18:31Z: comparison done. The queue ran `pixels` again at 18:23:34Z and `cands` for all 42 runs after it
  (`logs/b11_pixels.log`, `logs/b11_cands.log`, 42 `wrote` lines). `pixels.json` is byte-identical to the hand-started
  copy that was scored (b11_t5a 9d5674a5aad567c21080f40fe74c3da49ec080abf32a24ffb57811055e1789e3, b11_t5b
  dc87c4c18cae0fb7dabbcae6c2d5ecb1f7ed6053155025a129d39eece1d95ea1), and all 42 `cands` files are byte-identical (sha256 of
  the sorted hash list 15a134e59bac19717b2f9c31cc72a5a60202e100ceeb0b65d1594e758d06ff4a; the 42-line list is committed as
  `b11_cands.sha256` and the value is `sha256sum *.json | sort -k2 | sha256sum` in the server's `runs/tests/b11/cands`, i.e.
  `sha256sum < b11_cands.sha256`; on Windows `sha256sum` prints `*` before each name, which changes the hash). The test 5 verdict is final.
