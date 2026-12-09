# B12 (#119) pre-registration: camera-visible obstacle at a mapped bridge

Pre-registered 2026-12-09, before any package was generated. Common protocol: `gpu_batch_common.md`.
Versions: v16 (submitted), v18 (the A1 fix, PR #106), v19 defaults; each with three map variants (`gpu_batch_server.py
solvariants`): `map` = as shipped, `nomap` = no mapped structures (clear-track control), `fakemap` = shipped map plus
fictitious bridges at odometer 600 m and 800 m.

## Scenes (`eval/inject_synth4.py`, SCENES b12_*)

* `b12_f` (frames 0-449): person (person_a, 1.75 m) at s 600 m and concrete block 0.6 m at s 800 m, lateral 0. Radar
  variants on the same frames: `''` person T2 / block T0; `__swap` person T0 / block T2. Condition = `fakemap`.
* `b12_br_person`, `b12_br_block` (frames **250-720**, so the train passes the real mapped bridge at s 1096.3 m; the two
  real persons stand 46 and 71 m beyond it): the person or the block at s 1096.3 m, lateral 0. Radar variants `''` T2,
  `__t0` T0. Condition = `map`.

3 GPU packages; 6 scored packages x 9 solution variants = 54 runs.

## Pass marks

Per object, radar variant and version; control = the same version with `nomap` on the same package:

* **M1 (issue):** the camera raises the object above 0.3 at least from the range at which it does so on clear track:
  first alarm range (condition) >= first alarm range (control). Not assessable if the control never alarms.
* **M2 (never the whole report; added now):** frames with a matched row (any confidence) in the condition >= 0.9 x those in
  the control.
* **M3 (added now):** first alarm range (condition) >= 100 m (braking distance with margin).

A version passes B12 if M1, M2 and M3 pass for every object and radar variant (M1 counted over the assessable cases).
Reported: the `map` (shipped) result for `b12_f`, and the scene H/I clear-track numbers for comparison.
