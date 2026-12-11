# N12: can several frames make tiny objects recognisable?

2026-12-11. Code `eval/n12/`, plan frozen before scoring (`eval/out/n12_plan.md`), pictures `runs/night/n12_grid.png`.

**Short answer.** The standard tools are burst super-resolution, video super-resolution networks, adding up weak evidence over time, and averaged silhouettes. The first two need pictures whose pixels are too coarse for the lens ("aliased"); **this camera's pictures are not**, so extra frames
only remove noise. The test agrees: no method that merges frames beat one enlarged frame. Averaging the network's *answers* over frames is the only use of extra frames that did not hurt, and it gains only 1 person of 48 in each half. GAN enlargement is dangerous: it removed real people and invented objects.
**Recommendation: keep v25's single x4 crop plus the mean of the answers. Stop work on super-resolution.** What limits us at 600-800 m is contrast, not the number of frames.

## 1. The physics: can 5-10 frames of this camera hold more detail than one?

More frames give real resolution only if each frame is **aliased**: detail finer than the pixels must leave a trace that changes when the picture moves by a part of a pixel.
All classical methods rest on this ([Wronski et al. 2019](https://arxiv.org/abs/1905.03277) use raw colour-filter data because it is aliased; [drizzle](https://arxiv.org/abs/astro-ph/9808087) was made for undersampled telescope images).
Without aliasing, more frames only remove noise.

**Size of things** (focal length 4655 px):

| distance | 1 pixel | person 1.7 m tall | person 0.5 m wide | mast 0.15 m wide |
|---|---|---|---|---|
| 300 m | 6 cm | 26 px | 8 px | 2.3 px |
| 450 m | 10 cm | 18 px | 5 px | 1.6 px |
| 600 m | 13 cm | 13 px | 4 px | 1.2 px |
| 750 m | 16 cm | 11 px | 3 px | 0.9 px |
| 900 m | 19 cm | 9 px | 3 px | 0.8 px |

**Edge sharpness** (`eval/n12/physics_edges.py`, 225 straight edges of masts, signals and the bridge in 65 frames): a black-white edge is **1.0-1.1 px** wide (10-90 %), with a bright rim from the camera's own sharpening. The response is 0.4-0.6 at 0.375 cycles
per pixel and 0.1-0.2 at the finest pattern the pixels can carry. So blur is *below* the 1.5 px limit we set beforehand; sharpness alone does not settle it.

**Direct aliasing test** (`eval/n12/physics_alias.py`, 4,751 patch pairs of consecutive frames at the far end of the track). If there is aliasing, fine detail agrees between two frames when the shift is a whole number of pixels and disagrees at half a pixel. Agreement (1 = the same) at
fine detail, 0.35-0.45 cycles per pixel, sideways / up-down:

| pictures | whole-pixel shift | half-pixel shift |
|---|---|---|
| **ride camera** | 0.48 / 0.55 | 0.55 / 0.49 |
| control: ride frames made aliased on purpose | 0.74 / 0.86 | 0.52 / 0.53 |
| control: the same without aliasing | 0.80 / 0.90 | 0.72 / 0.83 |

The ride camera shows **no aliasing we can measure**: no drop at half a pixel. Its finest detail (0.45-0.5) has 0.2 % of the power of coarse detail and agrees only 0.2 between frames, so it is noise and compression. The camera or its video compression has already filtered it away.
(The JPEGs themselves are light, quantiser steps of 1-4; smeared grass in the frames points to an earlier video compression.)

**What is left for several frames:** in the band 0.35-0.45, one frame is about half noise, half signal. Averaging 5 frames cleans that band. That is a gain in noise, not in pixels, and it is what the earlier mean and the probability averaging already collect.
**Answer: multi-frame super-resolution cannot make a 12 px person a 24 px person with this camera.** It could with raw sensor data or with a longer lens.

**How many pixels are needed?** [Johnson's criteria](https://en.wikipedia.org/wiki/Johnson%27s_criteria) (human observers, 50 % success): 2 pixels across the object to detect, 8 to recognise the kind, 13 to identify. For a person at our focal length: detect beyond 1,000 m, recognise at about
290 m (counting the width) to 540 m (counting the square root of the area). Our 450-800 m zone is between the two: a "something" is visible, its kind is guessed from context and colour. Detectors behave the same: on [TinyPerson](https://arxiv.org/abs/1912.10664) (size = square root of box area) the baseline gets AP50 29 at 2-8 px, 48 at 8-12 px
and 53 at 12-20 px; a person at 600 m is about 7 px by that measure. Caltech's benchmark stops at 30 px because [its human annotators became unreliable below that](https://pdollar.github.io/files/papers/DollarCVPR09peds.pdf).

## 2. Standard methods

### 2a. Building a better picture from several frames

| method | date, licence, weights | what it needs | speed | invents detail? | causal |
|---|---|---|---|---|---|
| Shift-and-add, [drizzle](https://arxiv.org/abs/astro-ph/9808087) | 1998-2002; [code](https://github.com/spacetelescope/drizzle), own open licence | aliased frames, exact shifts | ms | no | yes |
| [HDR+ / handheld multi-frame SR](https://arxiv.org/abs/1905.03277) | 2019; Google code closed, [open version](https://github.com/Jamy-L/Handheld-Multi-Frame-Super-Resolution) MIT, no training needed | **raw** frames | 100 ms per 12 MP frame on a phone | no | yes |
| [DBSR](https://github.com/goutamgmb/deep-burst-sr) 2021, [BSRT](https://github.com/Algolzw/BSRT) 2022 (MIT), [Burstormer](https://github.com/akshaydudhane16/Burstormer) 2023 (MIT) | weights public | **raw** frames (DBSR and BSRT: 14) | not stated | little (pixel loss) | yes |
| Satellite multi-image SR ([PROBA-V](https://kelvins.esa.int/proba-v-super-resolution/), [RAMS](https://github.com/EscVM/RAMS) Apache-2.0, [HighRes-net](https://github.com/ServiceNow/HighRes-net)) | 2019-2021 | 9+ aliased 16-bit frames; must be trained on our own pairs | fast | little | yes |
| [BasicVSR++](https://arxiv.org/abs/2104.13371) | 2021, [Apache-2.0](https://github.com/ckkelvinchan/BasicVSR_PlusPlus), weights | ordinary video | 0.3-0.9 s per crop of 5 frames on our busy T4 | little (pixel loss) | yes, on a stored window |
| [RVRT](https://github.com/JingyunLiang/RVRT), [VRT](https://github.com/JingyunLiang/VRT) | 2022, **non-commercial** (RVRT CC-BY-NC) | 14-30 frames, much memory | slow | little | on a stored window |
| [RealBasicVSR](https://github.com/ckkelvinchan/RealBasicVSR) 2021 (Apache-2.0), [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) 2021 (BSD-3) | weights | real, degraded video | 0.15-0.3 s per crop | **yes (GAN)** | yes |
| [Stream-DiffVSR](https://arxiv.org/abs/2512.23709) 2025, causal | demo weights | video | 0.33 s per 720p frame on an RTX 4090 | **yes (diffusion)** | yes |
| [CDA-VSR](https://arxiv.org/abs/2603.07694) 2026, causal, uses the codec's motion vectors | [repository](https://github.com/sspBIT/CDA-VSR), no licence stated | the compressed stream | made for real time | little | yes |
| Turbulence removal ([DATUM](https://github.com/xg416/DATUM) 2024, TMT 2023) | weights public, **no licence stated** | long video, strong heat haze | not stated | some | not stated |

Why GAN and diffusion are ruled out: it is proven that looking natural and being correct are [at odds with each other](https://arxiv.org/abs/1711.06077). Such a network fills gaps with what was common in its training pictures, and people are common.
Also known for 20 years: beyond a small enlargement, [extra frames add less and less](https://ri.cmu.edu/publications/limits-on-super-resolution-and-how-to-break-them) and the prior does the work; the limit can be [calculated](https://www.microsoft.com/en-us/research/?p=151767).

### 2b. Recognising directly on few pixels

| method | finding |
|---|---|
| Enlarge / slice before detection ([SAHI](https://github.com/obss/sahi), MIT, 2022) | 5-7 AP points from slicing alone. **This is what v25's x4 crop does.** |
| Super-resolution before the detector | helps mostly when trained *with* the detector ([Haris et al.](https://arxiv.org/abs/1803.11316)). On real low-resolution faces, SR alone [was worse than giving the small image directly](https://idiap.ch/paper/synth-lrfr) to the recogniser; with very small images [SR no longer helps](https://yadda.icm.edu.pl/baztech/element/bwmeta1.element.baztech-2f73716f-e7c7-465e-92d8-ad6fc2aed095/c/11_koziarski_cyganek_impact_of_low_resolution_on_image_recognition_2018_4.pdf) |
| Classifier trained on degraded pictures | [staged training](https://arxiv.org/abs/1605.06695) (large pictures first, then small ones) works; shrinking in training [recovers most of the loss, less so with JPEG](https://arxiv.org/abs/2007.13005). N2 tests this |
| Video detectors that mix features of several frames (FGFA, MEGA; weights public) | **bad on tiny objects**: on [XS-VID](https://arxiv.org/html/2407.18137v1), objects under 12 x 12 px: FGFA 0.2 AP, MEGA 1.1, one-frame YOLOv8-S 17.8, a YOLO with movement features 21.5 |
| A few frames stacked into the detector's input | [+4.4 points](https://arxiv.org/abs/2506.20550) for 3 frames; needs retraining, and mostly helps moving objects. Ours stand still |
| Track-before-detect (radar, infrared): add weak evidence along the track before deciding | the standard answer for targets too weak for one frame; works [only if the object and the alignment are steady](https://arxiv.org/abs/2405.09054). Ours are; v25 and the solution's running score already do this |
| Number-plate reading from several frames | the nearest comparison of fusing *pictures* and fusing *answers*: [voting over frames raised 30 % to 42 %](https://arxiv.org/abs/2505.06393) after SR |

### 2c. Silhouettes

- **Averaged aligned silhouettes** are the standard in gait recognition (the "gait energy image": the mean of the silhouettes over one walking cycle). Inputs are normally [64 px tall](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11397920/) (an early system [scaled people to 80 px](https://www.cis.upenn.edu/~jshi/humanact/publication/collins02silhouette.pdf)).
  We found no published result at 10-20 px.
- **Template matching** of outlines ([Gavrila](https://www.cs.berkeley.edu/~malik/cs294/gavrila99.pdf), about 1999) needs clean edges along the outline. At 12 px the outline is 25-30 pixels in total.
- **Matting networks** ([MODNet](https://github.com/ZHKKKe/MODNet) Apache-2.0, [Robust Video Matting](https://github.com/PeterL1n/RobustVideoMatting) GPL-3.0) expect a person filling much of the picture. Not usable here.
- **Shape in metres** is the part that fits us: radar and calibration give the distance, so height and width in metres are known. At 600 m one pixel is 13 cm, so a 0.15 m mast and a 0.5 m person differ by 1 against 4 px.

## 3. Decision table

| method | needs | expected gain at 10-20 px | cost per crop | risk | verdict |
|---|---|---|---|---|---|
| x4 crop, one frame (v25) | - | done: +26 to +35 points over the whole frame | 32 ms GPU | low | **keep** |
| Burst merge with measured sharpening | 5 aligned frames | noise only | about 0.2 s CPU here, 10 ms if written well | low | **tried** |
| BasicVSR++, with a one-frame control | 5 frames | small; the control shows whether frames or prior do it | 0.3-0.9 s on the busy GPU | stripes when the motion guess fails | **tried** |
| Averaged silhouette + shape in metres | 5 aligned maps | names the object, weak below 15 px | segmentation + 1 ms | depends on the segmenter's map | **tried** |
| Real-ESRGAN | 1 frame | none expected | 0.3 s | **invents objects** | shown as a warning, never use |
| DBSR, BSRT, Burstormer, handheld SR | raw frames | none without aliasing | - | - | skip: we have no raw frames |
| Drizzle / shift-and-add | aliased frames | none | ms | - | skip: no aliasing; v25 tried its relatives |
| RVRT, VRT | non-commercial licence | as BasicVSR++ | seconds | licence | skip |
| FGFA, MEGA | retraining | negative on tiny objects | - | - | skip |
| Diffusion video SR | large GPU | - | > 0.3 s | **invents** | skip |
| Turbulence removal | long clips with heat haze | unknown; our limit is pixels, not haze | slow | no licence | skip |
| Track-before-detect | aligned maps | small on one second, larger over many seconds | 1 ms | correlated errors add up too | have it (v25 f:10); no change |
| Classifier trained on small pictures | labelled crops | the most promising in the literature | 5-10 ms | little data | N2's task |

## 4. What we tried

All methods go through v25's unchanged segmenter and scorer. "Found" = above the level that 5 % of clear places reach. 48 persons beyond 250 m per half. A difference of 1-2 persons is noise.

| method | DEV | CHECK | against one frame: won / lost (both halves) |
|---|---|---|---|
| **one frame, x4 (v25)** | **42** | **38** | |
| v25's winner: mean of 3 answers | 43 | 39 | +2 / -0 |
| one frame, sharpened (control) | 41 | 40 | +2 / -1 |
| burst merge of 5 frames, sharpened | 38 | 38 | +1 / -5 |
| SR network, the same frame 5 times (control) | 33 | 39 | +2 / -10 |
| SR network, 5 different frames | 35 | 40 | +3 / -8 |
| GAN, one frame | 22 | 34 | +3 / -27 |
| averaged silhouette (5) with shape + class shares | 36 | 29 | +4 / -19 |
| averaged silhouette (5), shape only | 9 | 17 | +0 / -54 |

**No method passes** the rule set beforehand (3 more persons in both halves).

- **Second set** (100 real persons at 300-750 m, 3 frames, 1,500 new clear places), persons found at 1 false alarm per 100 places: one frame 54 of 68 (DEV) and 22 of 32 (CHECK); mean of 3 answers 54 and 24; burst merge 42 and 25. Same picture.
- **Five frames against one frame in the same network: 35 to 33 and 40 to 39.** So any sharper look comes from the network's training, not from the extra frames, as the physics predicted.
- **Ride persons (report only, 40 windows beyond 250 m):** one frame 29, mean of 3 answers 35, burst merge 33, SR network 29, GAN 17.

**Silhouettes as a "what is it" classifier** (N2's labelled crops, 4 kinds, chance = 25 %, CHECK, persons 10-20 px tall):

| numbers used | 1 frame | 5 frames averaged |
|---|---|---|
| shape in metres only | 49 % | 47 % |
| shape + the network's class shares | 61 % | 65 % |
| class shares only (control, added after the first table) | 66 % | **68 %** |

- The shape numbers add nothing once the network's class shares are used. By person height, shape alone gives 54 % at 20 px, 52 % at 14 px and 40 % at 10 px.
- Averaging 5 frames gives +3.9 points with shape (95 % interval 0 to +7.7) and +2.3 without (+0.3 to +4.5). That is below the 5 points we asked for, but it points the same way as the mean of answers. It is cheap, so N2 can average its class answers over 5 frames.
- Persons found at 5 % wrong: 53 % from the network's score in one frame, 56 % from the mean of 5, 58 % with the silhouette classifier.

**Looked at 36 enlarged errors** (one frame, merge, SR network, GAN side by side):

| what the picture shows | count |
|---|---|
| missed person is a pale patch of colour in front of gravel or bushes, no outline in any version | 13 of 16 misses |
| missed: dark station / cluttered shop front / clear figure with hidden feet | 1 / 1 / 1 |
| persons lost by the 5-frame versions: the SR network drew stripes over dark scenes | 6 of 10 |
| persons lost although still clearly visible, score just below the line | 4 of 10 |
| false alarms: dark pillar or post 4, bushes 2, train lights in fog 2, fence 1, gravel 1 | 10 |

In the ride picture at 682 m the GAN turned both yellow vests into trees.

## 5. Limits of this test

- The shrunk video and pasted persons get *independent* noise in every frame. Real video compression repeats its errors from frame to frame. So the true gain of several frames is, if anything, smaller than measured here.
- Changes after the plan was frozen: two helper columns for the mean of 3 answers on the second set, one speed fix, and the "class shares only" control. The methods and their settings were not changed. On the second set the burst merge was read because it was the best 5-frame picture in DEV; the SR network and the silhouette were not run there.
- The persons are few (5 real people in CHECK), so the intervals are wide. A gain of 1-2 persons cannot be excluded.
- On N6's set the burst merge had only 3 frames. The SR network was trained on clean daylight video; fine-tuning on our own pictures could remove the stripes, but not create detail that the camera did not record.
- The aliasing test covers grey values of textured patches near the horizon in this ride. Another camera or raw data needs a new test (`physics_alias.py`, 2 minutes).
- The silhouette classifier learned from 132 persons at few places; pasted persons on gravel (10 of 28 in CHECK) show that it does not carry over well.

## 6. What to do instead

1. Keep the x4 crop; keep averaging answers over 3-5 aligned frames.
2. Work on contrast and on the recogniser: N2 (classifier on small crops, averaged over frames) and N7.
3. If hardware may change: a longer lens is the only sure way. Twice the focal length makes a person at 700 m look like one at 350 m today, where 11-12 of 12 are found. Raw camera data would help second.

**Public weights used:** BasicVSR++ c64n7 REDS4 ([MMEditing release of 2021-02-17](https://download.openmmlab.com/mmediting/restorers/basicvsr_plusplus/basicvsr_plusplus_c64n7_8x1_600k_reds4_20210217-db622b2f.pth), Apache-2.0, SHA-256 db622b2f...); Real-ESRGAN x4plus ([v0.1.0](https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.1.0), BSD-3, SHA-256 4fa0d389...);
network code from [BasicSR](https://github.com/XPixelGroup/BasicSR) (Apache-2.0), not copied into the repository. GPU time about 50 minutes on a shared T4, at most 2.4 GB.

**How far the sources were read:** papers mostly as abstract or search extract, repositories through their front page and licence field. "Not stated" means we did not find it there.
