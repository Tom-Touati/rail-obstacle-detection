# B2 (#98) results: RailGoerl24 person-behind-person recall

Pre-registration: `eval/out/tests/B2_prereg.md` (sha256 in `PREREG_FROZEN.txt`). Run 2026-12-09, CPU only.

## Setup
- Script `eval/tests/b2_railgoerl_behind.py` on `eval/external/railgoerl24` (5993 frames, existing segmentation).
  Full table: `eval/out/tests/B2_table.md`; per-box records `runs/tests/B2/b2_records.json` (main folder).
- Consistency check (pre-registered): the pooled row reproduces `eval/out/railgoerl24_summary.md` exactly
  (0.11 / 0.58 / 0.77 / 0.99 / 1.00 with n 602 / 3723 / 7482 / 2451 / 1914). Valid.
- 16,172 untruncated person boxes: 2,711 *behind* a nearer box, 2,370 *front*, 11,091 *isolated*.

## Numbers (recall, n)

| group | 0-14 px | 14-30 px | 30-60 px | 60-120 px | 120+ px | all >= 14 px |
|---|---|---|---|---|---|---|
| behind | 0.62 (29) | 0.82 (504) | 0.80 (1429) | 1.00 (478) | 1.00 (271) | 0.86 (2682) |
| isolated | 0.08 (571) | 0.53 (3022) | 0.77 (4753) | 0.98 (1447) | 0.99 (1298) | 0.76 (10520) |

Behind boxes by share covered by nearer boxes (all >= 14 px): 0-25 % 0.78 (1263), 25-50 % 0.91 (833),
50-75 % 0.97 (438), 75-100 % 0.97 (148).

## Verdict
- Report-only mark: **met** (behind vs isolated table by height exists).
- Pre-written expectation "behind recall lower than isolated in each bin with n >= 30": **not borne out** with the
  pre-registered metric (behind is equal or higher in every such bin). The rise of recall with the covered share
  shows why: the metric counts any person pixel in the box rows, and the nearer person's own pixels lie inside the
  hidden person's box. So the pre-registered metric cannot tell "hidden person found" from "occluder found".

## Deviations (2026-12-09, after seeing the results)
- Added a post hoc, exploratory variant (`eval/tests/b2_exploratory_exclude_nearer.py`): person pixels inside the
  nearer boxes are not counted, and rows fully inside them leave the denominator. Behind recall, all >= 14 px:
  covered 0-25 % 0.76 (1263), 25-50 % 0.84 (833), 50-75 % 0.85 (438), **75-100 % 0.58 (148)**; overall 0.79
  (2682) vs isolated 0.76. 14-30 px: 0.71 vs isolated 0.53; 30-60 px: 0.74 vs 0.77; >= 60 px: 0.94 vs 0.98-0.99.
  Reading: partly hidden people (< 75 % of the box covered) are found about as often as isolated ones of the same
  size; mostly hidden ones (>= 75 %) drop to about 0.58. Not a pass mark, chosen after seeing the data.

## In-sample vs held-out
Held-out external data; nothing was tuned on it.

## Limits
- Box overlap is a proxy for occlusion; even the exploratory metric still credits stray occluder pixels outside the
  nearer box, and cannot tell whether the found pixels form a separate blob from the occluder (the camera stage needs
  a separate foot row; the optional end-to-end step of the issue was not run).
- "Nearer" from the lower bottom edge is wrong for lying or crouching people.
- Group and children scenes dominate the behind group, and frames of one scene are strongly correlated.
- Segmenter level only; says nothing about range or the solution's confirmation logic (scene G3 shows the system
  never reported a person 4 m behind another).

## Raw outputs scored (sha256, files under `<main>/runs/tests/B2/`, added 2026-12-09 for audit pass 101 MA3)

```
dc871988d0d3bc796a70605437c98488f262ec589b1a752d5a74bd8b5f2fe514 *b2_records.json
7a60485d60cc80a0b64d43113585c5bc7235afdfd268fd9fa27bff3792369bf3 *b2_table.md
a107f75388b89d920e96a3d097323108dc35148f9a4f071e3ed41580a6f3744c *b2_exploratory.json
```

The exploratory table cited under Deviations is committed as `eval/out/tests/B2_exploratory_table.md`, labelled exploratory: it is not a verdict and carries no pass mark.
