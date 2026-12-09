# Causality check (frozen code, Mon Dec  7 23:10:33 JST 2026)

Rows up to each cut, full run vs run stopped at the cut (inject.py --end-ms):

- cut 90 s: 1228 rows, IDENTICAL
- cut 110 s: 1647 rows, IDENTICAL
- cut 130 s: 2089 rows, IDENTICAL
- cut 150 s: 2445 rows, IDENTICAL

## v13 (submitted code, runs/frozen_manifest_v13.txt, perception.py 32f44f63...), Mon Dec  7 23:33:36 UTC 2026

- cuts 90 / 110 / 130 / 150 s: 1228 / 1647 / 2089 / 2445 rows, all IDENTICAL

## v15 (solution_v15, OpenStreetMap prior), Tue Dec  8 06:16:28 UTC 2026

- cuts 90 / 110 / 130 / 150 s: 971 / 1309 / 1651 / 1951 rows, all IDENTICAL
