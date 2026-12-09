# B8 (#111) results: person at a mapped structure

Pre-registration: `B8_prereg.md` (frozen before the run). Run 2026-12-09, CPU, scenario A with its cached
segmentation, harness `eval/tests/ride_harness.py`, scored with `eval/own_eval.py` against
`eval/synth/scenA/labels.json`. Numbers: `<main>/runs/tests/B8/b8_report.md`, `b8_numbers.json`.

## Setup
A fictitious bridge added to a copy of the solution's map 3 m beyond the person (603 m for P1, 823 m for P2). The map
rule fired as intended: the person's radar object was flagged `known_infra` in 364 (P1) and 445 (P2) frames.

## Numbers (first row / first alarm >= 0.3 / first person-class alarm, metres ahead)

| version | case | P1 (fully visible) | P2 (lower 60 % hidden) | P2 rows 0-100 / 100-200 / 200-400 / 400-700 m coverage | mark |
|---|---|---|---|---|---|
| v16 | control | 576 / 308 / 308 | 787 / 466 / - | 0.14 / 1.0 / 1.0 / 1.0 | - |
| v16 | bridge at P1 | 576 / **280** / 280 | 787 / 466 / - | (unchanged) | **PASS** (P1) |
| v16 | bridge at P2 | 576 / 308 / 308 | 449 / **never** / - | 0.0 / 0.0 / 0.06 / 0.17 | **FAIL** (P2) |
| v18 | control | 576 / 308 / 308 | 787 / 466 / - | 0.14 / 1.0 / 1.0 / 1.0 | - |
| v18 | bridge at P1 | 576 / **280** / 280 | 787 / 466 / - | (unchanged) | **PASS** (P1) |
| v18 | bridge at P2 | 576 / 308 / 308 | 787 / **never** / - | 0.14 / 1.0 / 1.0 / 1.0 | **FAIL** (P2) |

False alarms (>= 0.3) are 41.6 s in every case: the known scenario-A paste artefact (PRODUCTION_CONDITIONS 7c), not
caused by the bridge.

## Verdict
- Primary mark (issue recipe, P1, v16): **PASS**, first alarm 280 m (control 308 m; the bridge delays it by about 28 m,
  still beyond 200 m). Same on v18.
- Second mark (P2, the hidden person the title is about): **FAIL** on both versions. Without the bridge P2 is
  alarmed from 466 m; next to the bridge it is never alarmed. On v16 it also nearly vanishes from the output (rows in
  at most 17 % of frames per band, none under 200 m); v18's A1 fix keeps its rows at the 0.16 floor (coverage back to
  the control's), but still never alarms. A visible person at a structure is rescued by the camera; a mostly hidden
  one is not.

## In-sample vs held-out
In-sample ride images with pasted persons; fictitious map entry.

## Limits
- The map entry was moved, not the person: the image shows no structure (a real bridge would add its own blobs and
  radar echoes).
- One position each, 3 m from the person.
- P2's radar track goes stale below 350 m by scenario design, which adds to the loss near the end.

## Raw outputs scored (sha256, `<main>/runs/tests/B8/`)
```
87853b23efa878e4a37b65ec00bf07da1c0752b0eb83aa67c163940df44712bb *v16_bridge_P1.csv
8ff582c372adfcecc6be5196db66a89582b97865902b34a59a65c0171b96d64d *v16_bridge_P2.csv
d8fc0230f24e12436e801f614c3afb0475f879ca6716b500668c83d1d3469a8a *v16_control.csv
a720780e31dc8e8cdd3e993a5af9c66c8f13e18fe4298249a3daebce88820ba9 *v18_bridge_P1.csv
10f5cacbb95f79413761057182339b3ee1cd9216cc469c406b57aab2f6bb64b1 *v18_bridge_P2.csv
8b87633d36d13fffe3f9066338f59c5fec8d2c6379895da4ad78d65b659df129 *v18_control.csv
3574ea0c60c8c978d110b2875a5e062e86520e60db4799acbb68053d6981e967 *b8_numbers.json
```

## own_eval summaries scored (sha256, added 2026-12-09, audit pass 104 PA4)

```
0a71a05c1a2e0713a7648ab81085e694a6f9a6f902583d08ad4cab4bfd81fed8 *own_v16_bridge_P1/summary.json
ad2a497419cdd14dfad707cf2e1a21b2729230b4fa09173dc22c9fdd0dfa4c56 *own_v16_bridge_P2/summary.json
ae6a3a06c718df7f218883d68ceecd84b0df84cea869e72fdc8bb3b5f3df8481 *own_v16_control/summary.json
2d0a6bdad728c5e86448a544d7d02e946290e4b874326d94e99103308b331655 *own_v18_bridge_P1/summary.json
5cf7e41bc925d6a0c3b6feed098ed18e0b6ffba2e98d826d4e07d498206f1f1b *own_v18_bridge_P2/summary.json
50e74dc725b09106d459b922e6f404e7f7059f6357b19ff5ac849121d365771c *own_v18_control/summary.json
```
