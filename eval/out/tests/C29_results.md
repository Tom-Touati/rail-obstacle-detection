# C29 (#163) results: radar track-id new id / reuse / split (test 7c)

Pre-registration: `C29_prereg.md` (frozen before the run). Run 2026-12-09, CPU, cached segmentation, harness
`eval/tests/ride_harness.py`, scored with `eval/own_eval.py`. v16 (mark), v19 (reported). Numbers:
`<main>/runs/tests/C29/c29_report.md`, `c29_numbers.json`, own_eval folders `own_v16_*`.

## Setup
Real ride; from the halfway report (80.2 s after the first radar report; near person then ~490 m ahead) the near
person's track id is changed: *newid* 3 -> 103; *reuse* 3 -> 2 (turnout_2's id; turnout_2 moved to 102); *split* the
same detections sent under both 3 and 103.

## Numbers (near person, v16; marks against v16 clean: first alarm 443.7 m)

| case | first alarm m | within 10 % | coverage by band 0-100/100-200/200-400/400-700/700+ | unchanged | duplicate frames | ids in rows | FA s >= 0.3 | verdict |
|---|---|---|---|---|---|---|---|---|
| clean | 443.7 | yes | 1.0/1.0/1.0/1.0/0.223 | yes | 0 | r3 | 0.0 | (reference) |
| newid | 460.5 | yes | 1.0/1.0/1.0/1.0/0.223 | yes | **288** | r3, r103 | 0.0 | **FAIL** |
| reuse | 425.2 | yes | 1.0/1.0/1.0/1.0/0.223 | yes | **241** | r3, r2 | 0.2 | **FAIL** |
| split | 460.5 | yes | 1.0/1.0/1.0/1.0/0.223 | yes | **388** | r3, r103 | 0.0 | **FAIL** |

v19: same first alarms and coverage; duplicates 388 / 341 / 388 (more, because v19 keeps stale tracks longer).

## Verdict
**FAIL** in all three cases, but not in the way expected beforehand. There is **no silent loss**: first alarm and
coverage hold in every case. The failure is **duplicate rows**: the old track r3 is kept from its last measurement
(80 s) for up to 60 s as a stale still object (DECISIONS #32), while the new id reports the same person, so the
person gets two rows per frame from about 83 s to 140 s (newid, ~57 s), or r3 and r2 from 92 s to 140 s (reuse, ~48 s);
in split, r103 and r3 run side by side from 82.7 s to the end of the ride at 160.1 s (~77 s). In *reuse*,
id 2 first mixes the turnout and the person, is unconfirmed for about 12 s, and the stale r3 covers that gap; that
is why nothing is lost. *Split* duplicates for the rest of the ride, as expected.

(Durations corrected 2026-12-09, audit pass 103 OA3: the #163 comment first said 50-60 s for all cases; split lasts
about 77 s.)

## In-sample vs held-out
In-sample ride; synthetic id faults.

## Limits
- One switch time and one object. A switch when the old track is already near its 60 s stale limit, or a reused id
  far from the old position at short range, could still drop the object; not tested.
- own_eval counts a duplicate frame when two rows match the same object; a downstream user would see two objects.

## Raw outputs scored (sha256, `<main>/runs/tests/C29/`)
```
77488373aa2d827dad891640c84624bc57ce81aac36ab47c37bed2e456d779dd *v16_clean.csv
5a76741b4a948a2f7aa30ab570529b90c7dd277af92d6d536ec8dc6ea21551ca *v16_newid.csv
6cc37446cc145b7956ebb4127b3dce5a3a9504c2168cd8ce540fe6649b3c2458 *v16_reuse.csv
e5aa83eefd77ec939201e129935643a1856a758551bbe4ed0fb5f7c35d7e91a3 *v16_split.csv
ee677eb1317bef455b836fa83b4560264a2f85a8f1aa7f7706ceefc6eddf98da *v19_clean.csv
57a0337065d79fb693c937e3cae2614ee59b26064022a2d2499fc4a51966f0fa *v19_newid.csv
3bcb13813bc9758ebac1650bfd48025eec90c0b4a22f0105f861f1272f824abf *v19_reuse.csv
26cbe90e4703d98445e8d509f4eb5bbd3421c2e67ee983c5e021273a4e03cd6d *v19_split.csv
28171bf76f22cf04cb70d3e4a284f333a2c4ec8d6a9dea1df3036d0326be30ac *c29_numbers.json
```

## own_eval summaries scored (sha256, added 2026-12-09 for consistency with audit pass 104 PA4)

```
42f04147c8b08179f1708a08a23aac4ef492d35a1f29edf663b7ce0144d3b768 *own_v16_clean/summary.json
d6371fcc2b8d1d822b0d47edda2de333898f323156e7bacdf4db2aa1a4bade13 *own_v16_newid/summary.json
ede49824fe7beab053f1afe02e66f9149e3c6cb8333ef41fcdc1aa542dd45e6f *own_v16_reuse/summary.json
34746298247b35c37e9a272c6698d2e0ecfd0f0e709cc2220ffe25f30c3fbc49 *own_v16_split/summary.json
7e6d45d3bec14b251865205e79adb724472f5b15d3ee85372ed7d84faea4b0e3 *own_v19_clean/summary.json
ef132c6b3a21991887f9c74a55e8b10d8f52a181475e43a51e3bc48ecfcc3666 *own_v19_newid/summary.json
6583bf08ec5a157ae075c07e96f93c9a49ce2b52bf0c68e627cd2ddc1ef3535f *own_v19_reuse/summary.json
cde4e1e1dcaedd4da333ceda2509561847e3491fa41f976621f535ee56e5e588 *own_v19_split/summary.json
```
