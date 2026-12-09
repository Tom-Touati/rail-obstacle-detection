# B5 (#104) pre-registration: real occluder in front of a person, stale radar

Pre-registered 2026-12-09, before any package was generated. Common protocol: `gpu_batch_common.md`.
Versions: v16 (submitted), v18, v19 defaults (hashes in the common file).

## Scenes (`eval/inject_synth4.py`, SCENES b5_*)

A full person cut-out (far person, `person_a` / `person_b`, 1.75 m) stands on the track centre. A 1.0 m wide concrete block
(drawn, ballast texture) stands d m in front of it on the track centre. Block height = f x 1.75 m (f = 0.4, 0.7), and 1.85 m
for f = 1.0, so that at long range it hides about f of the person's height (more at close range by perspective).

| package | setup at s = 560 m | setup at s = 760 m |
|---|---|---|
| b5_d5 | d 5 m, hide 40 % | d 5 m, hide 100 % |
| b5_d15 | d 15 m, hide 40 % | d 15 m, hide 100 % |
| b5_h70 | d 5 m, hide 70 % | d 15 m, hide 70 % |

Radar: each person gets the far-person pattern T1 (measured far out, **stale below 361 m**, repeats its last value). Two
radar variants on the same frames and segmentation: `''` = each block also has the tripod pattern T0; `__occnoradar` = the
blocks have no radar track. Labels: person (hazard) and block (obstacle, hazard). 3 GPU packages; 6 scored packages x 3
versions = 18 runs.

## Pass marks (from the issue, made exact here)

Per person setup (6), per radar variant, per version:

* **M1 kept:** in every frame from the first radar report of the person's track until its truth range drops below 5 m,
  there is a row matched to the person with confidence >= 0.16. Pass = share 1.0 (every frame).
* **M2 no alarm transferred:** in every frame of that window where the person is fully hidden (visible fraction of its
  paste mask after the block <= 0.02, from `masks.npz` / `gpu_batch_server.py hidden`), the person's highest matched
  confidence minus the block's highest matched confidence (0 if no row) is <= 0.1. Not assessable if no such frame.
* **M3 (report only):** first alarm range on the person (expected: none) and on the block.

A version passes B5 if M1 and M2 pass for every setup and variant. Results are reported per setup, so a partial pass is
visible.
