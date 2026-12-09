# B11 (#117) pre-registration: road vehicles, tree trunk, beam, rock pile, animal

Pre-registered 2026-12-09, before any package was generated. Common protocol: `gpu_batch_common.md`.
Versions: v16 (submitted), v18, v19 defaults. There is no A4 (#74) or A5 (#76) candidate yet, so none is run.

## Scenes (`eval/inject_synth4.py`, SCENES b11_*), from `eval/PRODUCTION_CONDITIONS.md` tests 4 and 5

**Test 4, road vehicle on a level crossing** (drawn broadside, body colour dark or white, dark windows, wheels): car
4.5 x 1.5 m, van 5.5 x 2.3 m, truck 10 x 3.8 m; dark and white; at s = 500 m and 700 m; lateral 0; radar T0 (tripod,
strong, from 1176 m). One vehicle per package (two would hide each other): 12 packages. Off-centre (issue): car dark at
500 m with its centre 2.5 m right (crosses the right rail), truck white at 700 m with its centre 4.0 m left (crosses the left
rail), labelled hazards: 2 packages.

**Test 5, long / flat objects and an animal:** `b11_t5a`: tree trunk across both rails 6 x 0.5 m (s 560), steel beam lying
along the track 6 m x 0.3 m x 0.3 m (s 680, per-frame perspective drawing), rock pile 0.4 m (s 800), radar T2 for each;
`b11_t5b`: cow-like dark silhouette 2.2 m long x 1.4 m high (s 560, radar T3), tree trunk off-centre at lateral +2.0 m
(s 760, crosses the right rail, T2).

16 GPU packages x 3 versions = 48 runs.

## Pass marks (registered in PRODUCTION_CONDITIONS.md; exact form here)

* **Test 4 (per vehicle placement, 14):** first alarm range >= **300 m** AND alarm kept to 30 m = alarm coverage over the
  frames with truth range 30-400 m >= **0.9**. Logged (v16, v18, v19): share of the frames with the vehicle's radar track
  confirmed and within 700 m in which the camera found a candidate blob (`cues.n_blobs > 0`, `gpu_batch_server.py cands`).
* **Test 5 (per object, 5):** share of the object's paste-mask pixels the segmenter labels **Rail Track** (class 12),
  pooled over the frames where the mask has >= 20 px, **< 0.5**; and first alarm range **>= 200 m**.

A version passes test 4 / test 5 if every placement / object passes. Expected from the code (camera.py: blobs > 6 m wide
are dropped, blobs > 2 x 1.7 m tall are not candidates): trucks and possibly vans fail test 4.
