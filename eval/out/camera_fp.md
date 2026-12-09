# Camera perturbations that no radar track explains (frozen submission code)

Frames replayed: 778. Free corridor blobs grouped into earth-fixed events (gap <= 2 frames).

Events: 110; frames per event: 1: 67, 2-4: 30, 5-9: 4, >= 10: 9.

Events lasting >= 5 frames:

| first frame | last | frames | s (m) | range at first (m) | max height px | person frames | median lateral m | nearest label | would pass camera-only size/lateral rule |
|---|---|---|---|---|---|---|---|---|---|
| 493 | 498 | 5 | 1850 | 1058 | 32 | 0 | -1.14 | - | no |
| 501 | 526 | 24 | 1838 | 621 | 37 | 0 | -0.25 | - | no |
| 583 | 596 | 11 | 1342 | 404 | 46 | 0 | -0.99 | - | no |
| 605 | 622 | 14 | 1421 | 408 | 61 | 0 | -0.81 | - | no |
| 625 | 660 | 35 | 1311 | 340 | 81 | 0 | -1.01 | - | no |
| 661 | 673 | 11 | 1221 | 185 | 99 | 0 | -0.47 | tripod | no |
| 686 | 694 | 8 | 1409 | 305 | 71 | 0 | -0.75 | - | no |
| 695 | 707 | 10 | 1379 | 277 | 81 | 0 | +0.34 | - | no |
| 697 | 702 | 5 | 1229 | 146 | 110 | 0 | -0.76 | tripod | no |
| 723 | 736 | 11 | 1381 | 261 | 81 | 0 | -0.69 | - | no |
| 738 | 750 | 10 | 1184 | 62 | 220 | 0 | -1.19 | person_far | no |
| 740 | 749 | 8 | 1310 | 183 | 102 | 0 | -0.50 | - | no |
| 759 | 774 | 14 | 1183 | 54 | 239 | 0 | -1.14 | person_far | no |

Camera-only candidates inside the solution: 3; max hits in the last 12 frames per candidate: [9, 3, 1] (reporting needs 10). Rows reported from camera only: 0.

Radar objects: runs of consecutive frames at confidence >= 0.3, and the largest one-frame rise of confidence

| object | runs >= 0.3 (frames each) | largest one-frame rise | frames whose camera evidence was positive with no blob of a person class |
|---|---|---|---|
| r0 tripod | [7, 3, 123] | +0.106 | 33 |
| r1 person_far | [327] | +0.099 | 20 |
| r3 person_near | [352] | +0.067 | 37 |
| r2 turnout_2 (non-hazard) | [27] | +0.100 | 45 |
| r4 turnout_1 (non-hazard) | [] | +0.141 | 0 |

Confidence integrates evidence with forgetting (0.97 per frame) and a correlated-frame discount (kappa 0.15), so one frame with a blob moves the log-odds by at most 0.15 x 3 = 0.45.

## Reading (checked on frames: eval/out/camera_fp_events.png)

- **Momentary perturbations are not taken for objects.** 97 of the 110 unexplained camera events last 1-4 frames
  (<= 0.8 s); none produced a row. Per frame, camera evidence moves the log-odds by at most kappa x 3 = 0.45; the largest
  one-frame confidence rise of any radar object is +0.14, and no non-hazard crossed 0.3 because of a single frame
  (turnout_2's one run above 0.3 lasts 27 frames, 5.4 s: a persistent misassignment, not a blip).
- **Camera saw something, radar did not: no reported row.** The 13 events lasting >= 5 frames are trackside structures
  near the horizon (signal post and the 93/60 sign about 1 m left of the track, masts where the line curves), plus
  parts of the tripod and of the far person that the assignment left over. None is person-labelled, so none can
  become a camera-only object. They matter only if a radar track happens to sit at the same image row (the phantom
  scenario).
- **Near miss:** camera-only candidate c1 (frames 744-753) is the near person with the feet cut off by the image bottom:
  the bottom row implies ~27 m instead of ~15 m, so the radar track 11 m away did not explain it. It reached 9 of the
  10 hits needed. A blob touching the image bottom has no foot row and should not create a camera-only object (fix
  noted, not applied after the freeze).
