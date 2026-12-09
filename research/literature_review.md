# Literature review: obstacle detection ahead of a train with a long-lens camera and a range-only radar

## Method

The review was produced by an iterative multi-agent workflow. In each round a planner set search directions, four paper finders searched for sources, a relevance grader scored each candidate per question (a-d, and relevance to the assignment), and a reader opened the most relevant ones and extracted findings. The workflow ran for 5 rounds. Stop reason: **Stopped at round cap (5) or exhausted directions; questions below 0.9: a, b, c, d.**

Citation rule: this document cites only sources the reader actually opened (read = true), plus dataset/model entries whose page was verified. Several items the search surfaced were not cited because they could not be opened. These include IPDA/JIPDA papers, the Bertozzi 2008 radar-vision paper, a 2022 radar perception survey (Zhou et al.), several range-only radar patents, the Elta patent text, TinyPerson and FRSign. Where the synthesis relies on them, the point is either dropped or marked "(inferred)". `evaluate.py` and the surveyed positions it holds were not read or used for any part of this review.

Assignment numbers used below come from the project calibration (F = f*h = 10572 px*m, f = 4655 px, horizon row v_h = 355.3). A 1.7 m person is h = f*1.7/Z px tall: about 32 px at 250 m, 16 px at 500 m and 11 px at 700 m. Range from a ground row is Z = F/(v - v_h). One image row spans about Z^2/F, which is 24 m at 500 m and 46 m at 700 m.

---

## a. Camera + radar fusion for railway obstacle detection

### Answer

**Established architecture.** Industry and research railway systems follow one pattern:
1. A long-range ranging sensor (radar, or lidar in short-range systems) provides early presence and range.
2. Electro-optical sensors (RGB, often with thermal or SWIR and a long-focal zoom) find the ego-track and classify or confirm the object.
3. Detections are gated to the ego-track corridor, using image track detection and/or GNSS plus a track map.
4. Object-level (late) fusion with tracking decides whether something is in the danger zone.

The review of on-board systems by [Ristic-Durrant et al. 2021](https://www.mdpi.com/1424-8220/21/10/3452) finds cameras dominant, with most systems fusing them with radar, lidar or a laser rangefinder for distance. It gives about 700 m stopping distance for a 2000 t freight train at 80 km/h. Two general radar-camera fusion reviews, [Shi et al. 2024](https://arxiv.org/abs/2410.19872) and [Yao et al. (IEEE T-IV 2023)](https://arxiv.org/abs/2304.10410), organise the field by calibration, representation and fusion level. Both argue the two sensors are complementary and cheap. The high-speed rail intrusion survey by [Shi et al. 2024 (Sensors)](https://www.mdpi.com/1424-8220/24/17/5463) lists radar-video fusion systems such as mmWave-YOLO, UKF image-plane tracking and CenterFusion-style frustum association. It names recognition of *static* foreign objects as an open problem.

**Requirements reference (Shift2Rail).** The SMART2 specification [D1.2](https://smart2rail-project.net/wp-content/uploads/2021/07/S2RSM2-WP1-D-S2R-002-03_-_D1.2_Analysis_of_requirements_and_definition_of_specifications_for_obst_detection__track_intrusion.pdf) sets out the radar requirement and the sensor set:
- **Radar requirement:** detect persons and vehicles larger than 0.5 m at up to 2000 m, with +/-0.25 m range error, and give direction and speed when Doppler is available.
- **Sensors:** thermal, SWIR and RGB zoom cameras plus a CHIRP pulse-compression marine radar (Raymarine Quantum 2, 6 m-45 km, MARPA tracking) on a gimbal.
- **Ranges:** SMART ([CORDIS 730836](https://cordis.europa.eu/project/id/730836)) set mid range at 200 m and long range at 1000 m. SMART2 ([CORDIS 881784](https://cordis.europa.eu/project/id/881784)) extended long range to 2000 m.

**Field and industrial reference points.**

| System | Sensors / fusion | Reported range and performance |
|---|---|---|
| Elta/NIART ODS tested by Alstom ([press release](https://www.alstom.com/press-releases-news/2022/4/alstom-takes-another-step-towards-autonomous-train-operation-netherlands)) | High-resolution radar scanning up to 200 times/s, fused with multispectral electro-optics; classical and ML classification | About 1000 m, day and night; detected a car, an animal and a person (2022 trial) |
| SMART2 field demo ([MDPI 2024](https://www.mdpi.com/2071-1050/16/7/2613)) | RGB zoom, thermal, SWIR on board, plus trackside, UAV and a GPS/track-map decision system | Up to 1.3 km; person about 900 m in SWIR; most distance errors under 10% (range -18.5% to +28.5%); staged, good weather |
| SMART concept ([TRA 2018](https://zenodo.org/records/1446119/files/Contribution_10429_fullpaper.pdf)) | Thermal, night vision, stereo, laser scanner | Laser 54.95 m vs stereo 51.28 m at a true 55 m; earlier combinations reached only about 100 m |
| Rail Vision Main Line ([brochure](https://railway-news.com/wp-content/uploads/2021/03/RailVision-MAINE_LINE.pdf)) | Narrow-FOV, wide-FOV and thermal cameras; no radar | Vendor claims: human 1500 m, vehicle 2000 m, end of rail 600 m |
| Metro camera + lidar, Hong Kong ([Zhang et al. 2023](https://www.mdpi.com/2071-1050/15/2/1184)) | Short- and long-focal cameras; lidar rail-plane RANSAC fit; clusters above the plane; late fusion | 9 months, >200,000 km, 0.008% false alarms, 0 misses; fused distance error ~3% vs up to 10% vision-only at 220 m; >240 m straight, 70-100 m on curves/ramps |
| Wayside radar-cued zoom camera ([Guo et al. 2024](https://emerald.com/insight/content/doi/10.1108/RS-11-2023-0043)) | mmWave radar slews a dome camera, YOLOv8 confirms a human; radar tracks keep the alarm when video is obscured | 0-200 m; 30 false alarms in 166 interference tests (18 from vegetation) |
| Siemens autonomous tram ([Palmer et al. 2020](https://arxiv.org/abs/2102.04034)) | 3 radars (to 250 m), lidars, 9 cameras; Kalman, Mahalanobis + nearest neighbour | Metal infrastructure (poles, sleepers) dominated the radar; pedestrian returns were indistinguishable |
| Rail FMCW radar ([Putri et al. 2022](https://jurnalet.brin.go.id/jet/article/view/482)) | 2D-CFAR + robust PCA against trackside wall clutter | Obstacles at about 675 m |

**Fusion methods (mostly automotive, transferable).**
- **Radar-cued image proposals.** [RRPN](https://arxiv.org/abs/1905.00526) projects radar detections into the image and scales anchors by distance. It is more than 100x faster than Selective Search, with higher precision and recall. [Nabati and Qi 2020](https://arxiv.org/abs/2009.08428) estimate detection and distance jointly.
- **Frustum association.** [CenterFusion](https://arxiv.org/abs/2011.04841) associates radar points with image detections inside a depth frustum and gains more than 12% NDS over camera-only on nuScenes.
- **Polar association plus cross-attention.** [CRAFT](https://arxiv.org/abs/2209.06535) gains +8.7 mAP and +10.8 NDS over camera-only.
- **Early fusion for distant, small targets.** [Chadwick et al. 2019](https://arxiv.org/abs/1901.10951) report that radar helps most on small, distant vehicles, where camera detectors degrade.
- **Object-level existence and class fusion.** The [Aeberhard thesis](https://eldorado.tu-dortmund.de/items/1b95f84a-15f0-459f-b5e0-47db614d8ca6) gives each object a state, an existence probability and a class. These are fused asynchronously across sensors (Dempster-Shafer), weighted by each sensor's measured reliability.
- **Track confirmation.** The [MathWorks tracker operating characteristic](https://www.mathworks.com/help/radar/ug/assessing-performance-with-the-tracker-operating-characteristic.html) quantifies M-of-N confirmation at P_FA = 1e-6. 2/4 needs Pd 0.55 and gives about 18 false tracks. 3/4 needs Pd 0.81 and gives about 1.

**Typical performance.**
- Rail radar alone: about 675 m (Putri).
- Fused or electro-optical systems: about 1-2 km claimed (Alstom/Elta, SMART2, Rail Vision). These figures come from vendors or staged demos.
- Field-validated camera + lidar on a metro: about 240 m.
- Wayside fusion: 200 m.
- Road long-range perception degrades sharply beyond 150 m ([TruckDrive](https://arxiv.org/abs/2603.02413)).

**Open problems.**
- Static targets, where Doppler gives nothing.
- Infrastructure clutter: Palmer, Putri and the Shi survey all report it.
- Curves and gradients (Zhang).
- Weather.
- Almost no open rail fusion data: [OSDaR23](https://arxiv.org/abs/2305.03001) is the only open rail set with radar.
- Km-range claims lack peer-reviewed quantitative evaluation.

### Main sources
Ristic-Durrant 2021 review; SMART2 D1.2, MDPI demo and CORDIS; SMART TRA 2018; Alstom 2022; Rail Vision brochure; Zhang 2023; Guo 2024; Palmer 2020; Putri 2022; CenterFusion, CRAFT, RRPN, Nabati 2020, Chadwick 2019; Aeberhard thesis; MathWorks TOC; Shi 2024 (both surveys); Yao 2023.

### Confidence: 0.84
- **Coverage:** all planned directions were covered. The final round added the SMART2 requirement spec, the Rail Vision ranges and the Zhang 2023 field deployment.
- **Saturation:** reference checks on SMART, SMART2 and Elta surfaced no further rail radar-camera system. Sensors4Rail, Thales and Bertozzi 2008 could not be opened.
- **Agreement:** each of these claims has at least two independent sources:
  - radar or ranging first, electro-optics confirm: SMART2, Alstom/Elta, Guo;
  - ranges of about 1-2 km for fused or electro-optical systems: SMART2, Rail Vision, Alstom;
  - a ranging sensor fixes camera range error: Zhang, SMART TRA 2018;
  - infrastructure clutter dominates rail radar: Palmer, Putri.
- **Remaining uncertainty:** there is no peer-reviewed quantitative evaluation of on-board rail radar-camera fusion at km range. The Elta patent and the Sensors4Rail and Thales details were not cited because they were not read first-hand.

---

## b. Camera-only obstacle detection (rail, long range)

### Answer

**Established practice.** Camera-only rail obstacle detection runs in two stages ([Ristic-Durrant et al. 2021](https://www.mdpi.com/1424-8220/21/10/3452)): extract the ego-track region of interest, then detect obstacles in it and judge their position relative to the rails. The current deep form is a multitask network with a shared backbone, a detection head and a track-segmentation head, plus rule-based risk post-processing:
- [MTP-Rail](https://researchwith.njit.edu/en/publications/real-time-railway-obstacle-detection-based-on-multitask-perceptio/) (IEEE T-ITS 2025): 54.3% mAP, 64.9% mIoU, 89.6% risk-level accuracy, 181 FPS on an RTX 3060Ti at 640x640.
- [RailSafeNet](https://arxiv.org/abs/2509.12125): SegFormer-B3 rail segmentation (65% IoU) plus YOLOv8 (75.6% mAP@0.5 on RailSem19) and a distance check based on rail gauge.
- The deployed metro pipeline of [Zhang et al. 2023](https://www.mdpi.com/2071-1050/15/2/1184) fits curves to the rail boundaries to decide on-track or off-track. It uses a long-focal camera for far range and a short-focal camera for near range.

**Ego-track and ego-path detection.**
- [TEP-Net](https://arxiv.org/abs/2403.13094): 97.5% IoU; sub-millisecond to 16 ms on a GPU, depending on the variant ([code](https://github.com/irtrailenium/train-ego-path-detection)).
- [Rail-Net / Rail-DB](https://arxiv.org/abs/2304.05667): row-based, 312 FPS light version, 92.77% accuracy.
- [rail_marking](https://github.com/xmba15/rail_marking): BiSeNetV2 on RailSem19.
- [RAIL-BENCH](https://arxiv.org/abs/2604.22507): public scoreboards and the LineAP rail metric.

**Class-agnostic cues.** These matter because a person standing in the track at 500 m is a small, low-contrast blob.
- **Rail interruption.** Two independent sources report it. SMART detected a pedestrian at 75 m as a break in the thermal rail detection ([TRA 2018](https://zenodo.org/records/1446119/files/Contribution_10429_fullpaper.pdf)). [Ciric et al. 2026](https://acta.uni-obuda.hu/Ciric_Pavlovic_Ivacko_Tomov_Nikolic_165.pdf) detect humans at 65-330 m from rail interruptions with homography range, max error 19 m (5.76%) at 330 m. They also note that an object between the rails, not on them, still interrupts the detected rail.
- **Gap in the rail mask.** [Brucker et al. 2023](https://arxiv.org/abs/2307.15478) use a small-receptive-field rail segmenter so that obstacles appear as gaps in the track mask.
- **Synthetic obstacles.** [Guo 2024](https://arxiv.org/abs/2406.18908) (semi-supervised binary segmentation plus optical flow) and [SynRailObs](https://arxiv.org/abs/2505.10784) (diffusion-generated rare obstacles).
- **Reference-run subtraction.** [Mukojima et al. 2016](https://wine.vislab.is.i.nagoya-u.ac.jp/~murase/pdf/1408-pdf.pdf) register against a previous run of the same track and filter boxes by size relative to the rail gauge at that image row.
- **Road out-of-distribution segmentation.** [RbA](https://arxiv.org/abs/2211.14293), [Mask2Anomaly](https://github.com/shyam671/Mask2Anomaly-Unmasking-Anomalies-in-Road-Scene-Segmentation), [PixOOD](https://arxiv.org/abs/2405.19882) and [UNO](https://arxiv.org/abs/2402.15374). UNO and EAM ship MIT code and Swin-L Mask2Former weights trained on Cityscapes + Mapillary Vistas ([Open-set-M2F](https://github.com/matejgrcic/Open-set-M2F)), the same family as the rail segmenter already used here.

**Long range and small objects.**
- **Pedestrian scale limit.** The Caltech benchmark ([Dollar et al. TPAMI 2012](https://pdollar.github.io/files/papers/DollarPAMI12peds.pdf)) calls pedestrians of 30 px or less "far". There the best detectors missed about 93-98% (log-average), and annotators themselves struggled. Here a person is 30 px or less beyond about 260 m (inferred).
- **Small-object benchmarks and tiling.** [SODA-D](https://arxiv.org/abs/2207.14096) has 24,828 images and 278k instances. [SAHI](https://arxiv.org/abs/2202.06934) tiling adds +5 to +7 AP from slicing at inference alone and +13 to +15 AP with sliced fine-tuning.
- **Long-range road perception.** [TruckDrive](https://arxiv.org/abs/2603.02413) has 2D labels to 1 km and finds that state-of-the-art models do not generalise beyond 150 m.
- **Sensors used in practice.** SMART2 ([demo](https://www.mdpi.com/2071-1050/16/7/2613)) detected persons at RGB about 190-290 m, thermal 230-400 m and SWIR about 900 m. Rail Vision claims 1500 m with narrow-FOV plus thermal ([brochure](https://railway-news.com/wp-content/uploads/2021/03/RailVision-MAINE_LINE.pdf)). The review places telephoto at 500-600 m and thermal at 1500 m.

**Distance estimation.**
- Box-size ranging is poor. [DisNet](https://project.inria.fr/ppniv18/files/2018/10/presentationHaseeb.pdf) gave 132 m in RGB for a true 100 m, and the person was not visible at 500 m in RGB.
- Vision-only distance error reaches about 10% at 220 m even in a deployed system (Zhang).
- Ground-plane homography is the established method. With NN correction it stays within 2% ([Ciric 2022](https://hrcak.srce.hr/en/272613)). Range-specific homographies with fuzzy correction stay within 7.1% at 450 m ([FuzzyH](https://mdpi.com/2073-8994/17/4/509)), but errors grow to 41% outside the calibrated band.
- Monocular 3D on OSDaR23 reaches only 250 m ([2504.18203](https://arxiv.org/abs/2504.18203)).
- Lidar-fused depth reaches 0.63 m MAE, on synthetic data only ([2604.14781](https://arxiv.org/abs/2604.14781)).

**Open problems.**
- Data scarcity.
- Ranging and detection beyond about 300 m in RGB.
- Staged evaluations.
- Weather and night.
- Interruption and OOD cues are not class-specific; shadows, switches, level crossings and vegetation can trigger them (inferred).

### Main sources
Ristic-Durrant 2021; MTP-Rail; RailSafeNet; Zhang 2023; TEP-Net; Rail-Net; SMART TRA 2018; Ciric 2026, 2022, FuzzyH; Brucker 2023; Mukojima 2016; RbA, Mask2Anomaly, PixOOD, UNO; Dollar 2012; SODA; SAHI; TruckDrive; SMART2 demo; DisNet.

### Confidence: 0.84
- **Coverage:** two-stage and multitask practice, ego-path models, class-agnostic cues, OOD code availability, small-object limits and distance methods.
- **Saturation:** the last round found no new high-relevance items, only confirmations.
- **Agreement:**
  - ROI-then-detect: review, MTP-Rail, Zhang.
  - Rail-interruption cue: SMART 2018, Ciric 2026.
  - Far-scale failure: Dollar, TruckDrive.
  - Poor vision-only ranging: DisNet, Zhang.
- **Remaining uncertainty:**
  - No peer-reviewed RGB camera-only rail person detection beyond about 300-400 m; SWIR reached about 900 m.
  - Transfer of road OOD methods to rail is unvalidated.
  - TinyPerson and the 2024 T-ITS rail-intrusion survey were not read.

---

## c. Object classification from radar alone (range-only, low resolution)

### Answer

**Established practice (automotive).** Classification works on tracks or clusters rather than single detections. Hand-crafted features such as RCS statistics, extent and Doppler feed random forests or LSTM/RNN ensembles:
- [Scheiner et al. 2018](https://arxiv.org/abs/1905.11256): 50 cluster features.
- [Scheiner et al. IV 2019](https://arxiv.org/abs/1905.11703): 98 features and novelty detection.
- [Scheiner et al. 2020](https://arxiv.org/abs/2006.05485): resolution gains come mainly from better clustering.
- Reflection-level networks: [DeepReflecs](https://arxiv.org/abs/2010.09273) classifies single reflections as pedestrian, cyclist, car or non-obstacle.
- Accumulating over a track beats single scans ([Chen et al. 2024](https://research.tudelft.nl/en/publications/track-cued-radar-point-cloud-target-classification/)).

These all assume angle and Doppler. With range-only reports (range, RCS, detected_count, track_age), the usable cues reduce to the time series of RCS and range along each track.

**Rail evidence.**
- Metal infrastructure dominates rail radar. On the Siemens tram, poles and sleepers were the most common detections and pedestrian returns were indistinguishable ([Palmer et al. 2020](https://arxiv.org/abs/2102.04034)).
- Wall clutter needs CFAR plus robust PCA ([Putri et al. 2022](https://jurnalet.brin.go.id/jet/article/view/482)).
- Static foreign objects remain an open problem ([Shi et al. 2024](https://www.mdpi.com/1424-8220/24/17/5463)).

**RCS fluctuation statistics.**
- **Swerling models.** Swerling 1 and 2 are chi-square with 2 degrees of freedom: many comparable scatterers, fluctuating scan-to-scan (SW1) or pulse-to-pulse (SW2) ([MathWorks](https://uk.mathworks.com/help/phased/ug/swerling-2-target-models.html)).
- **Measured ground vehicles.** Sandia measurements at X/Ku band ([Raynal et al. 2011](https://www.osti.gov/servlets/purl/1140880)) show a dominant scatterer, i.e. Swerling 3, in most cases. Oblique aspects average about 7 dBsm, with cardinal flashes of 10-20 dBsm. Trucks span -10 to 30 dBsm. Swerling 1 is recommended as the conservative design choice.
- **Human RCS.** The [JRC library](https://publications.jrc.ec.europa.eu/repository/handle/JRC78619) has 24/77 GHz lab measurements: band-averaged RCS is similar in both bands, height matters, and clothing is negligible. [Deep et al.](https://arxiv.org/abs/1910.13706) give a validated 77 GHz pedestrian scattering model. [Matsunami and Nakamura](https://www.jstage.jst.go.jp/article/transfun/E99.A/1/E99.A_204/_article/-char/en) measured 26/79 GHz pedestrian RCS (numbers behind a paywall).
- The read sources give no numeric human RCS at rail ranges. A prior of roughly -10 to +3 dBsm, strongly fluctuating, is an inference from the wider literature (inferred).

**Telling overhead or trackside structures from on-track obstacles without elevation.** This is the closest literature to "bridge versus person on a range-only, track-gated radar". The common physics: as range closes, direct and ground-bounce paths interfere, so received power oscillates with range at a frequency that grows with target height.
1. **Lobing frequency versus range.**
   - The [Diewald thesis (Ulm)](https://oparu.uni-ulm.de/xmlui/handle/123456789/2538) separates bridges (high oscillation frequency) from stationary obstacles (low): 98% true positives at 5% false positives.
   - Thales [US10585183](https://patents.google.com/patent/US10585183B2/en): height from modulation frequency, roughly h2 ~ lambda*d0^2*f/(2*h1*V), aimed at targets beyond 200 m.
   - Fujitsu Ten [US6812882](https://patents.google.com/patent/US6812882B2/en): three tests on level swing, slope and the spacing of extrema; thresholds depend on distance and speed.
   - Autoliv [US7623061](https://patents.google.com/patent/US7623061B2/en): correlation with stored height replicas; short range only.
   - Kohnert et al. ([2023](https://arxiv.org/abs/2312.11148), [2022](https://arxiv.org/abs/2312.11175)): Lomb-Scargle periodogram of amplitude versus range used as a height feature.
2. **Confirmation density or amplitude trend versus distance.** In Conti Temic [US8731816](https://patents.google.com/patent/US8731816B2/en), vehicles show high and rising detection density at close range, while gantries and bridges show low and falling density. A separating line over distance divides them.
3. **RCS characteristics of overhead structures** ([Oh et al., ICOIN 2018](https://doi.org/10.1109/ICOIN.2018.8343264)); no numbers available.
4. **Clutter maps.** [US4749994](https://patents.google.com/patent/US4749994) keeps a slowly updated map of position-keyed stored returns. A change must persist over several scans, and thresholds are raised where the map holds clutter.

**Track existence and confirmation.**
- M-of-N confirmation: 3/4 gives about 1 false track at Pd 0.81 ([MathWorks TOC](https://www.mathworks.com/help/radar/ug/assessing-performance-with-the-tracker-operating-characteristic.html)).
- Existence probability per object, fused across sensors ([Aeberhard](https://eldorado.tu-dortmund.de/items/1b95f84a-15f0-459f-b5e0-47db614d8ca6)).

**Open problems.**
- No labelled rail-radar human data.
- Range-only evidence comes mostly from patents with automotive thresholds and geometry.
- Infrastructure dominance.
- At about 0.8 s per report and roughly 20 m/s closing speed, lobing periods shorter than about 30-40 m of range are undersampled (inferred).

### Main sources
Scheiner 2018/2019/2020; DeepReflecs; Chen 2024; Palmer 2020; Putri 2022; MathWorks Swerling and TOC; Sandia vehicles 2011; JRC; Deep; Matsunami; Diewald thesis; US10585183, US6812882, US7623061, US8731816, US4749994; Kohnert 2022/2023; Oh 2018; Aeberhard.

### Confidence: 0.80
- **Coverage:** feature and track classifiers, fluctuation models with measured evidence, overhead-structure discrimination, existence tracking and human RCS.
- **Saturation:** the last round found no new high-relevance items.
- **Agreement:**
  - Infrastructure dominance and static-target difficulty: Palmer, Putri, Shi, Diewald.
  - Multipath lobing as a height cue: Diewald, Thales, Fujitsu Ten, Autoliv, Kohnert.
  - Dominant-scatterer fluctuation for vehicles: Sandia.
- **Remaining uncertainty:** the strongest range-only evidence is patents tuned for automotive geometry (antenna height about 0.4 m, short range). Some sources were not read and are not cited: human RCS numbers, Swerling-3 dismount statistics, scintillation-PDF classifiers, the Zhou survey and Park 2024 BiLSTM. Nothing read gives human RCS at 300-1000 m.

---

## d. Datasets and pretrained models

### Answer

Open rail data is scarce. A systematic review found 0 open datasets for autonomous train driving and only 7 open rail image sets as of 2021 ([Pappaterra et al.](https://mdpi.com/2412-3811/6/10/136)). The most useful resources for this assignment fall into four groups:
- **Ego-track gates:** RailSem19-trained models (TEP-Net, rail_marking, RailSafeNet).
- **Class-agnostic anomaly scorers** on the same Mask2Former/Vistas family as the current segmenter: Open-set-M2F, RbA, Mask2Anomaly.
- **Rail person data for fine-tuning or checks:** OSDaR23, RailGoerl24/25.
- **Radar priors:** RadarScenes, JRC. No public rail radar set exists apart from OSDaR23, whose radar specs are undocumented on the pages read.

| Name | Link | Licence | Size | Sensors & labels | How it helps here |
|---|---|---|---|---|---|
| OSDaR23 | [data.fid-move.de/osdar23](https://data.fid-move.de/dataset/osdar23) | Sensor data CC BY-SA 3.0 DE; annotations CC0 1.0 | 45 sequences, 1,534 multi-sensor frames, 204,091 annotations (73,421 person) | RGB, IR, lidar, radar, GNSS/IMU; 20+ classes incl. person, track, catenary pole, signal bridge | Rail person and infrastructure appearance. The only open rail set with radar, so a possible source of clutter statistics |
| RailGoerl24 | [data.fid-move.de/railgoerl24](https://data.fid-move.de/dataset/railgoerl24) | CC0 1.0 | 12,205 Full HD frames, 33,556 boxes | On-board RGB; person only | Fine-tune or validate a person-on-track detector |
| RailGoerl25 (XRAISE) | [data.fid-move.de/railgoerl25](https://data.fid-move.de/dataset/railgoerl25) | CC0 1.0 | Not stated | RGB, FLIR thermal, lidar (ROS 2 bag); auto-generated RGB labels | More rail person imagery; no radar |
| RailSem19 | [wilddash.cc/railsem19](https://www.wilddash.cc/railsem19) | Free for research; bundled terms | 8,500 images | Ego-view RGB; rail polylines, dense semantic labels | Ego-track segmentation training; base of TEP-Net, rail_marking, RailSafeNet |
| Rail-DB + Rail-Net | [github Sampson-Lee/Rail-Detection](https://github.com/Sampson-Lee/Rail-Detection) | Not verified | 7,432 images, 9 scene types | RGB; rail polylines | Row-based rail detector (312 FPS), a cheap ego-track gate |
| RAIL-BENCH | [mrt.kit.edu/railbench](https://www.mrt.kit.edu/railbench/) | Not verified | 5 challenges | RGB; rails (LineAP), objects, vegetation, MOT, VO | Benchmarks for rail and object detectors |
| DB InfraGO multi-sensor set | [arXiv 2608.04704](https://arxiv.org/abs/2608.04704) | On request; data licence not stated | >7M annotations | Multi-sensor (types not stated); rail and general objects | Large rail training data if access is granted |
| RAWPED | [zenodo 3741742](https://zenodo.org/records/3741742) | Restricted, non-commercial | 175.2 GB | On-board rail camera; pedestrian boxes | Rail pedestrian detector training and evaluation |
| SynRailObs | [arXiv 2505.10784](https://arxiv.org/abs/2505.10784) | Not stated (Kaggle) | Not stated | Synthetic rail images with obstacles; boxes | Obstacle-on-track training data |
| TEP-Net code + weights | [github irtrailenium](https://github.com/irtrailenium/train-ego-path-detection) | Code MIT; weights CC BY-NC-SA 4.0 | 6 variants | Monocular RGB; ego-path | Fast ego-track gate (IoU 0.963-0.977) |
| rail_marking | [github xmba15](https://github.com/xmba15/rail_marking) | MIT | 1 model | RGB; rail-raised, rail-track, background | CPU-friendlier real-time rail mask |
| RailSafeNet | [github oValach](https://github.com/oValach/RailSafeNet) | MIT | SegFormer-B3 + YOLOv8s weights | RGB; rail segmentation, detection, distance assessor | Open rail segmentation + detection + intrusion pipeline to reuse or compare |
| MTP-Rail | [paper](https://researchwith.njit.edu/en/publications/real-time-railway-obstacle-detection-based-on-multitask-perceptio/) | Paper only; no public code or weights found | S/M/L | RGB; boxes, track segmentation, risk level | Reference multitask design |
| Open-set-M2F (UNO/EAM) | [github matejgrcic](https://github.com/matejgrcic/Open-set-M2F) | MIT (Deformable-DETR parts Apache-2.0) | Swin-L Mask2Former checkpoints, Cityscapes or Cityscapes + Vistas | RGB; Cityscapes classes + outlier score | Anomaly score from the same backbone family as the current rail segmenter; flags unknown objects in the corridor |
| RbA | [github NazirNayal8](https://github.com/NazirNayal8/RbA) | MIT | Several Mask2Former checkpoints | RGB; unknown-region score | Anomaly score in the rail corridor |
| Mask2Anomaly | [github shyam671](https://github.com/shyam671/Mask2Anomaly-Unmasking-Anomalies-in-Road-Scene-Segmentation) | MIT (parts Apache-2.0) | Checkpoints for several benchmarks | RGB; anomaly masks | Alternative class-agnostic obstacle segmentation |
| PixOOD | [arXiv 2405.19882](https://arxiv.org/abs/2405.19882) | Not verified | Method + code | RGB; pixel OOD score | OOD score without anomaly training data |
| Ultralytics YOLO11 | [docs](https://docs.ultralytics.com/models/yolo11/) | AGPL-3.0 or Enterprise | YOLO11n 2.6M params, 56 ms CPU ONNX | RGB; COCO 80 classes incl. person | CPU person detector on a track crop at short to mid range |
| SODA-D | [arXiv 2207.14096](https://arxiv.org/abs/2207.14096) | Not verified | 24,828 images, 278,433 instances | Driving RGB; small-object boxes incl. people | Small-object pre-training and benchmark |
| SAHI | [arXiv 2202.06934](https://arxiv.org/abs/2202.06934), [code](https://github.com/obss/sahi) | Not verified | Library | Any detector | Tiled inference for 10-30 px people |
| TruckDrive | [arXiv 2603.02413](https://arxiv.org/abs/2603.02413) | Not stated | ~475k samples, 165k annotated | 11 cameras, FMCW lidars, 10 4D radars; 2D labels to 1 km | Closest long-range camera + radar data (road); shows failure beyond 150 m |
| CenterFusion | [github mrnabati](https://github.com/mrnabati/CenterFusion) | Not verified | Code + nuScenes models | Camera + automotive radar; 3D boxes | Reference for frustum radar-to-image association |
| RadarScenes | [radar-scenes.com](https://radar-scenes.com/) | CC BY-NC-SA 4.0 | >4 h, >7,500 objects | 77 GHz radar points with RCS; pedestrian labels | Pedestrian RCS and fluctuation priors (different domain) |
| JRC pedestrian RCS library | [JRC78619](https://publications.jrc.ec.europa.eu/repository/handle/JRC78619) | EU JRC public report | Technical report | Lab human RCS vs azimuth, 24/77 GHz | Reference human RCS for an RCS likelihood |
| Matsunami & Nakamura 26/79 GHz | [J-STAGE](https://www.jstage.jst.go.jp/article/transfun/E99.A/1/E99.A_204/_article/-char/en) | Journal, restricted | Paper | Anechoic RCS of vehicles and a pedestrian | Measured 79 GHz pedestrian prior (numbers paywalled) |

### Confidence: 0.86
- **Coverage:** rail, OOD, detector, small-object and radar resources.
- **Saturation:** the last round added one high-relevance item (Open-set-M2F).
- **Agreement:** data scarcity is stated by Pappaterra, Ristic-Durrant and 2604.14781. Licences were checked on source pages where stated.
- **Remaining uncertainty:**
  - Licences not verified: SAHI, SODA, TruckDrive, CenterFusion, Rail-DB, RAIL-BENCH, PixOOD, DB InfraGO.
  - Not opened, so omitted from the table: FRSign, TinyPerson, and the Hugging Face card for the Mask2Former Vistas model already in use.

---

## What this means for our assignment

Priorities are ordered by expected benefit for this ride: two people on the track, radar sees from about 1 km, and the camera rail mask reaches about 415 m.

### 1. Radar-track classification (highest priority: it sets first-detection range)
1. **Classify tracks, not reports.** Classification in the literature works on accumulated tracks (Scheiner; [Chen 2024](https://research.tudelft.nl/en/publications/track-cued-radar-point-cloud-target-classification/)). Keep per-track histories of range, RCS, detected_count and track_age. Confirm with M-of-N, for example 3 of 4 reports, which gives about 1 false track at Pd 0.81 in the [TOC analysis](https://www.mathworks.com/help/radar/ug/assessing-performance-with-the-tracker-operating-characteristic.html). At 0.8 s per report, 3/4 costs about 2.4 s of latency, roughly 50 m at 20 m/s (inferred).
2. **Stationarity check against INS.** Project each track to an earth-fixed along-track position using INS odometry, after estimating the radar clock offset. A static object's earth-fixed position stays constant while its range closes at the train's speed. People standing on the track and infrastructure are both static, so this check confirms "static object on the path" but does not separate the two (inferred). Range-rate consistency is the analogue of the ego-velocity static/dynamic split used in automotive radar (inferred).
3. **Causal clutter map keyed to along-track position.** Following [US4749994](https://patents.google.com/patent/US4749994), keep a slowly updated memory of where strong returns persist. On a single pass, the most useful form is a prior from the camera: segments where the camera or segmenter sees bridges, poles or signal gantries at the predicted row (inferred).
4. **RCS level and fluctuation as weak features.** Metal infrastructure is strong and dominates ([Palmer](https://arxiv.org/abs/2102.04034)). Vehicles and structures tend toward dominant-scatterer statistics ([Sandia](https://www.osti.gov/servlets/purl/1140880)). People are weaker and height-dependent ([JRC](https://publications.jrc.ec.europa.eu/repository/handle/JRC78619)). Use the mean RCS and the coefficient of variation in dB over the track as likelihood terms, not hard thresholds, and calibrate them on this ride's obvious infrastructure without using person positions (inferred).
5. **Amplitude-versus-range trend and lobing, as an optional height cue.** Bridges and overhead structures show high-frequency power oscillation and falling detection density at close range ([Diewald](https://oparu.uni-ulm.de/xmlui/handle/123456789/2538); [US8731816](https://patents.google.com/patent/US8731816B2/en); [US6812882](https://patents.google.com/patent/US6812882B2/en)). With 0.8 s sampling this is probably aliased at long range. Treat it as low priority and test it only if RCS-versus-range plots of known structures show structure (inferred).
6. **Per-track existence probability.** Combine the above into an existence/class probability per object and use it as the reported confidence, following object-level fusion practice ([Aeberhard](https://eldorado.tu-dortmund.de/items/1b95f84a-15f0-459f-b5e0-47db614d8ca6)). Report radar-only tracks early with modest confidence rather than waiting for the camera, as in the radar-first designs of SMART2 and Elta/Alstom ([D1.2](https://smart2rail-project.net/wp-content/uploads/2021/07/S2RSM2-WP1-D-S2R-002-03_-_D1.2_Analysis_of_requirements_and_definition_of_specifications_for_obst_detection__track_intrusion.pdf), [Alstom](https://www.alstom.com/press-releases-news/2022/4/alstom-takes-another-step-towards-autonomous-train-operation-netherlands)).

### 2. Camera confirmation of radar cues
1. **Treat range-only radar as a one-dimensional frustum.** This adapts RRPN and CenterFusion ([RRPN](https://arxiv.org/abs/1905.00526), [CenterFusion](https://arxiv.org/abs/2011.04841)) to a range-only sensor.
   - Predict the track's range to the frame time with INS, then map it to an image row with v = v_h + F/Z.
   - Take the column from the ego-track mask at that row.
   - Search a small window sized for a 1.7 m person (h = f*1.7/Z) (inferred).
   - Include the camera's 150-200 ms latency and the antenna offset (inferred).
2. **Rail-mask gap at the predicted row.** This is the cue with two independent field sources ([SMART 2018](https://zenodo.org/records/1446119/files/Contribution_10429_fullpaper.pdf), [Ciric 2026](https://acta.uni-obuda.hu/Ciric_Pavlovic_Ivacko_Tomov_Nikolic_165.pdf), plus [Brucker 2023](https://arxiv.org/abs/2307.15478)), and it is already visible in our Mask2Former output. Require persistence over several frames with ego-motion compensation. Down-weight gaps that coincide with structures the segmenter labels, such as bridges, level crossings or switches (inferred).
3. **Contrast blob or anomaly score inside the corridor.** A cheap local contrast or background-model test in the corridor window works on CPU. An OOD scorer from [Open-set-M2F](https://github.com/matejgrcic/Open-set-M2F) or [RbA](https://github.com/NazirNayal8/RbA) is an option if a GPU-class budget is acceptable. It reuses the Mask2Former/Vistas family, but must be documented as a pretrained artefact (inferred).
4. **Person classifier only at short and mid range.** Run [YOLO11n](https://docs.ultralytics.com/models/yolo11/) (56 ms CPU ONNX) or a RailSafeNet detector on an upscaled corridor crop when the predicted height exceeds about 30 px (Z below about 250 m). Below that height, detectors miss most pedestrians ([Dollar 2012](https://pdollar.github.io/files/papers/DollarPAMI12peds.pdf)).
5. **Range from radar when confirmed, from the calibrated row otherwise.** Fused range beats vision-only range in the field ([Zhang 2023](https://www.mdpi.com/2071-1050/15/2/1184): about 3% vs 10% at 220 m). Box-size ranging is poor ([DisNet](https://project.inria.fr/ppniv18/files/2018/10/presentationHaseeb.pdf)). One row equals about 24 m at 500 m, so row-based range should only gate association beyond about 300 m, not replace the radar range (inferred).

### 3. Long-range small-object detection (camera alone)
- Expect camera-only person detection in RGB to be unreliable beyond about 250-300 m. This matches SMART2's RGB range of 190-290 m ([demo](https://www.mdpi.com/2071-1050/16/7/2613)), the Caltech far-scale results and TruckDrive's 150 m cliff ([TruckDrive](https://arxiv.org/abs/2603.02413)).
- Beyond 300 m the camera should *veto or support* radar tracks, for example by explaining them as a bridge or confirming a corridor anomaly, rather than detect independently (inferred).
- If a detector is used at mid range, apply tiled inference on the corridor only ([SAHI](https://arxiv.org/abs/2202.06934)) to keep cost within the 200 ms budget (inferred).
- Beyond the segmenter's 415 m reach, extend the ego-path by extrapolating the fitted rail curve or by using INS heading history. Treat that extension as uncertain (inferred).

### 4. Reuse of datasets and models
- **Keep the existing Mask2Former rail segmenter**, but document it as a pretrained artefact (model, training data Mapillary Vistas, how it was run).
- **Consider a lighter CPU gate** such as [rail_marking](https://github.com/xmba15/rail_marking) (MIT) or [Rail-Net](https://arxiv.org/abs/2304.05667) for the real-time claim. [TEP-Net](https://github.com/irtrailenium/train-ego-path-detection) weights are non-commercial.
- **If fine-tuning a person detector,** use CC0 rail person data ([RailGoerl24](https://data.fid-move.de/dataset/railgoerl24), [OSDaR23](https://data.fid-move.de/dataset/osdar23) annotations). Do not use any data from this ride's evaluation reference.
- **For radar priors,** [RadarScenes](https://radar-scenes.com/) (CC BY-NC-SA) and the [JRC](https://publications.jrc.ec.europa.eu/repository/handle/JRC78619) library give only qualitative pedestrian RCS behaviour. Domain and band differ, so use them for the shape of the likelihood, not for thresholds (inferred).
- **State licences in the report:** AGPL for YOLO11, NC for TEP-Net weights and RadarScenes.

---

## Limitations

- **Citation scope.** Only sources opened by the reader are cited. Several sources used in the internal synthesis were excluded because they were not read first-hand: IPDA/JIPDA, Bertozzi 2008, the Zhou 2022 radar survey, the Elta patent text, the Park 2024 BiLSTM, Sandia dismount statistics, and several range-only radar patents. Some statements above are correspondingly weaker or marked "(inferred)".
- **Evidence quality.** Km-range rail performance figures come from vendors, press releases and staged demonstrations. No peer-reviewed quantitative evaluation of on-board rail radar-camera fusion at 500-1000 m was found.
- **Domain transfer.** Range-only radar classification evidence is almost entirely automotive, with different antenna heights, ranges and bands, much of it from patents without numeric thresholds. Nothing read gives human RCS at rail ranges or at this radar's band.
- **Abstract-only reading.** Many papers were read at abstract level, so the numbers reported are what the abstracts or landing pages state.
- **Unverified licences.** Licences for several datasets and models are unverified (marked in the table).
- **Search limits.** All four questions stayed below the 0.9 confidence target when the round cap was reached.
- **Evaluation script.** `evaluate.py` was not consulted.
