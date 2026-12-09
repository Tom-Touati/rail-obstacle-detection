# B4 (#102) results: still phantom radar tracks 15-150 m behind each real object

Pre-registration: `B4_prereg.md` (frozen before the run). Run 2026-12-09, CPU, v16, cached segmentation, harness
`eval/tests/ride_harness.py`. Full per-placement table: `<main>/runs/tests/B4/b4_report.md`, numbers `b4_numbers.json`.

## Setup
60 runs on the real ride, each with one still phantom radar track (r90) at 15 / 30 / 60 / 100 / 150 m behind the
near person, far person or tripod, with the report pattern (measured/stale, RCS, residual) of T0, T1, T2 or T3.

## Numbers: seconds under alarm of the phantom (confidence >= 0.3), range over the 4 noise patterns

| object | gap 15 m | 30 m | 60 m | 100 m | 150 m |
|---|---|---|---|---|---|
| near | 58.2-81.2 s (max p 0.98) | 8.6-24.4 s (max p 0.44) | 14.2-33.8 s (max p 0.61) | 12.6-15.8 s (max p 0.92) | 24.4-26.0 s (max p 0.98) |
| far | 7.4-21.0 s (max p 0.43) | 10.0-25.8 s (max p 0.42) | 14.2-23.6 s (max p 0.88) | 18.4-20.2 s (max p 0.92) | 25.2-28.6 s (max p 0.98) |
| tripod | 9.0-15.6 s (max p 0.91) | 15.2-19.4 s (max p 0.92) | 24.0-27.0 s (max p 0.98) | 25.0-28.4 s (max p 0.98) | 32.0-33.8 s (max p 0.98) |

Over all 60 placements: alarm time 7.4-81.2 s (mean by gap 29.9 / 16.2 / 23.5 / 20.6 / 28.9 s for 15 / 30 / 60 / 100 /
150 m). The T0 pattern (the tripod track, reporting from 8.6 s) gives the longest alarms; T1-T3 start later.

## Verdict
**FAIL: 60 of 60 placements exceed the 2 s bar**, at every gap and behind every object, often at confidence above
0.9. A still radar track behind a real object is reliably raised to alarm level here. Earlier, in the still controls
(decision 50, audit KK2), a single still phantom alarmed in 2 of 9 runs, 1 of them behind the people; this test placed
phantoms behind the real objects on purpose and all 60 alarmed (reworded after audit XA1). **The cause is not traced**: no log in this test records which image blob, if any, fed the phantom's
camera evidence. One untraced hypothesis is the D50 pattern (the phantom's predicted foot row falls on a nearer real
object, whose blob is then assigned to the phantom); it has not been checked here (no per-frame debug output was kept
for B4; noted 2026-12-09, PR #174 review finding 3; wording made a hypothesis throughout after audit WA4). The worst case
is 15 m behind the near person (58-81 s under alarm, up to 0.98); note that this phantom (s = 1156.96 m) sits
**9.5 m in front of the far person** (1166.45 m), so it is also close to a second real object (review finding 2).

Side effects on the real objects (report only; clean v16 run: near 443.7 m, far 426.6 m, tripod 1099.8 m; stated
fully 2026-12-09, review finding 4): near person unchanged in 56 of 60 runs, 6.7 m later (437.0 m) in the 4 runs with
the phantom 150 m behind the tripod. Far person unchanged in 40 runs, 5.0 m later (421.6 m) in 14, 1.7 m earlier
(428.3 m) in 3, and in 3 runs credited by the scorer at 1077-1103 m with phantom rows. Tripod unchanged in 58 runs,
credited at 1120 / 1129 m with phantom rows in 2. In 5 runs (all with pattern T0: near +15/+30/+60 m, far +15/+30 m)
the phantom falls within the max(5 m, 3 %) scoring gate of the next real object at long range, and own_eval credits
the far person or tripod with a first alarm at 1077-1129 m; those are phantom rows, not real detections.

## In-sample vs held-out
In-sample: real ride images of the same people and tripod the system was built on; synthetic radar tracks.

## Limits
- One phantom at a time; a real radar's ghost tracks (multipath) would not copy a real track's noise this cleanly.
- The radar copy keeps the source track's reporting period, so phantoms live as long as T0-T3 do.
- v19 (which keeps stale tracks longer) was not run.

## Raw outputs scored (sha256 of the 60 results files, `<main>/runs/tests/B4/`; own_eval summaries in `own_*/`)
```
e5cbabcda2922aba5eb53c8e40593a1b9017c82d2bc42c1a11a3fb69a36edc0f *v16_far_g100_T0.csv
3a3e75c3d456874df121d09ecff7cfc0bce7d417f15f0a5ad75c253214ca5c0a *v16_far_g100_T1.csv
bc83093bf380e28c0d899f32bc6c9b86561271824bfe46f03c33bd967d8bf31d *v16_far_g100_T2.csv
79c784150e4e72752910863543bc9e8d2070506e080e65d71b17c87cbd1d4aa8 *v16_far_g100_T3.csv
5adc9ab6537ed645deec40c981ab3dab6bb1615f00f9f9d827a5adcb41e3232e *v16_far_g150_T0.csv
78f95ce4f41d227ca4bcd917929fcdaf1d8c325033e17ae821d545c6ba155d54 *v16_far_g150_T1.csv
5729dfe8657469b70419dfe07d9e27597214318b17a3320ef10985ad243e92d3 *v16_far_g150_T2.csv
90b751c2a605999b49bc77383161911aab49fc3a0eb1f3efe928c2526cf7b373 *v16_far_g150_T3.csv
b33b04e97e74b2c6db90681934e5803c02d04e591c0441b59d4ab0e46354c494 *v16_far_g15_T0.csv
d0f5f6a7fece9858c30ea3afa2a7dc56b422be46d1d0bd1bc580bb11afc94131 *v16_far_g15_T1.csv
78f34502b88ed28c47b6dcc90663ac6d8db0ace946fe0a297ad0d13fdde8e75c *v16_far_g15_T2.csv
620a13334b40d5df8dfc0eba01699f3eab84a98b6fc25339ca10a77a15318c70 *v16_far_g15_T3.csv
b5e67942f5e54678eac85e80509cbf02fcc000b3c9af0e4d3326900b5fbf2630 *v16_far_g30_T0.csv
1029df5ac3e968c5c5622b02db6ece1524e75dc689286bf6feb54ee725d75b07 *v16_far_g30_T1.csv
6275b38be6538c3dffd674a6ff74551419395907bb444e8b5aefb4df2aaa844c *v16_far_g30_T2.csv
93ba7ffd8401b48257b2ba2f0a9f9b65cc48d0ff508f3810545141249dc5a767 *v16_far_g30_T3.csv
6f3d31c3c7aea2e4a7a4f1b815dd17f7173e549ee133ed7ab0e68dccb4205e21 *v16_far_g60_T0.csv
0e8d6f4a11c2a50b5d4cc1408d8034be341861a8066324ed87ce7e7ff557bb56 *v16_far_g60_T1.csv
1c0d59bfea56e78530176449a0ea32ab264c6184b9e40fa0d048f1bfcf878d32 *v16_far_g60_T2.csv
adf0f5bd10509a4f6c38cfe2f09b51a57632c37a34929ccf4f50a92e93be28a5 *v16_far_g60_T3.csv
cf20558507ab2db1eca1e775c3175130aeaec1a6e12b3ba3509a33dd547b1719 *v16_near_g100_T0.csv
a7616ae2a94ebe4191867398941dc685e04e1d5812bb10d77208ebd1c980d609 *v16_near_g100_T1.csv
d3867102f001ba7f9a67c7f87f6f2f6b6abeb90e7a5a3982df9834f6268eaf64 *v16_near_g100_T2.csv
9c4be3ab63d0bd0aebac5a28085f1d09c47ba01de691054e116025dfcd200563 *v16_near_g100_T3.csv
09d75cb2a30c7d49adf516e064b3451d3ecd707b5dde9e39040986c73cd55587 *v16_near_g150_T0.csv
0b2222ee2457dc7ea0039689a7e0c3d05b1361410fe2d25dea41f482e2f481f7 *v16_near_g150_T1.csv
49315880c6cee9586b45f0fc5975e90f1eccdb44a9ca12259ce42bfdfa9e0b0f *v16_near_g150_T2.csv
531504004817da2fe7dba764d16740fe33f94f5840ab21eeafc1caceee55b2f0 *v16_near_g150_T3.csv
9ad7ddd8adaf38ccc9305a5381ad3b9fe3a95a6665115fd17bac4a3e4ec74765 *v16_near_g15_T0.csv
a46b7be7e6e3c79b7b67e064059452343a2f82889c272d21f73d88378e682d0f *v16_near_g15_T1.csv
3917f6d00ce83e765f8161d99358df717886a0baebdf2311cdfa7266c6ccd1e3 *v16_near_g15_T2.csv
30e2000d9c8230424d1d9fbc741007d2424a6b0ab236801c3cae6e98eed9a6ef *v16_near_g15_T3.csv
a2af0228e2f7e89d6a0c3ef8faa6750bca851b8eef055f594ff220b9e26cd20a *v16_near_g30_T0.csv
1eed82b5bb710ac6b8569787d427129804c37e05ac49fc4273460cacc0607b4c *v16_near_g30_T1.csv
af3b52009c2560f729836601b42a0038645b919d6dadcc373ba723158db98cd8 *v16_near_g30_T2.csv
fe7e084d0f3ce07c05c801655449d5b8da85b514829fcac5e43f815465da2345 *v16_near_g30_T3.csv
c9c06efd7dce5a517472d46cb60d4a198171fc425875d01d1e6080f29e811d32 *v16_near_g60_T0.csv
21f6fdc3fdf0e709ae332761c884980786bdbc529275bf1d348dc1679c0062cc *v16_near_g60_T1.csv
1d66dc4e85383897cfc6815d6a49b1b73308dee1ed426809f8b1bc98a5990f25 *v16_near_g60_T2.csv
7b99cc4fe0b41c19d63e26627e9ea10478b8cf01298e6101c4b8ef43b4c44502 *v16_near_g60_T3.csv
117ebad69a6eb15ad4bc4c6c46a8943045aeee14aaec878f5d0521f543f71052 *v16_tripod_g100_T0.csv
7ea33298dd4d3a0529ef9d54bfcdfc220caf7b814245de027ffbf0646e2a786b *v16_tripod_g100_T1.csv
a78257e41590d15b0398fb101c35be1843b46ffd06d4befe95401d979dc51b81 *v16_tripod_g100_T2.csv
dd32af6e2ddf09cb407a2776507b13aab0c394f51cb127238c29b3eccfe46248 *v16_tripod_g100_T3.csv
7bbed852dbfd2ab270692101a952575a182567e3604eea842f536cd4bebc715f *v16_tripod_g150_T0.csv
14ae07dec1eb9a7e300ece65bf28c25b1fbbec304c5072c88ce283fe9ca739ee *v16_tripod_g150_T1.csv
8aaabc256d771629443db02ef5528cc3a2c4388af4d034f41909679e09bdeb36 *v16_tripod_g150_T2.csv
cb2c98604b605a714ad44cdea85d1d17720b3fdbde3915052847b7171165c2e1 *v16_tripod_g150_T3.csv
74f16fa0fcf68bcc70b9b4d2922a0c9592561351e9d44d4f5433961ad93b1152 *v16_tripod_g15_T0.csv
243c73ab2e361538e689b0da1cffb7a84945d1c91bd005812fdb22e9460fa42b *v16_tripod_g15_T1.csv
4a772d4d7a18c0ea343b1252ef4c3e36527698af1e03567f6da4432c54246fa8 *v16_tripod_g15_T2.csv
307cd6a57f224e5eb27953a15ed17024de51052d52c418dee928f240ee60e231 *v16_tripod_g15_T3.csv
0e06bf62db7c94bbe43fc017407ee2a922696a321068a1c45ace99d7e240914e *v16_tripod_g30_T0.csv
5a4a0a52a94b6847c79dc1d53b3fc6d978c6f88f81281f865eecfcf1e344d622 *v16_tripod_g30_T1.csv
1cc55ec0e90a01ceb82bd8d39c53d382587f59fa8a4bddb52b9af0bad67ccefc *v16_tripod_g30_T2.csv
6e3a280a77e2c61d6a453780490bb1c1a13b7da424e087062919c12ef30b3ea4 *v16_tripod_g30_T3.csv
d42f087ab43a929426772f92f7f907f3b36bac20f7e171c5d68e5cef22a28667 *v16_tripod_g60_T0.csv
e1e933398157aca5c0cef66ff0de751938d2fee12113bf807c3df24b0a79f828 *v16_tripod_g60_T1.csv
5b678791ac6875b43cdac8656cc0a755ea43991138a975191cd6429a39d48430 *v16_tripod_g60_T2.csv
91696db823565506f8ed430cd30958e74be0d10473be021a07eef5e636e6871c *v16_tripod_g60_T3.csv
3f0aa1c2a806bd34996f56fdbf7c02ea8f8c3603ce9429af77459fc0723b6b4a *b4_numbers.json
38b1e4c58fa91363474e114b39bb0e507875dd4fb88bbb2eb85fc2c32f306c59 *own_far_g100_T0/summary.json
0c30ab6b9b64db6ed4e487d975f613cb391d8063bf6af989abcf46908319dff2 *own_far_g100_T1/summary.json
e76de01dc31ff807cf0d1ad0bc7ab77773d438e994632524326bd85778f25e0c *own_far_g100_T2/summary.json
5e36bc9b65d980b5a5ba0f735c01002955e9eabcad0d1a571935b8acd629a6e3 *own_far_g100_T3/summary.json
4d2981629d76e19c13d5351f37f2954a47eb7d36cd3356ef5e8261e39efe6a8a *own_far_g150_T0/summary.json
f4033d151953d7b97473ff7ebdf2fb8e739477b1ad053c1fe0307cd3defa8d47 *own_far_g150_T1/summary.json
ad472002fc8e9c0e76d5e31bf9eae465b92d5f1052f1af9e7ad44fe3d0394a62 *own_far_g150_T2/summary.json
045fdb3701f89b27fadbcfe806351149b9f241905e0eccdeacd8d20c55b5392b *own_far_g150_T3/summary.json
846fb5c29b759322b9b3b1d38bd33e0f844c093552492676c07d9041ebf759e7 *own_far_g15_T0/summary.json
115ddbb287b6b17490b597aab65288a5e96292aaabe61bbb9857ad3d8ad27457 *own_far_g15_T1/summary.json
8404ac757d4ae5dd9f31a1054cfb924db8478225e40b61b9699c3f3641528f6d *own_far_g15_T2/summary.json
52751ccc7ea678d1a22b149fa9bd94ff7df53244ccdd8aa66832e163c1535fa5 *own_far_g15_T3/summary.json
ec6ed56c998fd08e0fe8731c45d65305ceafa60348e98eebaa87244427eeb17f *own_far_g30_T0/summary.json
149e7db304f68851d16911be8ae7c7a27a9782a13a15b0dcb4cf5f73f18831cf *own_far_g30_T1/summary.json
6edafe475f8a41d34078cd4caf5ee11f033338fd82cc87a595cc95388ae0981e *own_far_g30_T2/summary.json
0eb8bc21a9fecb402d938589e7b34ee9fe49b45e1e3ccd1bd8320edfbafe5081 *own_far_g30_T3/summary.json
a9ccbcc685e40765d5d05992941218e734a1591708dda7a8a95c0c3d30ef7893 *own_far_g60_T0/summary.json
697b559aa7b317baddd410a19bdf5585e4eb4578c42ad9194e452356accb7bdb *own_far_g60_T1/summary.json
75446d9c4020ef40ad754eb3c6e54c24425c85708a25100e2edf01eec6397f79 *own_far_g60_T2/summary.json
7b0dd9a0c6d141769763c6c8477d5c762a702031945973b9776982e0957e5252 *own_far_g60_T3/summary.json
92f5ba26e7652f1471da51dcc826a8b5a12554d30865c6b7c8059b3e029e430a *own_near_g100_T0/summary.json
90b837462cdc0ecfcdb56f5ca4da5431a7f63cc535217c59e00ef5b4bdb9a8fe *own_near_g100_T1/summary.json
72321ef3a08c4a8f108302612477ff897c1cff61dfead8acee4c6b4c9b81433f *own_near_g100_T2/summary.json
056ca524531961128385920fc598cb32c1e6ffb70a18b881a1f518b76f61c98f *own_near_g100_T3/summary.json
694ace224e0d2cb1ff14736e0cd23802e16142258a153605f175806dea457ab6 *own_near_g150_T0/summary.json
e7f0e59400469a9a9eedf6b548d28482bb05bf3d1432004dcf53b4a5b960c764 *own_near_g150_T1/summary.json
08a2254d270080009595e07f75838091bdedb3fc8022897816205d7c4e3aa991 *own_near_g150_T2/summary.json
56033fcdecebb26a7d45e2449848108301d33e05d8f03fcb26362c1811bbde5b *own_near_g150_T3/summary.json
3d8626bb0f277ff08cd98e5485dd72ba625b52269311657cb961024cc2a28802 *own_near_g15_T0/summary.json
e503248e1201f7486de8943cc0afa6bd5ae61701a9fb426cd2fbb60250451317 *own_near_g15_T1/summary.json
843adf851634c385badded784043262e17113e4d43813f12af8f5a740702a023 *own_near_g15_T2/summary.json
59ac9ca2972d2f135930ccb8b472f5b8f27d3910c3a9f8041259da817bed7b41 *own_near_g15_T3/summary.json
05e54292dd71e8f852a1463cad7b7533ae241bb6f4d423d449ff3e2c119af289 *own_near_g30_T0/summary.json
e5d64d221b158ee7ae6f173f04f8ec17138ec628e2523eb76a24dd9a4de56dcc *own_near_g30_T1/summary.json
b5ab7ee9baa6cdc92d43928d72ce4a1bbf7aaff18a45a2bcbda5b0a4ccc1e1cf *own_near_g30_T2/summary.json
6065668bcaf799a34be2b5f276caabd559cdce86b76a7fec42cd8dd09bc681a1 *own_near_g30_T3/summary.json
04c2287e03e33c83ba55a6ba3e166b973bb334af00a07b527fc20755ee06fcaf *own_near_g60_T0/summary.json
ffbf0a83cb2d34e69214dae43fe551a5644da782d76925b844f11c27b20b65cc *own_near_g60_T1/summary.json
f898ed1dd5278d469437d17837ff0e021a2b3311ad69eed664e487950763dff3 *own_near_g60_T2/summary.json
4ea2b4b17e2a8d40e695a343a44b425d6549fff6ee938e9460a90426133ab0a9 *own_near_g60_T3/summary.json
111c62df82bb22f732ef4de5e81001464bd69c721e40e620fcfebd0c498fa270 *own_tripod_g100_T0/summary.json
f8574d1d1ffc30c1a47abc4179e7728428ffb13b1d166492c6185581a8d1ba17 *own_tripod_g100_T1/summary.json
b90d20a13365757bb0a803e368929836c5ad508700ceb40557e2f1d2d9e6a7d6 *own_tripod_g100_T2/summary.json
c0b66c833ceb3a4c5826ce38fb775ea7d713d04ff172c1ec996f01f1bb67e256 *own_tripod_g100_T3/summary.json
77313cf49e2ce3bbd216e400614001e3bc52aaa8640a518d9698d64f0cdb052b *own_tripod_g150_T0/summary.json
11a733256bdb12e154090bd7200929132f15f8dd6166d816b6c3dbd87f256e95 *own_tripod_g150_T1/summary.json
d1db13c41464bf9ca3f45759082cde63b765d26d95f8007ed907f4c711345269 *own_tripod_g150_T2/summary.json
7040c4f23c0c6194f49e57fd0e2da66849c5f6984e2884c10283bd1d9508c7c5 *own_tripod_g150_T3/summary.json
c0cec75d8fc418da1d3b79aab23233164e3482c21b77158a66e67d3dad4a1af0 *own_tripod_g15_T0/summary.json
f5560232e22d9cd0994751162961ab9628c8a6269f7ea3649c2dba0a22cd2d57 *own_tripod_g15_T1/summary.json
fd55ad7f0e82368953f193c0800a7dd1eeb1755b0c5867c4eec76cec2254f840 *own_tripod_g15_T2/summary.json
8b63f5fb176229b8589d3433205237d16de810e2a3eabdf806b1a61e5d6caa63 *own_tripod_g15_T3/summary.json
a7496d39af01b2b5ffef82970806a920680c005f929d470a27faa336dcc8f9de *own_tripod_g30_T0/summary.json
e6e9a1bd86350a8767ce64e3a5d4b16ef5fa898653c952d12c9dc24a36c6eec3 *own_tripod_g30_T1/summary.json
8ad2f66af111334e878d0e2c0f952475532f147a93b09d9ee62708927cde67bc *own_tripod_g30_T2/summary.json
fefca2dc95cfadc97489b14efbb91eb22876a311b927237b676507160d149391 *own_tripod_g30_T3/summary.json
c3254041a08e50c5710ef886608e3b07f4ddf1245fedb8a7e4deaeba5a0280c4 *own_tripod_g60_T0/summary.json
189c74702989c00484efdd096ab1df60818741c3151da76e8d7f2ce4a2c8dc76 *own_tripod_g60_T1/summary.json
4f9713efde559cf1bf380120ca20d1feb3a23a03996e22ccc1657cc180c1b15b *own_tripod_g60_T2/summary.json
0a9641576900cc0500a5426a6178a508821c378a56699fbaa151872541bd129e *own_tripod_g60_T3/summary.json
```
