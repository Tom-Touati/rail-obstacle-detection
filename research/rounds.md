# Literature review: round log

Questions: **a** (rail camera+radar fusion systems), **b** (camera obstacle/person detection and ranging), **c** (radar-only classification, clutter, confidence), **d** (datasets and pretrained models).

---

## Round 1

### Directions proposed (23)

| id | questions | topic |
|---|---|---|
| a-rail-camera-radar-fusion-systems | a | Railway on-board obstacle detection systems fusing camera and radar (architectures, sensor suites, detection ranges) |
| a-shift2rail-europes-rail-projects | a, b | Shift2Rail / Europe's Rail obstacle detection projects and deliverables |
| a-industry-oem-systems | a | Industry obstacle detection products and pilots |
| a-radar-camera-fusion-automotive-transfer | a | Automotive radar-camera fusion transferable to range-only radar |
| a-safety-standards-requirements | a | Standards and requirements for obstacle detection in ATO (distance, false alarm, SIL) |
| a-track-gating-path-prediction | a, b | Rail track extraction and ego-path prediction as gating |
| b-rail-camera-obstacle-detection-dl | b | Camera-only railway obstacle detection with deep learning |
| b-anomaly-detection-rail | b | Unsupervised / anomaly-based rail obstacle detection |
| b-small-far-object-detection | b | Small / tiny / far object detection and SAHI-style tiling |
| b-temporal-moving-camera-change | b | Multi-frame detection, track-before-detect, ego-motion-compensated change detection |
| b-monocular-range-estimation-rail | b | Monocular range estimation on flat ground / rail geometry |
| b-thermal-night-multispectral-rail | b, a | Thermal / night-vision rail obstacle detection |
| c-rcs-statistics-classification | c | Classification from RCS statistics and fluctuation (Swerling, human vs vehicle vs infrastructure) |
| c-range-only-tracking-stationary | c | Range-only tracking and stationary-object discrimination using ego-motion |
| c-rail-radar-clutter-infrastructure | c, a | Railway radar clutter (bridges, masts, signals); map-based suppression |
| c-low-res-radar-ml-classification | c | ML classification of sparse radar detections and tracks |
| c-micro-doppler-human | c | Micro-Doppler human classification and relevance to range-only |
| c-detection-theory-confidence | c, a | Track existence probability (M-of-N, IPDA, Bayesian evidence) |
| d-rail-image-datasets | d | Rail camera datasets with obstacle/person labels |
| d-pretrained-rail-models | d, b | Pretrained rail segmentation / ego-track / obstacle models |
| d-small-object-person-models | d, b | Pretrained small/far person detectors, lightweight CPU detectors |
| d-radar-datasets | d, c | Radar datasets with RCS / target labels |
| d-surveys-rail-perception | a, b, c, d | Survey papers on rail obstacle detection |

### Directions searched (16)
a-rail-camera-radar-fusion-systems, a-shift2rail-europes-rail-projects, a-track-gating-path-prediction, b-rail-camera-obstacle-detection-dl, b-anomaly-detection-rail, b-small-far-object-detection, c-rcs-statistics-classification, c-range-only-tracking-stationary, c-rail-radar-clutter-infrastructure, d-rail-image-datasets, d-surveys-rail-perception, a-industry-oem-systems, a-radar-camera-fusion-automotive-transfer, b-temporal-moving-camera-change, b-monocular-range-estimation-rail, c-low-res-radar-ml-classification

### Backlog
a-safety-standards-requirements, b-thermal-night-multispectral-rail, c-micro-doppler-human, c-detection-theory-confidence, d-pretrained-rail-models, d-small-object-person-models, d-radar-datasets

### Queries run: 111
railway obstacle detection camera radar fusion survey; train on-board obstacle detection long range radar camera lidar; railway anomaly autoencoder unknown objects; train-borne mmWave radar clutter suppression; "Design of On-board Long-range Perception System for Train"; SMART night vision thermal 1000 m; radar camera fusion railway foreign object intrusion; OSDaR23 arXiv (x2); SegmentMeIfYouCan; RailFOD (x2); CenterFusion; RRPN; CRAFT; rail anomaly segmentation 2024-2025; radar clutter map railway bridge; train radar catenary poles clutter; railway radar localization landmark map; radar-camera fusion survey 2410.19872; Fishyscapes; Chadwick distant vehicle; rail PatchCore/normalizing-flow anomaly; Autonomous Siemens Tram; FMCW locomotive 2D-CFAR robust PCA 675 m; survey autonomous train perception (x3); Nisula thesis map filtering; radar track-to-track fusion JPDA; Lost and Found; OOD segmentation RailSem19; SynRailObs; SMART Shift2Rail (x2); SMART2 deliverable; SAHI; Ristic-Durrant review (x3); TAURO; TinyPerson; RailSem19; RAWPED; FRSign; GERALD; long-range camera radar fusion train 2024-2025; track-before-detect dim target; infrared small target survey; tiny object survey AI-TOD SODA; DisNet (x3); R2DATO; X2Rail-4; on-board optical flow ego-motion; RailEye3D / Rail-DB; Sensors SMART2 evaluation; long-range highway 1 km dataset; FR8RAIL; spatio-temporal tiny object drone; TEP-Net (x2); RailNet; pedestrian RCS 77 GHz (x2); RCS Swerling classification (x3); monocular distance rail gauge; TITS rail intrusion survey; map-based track projection GNSS; SMART long-range distance; Yamashita pedestrian RCS 76 GHz; track extraction curved vanishing point; ground-plane distance pitch YOLO; Sandia Ku-band vehicle RCS; camera radar fusion railway; Rail-Net Rail-DB; vanishing-point rail calibration; automotive static object RCS over range bridge manhole; 77 GHz train radar pedestrian; rail transit DL survey 2024-2025; YOLO rail long range; trespasser detection; stationary vs moving ego-motion; Rail Vision Main Line; RadarScenes; Siemens tram Potsdam; Bosch tram FCW; sensors4rail; radar pedestrian random forest; RCS time series; range-only static object; train radar bridge false alarm; SNCF tech4rail; railway small object IEEE Access; Remote Sensing 15 3473; Alstom/Hitachi/Thales pilots; Schumann RF vs LSTM; YOLO RailSem19 distance; 1-D range Kalman tracking; radar-camera time offset calibration; Thales teaching trains to see; deep radar perception survey; human RCS fluctuation FMCW; SMART2 CORDIS; track-cued classification RadarScenes 8.5%.

### Candidates
Found 122 / new after dedupe 105 / kept 70.

| title | link | a | b | c | d | asg |
|---|---|---|---|---|---|---|
| Long-Range Perception System for Road Boundaries and Objects Detection in Trains (Pan et al.) | https://mdpi.com/2072-4292/15/14/3473 | 3 | 0 | 3 | 0 | 3 |
| A Review of Vision-Based On-Board Obstacle Detection and Distance Estimation in Railways | https://www.mdpi.com/1424-8220/21/10/3452 | 3 | 4 | 1 | 2 | 4 |
| A Survey on Multi-Sensor Fusion Perimeter Intrusion Detection in HSR (Shi et al.) | https://www.mdpi.com/1424-8220/24/17/5463 | 4 | 2 | 1 | 1 | 3 |
| Human intrusion detection for HSR perimeter under all-weather condition (Guo et al.) | https://emerald.com/insight/content/doi/10.1108/RS-11-2023-0043 | 3 | 2 | 2 | 0 | 3 |
| OSDaR23 | https://arxiv.org/abs/2305.03001 | 2 | 2 | 1 | 5 | 4 |
| Intelligent Railway Foreign Object Detection (conv. autoencoder) | https://arxiv.org/abs/2108.02421 | 0 | 3 | 0 | 1 | 2 |
| Local and Global Information in Obstacle Detection on Railway Tracks (Brucker et al.) | https://arxiv.org/abs/2307.15478 | 0 | 4 | 0 | 2 | 4 |
| Universal Railway Obstacle Detection System (Q. Guo) | https://arxiv.org/abs/2406.18908 | 0 | 3 | 0 | 1 | 3 |
| SynRailObs | https://arxiv.org/abs/2505.10784 | 0 | 3 | 0 | 4 | 3 |
| SegmentMeIfYouCan | https://arxiv.org/abs/2104.14812 | 0 | 3 | 0 | 3 | 2 |
| Lost and Found | https://arxiv.org/abs/1609.04653 | 0 | 3 | 0 | 2 | 2 |
| The Autonomous Siemens Tram | https://arxiv.org/abs/2102.04034 | 3 | 1 | 2 | 0 | 3 |
| FMCW Radar Signal Processing for HSR Collision Avoidance (Putri et al.) | https://jurnalet.brin.go.id/jet/article/view/482 | 1 | 0 | 3 | 0 | 3 |
| Nisula MSc thesis (radar map filtering) | https://trepo.tuni.fi/handle/10024/131933 | 2 | 0 | 3 | 0 | 4 |
| US4749994 clutter maps | https://patents.google.com/patent/US4749994 | 0 | 0 | 3 | 0 | 4 |
| CenterFusion | https://arxiv.org/abs/2011.04841 | 3 | 1 | 0 | 2 | 3 |
| RRPN | https://arxiv.org/abs/1905.00526 | 3 | 1 | 0 | 2 | 4 |
| Distant Vehicle Detection Using Radar and Vision | https://arxiv.org/abs/1901.10951 | 4 | 2 | 0 | 1 | 4 |
| CRAFT | https://arxiv.org/abs/2209.06535 | 3 | 0 | 0 | 1 | 2 |
| Radar and Camera Fusion for Detection and Tracking: Survey | https://arxiv.org/abs/2410.19872 | 3 | 0 | 1 | 2 | 2 |
| Radar-Camera Fusion for Detection and Segmentation: Review | https://arxiv.org/abs/2304.10410 | 3 | 0 | 1 | 2 | 2 |
| Radar-Camera Fusion for Joint Detection and Distance (Nabati, Qi) | https://arxiv.org/abs/2009.08428 | 3 | 1 | 0 | 1 | 3 |
| SMART2 field demo (Sustainability 2024) | https://www.mdpi.com/2071-1050/16/7/2613 | 4 | 3 | 0 | 0 | 3 |
| SMART CORDIS 730836 | https://cordis.europa.eu/project/id/730836 | 3 | 2 | 0 | 0 | 2 |
| Haseeb PhD thesis (DisNet) | https://media.suub.uni-bremen.de/handle/elib/4668 | 1 | 3 | 0 | 0 | 3 |
| LiDAR-Guided Monocular 3D Detection for Long-Range Railway | https://arxiv.org/abs/2504.18203 | 1 | 3 | 0 | 3 | 3 |
| SAHI | https://arxiv.org/abs/2202.06934 | 0 | 4 | 0 | 4 | 4 |
| TinyPerson (Scale Match) | https://openaccess.thecvf.com/content_WACV_2020/html/Yu_Scale_Match_for_Tiny_Person_Detection_WACV_2020_paper.html | 0 | 3 | 0 | 4 | 3 |
| SODA-D / SODA-A | https://arxiv.org/abs/2207.14096 | 0 | 3 | 0 | 3 | 2 |
| TruckDrive | https://arxiv.org/abs/2603.02413 | 2 | 2 | 1 | 3 | 2 |
| Small Object Detection survey 2025 | https://arxiv.org/abs/2503.20516 | 0 | 3 | 0 | 1 | 2 |
| RailGoerl24 | https://arxiv.org/abs/2504.00204 | 0 | 2 | 0 | 5 | 4 |
| RailSem19 | https://www.wilddash.cc/railsem19 | 0 | 3 | 0 | 5 | 4 |
| RAWPED | https://zenodo.org/records/3741742 | 0 | 2 | 0 | 4 | 3 |
| Rail-DB | https://arxiv.org/abs/2304.05667 | 0 | 2 | 0 | 3 | 2 |
| RAIL-BENCH | https://arxiv.org/abs/2604.22507 | 0 | 2 | 0 | 3 | 2 |
| DB InfraGO multi-sensor dataset | https://arxiv.org/abs/2608.04704 | 1 | 1 | 0 | 3 | 2 |
| Exploiting Temporal Context for Tiny Object Detection (Corsel) | https://openaccess.thecvf.com/content/WACV2023W/RWS/papers/Corsel_Exploiting_Temporal_Context_for_Tiny_Object_Detection_WACVW_2023_paper.pdf | 0 | 3 | 0 | 0 | 3 |
| TEP-Net paper | https://arxiv.org/abs/2403.13094 | 0 | 3 | 0 | 3 | 3 |
| TEP-Net code + weights | https://github.com/irtrailenium/train-ego-path-detection | 0 | 2 | 0 | 4 | 3 |
| RCS Statistics of Ground Vehicles at Ku-band (Sandia) | https://www.osti.gov/servlets/purl/1140880 | 0 | 0 | 3 | 0 | 2 |
| RCS Statistics of Dismounts at Ku-band (Sandia) | https://www.osti.gov/servlets/purl/1141282 | 0 | 0 | 4 | 1 | 4 |
| JRC pedestrian dummies/humans RCS 24/77 GHz | https://publications.jrc.ec.europa.eu/repository/handle/JRC78619 | 0 | 0 | 4 | 2 | 4 |
| Polarimetric RCS of Pedestrians (Deep et al.) | https://arxiv.org/abs/1910.13706 | 0 | 0 | 3 | 1 | 3 |
| DEEPREFLECS | https://arxiv.org/abs/2010.09273 | 0 | 0 | 3 | 0 | 2 |
| SAE 2022-28-0310 over-ridable object RCS features | https://saemobilus.sae.org/downloads/papers/2022-28-0310/Full%20Text%20PDF | 0 | 0 | 4 | 0 | 4 |
| Railway Intrusion Detection Based on Machine Vision (TITS survey) | https://doi.org/10.1109/TITS.2024.3412170 | 2 | 4 | 0 | 1 | 3 |
| Railroad perception survey (Discover AI) | https://link.springer.com/article/10.1007/s44163-023-00066-4 | 2 | 2 | 1 | 3 | 2 |
| SMART project paper (Zenodo) | https://zenodo.org/records/1446119/files/Contribution_10429_fullpaper.pdf | 3 | 2 | 0 | 0 | 2 |
| Open AI datasets in railway (Pappaterra) | https://mdpi.com/2412-3811/6/10/136 | 0 | 0 | 0 | 3 | 2 |
| Near-incident detection lateral distance (Wang, CVPRW 2025) | https://openaccess.thecvf.com/content/CVPR2025W/USM3D/papers/Wang_Near-incident_detection_in_railroad_environments_lateral_distance_estimation_from_train-mounted_CVPRW_2025_paper.pdf | 0 | 3 | 0 | 1 | 3 |
| RailSafeNet paper | https://arxiv.org/abs/2509.12125 | 0 | 3 | 0 | 2 | 3 |
| Detection + LiDAR depth + segmentation for railway | https://arxiv.org/abs/2604.14781 | 1 | 3 | 0 | 1 | 2 |
| Real-time vehicle distance single view geometry (Ali) | https://openaccess.thecvf.com/content_WACV_2020/papers/Ali_Real-time_vehicle_distance_estimation_using_single_view_geometry_WACV_2020_paper.pdf | 0 | 3 | 0 | 0 | 3 |
| DisNet slides (PPNIV 2018) | https://project.inria.fr/ppniv18/files/2018/10/presentationHaseeb.pdf | 0 | 3 | 0 | 1 | 3 |
| Bounding Box Dataset Augmentation (Franke) | https://openaccess.thecvf.com/content/ICCV2021W/ILDAV/html/Franke_Bounding_Box_Dataset_Augmentation_for_Long-Range_Object_Distance_Estimation_ICCVW_2021_paper.html | 0 | 3 | 0 | 1 | 3 |
| Range-Only Multiple Target Particle Filter Tracker | https://infoscience.epfl.ch/record/151447/files/A%20RANGE-ONLY%20MULTIPLE%20TARGET%20PARTICLE%20FILTER%20TRACKER.pdf?version=2 | 0 | 0 | 3 | 0 | 3 |
| US 9297892 false stationary targets | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/9297892 | 1 | 0 | 3 | 0 | 4 |
| Rail Vision Main Line brochure | https://railway-news.com/wp-content/uploads/2021/03/RailVision-MAINE_LINE.pdf | 3 | 3 | 0 | 0 | 2 |
| Alstom / Elta NIART press release | https://www.alstom.com/press-releases-news/2022/4/alstom-takes-another-step-towards-autonomous-train-operation-netherlands | 4 | 1 | 1 | 0 | 3 |
| Bosch tram assist brochure | https://www.bosch-engineering.com/media/downloads/bosch_beg_tram-assist-broschuere_en_06-09-2024.pdf | 4 | 1 | 1 | 0 | 3 |
| Sensors4Rail | https://digitale-schiene-deutschland.de/en/Sensors4Rail | 3 | 1 | 0 | 0 | 2 |
| SMART2 CORDIS 881784 | https://cordis.europa.eu/project/id/881784 | 3 | 3 | 0 | 1 | 3 |
| Thales: Teaching trains to see | https://www.thalesgroup.com/en/worldwide/transport/news/teaching-trains-see | 3 | 1 | 0 | 0 | 2 |
| RadarScenes | https://arxiv.org/abs/2104.02493 | 0 | 0 | 3 | 4 | 2 |
| Radar-based Feature Design and Multiclass Classification (Scheiner 2018) | https://arxiv.org/abs/1905.11256 | 0 | 0 | 4 | 0 | 3 |
| RF vs LSTM radar classification (Schumann 2017) | https://unpaywall.org/10.1109%2FSDF.2017.8126350 | 0 | 0 | 3 | 0 | 2 |
| Track-Cued Radar Point Cloud Classification | https://research.tudelft.nl/en/publications/track-cued-radar-point-cloud-target-classification/ | 0 | 0 | 3 | 0 | 3 |
| Towards Deep Radar Perception (Zhou et al.) | https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9185239/ | 1 | 0 | 3 | 3 | 2 |
| Swerling target models (MathWorks) | https://uk.mathworks.com/help/phased/ug/swerling-2-target-models.html | 0 | 0 | 3 | 0 | 3 |

### Items read / carried over
Read this round: 25. Carried to next round: 45.

### New high-relevance (grade 4-5) items per question
a: 5, b: 4, c: 4, d: 9

### Direction coverage per question
a: 0.70, b: 0.73, c: 0.63, d: 0.40

### Confidence per question

- **a: 0.55.** Coverage: surveys (Ristic-Durrant 2021, Shi 2024, KTH 2026), industrial systems (Elta/NIART, Rail Vision patent, SMART2), automotive templates (RRPN, Chadwick); missing Bosch tram FCW content, SMART/Shift2Rail detail papers, Chinese radar-video intrusion work, CenterFusion/CRF-type tracking details, radar-cued long-range examples. Saturation: round 1, all high items new; reference check added Pan 2023, KTH survey, Rail Vision patent; not saturated. Agreement: radar for early range + camera for classification and track ROI (Ristic-Durrant, Shi, KTH, Alstom/Elta, Rail Vision); ~1 km claims only from vendors/demo. Uncertainty: no peer-reviewed rail radar-camera fusion paper with quantitative long-range person results read; vendor claims unverified.
- **b: 0.55.** Coverage: review, track-gap anomaly (Brucker), ego-path models, SAHI, TinyPerson, SMART2 ranges, RAWPED; missing TITS 2024 survey content, FishyRails and other anomaly benchmarks, DisNet detail, modern open-vocabulary/small-object detectors, temporal track-before-detect, Rail Vision field results. Saturation: first round, not saturated. Agreement: two-stage rail ROI then detection (review, Rail Vision patent); SMART2 and review agree on a few hundred metres for RGB. Uncertainty: no camera-only quantitative person results beyond ~300 m in RGB verified; TITS survey unread.
- **c: 0.40.** Coverage: RCS references (JRC; Sandia unread), feature classifier (Scheiner), clutter maps, stationary-structure patent, rail radar multipath (Pan); missing range-only/RCS-sequence classification (SAE paper did not load), human RCS at 77 GHz, track-based classification, rail clutter handling (Nisula unread), RCS-vs-range for bridges. Saturation: not saturated; key items unreadable. Agreement: bridge/overhead clutter as false stationary targets (US9297892, Pan); human RCS small and fluctuating (JRC, Sandia snippet). Uncertainty: no verified dBsm values for humans; nothing read on classification from range + RCS alone.
- **d: 0.60.** Coverage: licences and sizes verified for OSDaR23, RailGoerl24, RailSem19, RAWPED, TEP-Net, RadarScenes, SynRailObs (partial); missing FRSign, FishyRails, RailSet, Mask2Former Vistas card, YOLO person models, TinyPerson licence, CARRADA/CRUW, RailSem19 licence text. Saturation: many new entries; more datasets likely. Agreement: each dataset verified from its own page plus arXiv for OSDaR23 and RailGoerl24. Uncertainty: SynRailObs size and licence unknown; TinyPerson details from search only.

---

## Round 2

### Directions proposed (12)

| id | questions | topic |
|---|---|---|
| a-china-hsr-radar-video-intrusion | a | Chinese radar + video fusion for HSR/metro intrusion with quantitative ranges; chase Shi 2024 refs |
| a-smart2-rail-vision-field-papers | a, b | Full texts of SMART/SMART2, DisNet, Chadwick, Rail Vision / Elta trials, Bosch tram FCW |
| b-tits-machine-vision-intrusion-and-long-range-person | b | Quantitative camera-only person results beyond 300 m on rail |
| b-rail-anomaly-benchmarks-fishyrails | b, d | Rail anomaly segmentation benchmarks and methods (FishyRails, PixOOD, RbA, Mask2Anomaly) |
| c-range-rcs-only-classification | c | Classification from range and RCS alone (RCS-vs-range, Swerling, two-ray oscillation, SAE paper, Nisula) |
| c-measured-human-rcs-77ghz | c | Measured human RCS at 24/77/79 GHz and infrastructure RCS |
| c-detection-confidence-existence | c, a | Track existence probability and confidence fusion (IPDA, M-of-N, SPRT, Dempster-Shafer) |
| c-micro-doppler-human-relevance | c | Micro-Doppler as gold standard; what survives without Doppler |
| d-dataset-model-licence-verification | d | Verify links, sizes, licences (FRSign, RailSet, SynRailObs, Mask2Former card, TinyBenchmark, SAHI) |
| d-radar-datasets-human-labels | d, c | Radar datasets with human labels and RCS |
| d-small-person-open-vocab-models | d, b | Pretrained small-person / open-vocabulary detectors on CPU |
| a-safety-standards-detection-range | a | Requirements for obstacle detection in GoA3/4 |

### Directions searched (16)
a-china-hsr-radar-video-intrusion, a-smart2-rail-vision-field-papers, b-tits-machine-vision-intrusion-and-long-range-person, b-rail-anomaly-benchmarks-fishyrails, c-range-rcs-only-classification, c-measured-human-rcs-77ghz, c-detection-theory-confidence, d-pretrained-rail-models, d-small-object-person-models, d-radar-datasets, c-detection-confidence-existence, d-dataset-model-licence-verification, d-radar-datasets-human-labels, d-small-person-open-vocab-models, a-safety-standards-requirements, b-thermal-night-multispectral-rail

### Backlog
c-micro-doppler-human, c-micro-doppler-human-relevance, a-safety-standards-detection-range

### Queries run: 83
mmWave radar video fusion HSR intrusion; train-borne radar camera metro mmWave distance; CARS active obstacle detection; BJTU radar vision fusion; Shi 2024 survey refs; railway radar-camera fusion Sensors; tram mmWave radar camera 2023; Onboard Active Obstacle Detection System 2024; mmWave point cloud clustering IEEE Access; mmWave camera fusion long distance (extended); RCS fluctuation vs range multipath; pedestrian RCS 77 GHz Swerling; two-ray RCS oscillation height; static classification amplitude features; TinyPerson weights (x2); RbA github; OWLv2 / Grounding DINO small objects (x3); SAHI (x2); RT-DETR (x2); CrowdHuman; CARRADA (x2); RadarScenes licence (x2); View-of-Delft (x2); RADIal; CRUW; OSDaR23 radar (x2); Chadwick; DisNet; pedestrian RCS 77 GHz dBsm (x2); SMART2 fusion results; Facta Universitatis SMART; JRC pedestrian RCS pdf; Bosch tram FCW; Rail Vision field test 1 km; Ciric Acta Polytechnica night vision; railway radar-camera fusion 2023-2024; Yamada pedestrian RCS 76 GHz; overhead bridge discrimination; RADIATE; RCS patterns pedestrians 76-77 GHz; Geary pedestrian RCS; PIMRC 2016 77 GHz RCS; YOLO11 docs; ELTA railway radar; Astyx HiRes2019; TITS machine-vision intrusion survey; long focal length 500 m; IPDA Musicki (x2); Munz existence fusion; GoA4 requirements EN 62267; GoA4 freight risk assessment; Aeberhard Dempster-Shafer; telephoto 600 m SMART; Mukojima background subtraction; SMART2 zoom camera results; M-of-N false track; ORR GoA4 guidance; obstacle detection requirements SIL; Tagiew metric; SPRT track initiation; Rosic certification; FishyRails; RailSem19 OOD; PixOOD github; RbA / Mask2Anomaly github; OSDaR-AR; RailSem19 weights; OSDaR23 YOLO weights; Mapillary Vistas licence; FRSign licence; RailSet; SynRailObs Kaggle; thermal rail night (x2); SMART night vision; Ristic-Durrant thermal; multispectral fusion rail intrusion; thermal rail dataset 2023-2025.

### Candidates
Found 113 / new after dedupe 106 / kept 58.

| title | link | a | b | c | d | asg |
|---|---|---|---|---|---|---|
| Automatic Obstacle Detection Method for the Train (Zhang et al., BJTU) | https://www.mdpi.com/2071-1050/15/2/1184 | 1 | 3 | 0 | 1 | 2 |
| Multi-Sensor Fusion Based Railway Transit Environment Intelligent Perception | https://ieeexplore.ieee.org/abstract/document/11178822/ | 3 | 1 | 1 | 0 | 2 |
| Obstacle detection between train tracks based on multi-sensor fusion (SPIE) | https://remotesensing.spiedigitallibrary.org/conference-proceedings-of-spie/13064/130640U/Research-on-obstacle-detection-between-train-tracks-based-on-multi/10.1117/12.3016012.short | 3 | 1 | 0 | 0 | 2 |
| Robust AI-Aided Multimodal Rail-Obstacle Detection (Cao et al.) | https://mdpi.com/2076-3417/14/7/2795 | 2 | 3 | 0 | 0 | 2 |
| MTP-Rail | https://researchwith.njit.edu/en/publications/real-time-railway-obstacle-detection-based-on-multitask-perceptio/ | 1 | 3 | 0 | 1 | 3 |
| FMCW Radar Height Estimation by Multipath (Kohnert 2023) | https://arxiv.org/abs/2312.11148 | 0 | 0 | 4 | 0 | 4 |
| Radar Classification of Vehicles Using a Ground-Reflection Model (Kohnert 2022) | https://arxiv.org/abs/2312.11175 | 0 | 0 | 4 | 0 | 3 |
| US 12246748 RCS-based classification | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12246748 | 0 | 0 | 4 | 0 | 4 |
| US 12416720 scintillation NN | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12416720 | 0 | 0 | 3 | 0 | 3 |
| US 6404328 discrimination of objects in path | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6404328 | 0 | 0 | 4 | 0 | 5 |
| US 6377205 classifying overhead objects | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6377205 | 0 | 0 | 4 | 0 | 4 |
| US 7053817 target determination | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7053817 | 0 | 0 | 3 | 0 | 3 |
| ML MMW radar classification from RCS statistics | https://ieeexplore.ieee.org/document/9319548 | 0 | 0 | 3 | 0 | 2 |
| High Resolution Radar Based Road User Classification (thesis) | https://kluedo.ub.rptu.de/files/6279/high_resolution_radar_based_road_user_classification.pdf | 0 | 0 | 3 | 0 | 2 |
| TOV_mmdetection TinyPerson configs | https://github.com/ucas-vg/TOV_mmdetection/blob/main/configs2/TinyPerson/TinyPerson.md | 0 | 3 | 0 | 2 | 2 |
| SSPNet | https://arxiv.org/pdf/2107.01548 | 0 | 3 | 0 | 1 | 2 |
| RT-DETR | https://arxiv.org/abs/2304.08069 | 0 | 3 | 0 | 3 | 2 |
| CrowdHuman | https://arxiv.org/abs/1805.00123 | 0 | 2 | 0 | 3 | 2 |
| RbA | https://arxiv.org/abs/2211.14293 | 0 | 4 | 0 | 4 | 4 |
| Mask2Anomaly code + weights | https://github.com/shyam671/Mask2Anomaly-Unmasking-Anomalies-in-Road-Scene-Segmentation | 0 | 4 | 0 | 4 | 3 |
| Retrieving OOD Road Obstacles | https://arxiv.org/abs/2309.04302 | 0 | 3 | 0 | 1 | 3 |
| Open-Vocabulary Models in Unusual Street Scenes | https://arxiv.org/abs/2408.11221 | 0 | 3 | 0 | 2 | 2 |
| RODNet | https://arxiv.org/abs/2003.01816 | 2 | 0 | 3 | 1 | 2 |
| AI Powered Obstacle Distance Estimation (Ciric 2022) | https://hrcak.srce.hr/en/272613 | 0 | 4 | 0 | 0 | 3 |
| Obstacle Detection Based on Night Vision System (Ciric 2026) | https://acta.uni-obuda.hu/Ciric_Pavlovic_Ivacko_Tomov_Nikolic_165.pdf | 0 | 4 | 0 | 0 | 4 |
| DisNet (paperswithcode) | https://paperswithcode.com/paper/disnet-a-novel-method-for-distance-estimation | 0 | 3 | 0 | 1 | 2 |
| Railway Gazette: Bosch tram assist | https://railwaygazette.com/light-rail-and-tram/tram-assist-suite-developed-as-the-next-step-toward-automation/67489.article | 3 | 1 | 0 | 0 | 2 |
| US 12,403,942 B2 Elta | https://patentsgazette.uspto.gov/week35/OG/html/1538-1/US12403942-20250902.html | 3 | 1 | 0 | 0 | 3 |
| RCS Patterns of Pedestrians at 76-77 GHz (Chen) | https://ieeexplore.ieee.org/abstract/document/7829378 | 0 | 0 | 4 | 1 | 3 |
| RCS measurement with 77 GHz FMCW radar (human RCS) | https://www.researchgate.net/publication/311897788_Radar_cross_section_measurement_with_77_GHz_automotive_FMCW_radar | 0 | 0 | 4 | 1 | 4 |
| NHTSA pedestrian mannequin RCS | https://rosap.ntl.bts.gov/view/dot/88137/dot_88137_DS1.pdf | 0 | 0 | 3 | 1 | 2 |
| RCS of road debris 79 GHz | https://www.jstage.jst.go.jp/article/comex/10/2/10_2020XBL0163/_article | 0 | 0 | 3 | 1 | 2 |
| RCS of vehicles and pedestrians 26/79 GHz (Matsunami) | https://www.jstage.jst.go.jp/article/transfun/E99.A/1/E99.A_204/_article/-char/en | 0 | 0 | 3 | 1 | 3 |
| US 6,765,523 overhead bridge discrimination | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6765523 | 0 | 0 | 4 | 0 | 4 |
| US 7,592,945 target elevation | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7592945 | 0 | 0 | 4 | 0 | 4 |
| OWLv2 | https://arxiv.org/abs/2306.09683 | 0 | 3 | 0 | 3 | 2 |
| Grounding DINO | https://arxiv.org/abs/2303.05499 | 0 | 3 | 0 | 3 | 2 |
| Ultralytics YOLO11 docs | https://docs.ultralytics.com/models/yolo11/ | 0 | 3 | 0 | 4 | 4 |
| Moving camera background subtraction (Mukojima) | https://wine.vislab.is.i.nagoya-u.ac.jp/~murase/pdf/1408-pdf.pdf | 0 | 4 | 0 | 0 | 3 |
| Review of Intrusion Detection for Railway Perimeter (DOAJ) | https://doaj.org/article/1baefd7f8dba40c4ab3e2c12e3e559f5 | 2 | 3 | 0 | 1 | 2 |
| Frontal Obstacle Detection by Background Subtraction (Nakasone) | https://cir.nii.ac.jp/crid/1390001204463316992 | 0 | 3 | 0 | 0 | 2 |
| IPDA (Musicki 1994) | https://dblp.uni-trier.de/rec/journals/tac/MusickiES94.html | 2 | 0 | 3 | 0 | 4 |
| Tracker Operating Characteristic (MathWorks) | https://www.mathworks.com/help/radar/ug/assessing-performance-with-the-tracker-operating-characteristic.html | 1 | 0 | 3 | 0 | 3 |
| M-of-N vs SPRT (ProQuest) | https://www.proquest.com/docview/1637583057 | 1 | 0 | 3 | 0 | 2 |
| Aeberhard PhD thesis | https://eldorado.tu-dortmund.de/items/1b95f84a-15f0-459f-b5e0-47db614d8ca6 | 4 | 0 | 1 | 0 | 3 |
| Aeberhard 2011 Dempster-Shafer existence | https://dblp.uni-trier.de/rec/conf/ivs/AeberhardPKB11.html | 4 | 0 | 1 | 0 | 3 |
| Sensor model-based existence fusion (TRID) | https://trid.trb.org/View/2732062 | 3 | 0 | 1 | 0 | 2 |
| Munz et al. (manuscript.isc.ac) | https://manuscript.isc.ac/Inventory/49/1305607.htm | 3 | 0 | 1 | 0 | 2 |
| PixOOD | https://arxiv.org/abs/2405.19882 | 0 | 4 | 0 | 3 | 3 |
| Towards Real-Time PixOOD | https://arxiv.org/abs/2607.28483 | 0 | 3 | 0 | 1 | 2 |
| RbA code (misraya) | https://github.com/misraya/RbA | 0 | 3 | 0 | 4 | 3 |
| OSDaR-AR | https://arxiv.org/abs/2602.22920 | 0 | 2 | 0 | 3 | 2 |
| rail_marking BiSeNetV2 | https://github.com/xmba15/rail_marking | 0 | 3 | 0 | 4 | 4 |
| Mask2Former repo | https://github.com/facebookresearch/Mask2Former | 0 | 2 | 0 | 3 | 3 |
| Mask2Former Mapillary Vistas HF card | https://huggingface.co/facebook/mask2former-swin-large-mapillary-vistas-semantic | 0 | 2 | 0 | 3 | 3 |
| Mapillary Vistas dataset paper | https://openaccess.thecvf.com/content_ICCV_2017/papers/Neuhold_The_Mapillary_Vistas_ICCV_2017_paper.pdf | 0 | 2 | 0 | 3 | 2 |
| FuzzyH | https://mdpi.com/2073-8994/17/4/509 | 0 | 4 | 0 | 0 | 3 |
| Monocular thermal rail obstacle detection (Springer) | https://link.springer.com/chapter/10.1007/978-3-319-19665-7_42 | 0 | 3 | 0 | 0 | 2 |

### Items read / carried over
Read this round: 25. Carried to next round: 78.

### New high-relevance (grade 4-5) items per question
a: 2, b: 7, c: 9, d: 5

### Direction coverage per question
a: 0.93, b: 1.00, c: 0.85, d: 1.00

### Confidence per question

- **a: 0.80.** Coverage 93%: industrial systems, field demos, wayside radar-cued camera, automotive fusion, existence-probability fusion (Dempster-Shafer thesis; IPDA by DOI only). Saturation: 2 relevant items added (Guo wayside, Aeberhard thesis); search budget exhausted, no cited-by checks; on-board rail radar-camera papers with numbers remain thin. Agreement: radar-early/camera-confirm (review, KTH, Alstom/Elta, SMART2, Guo); ranges (review, Pan, SMART2). Uncertainty: no peer-reviewed on-board fusion paper with long-range person results; industrial claims are press releases; IPDA unread.
- **b: 0.85.** Coverage 100%: ego-path, interruption cues, background subtraction, OOD segmentation, long-range distance, small objects, CPU detectors. Saturation: 7 high items, mostly confirming structure; no cited-by checks. Agreement: interruption/gap cue (Ciric 2026, Brucker 2023); homography error growth (Ciric 2026, FuzzyH, SMART2); ROI-then-detect (review, Rail Vision patent). Uncertainty: no >400 m daylight RGB person benchmark; road OOD transfer to rail unverified.
- **c: 0.75.** Coverage 85%, strong overhead-structure line (5 patents, 2 papers); human RCS only partly verified. Saturation: 9 new high items; patent citations not chased. Agreement: amplitude-vs-range and multipath variance (US6404328, US6377205, US12246748, Kohnert); close-range persistence (US6765523, US7592945). Uncertainty: human 77 GHz RCS mean/std unverified; rail scale untested against automotive thresholds.
- **d: 0.85.** Coverage 100%: rail data, ego-track, anomaly, CPU detectors, radar references. Saturation: 5 new items, further additions likely marginal. Agreement: licences and sizes from official pages. Uncertainty: SAHI and TinyPerson licences unverified; SynRailObs licence not stated; no rail radar classification dataset beyond OSDaR23.

---

## Round 3

### Directions proposed (12)

| id | questions | topic |
|---|---|---|
| c-human-rcs-77ghz-open-copies | c | Verify human RCS at 24/77/79 GHz via open copies; soft-target specs; pedestrian RCS beyond 200 m |
| c-iso19206-target-rcs-standards | c, d | ISO 19206 / Euro NCAP targets as reference RCS distributions |
| c-patent-forward-citations-stationary | c, a | Forward citations of US6404328, US6377205, US6765523 and rail radar patents |
| c-elevated-target-multipath-height | c | Height of stationary targets from range-only amplitude (two-ray) |
| a-ipda-existence-confidence-open | a, c | Open reads of IPDA, JIPDA, Munz/Aeberhard existence fusion |
| a-r2dato-europes-rail-fp2-deliverables | a, b | R2DATO deliverables, sensors4rail, Siemens/Alstom GoA4 ranges |
| a-china-train-radar-camera-2022-2025 | a | 2022-2025 Chinese train-mounted mmWave + camera fusion |
| b-brucker-ciric-citedby-rail-anomaly | b | Cited-by chase of Brucker 2023 and Ciric 2026; RbA/Mask2Anomaly/UNO on rail |
| b-track-occlusion-gap-cue | b, a | Rail-mask continuity/occlusion as obstacle cue |
| c-micro-doppler-relevance-condensed | c | Micro-Doppler surveys and what is possible without Doppler |
| d-licences-sahi-tinyperson-synrailobs | d | Licences for SAHI, TinyPerson, SynRailObs, RAWPED, RailFOD, OSDaR23 |
| d-rail-radar-data-osdar23-details | d, c | OSDaR23 radar specifics and other rail radar data |

### Directions searched (15)
c-human-rcs-77ghz-open-copies, c-patent-forward-citations-stationary, c-elevated-target-multipath-height, a-r2dato-europes-rail-fp2-deliverables, c-iso19206-target-rcs-standards, a-ipda-existence-confidence-open, a-china-train-radar-camera-2022-2025, b-brucker-ciric-citedby-rail-anomaly, b-track-occlusion-gap-cue, d-licences-sahi-tinyperson-synrailobs, c-micro-doppler-human, c-micro-doppler-human-relevance, a-safety-standards-detection-range, c-micro-doppler-relevance-condensed, d-rail-radar-data-osdar23-details

### Backlog
(empty)

### Queries run: 31 (many web searches not run: shared 200-search budget exhausted)
Not run: "RCS measurement with 77 GHz automotive FMCW radar"; Chen & Chen 2014; ISO 19206-2 RCS; rail occlusion ego-track continuity; patent cited-by US6404328; rail radar patent bridge/catenary; Rail Vision patent; Musicki IPDA; height multipath overdrivable; Diewald height; Laribi bridge; R2DATO; sensors4rail; safe.trAIn; rail anomaly 2025; micro-Doppler survey. Fetched: iso.org/standard/70133 (403); DOI 10.1109/MAP.2014.6931711 (closed access); Euro NCAP protocol pages; 4activeSystems; CORDIS 881806, 101102001; guessed DOI for Yamada 2005 (wrong paper, dropped); Google Patents cited-by for US6404328B1, US6377205B1, US6765523B2; US6812882B2, US7623061B2, US10585183B2, US8731816B2, WO2023147160A1; Crossref/S2 lookups for IPDA, JIPDA, Munz 2010, Aeberhard 2012, Chen 2006, Gurbuz & Amin 2019; mdpi 2072-4292/11/9/1068; SAHI LICENSE, OSDaR23 data page, PointTinyBenchmark, HF 'railsem19' search, HF mask2former cityscapes card; Crossref DOIs (several verified, two unrelated dropped); arXiv 2305.03001 PDF; data.fid-move.de pages (osdar23, railgoerl24, railgoerl25, rail catalogue); arXiv 2006.05485; researchdata.gla.ac.uk/848; ars.copernicus.org 10/45/2012; navtechradar.com; S2 citations of 2307.15478 (429); arXiv 2105.00363, 2402.15374, 2004.12165, 1905.11703; further DOIs (one 403, one 404 dropped); guessed rail-research.europa.eu / digitale-schiene-deutschland.de URLs (404).

### Candidates
Found 47 / new after dedupe 40 / kept 15.

| title | link | a | b | c | d | asg |
|---|---|---|---|---|---|---|
| US6812882B2 (Fujitsu Ten) | https://patents.google.com/patent/US6812882B2/en | 0 | 0 | 4 | 0 | 4 |
| US7623061B2 (Autoliv/M/A-Com) | https://patents.google.com/patent/US7623061B2/en | 0 | 0 | 4 | 0 | 3 |
| US10585183B2 (Thales) | https://patents.google.com/patent/US10585183B2/en | 0 | 0 | 4 | 0 | 4 |
| US8731816B2 (Conti Temic) | https://patents.google.com/patent/US8731816B2/en | 1 | 0 | 4 | 0 | 4 |
| JIPDA (Musicki, Evans) | https://doi.org/10.1109/TAES.2004.1337482 | 4 | 0 | 2 | 0 | 3 |
| Generic Centralized Multi Sensor Data Fusion (Munz et al.) | https://doi.org/10.1109/MITS.2010.937293 | 4 | 0 | 1 | 0 | 4 |
| Track-to-Track Fusion With Asynchronous Sensors (Aeberhard 2012) | https://doi.org/10.1109/TITS.2012.2202229 | 4 | 0 | 0 | 0 | 3 |
| HF models fine-tuned on RailSem19 (BhavanaMalla) | https://huggingface.co/BhavanaMalla/Mask2Former_Finetuning_cityscapes_swin_railSem19_50epchs_1ptch_1024 | 0 | 2 | 0 | 3 | 2 |
| Radar-interference-based bridge identification (Diewald 2011) | https://doi.org/10.1109/IVS.2011.5940422 | 1 | 0 | 5 | 0 | 5 |
| Automotive Radar Multipath Propagation (Kamann 2018) | https://doi.org/10.1109/ITSC.2018.8570016 | 0 | 0 | 3 | 0 | 3 |
| Pedestrian recognition using automotive radar (Bartsch) | https://ars.copernicus.org/articles/10/45/2012/ | 0 | 0 | 3 | 0 | 2 |
| Off-the-shelf vs experimental radar (Scheiner 2020) | https://arxiv.org/abs/2006.05485 | 0 | 0 | 4 | 0 | 3 |
| RailGoerl25 | https://data.fid-move.de/dataset/railgoerl25 | 1 | 3 | 0 | 4 | 3 |
| UNO | https://arxiv.org/abs/2402.15374 | 0 | 3 | 0 | 2 | 3 |
| Radar Road User Classification and Novelty Detection with RNN Ensembles | https://arxiv.org/abs/1905.11703 | 0 | 0 | 4 | 0 | 3 |

### Items read / carried over
Read this round: 25. Carried to next round: 68.

### New high-relevance (grade 4-5) items per question
a: 3, b: 0, c: 7, d: 1

### Direction coverage per question
a: 1.00, b: 1.00, c: 1.00, d: 1.00

### Confidence per question

- **a: 0.82.** Coverage: all directions covered (industrial, rail field trials, automotive fusion, existence and track-to-track fusion). Saturation: Siemens tram clutter and CenterFusion confirm the picture; cited-by of RRPN and review gave mostly lidar/other rail papers, a simulation-only 1 km FMCW paper, and "Sensor Fusion Method for Train Forward Surveillance" (not opened, 429). Agreement: radar early range + camera confirmation in ego-track (review, KTH, SMART2, Guo, Alstom/Elta); infrastructure clutter (Palmer, Putri, Pan); existence fusion (Aeberhard thesis, Munz/JIPDA metadata). Uncertainty: JIPDA, Munz, Aeberhard 2012 not read in full; no peer-reviewed on-board fusion with person metrics at ~1 km.
- **b: 0.85.** Coverage: ego-path, interruption cue, anomaly segmentation, long-range sensors, homography, DisNet and learned 3D distance, small objects, rail person data. Saturation: no new 4-5 items; DisNet numbers, RailSafeNet, monocular 3D (250 m) consistent; Franke 2021 and Wang 2025 returned 403. Agreement: ROI-then-detect (review, Ciric, RailSafeNet, TEP-Net); long-range limits (SMART2, DisNet, monocular 3D); homography (Ciric 2022, FuzzyH, Ciric 2026). Uncertainty: Franke 2021 and Wang 2025 unread; no rail benchmark for persons beyond 400 m in RGB.
- **c: 0.84.** Coverage: track-feature classifiers, resolution effects, overhead-vs-in-path discrimination, clutter maps, human RCS, existence filtering. Saturation: 7 new high items, mostly patents confirming two mechanisms; Diewald cited-by surfaced Laribi 2017, Park 2024 (read), Deusch 2013, ICOIN 2018 (metadata); close to saturated, Diewald content unread. Agreement: amplitude trend (US6404328, US8731816, Park 2024); multipath height (US6377205, US6812882, US7623061, US10585183, Laribi, Kohnert); rail infrastructure dominance (Palmer, Putri). Uncertainty: thresholds from automotive work at 13-300 m; nothing at 1 km rail scale with 0.8 s updates; human RCS mean unverified; Diewald abstract unread.
- **d: 0.85.** Coverage: rail datasets, segmentation, anomaly, detectors, radar datasets. Saturation: one new item (RailGoerl25). Agreement: dataset facts from official pages; main licences verified. Uncertainty: RailGoerl25 size; SAHI, TinyPerson, RailSafeNet licences unverified; FRSign unchecked.

---

## Round 4

### Directions proposed (9)

| id | questions | topic |
|---|---|---|
| a-sensor-fusion-train-forward-surveillance-2024 | a | Full text of "Sensor Fusion Method for Train Forward Surveillance" (2024) and the 2022 UAV-complemented paper |
| a-munz-aeberhard-existence-open-copies | a, c | Open copies of Munz 2010 and Aeberhard 2012: existence probability as object confidence |
| c-diewald-deusch-bridge-stationary | c | Readable Diewald IV 2011 and Deusch IV 2013; features and separation |
| c-upper-structure-rcs-recognition | c | Korean upper-structure / road-structure recognition from RCS statistics |
| c-rail-radar-clutter-specific | c, a | Rail-specific radar clutter and bridge suppression |
| b-franke-disnet-augmentation-wang-gauge | b | Numbers from Franke ICCVW 2021 and Wang CVPRW 2025 |
| b-corsel-temporal-tiny-objects | b | Temporal context for tiny objects (Corsel and follow-ups) |
| d-railgoerl25-frsign-licences | d | RailGoerl25 details, FRSign, SAHI/TinyPerson/RailSafeNet licences |
| c-human-rcs-mean-verification | c | One reliable standing-human RCS value at 77-79 GHz |

### Directions searched (9)
All nine proposed directions.

### Backlog
(empty)

### Queries run: 26 (web search budget exhausted for most)
S2 lookup a3821672e08ebf95e6b0dea01c2f28c33d0640d3 (ok on retry); doi 10.1541/ieejias.144.70 -> J-STAGE; not run: UAV holistic obstacle paper, standing pedestrian RCS 77 GHz, Munz pdf, Munz dissertation, Aeberhard 2012 pdf, Diewald bridge, Deusch ACC, Corsel arXiv, ICOIN upper structure, road structure T-ITS, RailGoerl25 search; Franke ICCVW PDF (403); S2: Diewald 2011 record + citations; S2: DOIs IVS.2013.6629644, TIM.2023.3343741, ICOIN.2018.8343264, TITS.2018.2865588, ITSC.2018.8569923, ACCESS.2020.2970440, TVT.2015.2460992; OPARU Diewald dissertation; ARS Laribi 2017; arXiv 1904.09715, 2210.08423, 2103.17242, 2202.05659, 1807.01864; CVF Corsel page (403); data.fid-move.de railgoerl25 + DOI; frsign.irt-systemx.fr; ucas-vg/TinyBenchmark (+README); oValach/RailSafeNet + HF space; arXiv 1912.10664; dblp ICOIN 2018 TOC (blocked).

### Candidates
Found 20 / new after dedupe 18 / kept 12.

| title | link | a | b | c | d | asg |
|---|---|---|---|---|---|---|
| Sensor Fusion Method for Train Forward Surveillance (Kageyama, Nagamine) | https://www.jstage.jst.go.jp/article/ieejias/144/3/144_70/_article/-char/en/ | 3 | 2 | 0 | 0 | 2 |
| Diewald PhD thesis (Univ. Ulm) | https://oparu.uni-ulm.de/xmlui/handle/123456789/2538 | 1 | 0 | 4 | 0 | 4 |
| Spatial memory against stationary ACC false alarms (Deusch 2013) | https://api.semanticscholar.org/graph/v1/paper/DOI:10.1109/IVS.2013.6629644 | 1 | 0 | 3 | 0 | 2 |
| BiLSTM Overhead Target Classification (Park 2024) | https://doi.org/10.1109/TIM.2023.3343741 | 0 | 0 | 4 | 0 | 3 |
| Recognition of the upper structure using RCS (Oh 2018) | https://doi.org/10.1109/ICOIN.2018.8343264 | 0 | 0 | 4 | 0 | 3 |
| Target-Height Estimation via Multipath (Laribi 2017) | https://ars.copernicus.org/articles/15/61/2017/ | 0 | 0 | 3 | 0 | 3 |
| ML Approach for Radar Height Estimation (Laribi 2018) | https://api.semanticscholar.org/graph/v1/paper/DOI:10.1109/ITSC.2018.8569923 | 0 | 0 | 3 | 0 | 2 |
| Statistical Road Structure Recognition FMCW (Lee) | https://api.semanticscholar.org/graph/v1/paper/DOI:10.1109/TITS.2018.2865588 | 0 | 0 | 3 | 0 | 2 |
| Height estimation MIMO group-sparse (Simoni) | https://arxiv.org/abs/1904.09715 | 0 | 0 | 3 | 0 | 2 |
| TransVisDrone | https://arxiv.org/abs/2210.08423 | 0 | 3 | 0 | 1 | 2 |
| Dogfight | https://arxiv.org/abs/2103.17242 | 0 | 3 | 0 | 0 | 2 |
| RailSafeNet code | https://github.com/oValach/RailSafeNet | 0 | 3 | 0 | 4 | 3 |

### Items read / carried over
Read this round: 25. Carried to next round: 55.

### New high-relevance (grade 4-5) items per question
a: 0, b: 0, c: 3, d: 1

### Direction coverage per question
a: 1.00, b: 1.00, c: 1.00, d: 1.00

### Confidence per question

- **a: 0.86.** Coverage: full; added primary Elta patent (radar-primary, path-gated, EO confirmation, 500 m to 5 km), CRAFT, fusion survey, tracker operating characteristic. Saturation: no new 4-5 items; cited-by search could not run. Agreement: path-gated radar + EO confirmation (Elta patent, Alstom, SMART2, Rail Vision, review); infrastructure clutter (Palmer, Putri); frustum/proposal association (CenterFusion, CRAFT, RRPN). Uncertainty: industrial performance from patents/press; no peer-reviewed rail fusion with person detection beyond 500 m.
- **b: 0.85.** Coverage: ego-path, multitask (MTP-Rail), anomaly/OOD (UNO), small objects, distance, rail datasets. Saturation: incremental only. Agreement: track-then-object design (review, MTP-Rail, RailSafeNet); ranging limits (DisNet, monocular 3D, FuzzyH). Uncertainty: no rigorous >400 m RGB person benchmark; OOD transfer to rail unverified.
- **c: 0.84.** Coverage: overhead discrimination (Diewald thesis read, with TPR/FPR), RCS scintillation/Swerling, track-level classification, confirmation logic, human RCS. Saturation: 3 relevant items, reinforcing existing themes. Agreement: multipath lobing (Diewald, Thales, Fujitsu Ten, Laribi); pedestrian fluctuation (GM Cruise Swerling-3, Fujitsu Ten, Sandia); infrastructure steady and strong (Fujitsu Ten, Palmer). Uncertainty: almost no rail-specific range-only literature; automotive short-range thresholds; 79 GHz human RCS numbers unread.
- **d: 0.85.** Coverage: main rail datasets, segmentation, multitask, anomaly, detector, radar resources with licences; RailSafeNet weights and MIT verified. Saturation: one new usable item. Agreement: licences verified on official pages; Pisel dataset not opened. Uncertainty: SAHI, TinyPerson, PixOOD, CenterFusion licences, Pisel, Mapillary weight terms, UNO code unverified.

---

## Round 5

### Directions proposed (9)

| id | questions | topic |
|---|---|---|
| c-diewald-thesis-oparu-pdf | c | Diewald dissertation PDF: ranges, lobing features, sampling requirement, accuracy; feasibility at 0.8 s reports |
| c-citedby-diewald-park2024-amplitude-sequence | c | Cited-by of Diewald 2011 and Park 2024; amplitude/RCS-sequence classifiers |
| c-matsunami-human-rcs-fulltext | c | Full text of Matsunami and Yamada 2005 for a citable human RCS |
| a-elta-niart-prorail-trial-report | a | Elta/NIART/Alstom/ProRail trial report with person range and false alarms |
| a-smart2-results-in-brief-final-deliverable | a, b | SMART2 results in brief, final deliverables, final papers |
| d-licence-check-sahi-tinyperson-pixood-centerfusion | d | Licence verification for SAHI, TinyPerson, PixOOD, CenterFusion, Mask2Former Mapillary card |
| d-pisel-railway-dataset-uno-code | d, b | Pisel railway dataset; UNO code and weights |
| a-radar-cued-camera-roi-rail | a, b | Radar range cueing a camera ROI along the track |
| b-far-person-track-gap-gt-numbers | b | Detection rate vs pixel height for 8-30 px persons |

### Directions searched (9)
All nine proposed directions.

### Backlog
(empty)

### Queries run: 41 (web search budget exhausted for most searches; direct fetches used)
Diewald dissertation PDF + pdftotext; height multipath bridge search (refused); smart2rail-project.net home/publications/deliverables/results; SMART2 D1.2 PDF; doi 10.22190/FUACR210319006R; doi 10.1177/09544097211032738 (403); mdpi 2076-3417/12/12/6045 and 12/6/3041; DollarPAMI12peds.pdf; arXiv 1807.01438, 1702.05693, 1805.07193, 1510.08160, 1607.07032; Wikipedia Johnson's criteria, two-ray model; Mapillary licence search (blocked); S2 citations of Park 2024 and Diewald 2011; S2 abstracts (ICVTTS 2025, ISIVC 2026, ACCESS x3, TVT 2015, IROS 2019, IET-RSN 2018.5270, EuRAD 2021); TinyBenchmark + dataset; CenterFusion + LICENSE; vojirt/PixOOD; HF Mask2Former Mapillary card; Mask2Former LICENSE; obss/sahi LICENSE; mapillary.com vistas + licence (empty); mapillary_vistas repo + LICENSE.md; HF mapillary/vistas (401); Matsunami / Yamada / radar-cued ROI searches (blocked); Toyota R&D Review guessed PDF (404); doi EUMC.2005.1610145 (unrelated, dropped); S2 Bertozzi 2008 (confirmed); other DOIs (unrelated/404, dropped); Elta/ProRail, Pisel, UNO searches (failed); arXiv 2402.15374 (no code link); github matejgrcic, Open-set-M2F, DenseHybrid; arXiv 2301.03407, 2207.02606; SMIYC leaderboard; prorail.nl guessed URL (404).

### Candidates
Found 38 / new after dedupe 37 / kept 15.

| title | link | a | b | c | d | asg |
|---|---|---|---|---|---|---|
| SMART2 D1.2 requirements and specifications | https://smart2rail-project.net/wp-content/uploads/2021/07/S2RSM2-WP1-D-S2R-002-03_-_D1.2_Analysis_of_requirements_and_definition_of_specifications_for_obst_detection__track_intrusion.pdf | 3 | 2 | 1 | 1 | 3 |
| DL obstacle detection and distance via bounding box (Ristic-Durrant et al.) | http://casopisi.junis.ni.ac.rs/index.php/FUAutContRob/article/view/7589 | 1 | 3 | 0 | 0 | 2 |
| SMART on-board multi-sensor system (IMechE Part F) | https://doi.org/10.1177/09544097211032738 | 3 | 3 | 0 | 0 | 3 |
| Pedestrian Detection: Evaluation of the State of the Art (Dollar) | https://pdollar.github.io/files/papers/DollarPAMI12peds.pdf | 0 | 3 | 0 | 1 | 3 |
| TLL small-scale pedestrian detection | https://arxiv.org/abs/1807.01438 | 0 | 3 | 0 | 0 | 2 |
| Road Environment Recognition FMCW CNN (Sim) | https://doi.org/10.1109/ACCESS.2020.3013263 | 0 | 0 | 3 | 0 | 2 |
| Periodic clutter suppression in iron road structures (Lee) | https://doi.org/10.1049/IET-RSN.2018.5270 | 0 | 0 | 3 | 0 | 2 |
| Short Range Height Classification in FMCW Radar | https://doi.org/10.1109/EuRAD48048.2021.00040 | 0 | 0 | 3 | 0 | 2 |
| mrnabati/CenterFusion repo | https://github.com/mrnabati/CenterFusion | 3 | 1 | 0 | 3 | 2 |
| TinyBenchmark dataset page | https://github.com/ucas-vg/TinyBenchmark/tree/master/dataset | 0 | 2 | 0 | 3 | 2 |
| Obstacle detection and classification fusing radar and vision (Bertozzi 2008) | https://doi.org/10.1109/IVS.2008.4621304 | 4 | 1 | 0 | 0 | 3 |
| Open-set-M2F (UNO + EAM code) | https://github.com/matejgrcic/Open-set-M2F | 0 | 3 | 0 | 4 | 3 |
| EAM | https://arxiv.org/abs/2301.03407 | 0 | 3 | 0 | 2 | 2 |
| DenseHybrid | https://arxiv.org/abs/2207.02606 | 0 | 3 | 0 | 1 | 2 |
| DenseHybrid code and weights | https://github.com/matejgrcic/DenseHybrid | 0 | 2 | 0 | 3 | 2 |

### Items read / carried over
Read this round: 25. Carried over: 45.

### New high-relevance (grade 4-5) items per question
a: 1, b: 0, c: 0, d: 1

### Direction coverage per question
a: 1.00, b: 1.00, c: 1.00, d: 1.00

### Confidence per question

- **a: 0.84.** Coverage 100%; added SMART2 requirement spec (2000 m, 0.5 m objects, +/-0.25 m range error, marine CHIRP radar), Rail Vision brochure ranges, field-validated metro camera+lidar deployment (Zhang 2023). Saturation: one new high item (SMART2 D1.2); reference checks on SMART, SMART2, Elta found no new radar-camera rail system; Bertozzi abstract unreadable; Sensors4Rail and Thales pages failed. Agreement: radar-first/EO-confirm (Elta patent, SMART2 D1.2, Alstom); ~1-2 km ranges (SMART2, Rail Vision, Elta); fusion fixing camera range error (Zhang 2023, SMART TRA 2018); infrastructure clutter (Palmer, Putri, Zhou). Uncertainty: no peer-reviewed km-range rail fusion evaluation; Sensors4Rail and Thales details unverified.
- **b: 0.84.** Coverage: two-stage/multitask practice, ego-path, class-agnostic cues (rail interruption now two sources), OOD code availability, small-object limits (Caltech far scale, SODA, TruckDrive), distance methods. Saturation: no new 4-5 items; core practice appears saturated. Agreement: ROI-then-detect (review, MTP-Rail, Zhang 2023); rail-interruption cue (SMART 2018, Ciric 2026); far-scale failure (Dollar 2012, TruckDrive); poor vision-only ranging (DisNet, Zhang 2023). Uncertainty: no peer-reviewed camera-only rail person detection beyond ~400-900 m in RGB; road OOD transfer unvalidated.
- **c: 0.80.** Coverage: feature/track classifiers, RCS fluctuation (Sandia Swerling-3), static-object and elevation limits (Zhou), overhead discrimination, existence tracking, human RCS. Saturation: no new 4-5 items; Zhou survey and Sandia fits add support. Agreement: static classification difficulty and bridge confusion (Zhou, KTH, Palmer, Diewald); Swerling 3 fluctuation (Sandia, GM patent); RCS level and fluctuation as features (Zhou citing Cai, Fujitsu patent, Scheiner). Uncertainty: rail range-only evidence mostly patents and automotive; Cai et al. not read; no human RCS at rail ranges.
- **d: 0.86.** Coverage: adds Open-set-M2F (UNO/EAM weights), Rail-DB, RAIL-BENCH, DB InfraGO set, SODA-D, TruckDrive, Pappaterra census. Saturation: one new high item; FRSign never verified. Agreement: dataset scarcity (Pappaterra, Ristic-Durrant review, arXiv 2604.14781); licences verified where marked. Uncertainty: licences unverified for SAHI, TinyPerson, CenterFusion, TruckDrive, SODA, DB InfraGO set; FRSign not opened; Rail-DB licence unchecked.

---

## Stop reason

Stopped at round cap (5) or exhausted directions; questions below 0.9: a, b, c, d.
