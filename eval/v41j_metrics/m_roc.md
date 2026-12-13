# AUC-ROC of the row confidence per object type (rows; ride and external never pooled)

## Ride (own hindsight labels, eval/labels/objects.json)

AUC (positive rows / negative rows) per range band of the row.

| type | version | all | 0-150 | 150-300 | 300-700 | 700+ |
|---|---|---|---|---|---|---|
| person | v41j | 0.78 (1201 / 432) | 1.00 (274 / 224) | 1.00 (193 / 107) | 0.68 (526 / 101) | n/a (208 pos, 0 neg) |
| person | v38i | 0.75 (1201 / 378) | 1.00 (274 / 170) | 1.00 (193 / 107) | 0.59 (526 / 101) | n/a (208 pos, 0 neg) |
| obstacle | v41j | 0.66 (750 / 432) | 1.00 (87 / 224) | 1.00 (106 / 107) | 0.70 (263 / 101) | n/a (294 pos, 0 neg) |
| obstacle | v38i | 0.53 (750 / 378) | 1.00 (87 / 170) | 0.83 (106 / 107) | 0.23 (263 / 101) | n/a (294 pos, 0 neg) |

Negatives of v41j (ride): empty switch 378, ghost echo 0, infrastructure 0, nothing 54.
Negatives of v38i (ride): empty switch 378, ghost echo 0, infrastructure 0, nothing 0.

## External recordings (eval30 packages and their labels)

AUC (positive rows / negative rows) per range band of the row.

| type | version | all | 0-150 | 150-300 | 300-700 | 700+ |
|---|---|---|---|---|---|---|
| person | v41j | 0.93 (2354 / 1696) | 0.97 (362 / 1090) | 0.99 (464 / 310) | 0.99 (1239 / 296) | n/a (289 pos, 0 neg) |
| person | v38i | 0.94 (2431 / 2433) | 0.99 (367 / 1507) | 0.94 (536 / 496) | 0.95 (1239 / 430) | n/a (289 pos, 0 neg) |
| obstacle | v41j | 0.80 (456 / 1696) | 0.68 (170 / 1090) | 0.97 (87 / 310) | 0.92 (199 / 296) | - |
| obstacle | v38i | 0.81 (514 / 2433) | 0.74 (228 / 1507) | 0.99 (87 / 496) | 0.87 (199 / 430) | - |
| small object | v41j | 0.70 (573 / 1696) | 0.80 (492 / 1090) | 0.23 (81 / 310) | - | - |
| small object | v38i | 0.72 (671 / 2433) | 0.89 (590 / 1507) | 0.11 (81 / 496) | - | - |
| lying person | v41j | 0.91 (425 / 1696) | 0.95 (192 / 1090) | 0.78 (173 / 310) | 0.86 (60 / 296) | - |
| lying person | v38i | 0.90 (451 / 2433) | 0.96 (218 / 1507) | 0.78 (173 / 496) | 0.80 (60 / 430) | - |

Negatives of v41j (ext): empty switch 409, ghost echo 434, infrastructure 0, nothing 853.
Negatives of v38i (ext): empty switch 405, ghost echo 434, infrastructure 0, nothing 1594.
