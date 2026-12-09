# B10 (#115) pre-registration: pastes at lower opacity (reduced plan)

Pre-registered 2026-12-09, before any package was generated. Common protocol: `gpu_batch_common.md`.

## Scope (owner's comment on #115, 2026-12-09)

> do it with less gpu time. just check 2 more opacity configurations. only the latest submission

So: **v16 only**, today's render mode only, **opacity 0.8 and 0.6**, against the existing opacity-1.0 packages. The issue's
other render modes, opacity 0.4, the fit-set packages, the other versions, and the G1 realism gate (which needs the
distance-matched render mode) are **not run**.

## Scenes

The four existing held-out scenes with persons: **scenA** (P1 visible, P2 lower 60 % cropped), **scenB** (P3 camera-only,
P4 late radar), **scenF** (random scene, seed 37), **scenG** (clusters). Re-rendered by `eval/inject_synth4.py b10` with
every paste's alpha multiplied by the opacity; radar, INS, labels and truth copied unchanged from the existing packages
(`~/suite/eval/synth/<scene>`). Opacity 1.0 = the existing packages and their existing segmentation. 8 GPU packages; v16 on
12 packages (8 new + 4 existing).

## Marks (from the issue, those that apply to this scope)

Persons = labelled person hazards of the scenes (the real persons of the ride are not in these frames' range).

* **G0:** `inject_synth4.py b10 ... 1.0` reproduces the existing frames byte for byte (md5 of every frame), and v16 on the
  existing segmentation reproduces the existing `~/suite/runs/suite/v16__<scene>.csv` (sha256).
* **G2 monotone:** per person, first alarm range and alarm coverage at 0-400 m at opacity 0.8 are <= 1.05 x the 1.0 value,
  and at 0.6 <= 1.05 x the 0.8 value (never = 0).
* **G3:** at 0.8, every person that alarms at 1.0 still alarms, with first alarm >= 0.85 x and alarm coverage 0-400 m
  >= 0.85 x the 1.0 value.
* **G4:** at 0.6, every person alarms by >= 150 m ahead (first alarm range >= 150 m).
* **G5:** per scene, seconds under false alarm (conf >= 0.3) <= the 1.0 value + 2 s, and person rows not on a person
  (conf >= 0) <= 2 x the 1.0 count.
* **G6 restatement trigger (not pass/fail):** if the mean first-as-person range over the persons of scenes A, F and G at
  0.8 or 0.6 is < 0.75 x the 1.0 mean (never = 0), the report's held-out synthetic table should be restated.
