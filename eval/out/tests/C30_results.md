# C30 (#164) results: INS speed error, INS gap, GNSS jump

Pre-registration: `C30_prereg.md` (frozen before the run). Run 2026-12-09, CPU, cached segmentation, harness
`eval/tests/ride_harness.py`, scored with `eval/own_eval.py` (truth always from the true INS). v16 (marks), v18
and v19 (reported). Numbers: `<main>/runs/tests/C30/c30_report.md`, `c30_numbers.json`.

## Numbers (v16)

| case | far person stale window (from 135.4 s): kept, median err, p90 abs err | near / far first alarm m | FA s >= 0.3 | mark |
|---|---|---|---|---|
| clean | 124/124, -0.78 m, 0.78 m | 443.7 / 426.6 | 0.0 | (reference) |
| speed x 1.02 | 124/124, **-7.40 m, 7.91 m** | 447.1 / 426.6 | **28.2** | **FAIL** (stale bar) |
| 3 s INS gap at 140 s | 124/124, -0.74 m, 0.78 m (max 0.85) | 443.7 / 426.6 | 0.0 | **PASS** |
| GNSS +30 m north | 124/124, -0.78 m, 0.78 m | 443.7 / 426.6 | **5.4** | **FAIL** (FA bar) |
| GNSS -30 m | 124/124, -0.78 m, 0.78 m | 443.7 / 426.6 | **5.4** | **FAIL** (FA bar) |

v18 and v19 give the same stale errors, first alarms and FA s >= 0.3 in every case (their FA over all rows is
103-118 s, the known effect of keeping the 0.16 floor).

## Verdict
- **Speed x 1.02: FAIL.** The far person's stale range drifts to 7.4-7.9 m too short (2 % of the ~360 m driven since
  its last radar measurement), so its row leaves the max(5 m, 3 %) gate: own_eval counts 28.2 s of false alarm on
  "nothing" (the drifted r1 row, from 126.6 s) and the far person's 0-100 m coverage falls from 1.0 to 0.0
  (100-200 m: 0.26). Same on v18/v19. As predicted beforehand from the code.
- **3 s INS gap: PASS.** Extrapolating the last speed through a 3 s gap while braking costs under 0.1 m.
- **GNSS +/- 30 m: FAIL**, but not in the feared way. The persons are untouched (same first alarms), and the 8 m map
  gate never moved onto them. Instead the shift moves the mapped bridge (1096 m) away from turnout_2 (1091 m),
  which the map had been explaining: the turnout's radar object comes back as a false alarm, 27 frames (5.4 s) at
  >= 0.3, the same 5.4 s as running with no map at all (`runs/map_penalty`, ref-nomap). Both directions give the
  same numbers.

**Added 2026-12-09 (audit pass 105 QA2; verdicts unchanged).**
- Under both GNSS shifts, v16's false-alarm time over **all rows** (any confidence) rises from **16.8 s** (clean) to
  **103.4 s**: the turnout_2 radar object, no longer explained by the shifted bridge, stays in the output at the 0.16
  floor from 37.8 s to 141.0 s (517 frames). Source: `c30_report.md` rows v16 clean / gnssN30 / gnssS30 (column
  "FA s all") and `own_v16_gnssN30/summary.json`, `own_v16_gnssS30/summary.json` (`false_alarms.conf>=0.by_target`).
- The gnssS30 output is **byte-identical** between v18 and v19 (both `v18_gnssS30.csv` and `v19_gnssS30.csv` have
  sha256 `d3ef3da2df71d7fcedab4ca10ffe2f6f07d7a34f3cfcd8f25a795f7b82baf6a0`); gnssN30 is identical between them too
  (checked with `cmp`).

## In-sample vs held-out
In-sample ride; synthetic INS / GNSS faults.

## Limits
- One factor (1.02), one gap position, a constant (not sudden mid-ride) GNSS offset, one shift size.
- The stale bar can only be tested on the far person (the only naturally stale track).
- The GNSS result shows the map prior currently suppresses a real false alarm by coincidence of position (turnout
  5 m from a mapped bridge); a GNSS error removes that.

## Raw outputs scored (sha256, `<main>/runs/tests/C30/`)
```
77488373aa2d827dad891640c84624bc57ce81aac36ab47c37bed2e456d779dd *v16_clean.csv
2d8166b153d6085b77b9e0630e1740b4836f849aaac7b399513036c00f65deff *v16_gap3s.csv
0569ccfd13ab69cf3fb94d48663ed28c107e0b9704d3eb7856df4f27b20ce522 *v16_gnssN30.csv
d3ef3da2df71d7fcedab4ca10ffe2f6f07d7a34f3cfcd8f25a795f7b82baf6a0 *v16_gnssS30.csv
99aee376a1bc22cc117c7c7770e05b265a94f7a135774c5ca3d6521ceb50a52c *v16_spd102.csv
ee677eb1317bef455b836fa83b4560264a2f85a8f1aa7f7706ceefc6eddf98da *v18_clean.csv
8d8c81c4cee8c160d53fff274744059c1e28c20fbd505ae486e39bb8af6dd398 *v18_gap3s.csv
3376ad6b3c382e68fecf3f5aa33c2399d314ab0bc3228284e0ca3336bccc31fe *v18_gnssN30.csv
d3ef3da2df71d7fcedab4ca10ffe2f6f07d7a34f3cfcd8f25a795f7b82baf6a0 *v18_gnssS30.csv
fedcab8ffcea5dbbc5c3ca519065aeb0805f8987fa64d0b9e24dbde5f864c65c *v18_spd102.csv
ee677eb1317bef455b836fa83b4560264a2f85a8f1aa7f7706ceefc6eddf98da *v19_clean.csv
8d8c81c4cee8c160d53fff274744059c1e28c20fbd505ae486e39bb8af6dd398 *v19_gap3s.csv
3376ad6b3c382e68fecf3f5aa33c2399d314ab0bc3228284e0ca3336bccc31fe *v19_gnssN30.csv
d3ef3da2df71d7fcedab4ca10ffe2f6f07d7a34f3cfcd8f25a795f7b82baf6a0 *v19_gnssS30.csv
fedcab8ffcea5dbbc5c3ca519065aeb0805f8987fa64d0b9e24dbde5f864c65c *v19_spd102.csv
bc07c4658bc35bda5d5710be62ebd2a0371115f6efb898e74bd42234d0613638 *c30_numbers.json
477c45b49fe0ae600bcb51f8b0323ed94d51a2fc7f2671ce301d99c821b5b009 *own_v16_clean/summary.json
d0c74f7ab7efe721629faa4da311adf61e76c39575d4d95bb372349cd0c77bdc *own_v16_gap3s/summary.json
38b3685f619008563b272b81ea5f36c00fc1186ef31bcc2eb0fc8bde052f4b06 *own_v16_gnssN30/summary.json
41ef993d4a2f7a57191c63aac14332f8591d2116a0f1c043d13d79116c6c870c *own_v16_gnssS30/summary.json
fb4426859bc6f2a32ddd4a916669c7e5356b8b5917138bd1e7e1b5878e7d2e47 *own_v16_spd102/summary.json
22d4f8b86ee216a1d57cacd5aa97018e0dfc58b8dd4d4703ba15efc8b146746b *own_v18_clean/summary.json
57e9d420d679528e0696fb1af72bb80f254ba4c5990f8b1c77a29d4005a8e57d *own_v18_gap3s/summary.json
ba4773af8ab60935f588b300a0ba870ecb7c774db34d9de235321e877120c09d *own_v18_gnssN30/summary.json
53f6ecbe0172cc9045806ab9cf1bf8937b8965e3004806b2c88275474ac3cb81 *own_v18_gnssS30/summary.json
9ffe1da61cdb3904192bb1b46b7ee1dfa4793065ca25b535eaf20f75e9060a4c *own_v18_spd102/summary.json
af07ba7cde9e8cfb322a2386381d4b73e144aae69db6da9a007c3f4ccc0d530d *own_v19_clean/summary.json
d8cc78e12d73222152249b0a1398eaa2eb73bb64d4f849356ffb7e062c3a48c2 *own_v19_gap3s/summary.json
183c78df0b081adce39e40259fc7252f9682f13290a0f63474218f5813c1fc74 *own_v19_gnssN30/summary.json
344afe3fd89a1132f97a8dd07e66f847fa9395f155bba8ddd7818dd13ab62d3d *own_v19_gnssS30/summary.json
89562cbb37f7ea91dabd031e983d58f9507e38a7e3db250fb1c5a8697937e1bf *own_v19_spd102/summary.json
```

## Review of PR #174 (2026-12-09, finding 6)
Under the gnssS30 shift, **v16's output is byte-identical to v18's and v19's** (all three `*_gnssS30.csv` have sha256
`d3ef3da2df71d7fcedab4ca10ffe2f6f07d7a34f3cfcd8f25a795f7b82baf6a0`). Under gnssN30, v18 = v19
(`3376ad6b...`) but v16 differs (`0569ccfd...`; first difference at line 285), as it does on the clean ride (v18 keeps
the 0.16 floor for objects at mapped structures).
