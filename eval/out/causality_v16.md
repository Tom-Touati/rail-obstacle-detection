# Causality check, submitted v16 (eval/causality_check.py, dev cache, 2026-12-09)

On the clean ride v16's drift tracker never shifts the horizon, so this run does not exercise that code path under drift.

```
cut at 90 s: 971 rows in the full run up to the cut, 971 in the truncated run: IDENTICAL
cut at 110 s: 1309 rows in the full run up to the cut, 1309 in the truncated run: IDENTICAL
cut at 130 s: 1651 rows in the full run up to the cut, 1651 in the truncated run: IDENTICAL
cut at 150 s: 1951 rows in the full run up to the cut, 1951 in the truncated run: IDENTICAL
CAUSALITY CHECK PASSED
```
