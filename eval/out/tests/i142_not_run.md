# #142 (new pre-registered vision-model attempt without a latency gate): not run in this batch

Decision 2026-12-09, after the B-test queue ended (18:30Z); no GPU time used, nothing pre-registered or frozen for it.

Why not: #142 is not a ready test but a new protocol that still has to be written and frozen. It needs (1) a 5 fps
sequence manifest (4 preceding frames per scored RailGoerl24 image), (2) a persistence filter (M of N frames at a
consistent ground position) applied to both the baseline segmenter's label maps and every candidate model's outputs before
the frozen `eval/vision_compare/score.py` can score them unchanged, (3) depth threshold and VLM rules, and then (4) about
4-12 GPU hours (issue estimate; about twice the test-split cost if the fit split also needs sequences). That is a separate
piece of work, larger than this batch, and needs its own review before any run.

Found while checking feasibility (useful for whoever builds it): the source videos are already on the GPU server
(`~/ext/railgoerl24_raw/imgs/2024-04-25_TUEV_Elchingen/*.mp4`, 61 entries, 8.0 GB with the annotation archive), and the
manifest's image ids carry the scenario and source frame number (for example `rg_57_00002730`), so the preceding frames
can be extracted on the server without any download. The server had 71 GB free at the end of this batch.
