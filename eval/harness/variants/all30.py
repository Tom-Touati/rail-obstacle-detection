"""Night 2 (branch exp/all-objects): ALL objects on the track as ONE list of tracks in track coordinates (place on the line = odometer + range).
One track per thing; a row per confirmed track; the row's class, confidence and sources are read from the track's own evidence sums.

  sources of a track
    radar      a confirmed, still radar echo (the solution's own radar bookkeeping) -> a track of class 'object' with the radar-backed prior
    camera     candidates of every picture, each with its foot row and that row's uncertainty:
                 seg    pieces of the whole-frame segmenter that are not background and stand in our corridor (any label; 'person' pieces are marked)
                 far    person peaks of the zoomed far crop (the solution's second look at echoes 200-700 m ahead), every peak of every crop, one body per column
                 hole   rows where our own rail should be seen and is not (the solution's rail-hole layer, Kalman-tracked)
                 dino   confirmed regions of the DINOv3 strip detector (variants/dino16.py) with the k-NN 'a thing' share of their embedding
               A candidate is associated in METRES: its range from the foot row, sigma_z = sigma_rows x Z^2 / (f x h), sigma_rows^2 = horizon shake^2 +
               foot localisation^2 (+ the track's own place uncertainty). Nearest track in sigmas first, one candidate of a kind per track, one track per
               candidate, gate GATE sigmas. A candidate that no track takes opens a camera-only track (tentative until it is seen in HITS of WIN pictures
               and has kept its place while the train moved by its place tolerance: a thing fixed in the picture cannot do that).
  evidence (log-odds, one forgetting sum per question; nothing is clipped by a floor)
    object     base + cam.  base = radar term (grows with re-detections, decays when the radar stops listing the echo) or the camera-only prior.
               cam = forgetting sum of the per-picture terms of the kinds above, and of 'well seen and clear' (the place is inside the mask's reach,
               large enough in the picture, not hidden, the rail continuous there, and no candidate): bounded below by CAM_MIN, the log-odds a miss of the
               camera stage is worth (it misses things).  While the place cannot be seen (below the picture, hidden) the sum is held, not forgotten.
    person     forgetting sum: + a person-labelled piece or a far-crop person peak on the track, - a non-person piece; the class is earned and kept with hysteresis.
    infra      forgetting sum of infrastructure evidence at the place (the rail band wider than one track around the foot row; k-NN 'track furniture').
               A SEPARATE question: it is reported as scene context in the side data ('at_switch'); the class becomes 'infrastructure' (and the
               confidence is lowered by INFRA_PEN) only when it is strong AND the object evidence at the place is negative (the camera could see a
               thing there and saw none). An object on a switch stays an object.
  output     confidence = sigmoid of the smoothed log-odds (rises at most UP, falls at most DOWN per picture: no jumps); range = place - odometer, the place
             moves at most a step per picture when its source changes; class with hysteresis; sources 'radar', 'camera' or 'radar+camera' (only when the
             camera's positive evidence or its infrastructure verdict contributed); a track ends when its place is passed, or when its evidence is gone
             (the radar no longer lists it, the camera has nothing, the published confidence is under REPORT_MIN).  No fixed stale timeout.

Every number and what it was set on (R = reasoned, not fitted; X = from external data; C = the recording's own calibration; D = dino16.py's, set on external DEV):
  R_AT, R_STEP, R_CAP   -1.8, +0.15 per re-detection, -1.2  R: a confirmed echo is 'something reflects on our track', and on a railway that is far more often a switch, a bridge or a
                                                            crossing than an obstacle: p 0.14 at confirmation, 0.23 after 4 more reports, still above a place with no echo (0.12).
                                                            No radar data other than the ride exists, so nothing can be fitted (v30a / v30b: -0.6, 0.2, 0.0 = p 0.35 -> 0.5).
  R_STALE, R_GONE       0.01 per s, 0.05 per picture       R: listed but not measured (the solution's figure); no longer listed by the radar
  CAM_PRIOR             -2.0                                the solution's prior (p 0.12) for a place with no echo: a camera-only row needs camera evidence
  E_SEG, E_PERSON, E_FAR, E_HOLE, E_HOLE_T   0.5, 0.7, 0.5, 0.4, 0.2   R: per-picture terms, already discounted for correlated pictures (a detection is worth
                                                            ln(Pd / Pfa) of about 2 on external crops: far-crop table fpr 0.09; a third of it per picture)
  E_DINO                0.3 x dino16's fitted LLR (X, D)    the LLR is a logistic fit on external DEV regions (out/step16/llr_dino16_v3.json), +-2.5
  E_NEG, S_NEG          -0.12 per picture, 15 px per m      X: whole-frame pieces show standing persons in 84-99 % of pictures nearer than about 260 m and in 36-50 %
                                                            at 300-450 m (REPORT / TRANSFER.md); below 15 px per metre a clear look says nothing
  CAM_MIN, CAM_MAX      -1.0, +4.0                          X: the camera stage found 10 of 30 external objects: ln(0.67 / 0.95) = -0.35 per independent look; three looks
  FORGET, FORGET_I      0.97, 0.995 per picture             the solution's camera memory (6.6 s); infrastructure is fixed on the line (40 s)
  P_STEP, P_MIN_PX, P_ON, P_OFF   +1 / -0.5, 14 px, 4.0, 1.0   the solution's 14 px limit of the person label; earned in about 1 s of pictures (R), kept until 1.0
  I_WIDE, I_STEP, I_KNN, I_ON, I_OFF, I_CTX, INFRA_PEN   1.4 track widths (the solution's cue bin), 0.25, 0.5, 3.0, 1.5, 1.5, 1.5   R
  GATE, LOC_SEG, LOC_FAR, LOC_HOLE   2 sigmas; 1.0, 1.0, 4.0 rows (track.py's hole figure)   R / C;  horizon shake = the calibration's frame-to-frame SD (C)
  HITS, WIN, STAND, MOVE   6 of 8 pictures, 10 standing, 1 x tolerance    D (dino16.py's confirmation rule, set on external DEV)
  MIN_OPEN_PX           8 px                                 the harness's 'first sight' size: a smaller piece cannot open a track of its own
  UP, DOWN              0.6, 0.06 log-odds per picture       R: 0.5 -> 0.27 takes 3.4 s, a rise of 2 takes 0.8 s
  S_STEP                max(0.5 m, 2 % of the range) per picture   R
  REPORT_MIN, END_S     0.05, 3 s                            R: rows under 0.05 are not written (v30a / v30b: 0.10)
  CAP_CAM               0.85                                 R: a camera-only row never reaches the confidence radar + camera can
  own: K_OWN, HIST, MIN_N   3 sigmas; 1, 2 = no smoothing of residuals (v30b: order11.py's 15 / 5 pictures; a track's 'nearest body' flips between two bodies, so its median
                                                            mixed them; from v30c the pictures are joined in the evidence means instead); 3 sigmas: the cost decides, the gate bounds the search (R)
  OFF_M, FOOT_M, SIG_B, CB   1.5 m, 0.1 m, the calibration's horizon SD (C), 9 (= K_OWN^2)   R: unmeasured radar / camera offset and radar noise (a third of the 5 m match tolerance); where a foot stands against
                                                            the rail plane and where its mask ends (sleeper, ballast shoulder, shoe, shadow), as rows at the range; how far the
                                                            horizon model's error wanders over a stretch (ride: stretch medians +-4 rows; external: not measured)
  SURE, OPEN_LAT        0.8, 1.2 m                           R: the running offset b0 learns only from pictures whose assignment has this much of the probability; a camera-only track is
                                                            opened only for a piece clearly inside the gauge (its lateral place is as coarse as its range)
  still: STILL, BAD     0.35 m per m, 3 pictures             R: a piece 0.9 m above the ground drifts 0.66 m per metre travelled, a thing fixed in the picture 1.0, a walker 0.17
  prob (v30c): the sums of v30a / v30b saturate, so a body shared by four echoes ended as full evidence on each. Here every sum is a running mean:
    ALPHA               0.1 per picture (2 s)                 R: a class is earned by about 1 s of pictures that are certainly this track's
    D_*                 person piece 1.0, far-crop peak 0.8, other piece 0.8, steady hole 0.7 (0.35 before it is steady), DINO region = its LLR / 2.5, clear look -0.25   R
                        (camera evidence = CAM_MAX x the running mean, so the bounds CAM_MIN / CAM_MAX above are kept)
    pi                  probability that the body is this track's: the one-to-one assignments of every common row offset, weighted by exp(-cost / 2)
    PP_ON, PP_OFF       0.6, 0.3                              R: 'person' when the track owned SOME person body (summed over the picture's bodies) clearly more likely than not over the last 2 s; kept until 0.3
    S_FLAT              90 px per m                           X: external flat things (box, lying bicycle, ladder, lying person) are lastingly found from 46-70 m of our lens (RESULTS 16.6):
                        only a clear look at that size says that nothing lies on the place; 'infrastructure' needs such looks (running mean 0.5)
    split               the horizon shake is common to a picture's bodies, so it widens the prior of the common offset (SIG_B^2 + (1.25 shake / sqrt(n))^2), not each
                        pair's interval; a pair keeps its localisation (averaged over its pictures), the foot height FOOT_M and the offset OFF_M
    imap: I_CELL, I_WEDGE, I_GROW, I_MINPX, I_NEAR, I_BEYOND, I_SPAN   5 m, 1.35 track widths, 0.5 m, 6 px, 15 m, 60 m: variants/switch10.py's and forks.py's figures (set there on the
                        ride and RailGoerl24 DEV; NEAR / BEYOND are a turnout's length); 40 m: the middle of switch10's crop lengths (R)
  name (v30d): the name of a track with camera evidence of its own, agent D's 'either' rule (variants/dino18.two_step; set by D on external DEV, place left out)
    votes               dino.txt on the plain crop (mean of its last 6 scores), every TXT_EVERY = 3rd picture from TXT_MIN_S = 8 px per m (dinotxt17.py's): the class of the
                        one softmax over thing and background prompts if it is a thing; else, if the k-NN 'a thing' share of the track's DINOv3 regions is persistent
                        (Q_N = 5 pictures) and at least Q_ON = 0.9, the best thing prompt; else no vote. The k-NN never gates dino.txt (that lost ladder and gate).
    NAME_N              a name needs 4 of the last 6 votes (R); it is dropped when a full window has none. 'person' from dino.txt counts as the class (lying persons)
    NAVG                the store is asked with the mean of the track's last 5 region embeddings, weighted by size (D: thing-or-not AUC 0.920 -> 0.937); 1 = step 16
    k-NN infrastructure the store's not-a-thing classes other than clear track / ballast (switch points or blade, frog, check rail, point machine, crossing paving) with
                        half of the votes count as infrastructure evidence at the place (I_KNN) and are written to the side data (infra_kind), never to the class
  open2 (from v30d)     a DINO region within 3 sigmas of an echo's place is that echo's (2 sigmas for camera-only tracks); a piece opens a camera-only track only if
                        BOTH track axes (the segmenter view's centre line and the rail-hole layer's fitted axis) put it inside OPEN_LAT (bystanders on a parallel track)
  infra_pos (from v30d) two things are kept apart: an echo is EXPLAINED (confidence - INFRA_PEN, side data 'explained') by a switch seen on the line at its place plus clear
                        looks at flat-thing size; its CLASS becomes 'infrastructure' only when the k-NN named an infrastructure part there in at least 6 pictures
                        (I_KNN sum >= I_ON). v30c called every explained echo 'infrastructure' and so named a branch lying on a switch (eval30: 11 rows)
  merge (v30h): DUP_N   3 pictures                           R: a camera-only track within 2 sigmas of an echo's place (its own place uncertainty, the horizon SD at its range, OFF_M)
                        is merged into the echo's track unless both own different bodies in the picture; a hole within 3 sigmas of an echo is the echo's;
                        with hold, the person evidence of a track that had own evidence is also kept between bodies (A_HOLD)
  decide (v30j)         ownership is kept once decided: a track whose summed share of the picture's bodies has a running mean >= PP_ON (until < PP_OFF) is an owner;
                        a body that the picture gives mostly (>= 0.5) to owners gives nothing to the other tracks (the switch echo in front of two workers stops collecting)
  wide (v30o): WIDE_COLS  12 of the strip's 15 columns        agent D (external DEV, place-free): a strip region that is hot across the band at its foot rows is a ground change (paved
                        crossing: 93-96 % of its track-pictures; persons 1-4 %, bicycle / wheelchair 0 %, box 6 %, ladder 15 %, a gate across the track 100 %).
                        With no thing name on the track it gives no object evidence and the class is 'infrastructure' (side data: ground change); with a name it stays the thing
  v30o: moving          an echo that was a track and is still listed stays radar-backed when its ranges stop fitting a still thing (place = median of its last 3 measurements)
        OWN_KEEP 0.2    an owner keeps a body while the picture gives it at least this share (v30j: 0.5; the competing echo collected the body in stretches and was named 'person')
        K_HOLD 2        the kept evidence is forgotten over 2 pictures per picture of own evidence (plus ALPHA's 2 s; at most A_HOLD's 20 s): 12 pictures of a piece are
                        forgotten in 7 s, a person seen for 10 s in the far crop is kept for the 15 s until the near detectors take over (R; the two external cases)
        dbody           a strip region at the range (one patch row) and side of a body is that body's owner's (the walker's region went to the echo 50 m in front)
  echo_cap (v30t): CAP_SW 0.28   the MIDDLE form between the low radar-only prior and echo-first: an echo rises to 0.40 by itself EXCEPT where the infrastructure map on
                        the line shows a switch at its place (at_switch): there it is held at 0.28, just under the 0.30 alarm line, as 'object', until the track has camera
                        evidence of its own (WAS) or owns a body (owner). What it gives up: a thing lying or standing at a switch is alarmed only when the camera resolves
                        it (on the ride the two workers stand on a turnout: alarm from where their bodies are owned, about 480 m, instead of 3 s after the echo)
  look (v31): A_MIN 0.003  a miss counts against kept evidence only for a detector that is STILL LOOKING at the place: the far crop looks at echoes 200-700 m ahead, so a
                        thing it showed (a lying person at 290-200 m) is not forgotten when it comes nearer and the far crop stops looking (A_MIN: 5 min); the whole-frame
                        pieces, the holes and the strip regions look all the way, so their misses count (K_HOLD). eval30: the lying person sagged under the alarm at 176-76 m
  v32: LOOK_SHARE 0.3   a detector counts as one that 'gave the track its evidence' only with 30 % of its own-evidence pictures (v31a: any; one whole-frame piece
                        among twelve far-crop pictures made the lying person's evidence forgettable again)
       GC_VOTES 6       a band-wide ground change gives no object evidence at once, but is CALLED 'infrastructure' only after the namer has had 6 votes without a
                        thing name (v31a: one 'infrastructure' row on the gate before its name arrived)
  v33: OWN_KEEP2 0.5    ownership is REVISABLE: in a picture with two or more bodies an owner keeps its body only if that picture gives it at least half (their
                        gaps decide); with one body the kept owner still fills in (OWN_KEEP 0.2). The fog run of v31d: the first single body was owned by the echo in
                        front and never given back when the second body appeared
  v34: OWN_STRONG       the revisable rule of v33 applies to owners that became owners while only one body was in view; an owner that earned its ownership in
                        pictures with two or more bodies (same running mean >= PP_ON over those pictures) keeps its body at OWN_KEEP as before. v33 alone let the
                        switch-2 echo collect again on the clear ride (alarm-level pictures 134 -> 185)
  dfoot (v36)           'person': a camera-only track whose body is a person-labelled piece takes its place from the strip region's FOOT range when a region stands
                        there (agent D: the lower edge of the segmenter's person piece reads 4-7 % long). Measured here (eval30, no radar): walking persons in the
                        tolerance from 166 / 248 m for 69 / 121 pictures against 80 / 248 m for 19 / 50. For every body (dfoot=True, v35a) the wheelchair and the
                        upright bicycle got worse (43 -> 23 m, an id change), so it is limited to person pieces
  SIG_CAM (v36)         0.07 of the range, added to the stated sigma_m of a camera-only row (side data only). X: agent E measured a median error of 3.1 m against a
                        stated 1.4 m on the external camera-only rows (36 % within 2 sigma); agent D: a segmenter piece's lower edge reads 4-7 % long
  v37: name_keep        a thing name earned by a track is replaced by another only when the other leads the votes of the whole track (not only the last 6 votes)
       P_HLO 1.0, P_HHI 2.5 m   R (coordinator's bounds for a standing person): a segmenter person piece outside them at the track's range, with 2 sigma of the range,
                        gives object evidence but no 'person' (P_HHI 0 = off). Cut pieces and far-crop bodies are exempt
  p_res (v37p)          the PERSON class is held through pictures without a body (A_HOLD) only where the camera cannot resolve a thing; at S_NEG px/m and finer (the
                        existing level of a 'clear look', about 310 m and nearer) a person nobody sees loses the class at the normal rate (ALPHA). No new number.
                        Why: a gate and a switch lever were called 'person' by far-crop peaks at 200-300 m and kept the class for 60-100 pictures that showed no
                        person body at all. A lying person is not touched (its class is a NAME from dino.txt, not this evidence)
  SEG_EVERY (switch-span latency test)  1 = every picture; 2 = the whole-frame segmenter on every second picture, the masks reused in between
  swname (v38)          the class word of an ECHO at a switch: 'object at switch' while it has no camera evidence of its own and no name; 'switch' when the existing
                        clear-look rule has explained it (a switch seen at its place + clear looks at flat-thing size; its confidence falls by INFRA_PEN as before);
                        'person' / a thing name as before, also inside a span. At a switch = the infrastructure map's tag OR a span of variants/span38.SpanMap
                        (our rail band at least 10 % wider than the recording's own nominal, accumulated on the line) within I_NEAR / I_BEYOND of the echo.
                        The tag is kept once set. No confidence term. The published word never steps back in the order object -> object at switch -> final word (side data: cls_now). An echo outside any span: 'object' as before
  nmap (v39)            'name verify' (the user's idea, variants/nmap39.py): a thing name voted by dino.txt (not 'person') at NM_MIN_S = 20 px per m and larger counts
                        only if dino.txt's own patch map of that name has a region at the track's foot point with a plausible height and width in metres;
                        else the vote goes to the thing name whose map does agree there, if any; else 'strict': no vote (the row stays 'object'), 'swap': the
                        vote is kept. Off by default. The person class, ownership and the track count are not touched (offline tables: no separation)
  swword (v38f)         wording only: an echo whose word is 'object at switch' becomes 'switch (nothing seen)' once the camera had a close, clear look at its place and found
    SWW_R, SWW_N, SWW_K   nothing: reported range <= SWW_R (150 m) and, on SWW_K (4) of the last SWW_N (5) pictures, the existing clear look of step 6 (in view, no hit, s_px >= S_FLAT,
                        within the mask's reach, not occluded, gap < 0.3) as computed BEFORE sw_safe drops it, and no camera support (not 'was', sources not radar+camera).
                        GIVEN by the user (150 m, 4 of 5), not tuned. Kept once set. Order: object -> object at switch -> switch (nothing seen) -> final word. No confidence term
  onsw (v38f)           wording only: an echo whose word is 'object at switch' (or 'switch (nothing seen)') becomes 'object on switch' when the camera has object evidence at its
    ONSW_Q, _N, _K      place on ONSW_K (3) of the last ONSW_N (5) pictures (GIVEN by the user). ONSW_Q picks an EXISTING per-picture quantity of step 6: 'hit' any camera hit,
                        'mine' the track's own positive evidence (what feeds 'was'), 'dino' a strip region whose k-NN top class is a thing and whose LLR is above 0 (the
                        fit's own zero; not switch parts). Kept once set; wins over 'switch (nothing seen)'. No confidence term. oevlog: the three counts in the side data
  sw_safe (v38c)        an echo that the radar still lists and measures is never 'explained' by clear looks and not lowered by them: no INFRA_PEN, no clear-look term, never 'switch'. Why: the branch on the yard turnout of
                        recording 11 (no camera stage sees it) was explained away at 38-22 m. Cost: an empty switch echo keeps its level and the word 'object at switch' to the end
  span_shape (v38e)     the span's ends from the SHAPE of the width profile (per-cell medians; the jump where the tracks part, the taper to the blade tips; spans seen
                        only from far and long low spans are not reported): variants/span38.SpanMap.spans
  BACK_N (v38c)         25 pictures (5 s; R): the word may step back ONCE per track, from a final word to this picture's own lower class, after BACK_N pictures in a row
                        without the word's evidence at S_NEG px per m or finer (a lever named 'person' by far-crop peaks). 0 = never
  A_UP (v30l)           0.2 per picture (1 s)                R: the object evidence follows a higher score twice as fast as a lower one (rises quickly, falls slowly)
  hold (v30f): A_HOLD   0.01 per picture (20 s)               R: a track that had object evidence of its own (WAS) keeps it while the place is ahead: between detections its mean
                        falls with a 20 s time constant, and only a clear look at flat-thing size (S_FLAT) lowers it at the normal rate
  echo_first (v30g): the user's rule 'detect by an echo OR by a detector with good confidence': R_AT, R_STEP, R_CAP = -1.4, +0.25, -0.4 (p 0.20 at confirmation,
                        0.40 = above the 0.30 alarm line after 4 more reports, about 3 s); a clear look lowers an echo's track only at S_FLAT (where the camera
                        resolves flat things; X); the class 'infrastructure' and its penalty need positive infrastructure evidence on the line AND such looks
    WAS                 0.25                                  R: a track that ever had this much object evidence OF ITS OWN (running mean; a hole, a DINO region, or a body that is more likely its
                        than not) is never called 'infrastructure': an object on a switch stays an object. A share of a body that several echoes could own does not count
"""
import collections, json, math, os, sys, time

import numpy as np

DEF = dict(R_AT=-1.8, R_STEP=0.15, R_CAP=-1.2, R_STALE=0.01, R_GONE=0.05, CAM_PRIOR=-2.0, E_SEG=0.5, E_PERSON=0.7, E_FAR=0.5, E_HOLE=0.4, E_HOLE_T=0.2, E_DINO=0.3, E_NEG=-0.12, S_NEG=15.0,
           CAM_MIN=-1.0, CAM_MAX=4.0, FORGET=0.97, FORGET_I=0.995, P_STEP=1.0, P_NOT=-0.5, P_MIN_PX=14.0, P_ON=4.0, P_OFF=1.0, P_MAX=8.0, I_WIDE=1.4, I_STEP=0.25, I_KNN=0.5, I_ON=3.0, I_OFF=1.5, I_CTX=1.5,
           I_MAX=6.0, I_CAM=-0.5, INFRA_PEN=0.7, GATE=2.0, LOC_SEG=1.0, LOC_FAR=1.0, LOC_HOLE=4.0, HITS=6, WIN=8, STAND=10, MOVE=1.0, MIN_OPEN_PX=8.0, MAX_H_M=4.5, UP=0.6, DOWN=0.06, S_STEP_M=0.5, S_STEP_R=0.02,
           REPORT_MIN=0.05, END_S=3.0, CAP_CAM=0.85, LIST_MS=2500, POS_SRC=0.5, dino=True, dino_spec=None, mdsw=False, mdsw_lag=False, par_strip=False, swword=False, foot=False, FOOT_W=0.5, FOOT_SMAX=25.0, FOOT_PX=2.0, FOOT_MIN=5.0, swword_foot=False, FOOT_HITONLY=False, FOOT_PI=True, stab=False, STAB_N=10.0, STAB_BAND=0.05, SWW_R=150.0, SWW_N=5, SWW_K=4, onsw=False, ONSW_Q='dino', ONSW_N=5, ONSW_K=3, oevlog=False, dino_table='out/step16/llr_dino16_v3.json', dino_store='out/step16/store_v3.npz', DINO_SIG=0.075, DINO_MIN_M=3.0,
           far=True, FAR_T=None, FAR_Z=0.0, holes=True, seg=True, own=True, K_OWN=3.0, HIST=1, MIN_N=2, OFF_M=1.5, FOOT_M=0.1, split=True, SURE=0.8, OPEN_LAT=1.2, SIG_B=0.0, CB=9.0, still=True, STILL=0.35, BAD=3, prob=True, ALPHA=0.1, D_FAR=0.8, D_SEG=0.8, D_HOLE=0.7, D_HOLE_T=0.35, D_NEG=0.25, PP_ON=0.6, PP_OFF=0.3, PP_SRC=0.1, S_FLAT=90.0, WAS=0.25, WAS_OWN=True, NEAR_M=40.0, hold=False, A_HOLD=0.01, echo_first=False, open2=True, infra_pos=True, merge=False, DUP_N=3, decide=False, OWN_KEEP=0.5, OWN_KEEP2=0.0, OWN_STRONG=False, A_UP=0.0, wide=False, WIDE_COLS=12, moving=False, K_HOLD=0.0, dbody=False, did_fix=False, echo_cap=False, CAP_SW=0.28, dfoot=False, SIG_CAM=0.0, name_keep=False, P_HLO=1.0, P_HHI=0.0, p_res=False, look=False, A_MIN=0.003, LOOK_SHARE=0.0, GC_VOTES=0, imap=True, I_CELL=5.0, I_NEAR=15.0, I_BEYOND=60.0, I_WEDGE=1.35, I_GROW=0.5, I_SPAN=40.0, I_MINPX=6.0, swname=False, sw_safe=False, BACK_N=0, span_shape=False, name=False, txt=False, NAVG=1, Q_N=5, Q_ON=0.9, Q_OFF=0.5, SG_ON=0.5, SG_OFF=0.2, KNN_NAME=0.6, TXT_MIN_S=8.0, TXT_EVERY=3, NAME_N=4, nmap=None, NM_MIN_S=20.0, SEG_EVERY=1, EDGE_PX=0.0, foot_route=False, sw2=False, SW2_N=5, SW2_K=3, SW2_FAR=0.025, hconf=False, HC_FAR=0.025, HC_ZMIN=200.0, hole_rails=False, RAIL_HALF_M=0.7535, span_edge=False, FOOT_P=1.0)
sg = lambda x: 1.0 / (1.0 + math.exp(-x))
lg = lambda p: math.log(max(p, 1e-4) / max(1 - p, 1e-4))


class Tr:
    def __init__(self, i, s, var, k, odo):
        self.id, self.s, self.var, self.k0, self.odo0 = i, s, var, k, odo
        self.tid = None; self.rad = None; self.R = None                                    # radar echo bound to this track; its term
        self.cam = 0.0; self.pos = 0.0; self.pl = 0.0; self.il = 0.0                       # object evidence, its positive part (for 'sources'), person evidence, infrastructure evidence
        self.cls = 'object'; self.person = False; self.infra = False
        self.hits = collections.deque(maxlen=64); self.conf = False; self.last = k; self.lat = None; self.did = None; self.res = collections.deque(maxlen=64)
        self.nmv = []; self.Lp = None; self.sp = None; self.low = 0; self.seen = {}; self.names = {}; self.knn = None; self.ms = []; self.bad = 0; self.cl = 0.0; self.was = False; self.own = 0.0; self.expl = False; self.dup = 0; self.pim = 0.0; self.owner = False; self.pim2 = 0.0; self.strong = False; self.mute = False; self.srcs = set(); self.nsrc = {}; self.wd = 0.0; self.gc = False; self.nown = 0; self.ik = 0.0; self.q = None; self.qn = 0; self.sg = 0.0; self.thing = False; self.atsw = False; self.swc = None; self.rk = 0; self.pcls = 'object'; self.lown = 0; self.nback = 0; self.name = None; self.nh = collections.deque(maxlen=6); self.nall = collections.Counter(); self.tx = collections.deque(maxlen=6); self.nk = 0; self.mine = -1; self.clr = collections.deque(maxlen=16); self.swn = False; self.oev = collections.deque(maxlen=16); self.onw = False; self.fw = collections.deque(maxlen=16); self.fbw = 0.0; self.fswn = False; self.fq = collections.deque(maxlen=16)


def seg_bodies(view, P, c_):
    """the whole-frame segmenter's pieces in our corridor that are not background; a piece that holds person pieces is given by those"""
    comps = view._components(); par = {c['k'] for c in comps if c['kind'] == 'person'}; out = []
    for c in comps:
        if c['kind'] == 'thing' and (c['k'] in par or c['person_frac'] >= 0.5): continue
        if c['h'] * c['Z'] / P.F_PX > c_['MAX_H_M']: continue
        out.append(dict(u=float(c['u']), v=float(c['v']), top=float(c['top']), h=float(c['h']), w=float(c['w']), Z=float(c['Z']), lat=float(c['lat']), person=c['kind'] == 'person', src='seg', cut=bool(c['v'] >= view.H - 2), sig=c_['LOC_SEG'], on=bool(view.centre_at(c['v'])[1])))
    out.sort(key=lambda b: -b['v']); keep = []
    for b in out:                                                                           # pieces of one body above each other (legs / vest) are one body
        m = next((k for k in keep if min(k['u'] + k['w'] / 2, b['u'] + b['w'] / 2) - max(k['u'] - k['w'] / 2, b['u'] - b['w'] / 2) >= 0.5 * min(k['w'], b['w']) and b['v'] >= k['top'] - 0.3 * k['h'] - 2), None)
        if m is None: keep.append(b)
        else: m['top'] = min(m['top'], b['top']); m['h'] = m['v'] - m['top'] + 1; m['person'] = m['person'] or b['person']
    return keep


def far_bodies(far, view, objs, P, c_, sh):
    """every person peak of every far crop of this picture (as variants/order11.py finds them), one body per column"""
    import crop25 as C
    if far is None or not getattr(far, 'past', None): return []
    T = far.T['stack' if C.STACK else 'single']; rec = far.past[-1]; ob = {o['tid']: o for o in objs}; peaks = []; hps = []
    for tid, (f, m) in rec['maps'].items():
        if m is None or tid not in ob: continue
        Z = ob[tid]['z_cam']; hp = C.HK / Z; hps.append(hp); b = C.boxmean(m, hp).copy(); tu = C.P.CORRIDOR_HALF_M * C.P.F_PX / Z; x = np.arange(C.N)
        b[:, np.abs(x - C.FX) > tu + 1] = 0; b[np.abs(np.arange(C.N) - C.FY) > c_['GATE'] * (sh ** 2 + c_['LOC_FAR'] ** 2) ** 0.5 + 2] = 0; top = None
        if os.environ.get('A30_FARLOG'):
            with open(os.environ['A30_FARLOG'], 'a', encoding='utf-8') as fh: fh.write(json.dumps(dict(tid=tid, z=round(Z, 1), s=float(b.max()))) + '\n')
        thr = c_['FAR_T'] if c_['FAR_T'] and Z >= c_['FAR_Z'] else T['threshold']          # the external level where it was measured (beyond FAR_Z); nearer the solution's level
        for _ in range(3):
            y_, x_ = np.unravel_index(int(np.argmax(b)), b.shape); s = float(b[y_, x_])
            if s <= thr or (top is not None and s < 0.3 * top): break
            top = s if top is None else top; peaks.append((f[0] + x_ - C.FX, f[1] + y_ - C.FY, s, hp)); b[:, max(0, int(x_ - 0.5 * hp) - 1):int(x_ + 0.5 * hp) + 2] = 0
    out = []
    if peaks:
        w = 0.35 * float(np.mean(hps))
        for u, v, s, hp in sorted(peaks, key=lambda p: -p[2]):
            c = next((c for c in out if abs(c['u'] - u) < max(w, 2.0)), None)
            if c is None: out.append(dict(u=float(u), vs=[v], s=s, hp=hp))
            else: c['vs'].append(v)
    res = []
    for c in out:
        v = float(np.median(c['vs'])); Z = view.range_of_row(v)
        if not np.isfinite(Z): continue
        uc, _ = view.centre_at(v); res.append(dict(u=c['u'], v=v, top=v - c['hp'], h=c['hp'], w=0.35 * c['hp'], Z=float(Z), lat=float((c['u'] - uc) * Z / P.F_PX), person=True, src='far', cut=False, sig=c_['LOC_FAR'], score=c['s']))
    return res


class Store30:
    """k-NN store of DINOv3 region embeddings (external DEV recordings only): step 16's file (X, y, src; classes dino16.KCLS) or agent D's (classes, n_things,
    place). k nearest by cosine, similarity-weighted votes -> (class, its share, share of ANY thing class, is the class a thing, best not-a-thing class).
    In a run the entries of the played recording are left out, and with D's file every entry of the same PLACE (recordings of one turnout / one crossing)."""
    NOT_INFRA = ('clear track', 'ballast or vegetation')

    def __init__(self, path, leave=None, k=10):
        from variants import dino16 as D
        z = np.load(path, allow_pickle=True); src = np.array([str(q) for q in z['src']]); keep = src != leave
        if 'place' in z.files and leave is not None and (src == leave).any():
            pl = np.array([str(q) for q in z['place']]); keep &= ~np.isin(pl, np.unique(pl[src == leave]))
        self.X = z['X'].astype(np.float32)[keep]; self.y = z['y'][keep]; self.k = k
        self.classes = [str(q) for q in z['classes']] if 'classes' in z.files else list(D.KCLS); self.nt = int(z['n_things']) if 'n_things' in z.files else len(D.KCLS) - 2

    def __call__(self, v):
        v = v / max(float(np.linalg.norm(v)), 1e-9); c = self.X @ v; o = np.argsort(-c)[:self.k]; w = np.zeros(len(self.classes)); np.add.at(w, self.y[o], np.maximum(c[o], 0)); kk = int(w.argmax()); t = max(float(w.sum()), 1e-9)
        return self.classes[kk], float(w[kk] / t), float(w[:self.nt].sum() / t), kk < self.nt, self.classes[self.nt + int(w[self.nt:].argmax())]


class Layer:
    def __init__(self, V, c_, pk):
        self.V, self.c, self.pk = V, c_, pk; self.T = []; self.by = {}; self.nid = 0; self.rn = {}; self.k = -1; self.det = None; self.uc = None; self.ctx = []; self.b0 = 0.0; self.dev = collections.deque(maxlen=50); self.ms = {}; self.IW = {}; self.near_echo = set(); self.echo_j = set(); self.txt = getattr(V, '_txt', None); self.nmap = None; self.nm = collections.Counter(); self.span = None
        if c_['dino']:
            from variants import dino16 as D
            P = V.P; self.D = D; g_ = dict(V_H=P.V_H, U_VP=P.U_VP, F_PX=P.F_PX, F_FOOT=P.F_FOOT); self.dmem = {}
            if c_['dino_spec']:
                from variants import dino18
                self.det = dino18.Multi(g_, c_['dino_spec'])                              # agent D's strides (variants/dino18.py): step 16's term + the before-only term
            else: self.det = D.Detector(g_)
            self.store = Store30(c_['_store'], leave=getattr(V, '_pksrc', None)) if c_.get('_store') else None
        if c_.get('mdsw'):                                                                   # v42: the switch scorer is loaded and warmed up here, not in a picture
            from variants import mdsw
            self._mds = mdsw.Scorer(); self._mds.warm(self.det.zc, V.P.F_FOOT / V.P.F_PX) if self.det is not None else None

    def prestrip(self, img):
        """par_strip: the strip and its DINOv3 features of this picture in a worker thread and CUDA stream (axis = the previous picture's)"""
        import torch
        if getattr(self, '_pool', None) is None:
            import concurrent.futures as cf
            self._pool = cf.ThreadPoolExecutor(1); self._sst = torch.cuda.Stream() if torch.cuda.is_available() else None
        uc, D, g, geo, dn, st_ = self.uc, self.D, self.det.g, (self.det.v, self.det.s, self.det.nr), self.V._dn, self._sst
        if st_ is not None: st_.wait_stream(torch.cuda.current_stream())

        def run():
            x = D.strip(img, uc, g, geo)
            if st_ is None: A = dn(x)
            else:
                with torch.cuda.stream(st_): A = dn(x)
                st_.synchronize()
            return uc, x, A, dn.F
        return self._pool.submit(run)

    def foot_sig(self, z):
        """foot (v38g): range sigma of a foot row: FOOT_PX rows of foot-row error at Z = F / (v - v_h) give dZ = Z^2 / F * FOOT_PX, floored at the 5 m scoring gate"""
        F = getattr(self.V.P, 'F_TIMES_H', None) or self.V.P.F_FOOT
        return max(self.c['FOOT_MIN'], z * z / F * self.c['FOOT_PX'])

    def foot_w(self, zf, z):
        s_ = self.foot_sig(max(z, 1.0)); return math.exp(-0.5 * ((zf - z) / s_) ** 2)

    def new(self, s, var, odo, tid=None):
        """a track's id says what first saw it: r<echo id> (a re-used echo id gets a letter) or c<number>; it never changes afterwards"""
        if tid is None: self.nid += 1; i = f'c{self.nid}'
        else: n = self.rn.get(tid, 0); self.rn[tid] = n + 1; i = f'r{tid}' + ('' if n == 0 else chr(ord('a') + n))
        t = Tr(i, s, var, self.k, odo); self.T.append(t); return t

    def mdsw_on(self, T, odo):
        """v42: 'object on switch' when the mean of the in-rails masked-DINOv3 scores of pictures k, k-2, k-4 (those scored) reaches the artefact's
        threshold (variants/mdsw.py). Scored only here, i.e. only for an echo at a switch, on this picture's strip (the strip detector's features)"""
        t0 = time.perf_counter(); k = self.k
        if getattr(self, '_mds', None) is None:
            from variants import mdsw
            self._mds = mdsw.Scorer()
        d = T.__dict__.setdefault('mds', {})
        if self.c.get('mdsw_lag'):                                                           # one picture behind: collect the earlier pictures' scores, start this one's
            q = T.__dict__.setdefault('mdq', {})
            for kk in sorted(q):
                if kk < k:
                    s_ = q.pop(kk).result()
                    if s_ is not None: d[kk] = s_
                    if os.environ.get('MDSW_LOG'):
                        with open(os.environ['MDSW_LOG'], 'a', encoding='utf-8') as fh: fh.write(json.dumps(dict(pk=self.pk.get('name'), k=kk, id=T.id, s=s_, lag=1)) + '\n')
            if getattr(self, '_stk', None) == k and k not in d and k not in q:
                q[k] = self._mds.submit(getattr(self.V._dn, 'F', None), self.det.zc, T.s - odo, self.V.P.F_FOOT / self.V.P.F_PX)
            j = max(d) if d else None; v = [d[x] for x in (j, j - 2, j - 4) if x in d] if j is not None else []
            self.ms['mdsw'] = self.ms.get('mdsw', 0.0) + 1e3 * (time.perf_counter() - t0)
            return len(v) == 3 and float(np.mean(v)) >= self._mds.thr
        if getattr(self, '_stk', None) == k and k not in d:
            F = getattr(self.V._dn, 'F', None)
            if F is None and getattr(self, '_st', None) is not None: F = self._mds.feats(self._st)
            s_ = self._mds.score(F, self.det.zc, T.s - odo, self.V.P.F_FOOT / self.V.P.F_PX)
            if s_ is not None: d[k] = s_
            if os.environ.get('MDSW_LOG'):
                with open(os.environ['MDSW_LOG'], 'a', encoding='utf-8') as fh: fh.write(json.dumps(dict(pk=self.pk.get('name'), k=k, id=T.id, z=round(float(T.s - odo), 1), s=s_)) + '\n')
        v = [d[j] for j in (k, k - 2, k - 4) if j in d]; self.ms['mdsw'] = self.ms.get('mdsw', 0.0) + 1e3 * (time.perf_counter() - t0)
        return len(v) == 3 and float(np.mean(v)) >= self._mds.thr                        # the rule is the mean over pictures k, k-2, k-4: decided only once all three are scored

    # ------------------------------------------------------------------ candidates of this picture
    def dino(self, f, view, odo_exp):
        D, c = self.D, self.c; uc = self.uc; m = f.get('rail'); img = f.get('image')
        if m is not None:
            x = D.centre(m >= 128, self.det.g); self.uc = x if x is not None else uc           # this picture's axis is for the NEXT picture
        if uc is None or img is None or img.shape[0] < 100: return []
        pre = self.__dict__.pop('_pre', None); pre = pre.result() if pre is not None else None
        if pre is not None and pre[0] is uc: self._st, A = pre[1], pre[2]; self.V._dn.F = pre[3]          # par_strip: computed while the base pipeline ran
        else: self._st = D.strip(img, uc, self.det.g, (self.det.v, self.det.s, self.det.nr)); A = self.V._dn(self._st)
        self._stk = self.k; out = []
        for t in self.det.step(A, odo_exp):
            mem = self.dmem.setdefault(t['id'], dict(q=[], k=None, ev=[]))
            if self.store is not None and t['reg'] is not None and self.V._dn.F is not None:
                cl = t['reg']['cells']; mem['ev'] = (mem['ev'] + [(self.V._dn.F[cl[:, 0], cl[:, 1]].mean(0).cpu().numpy(), t['s'])])[-c['NAVG']:]      # the mean of the track's last NAVG regions, weighted by size (agent D, RESULTS 18.3)
                kc, sh, q, thing, ik = self.store(sum(e_ * s_ for e_, s_ in mem['ev'])); mem['q'].append(q); mem['k'] = (kc, sh, thing, ik)
            q = float(np.mean(mem['q'])) if mem['q'] else (0.5 if self.store is not None else None)
            out.append(dict(id=t['id'], z=t['z'], lat=t['lat'], hit=t['reg'] is not None, llr=D.llr(self.V._dT, t['zs'], t['n'], q), q=q, knn=mem['k'], n=t['n'], w_m=t['w_m'], h_m=t['h_m'],
                            wide=t['reg'] is not None and len({int(j_) for i_, j_ in t['reg']['cells'] if i_ >= t['reg']['i1'] - 2}) >= c['WIDE_COLS']))      # agent D's place-free flag: hot across the band at its foot rows
        return out

    # ------------------------------------------------------------------ one picture
    def step(self, f, dbg, view):
        V, c = self.V, self.c; P = V.P; p = V.p; self.k += 1; k = self.k; self.ctx = []; self.ms = {}
        if dbg is None or not p.ego.ready(): return []
        t = int(f['time_ms']); odo = dbg['odo']; odo_exp = p.ego.odo_at(t - P.FRAME_LATENCY_MS); sh = float(P.HORIZON_SD_PX); FF = P.F_FOOT
        # 1 radar echoes -> tracks
        objs = []
        for o in dbg['objects']:
            tid = int(o['id'][1:]); rt = p.radar.tracks.get(tid); listed = rt is not None and rt.last_report_ms is not None and t - rt.last_report_ms <= c['LIST_MS']
            objs.append(dict(tid=tid, z_cam=o['s_obj'] - odo_exp, confirmed=o['confirmed'])); T = self.by.get(tid)
            if T is not None and abs(T.rad['s'] - o['s_obj']) > 30.0 and not listed: continue
            if T is None:
                if not (o['confirmed'] and listed) or o['s_obj'] - odo <= 0: continue
                near = [x for x in self.T if x.tid is None and abs(x.s - o['s_obj']) <= c['GATE'] * max(3.0, x.var ** 0.5)]      # a camera-only track at this place takes the echo and keeps its id
                T = min(near, key=lambda x: abs(x.s - o['s_obj'])) if near else self.new(o['s_obj'], 0.1, odo, tid); T.tid = tid; self.by[tid] = T; T.conf = True
            ok = o['confirmed']; s_ = o['s_obj']
            if c['moving'] and not ok and listed and o['n'] >= P.CONFIRM_N and rt.meas:        # once a track, an echo that the radar still lists stays one although its ranges no longer fit a still thing
                ok = True; mm = rt.meas[-4:]; s_ = float(np.median([m_[3] for m_ in mm[-3:]]))   # (it moves, or its ranges are noisy): its place then follows the newest measurements
                if c['did_fix'] and len(mm) >= 3 and mm[-1][0] > mm[0][0]:                        # a line through the last four, read at this picture's time (the median of three lags a moving thing by one report)
                    a1, a0 = np.polyfit([(m_[0] - mm[-1][0]) / 1000.0 for m_ in mm], [m_[3] for m_ in mm], 1); s_ = float(a0 + a1 * min(2.0, max(0.0, (t - mm[-1][0]) / 1000.0)))
            T.rad = dict(s=s_, n=o['n'], stale=o['stale_s'], listed=listed, ok=ok)
        for T in self.T:
            if T.tid is None: continue
            r = T.rad
            if r['listed'] and r['ok']: T.R = min(c['R_CAP'], c['R_AT'] + c['R_STEP'] * (r['n'] - P.CONFIRM_N)) - c['R_STALE'] * r['stale']; T.s = r['s']; T.var = 0.1
            else: T.R = max(c['CAM_PRIOR'], (T.R if T.R is not None else c['R_AT']) - c['R_GONE'])
        if view is None: return self.publish(odo, None, {})
        # 2 camera candidates
        bod = seg_bodies(view, P, c) if c['seg'] else []
        fb_ = far_bodies(getattr(p, 'far', None), view, objs, P, c, sh) if c['far'] else []
        if c['hconf']: bod += self.human_bodies(view, P, fb_, getattr(p, 'far', None), bod)       # v41j r2: RailSem19 'human' pieces confirmed by the far crop's Mapillary person map
        if c['far']:
            for b in fb_:
                m = next((x for x in bod if x['person'] and abs(x['u'] - b['u']) < 0.35 * max(x['h'], b['h']) and min(x['v'], b['v']) - max(x['top'], b['top']) > 0.5 * min(x['h'], b['h'])), None)
                if m is None: bod.append(b)
                else: m['far'] = True
        holes = [b for b in getattr(p.blob, 'blobs', [])] if (c['holes'] and getattr(p, 'blob', None) is not None) else []
        for h in holes:
            h['_v'] = view.v_h + FF / max(h['z_foot'], 1.0); h['_on'] = next((b for b in bod if p.blob.on_body(h, b)), None)
            if h['_on'] is not None: h['_on']['hole'] = h
        cand = [dict(kind='body', v=b['v'], sig=b['sig'], lat=b['lat'], cut=b['cut'], x=b) for b in bod] + [dict(kind='hole', v=h['_v'], sig=c['LOC_HOLE'], lat=h['lat'], cut=bool(h.get('foot_cut')), x=h) for h in holes if h['_on'] is None]
        # 3 association in metres (written in rows: sigma_z = sigma_rows Z^2 / (f h))
        vis = []
        for T in self.T:
            z = T.s - odo_exp
            if z <= 1.0: continue
            vis.append((T, view.row_of(z), (T.var ** 0.5) * FF / (z * z), z))
        def isp(x, T, z):                                                                  # does this body count as a PERSON for the track at range z?
            if not x['person']: return False
            if x['src'] == 'far' or x.get('far'): return True                              # (a far-crop body has no measured height)
            if x['h'] < c['P_MIN_PX']: return False
            if c['P_HHI'] and not x['cut']:                                                 # P_HLO / P_HHI: a segmenter person piece whose height at the track's range (+- 2 sigma) is under P_HLO or over
                sg = 2.0 * T.var ** 0.5                                                     # P_HHI metres is not a standing person: it stays object evidence, but gives no 'person'
                if x['h'] * (z + sg) / self.V.P.F_PX < c['P_HLO'] or x['h'] * max(z - sg, 1.0) / self.V.P.F_PX > c['P_HHI']: return False
            return True
        t_ = time.perf_counter(); got, ui, beta, PI = self.associate(cand, vis, view, sh); self.ms['a30_assign'] = 1e3 * (time.perf_counter() - t_)
        if os.environ.get('A30_LOG'):
            with open(os.environ['A30_LOG'], 'a', encoding='utf-8') as fh: fh.write(json.dumps(dict(pk=self.pk.get('name'), k=k, odo=round(odo_exp, 2), vh=round(float(view.v_h), 2), hw=view.horizon_from_width(), pitch=p.ego.pitch_at(t - P.FRAME_LATENCY_MS), tr=[[T.id, T.tid, round(float(r), 2), round(float(z), 1)] for T, r, sr, z in vis],
                                                                                                  bod=[[round(b['v'], 2), b['src'], int(b['person']), round(b['h'], 1), round(b['u'], 1), int(bool(b.get('far'))), round(b['w'], 1), next((vis[j][0].id for (j, kd), a in got.items() if a['x'] is b), None)] for b in bod], beta=beta, b0=round(self.b0, 2), sh=round(getattr(self, 'sh', sh), 2), hol=[[round(h['_v'], 2), int(bool(h.get('steady')))] for h in holes])) + '\n')
        frame = {}                                                                         # track id -> what the camera has on it in this picture
        for (j, kind), a in got.items():
            T = vis[j][0]; d = frame.setdefault(T.id, {}); d[kind] = a['x']
            if kind == 'body' and a['x'].get('hole') is not None: d['hole'] = a['x']['hole']
        kpic = len({i for (i, jj) in PI})
        if c['prob'] and c['decide']:                                                      # ownership, once decided, is kept: a track whose share of the bodies has been clearly more likely than not
            for j, (T, r, sr, z) in enumerate(vis):                                        # (running mean >= PP_ON, until it falls under PP_OFF) is an owner; a body that the picture gives mostly to owners
                tot = min(1.0, sum(pp for (i, jj), pp in PI.items() if jj == j))               # is taken from the other tracks, and their share goes to the owners
                if any(jj == j for (i, jj) in PI): T.pim += c['ALPHA'] * (tot - T.pim)
                T.owner = T.pim >= c['PP_ON'] or (T.owner and T.pim >= c['PP_OFF'])
                if kpic >= 2 and any(jj == j for (i, jj) in PI): T.pim2 += c['ALPHA'] * (tot - T.pim2)      # the same mean over pictures with two or more bodies only (their gaps anchor the assignment)
                T.strong = T.owner and (T.strong or T.pim2 >= c['PP_ON'])                   # an owner that earned its ownership in such pictures
            keep_ = c['OWN_KEEP'] if len({i for (i, jj) in PI}) <= 1 or not c['OWN_KEEP2'] else c['OWN_KEEP2']      # kept ownership fills in when the picture cannot decide (one body); with two or more bodies their gaps decide
            claim = {}                                                                     # an owner claims ONE body: its most probable one, if the picture still gives it a share of at least OWN_KEEP
            for j, (T, r, sr, z) in enumerate(vis):
                if not T.owner: continue
                q = max(((pp, i) for (i, jj), pp in PI.items() if jj == j), default=None)
                if q is not None and q[0] >= (c['OWN_KEEP'] if (T.strong and c['OWN_STRONG']) else keep_): claim.setdefault(q[1], set()).add(j)
            for i, js in claim.items():                                                    # a claimed body gives nothing to the other tracks; their share goes to its claimer(s)
                mine_ = sum(pp for (ii, jj), pp in PI.items() if ii == i and jj in js); rest = sum(pp for (ii, jj), pp in PI.items() if ii == i and jj not in js)
                if mine_ > 0 and rest > 0:
                    for key in [key for key in PI if key[0] == i]: PI[key] = PI[key] * (mine_ + rest) / mine_ if key[1] in js else 0.0
        FW = {}                                                                            # foot (v38g): weight of body i for echo track j = exp(-0.5 ((Z_foot - z) / sigma(z))^2), only for the echo it fits best (0 for the others)
        if c['foot']:
            FWALL = {}
            for i, a in enumerate(cand):
                if a['kind'] != 'body' or a['cut']: continue
                zf = FF / max(a['v'] - beta - view.v_h, 0.5)
                for j, (T, r, sr, z) in enumerate(vis):
                    if T.tid is not None: FWALL[(i, j)] = (self.foot_w(zf, z), zf)
            for i in {i for (i, j) in FWALL}:
                js = [(FWALL[(i, j)][0], j) for (ii, j) in FWALL if ii == i]; jb = max(js)[1]
                fp_ = c['FOOT_P']; sw_ = sum(w_ ** fp_ for w_, j in js)                  # foot='soft' (v38h): the body is shared among the echoes in proportion to w (w_j / sum w), not winner-takes-all; FOOT_P (v41j round 2b, given by the user): w^p / sum w^p
                for w_, j in js: FW[(i, j)] = ((w_ ** fp_ / sw_ if sw_ > 1e-12 else 1.0 / len(js)) if c['foot'] == 'soft' else (w_ if j == jb else 0.0), FWALL[(i, j)][1], w_)
        self.fwmap = FW
        if c['prob']:                                                                      # every track gets its most probable body with that probability; a body probably nobody's may open a track
            for j, (T, r, sr, z) in enumerate(vis):
                q = max(((pp, i) for (i, jj), pp in PI.items() if jj == j), default=None); d = frame.setdefault(T.id, {})
                if q is not None and q[0] >= 0.05:                                          # the track owns SOME body with the summed probability (which one may still be open)
                    fw_ = (lambda i: FW[(i, j)][0] if (i, j) in FW else 1.0) if (c['foot'] and T.tid is not None) else (lambda i: 1.0)      # foot (v38g): an echo's body shares are weighted by the foot match
                    d['body'] = cand[q[1]]['x']; d['pi'] = q[0] * fw_(q[1]) if (c['FOOT_PI'] or fw_(q[1]) < c['FOOT_W']) else q[0]; own = [(pp * fw_(i), cand[i]['x']) for (i, jj), pp in PI.items() if jj == j]
                    d['dp'] = min(1.0, sum(pp * (1.0 if x['person'] and x['src'] == 'seg' else c['D_FAR'] if x['src'] == 'far' else c['D_SEG']) for pp, x in own))
                    own_pp = [(pp, cand[i]['x']) for (i, jj), pp in PI.items() if jj == j] if c['foot'] == 'soft' else own      # soft: the person-naming evidence stays unweighted
                    d['pp'] = min(1.0, sum(pp for pp, x in own_pp if isp(x, T, z))) - 0.5 * min(1.0, sum(pp for pp, x in own_pp if not x['person']))
                    if c['foot'] and T.tid is not None: d['fbw'] = max((fw_(i) for (i, jj), pp in PI.items() if jj == j and pp >= 0.05), default=0.0)
                    if c['sw2'] and T.tid is not None: d['fq'] = max((FW[(i, j)][2] for (i, jj), pp in PI.items() if jj == j and pp >= 0.05 and (i, j) in FW and (cand[i]['x']['src'] != 'far' or cand[i]['x'].get('score', 0.0) >= c['SW2_FAR'])), default=0.0)      # v41j: raw foot weight of a body above its detector's external level
                    if d['body'].get('hole') is not None: d['hole'] = d['body']['hole']
                elif not (d.get('body') is not None and d['body']['cut']): d.pop('body', None)
            for i, a in enumerate(cand):                                                    # a body may open a camera-only track when it is probably nobody's, and, if it stands inside an echo's
                if a['kind'] == 'body' and not a['cut']:                                    # range interval, only when every such echo already has a body of its own (more bodies than echoes)
                    free = 1.0 - sum(pp for (ii, jj), pp in PI.items() if ii == i) >= 0.5
                    if free and i in getattr(self, 'near_echo', ()):
                        free = all(any(pp >= 0.5 and ii != i for (ii, jj), pp in PI.items() if jj == j) for j in self.echo_j if abs(a['v'] - vis[j][1]) <= 3 * (sh * sh + a['sig'] ** 2) ** 0.5 + 3 * vis[j][2])
                    if free: ui.discard(i)
                    else: ui.add(i)
        t_ = time.perf_counter()
        if c['imap']: self.infra_map(view, odo_exp)
        if c['swname'] or os.environ.get('A30_SPANLOG'):
            from variants import span38
            pr_ = span38.profile(view, P, neigh=bool(os.environ.get('A30_SPANLOG')), edge_px=c['EDGE_PX'] if c['span_edge'] else 0.0)
            if c['swname']:
                if self.span is None: self.span = span38.SpanMap(W0=P.RAIL_BAND_W, CELL=c['I_CELL'], SHAPE=c['span_shape'])
                self.span.update(pr_, odo_exp)
        if os.environ.get('A30_SPANLOG'):
            with open(os.environ['A30_SPANLOG'], 'a', encoding='utf-8') as fh: fh.write(json.dumps(dict(pk=self.pk.get('name'), k=k, i=f.get('index'), odo=round(odo_exp, 2), vh=round(float(view.v_h), 2), prof=pr_)) + '\n')
        self.ms['a30_imap'] = 1e3 * (time.perf_counter() - t_); t_ = time.perf_counter()
        # 4 the strip detector's regions, in metres
        dets = self.dino(f, view, odo_exp) if self.det is not None else []
        if c['did_fix']:                                                                   # a track bound to a strip track that is no longer reported is free for the next one (v30j opened a new camera-only track every third picture)
            live = {d['id'] for d in dets}
            for T in self.T:
                if T.did is not None and T.did not in live: T.did = None
        for d in dets:
            s = odo_exp + d['z']; sd = max(c['DINO_MIN_M'], c['DINO_SIG'] * d['z']); T = next((x for x in self.T if x.did == d['id']), None)
            if T is not None and abs(T.s - s) > 2 * c['GATE'] * (sd * sd + T.var) ** 0.5: T.did = None; T = None
            if T is None and c['dbody']:                                                    # the region lies where a body of this picture stands (same range within a patch row, same side): it is that body's owner's
                for T_, r_, sr_, z_ in vis:
                    b_ = frame.get(T_.id, {}).get('body')
                    if b_ is not None and not b_['cut'] and frame[T_.id].get('pi', 1.0) >= 0.5 and T_.did is None and abs(FF / max(b_['v'] - beta - view.v_h, 0.5) - d['z']) <= max(3.0, 0.15 * d['z']) and abs(b_['lat'] - d['lat']) <= 1.0: T = T_; T.did = d['id']; break
            if T is None:
                near = [x for x in self.T if x.did is None and abs(x.s - s) <= (3.0 if c['open2'] and x.tid is not None else c['GATE']) * (sd * sd + x.var) ** 0.5 and (x.lat is None or x.tid is not None or abs(x.lat - d['lat']) <= 1.0)]
                T = min(near, key=lambda x: abs(x.s - s)) if near else None
                if T is None: T = self.new(s, sd * sd, odo); T.conf = True; T.lat = d['lat']
                T.did = d['id']
            frame.setdefault(T.id, {})['dino'] = d; d['_s'] = s; d['_sd'] = sd
        self.ms['a30_dino'] = 1e3 * (time.perf_counter() - t_)
        # 5 candidates no track took open camera-only tracks
        ax = getattr(getattr(p, 'blob', None), 'ax', None)
        for i, a in enumerate(cand):
            if i in ui or a['cut']: continue
            x = a['x']; z = FF / max(a['v'] - beta - view.v_h, 0.5)
            if a['kind'] == 'body' and (x['h'] < c['MIN_OPEN_PX'] or abs(a['lat']) > c['OPEN_LAT'] or not x.get('on', False)): continue          # (a far-crop peak or a piece beyond the followed rail band has no reliable place across the track)
            if a['kind'] == 'hole' and not x.get('steady'): continue
            if c['hole_rails'] and a['kind'] == 'hole' and not self.cuts_rails(x, getattr(p, 'blob', None)): continue      # v41j r2: a camera-only hole must cut both running rails (RailSem19 rail-head class)
            if c['foot_route'] and any(T_.tid is not None and T_.rad is not None and T_.rad['listed'] and abs(z - z_) <= self.foot_sig(z_) for T_, r_, sr_, z_ in vis): continue      # v41j: a candidate whose foot is within sigma of a listed echo is that echo's evidence, never a new track
            if c['merge'] and a['kind'] == 'hole':                                            # a hole inside an echo's range interval is that echo's (3 sigmas; the plain gate above is 2)
                e_ = [(abs(a['v'] - r - beta) / (sh * sh + a['sig'] ** 2 + sr_ * sr_ + (c['OFF_M'] * FF / (z_ * z_)) ** 2) ** 0.5, T_) for T_, r, sr_, z_ in vis if T_.tid is not None and 'hole' not in frame.get(T_.id, {})]
                e_ = [q for q in e_ if q[0] <= 3.0]
                if e_: frame.setdefault(min(e_, key=lambda q: q[0])[1].id, {})['hole'] = x; continue
            if c['open2'] and a['kind'] == 'body' and ax is not None:                          # the second track axis (the rail-hole layer's fit) must also put the piece inside the gauge
                u2 = float(ax.u[int(min(max(x['v'], 0), ax.H - 1))])
                if np.isfinite(u2) and abs((x['u'] - u2) * x['Z'] / P.F_PX) > c['OPEN_LAT']: continue
            sr = (sh * sh + a['sig'] ** 2) ** 0.5; T = self.new(odo_exp + z, (sr * z * z / FF) ** 2, odo); T.lat = a['lat']; frame[T.id] = {a['kind']: x}
            if a['kind'] == 'body' and x.get('hole') is not None: frame[T.id]['hole'] = x['hole']
        if c['merge']:                                                                     # a camera-only track inside an echo's range interval is the echo's thing, unless both own different bodies
            for C in [T for T in self.T if T.tid is None]:
                zc = C.s - odo_exp
                if zc <= 1.0: continue
                R = min((T for T in self.T if T.tid is not None and T.s - odo_exp > 1.0), key=lambda T: abs(T.s - C.s), default=None)
                if R is None: continue
                sm = (C.var + (sh * zc * zc / FF) ** 2 + c['OFF_M'] ** 2) ** 0.5; fc, fr = frame.get(C.id, {}), frame.get(R.id, {})
                two = fc.get('body') is not None and fr.get('body') is not None and fc['body'] is not fr['body'] and fc.get('pi', 1.0) >= 0.5 and fr.get('pi', 1.0) >= 0.5
                C.dup = C.dup + 1 if abs(C.s - R.s) <= 2.0 * sm and not two else 0
                if C.dup >= c['DUP_N']:
                    R.cam = max(R.cam, C.cam); R.pl = max(R.pl, C.pl); R.own = max(R.own, C.own); R.was = R.was or C.was; R.pos = max(R.pos, C.pos); R.lat = C.lat if R.lat is None else R.lat
                    if R.did is None: R.did = C.did
                    if R.q is None: R.q, R.qn, R.knn = C.q, C.qn, C.knn
                    if not R.nh: R.nh, R.tx, R.name = C.nh, C.tx, C.name
                    for kk, vv in fc.items(): fr.setdefault(kk, vv)
                    frame[R.id] = fr; frame.pop(C.id, None); self.T.remove(C)
        # 6 evidence
        todo = []; import crop25 as C25; far_lo, far_hi = C25.Z_MIN, C25.Z_MAX
        for T in self.T:
            z = T.s - odo_exp; d = frame.get(T.id, {}); b = d.get('body'); h = d.get('hole'); dn = d.get('dino'); s_px = P.F_PX / max(z, 1.0)
            cues = view.cues(z, []) if z > 5 else None; inview = cues is not None; e = 0.0; hit = False
            fo = c['foot'] and T.tid is not None; wh = wd = 1.0; fbw = 0.0                 # foot (v38g): the hole's and the strip region's foot ranges against the echo's range
            if fo:
                if h is not None: zf_ = h.get('z_foot') or FF / max(h['_v'] - beta - view.v_h, 0.5); wh = self.foot_w(zf_, z); fbw = max(fbw, wh)
                if dn is not None and dn['hit']: wd = self.foot_w(dn['z'], z); fbw = max(fbw, wd)
                if c['foot'] == 'soft': wh = wd = 1.0                                       # soft: a hole / strip region is bound to one track, so its share is w / sum w = 1
                if b is not None: fbw = max(fbw, d.get('fbw', 1.0 if b['cut'] else 0.0))
                if c['sw2']:                                                                # v41j: a high-confidence detection foot-matched to the echo in this picture (raw w >= FOOT_W)
                    q_ = d.get('fq', 0.0) if b is not None else 0.0
                    if h is not None and h.get('steady'): q_ = max(q_, self.foot_w(h.get('z_foot') or FF / max(h['_v'] - beta - view.v_h, 0.5), z))
                    if dn is not None and dn['hit']: q_ = max(q_, self.foot_w(dn['z'], z))
                    T.fq.append(q_ >= c['FOOT_W'])
                T.fbw = fbw; T.fw.append((bool(inview and not cues['occluded'] and self.foot_sig(z) <= c['FOOT_SMAX'] and (hit or not c['FOOT_HITONLY'])), fbw))      # FOOT_HITONLY: only pictures with a camera hit near the echo count (no hit is no look)
                if os.environ.get('A30_FOOTLOG'):
                    hl = [['body', round(FW[k_][1], 1), round(FW[k_][2], 3), round(FW[k_][0], 3), round(PI.get(k_, 0.0), 3), cand[k_[0]]['x']['src'], int(cand[k_[0]]['x']['person'])] for k_ in FW if vis[k_[1]][0] is T and PI.get(k_, 0.0) >= 0.05]
                    if h is not None: hl.append(['hole', round(float(zf_), 1), round(wh, 3), round(wh, 3), 1.0, 'hole', 0])
                    if dn is not None and dn['hit']: hl.append(['dino', round(float(dn['z']), 1), round(wd, 3), round(wd, 3), 1.0, 'dino', 0])
                    with open(os.environ['A30_FOOTLOG'], 'a', encoding='utf-8') as fh: fh.write(json.dumps(dict(pk=self.pk.get('name'), k=k, i=f.get('index'), tid=T.tid, id=T.id, z=round(z, 1), sig=round(self.foot_sig(z), 1), hits=hl)) + '\n')
            if b is not None: e += c['E_PERSON'] if b['person'] and b['src'] == 'seg' else c['E_FAR'] if b['src'] == 'far' else c['E_SEG']; hit = True; T.seen['far' if b['src'] == 'far' else 'seg'] = k
            if h is not None: e += c['E_HOLE'] if h.get('steady') else c['E_HOLE_T']; hit = True; T.seen['hole'] = k
            if dn is not None and dn['hit']: e += c['E_DINO'] * dn['llr']; hit = True; T.seen['dino'] = k; T.knn = dn['knn']
            clear = inview and not hit and s_px >= (c['S_FLAT'] if c['echo_first'] and T.tid is not None else c['S_NEG']) and z <= cues['reach_m'] and not cues['occluded'] and cues['gap'] is not None and cues['gap'] < 0.3
            f_dino = dn is not None and dn['hit'] and dn['llr'] > 0 and dn['knn'] is not None and bool(dn['knn'][2]); f_mine = False      # onsw (v38f): object evidence of this picture (k-NN 'thing' region with positive LLR)
            T.clr.append(clear)                                                             # swword (v38f): the clear look as computed BEFORE sw_safe drops it (wording only, no confidence term)
            if clear and c['sw_safe'] and T.tid is not None and T.rad['listed'] and T.rad['ok']: clear = False      # v38c: clear looks do not lower an echo the radar still reports (no camera stage sees a thin branch)
            if clear: e += c['E_NEG']
            flat = clear and s_px >= c['S_FLAT']
            if c['prob'] and (hit or clear or (inview and not cues['occluded'])):               # v30c: every sum is a running mean (ALPHA) of a per-picture score; a body counts with the probability that it is this track's
                pi = d.get('pi', 1.0); dp = 0.0; dm = 0.0; a_ = c['ALPHA']
                if b is not None: dp = d['dp'] if 'dp' in d else pi * (1.0 if b['person'] and b['src'] == 'seg' else c['D_FAR'] if b['src'] == 'far' else c['D_SEG'])
                dpb = dp
                if h is not None: dp = max(dp, (c['D_HOLE'] if h.get('steady') else c['D_HOLE_T']) * wh)
                if c['wide'] and dn is not None and dn['hit']: T.wd += a_ * ((1.0 if dn['wide'] else 0.0) - T.wd)
                T.gc = c['wide'] and T.wd >= 0.5 and not T.person and T.name is None          # a ground change across the whole band with no thing name (a paved crossing): not an object
                if dn is not None and dn['hit'] and not T.gc: x_ = max(-1.0, min(1.0, dn['llr'] / 2.5)); dp = max(dp, x_ * wd if x_ > 0 else x_); dm = min(dm, max(x_, -c['D_NEG']))
                if clear: dm = -c['D_NEG']
                if T.gc: dp = dpb                                                           # (the hole under a ground change is the same ground change)
                dd = dp if dp > 0 else dm
                if c['hold'] and T.was and (dp <= 0 or (c['did_fix'] and c['CAM_MAX'] * dd < T.cam)) and not flat:                              # a still thing that had evidence of its own does not leave: without a clear look at a size at which
                    tot_ = max(1, sum(T.nsrc.values())); big = {q for q, n_ in T.nsrc.items() if n_ >= c['LOOK_SHARE'] * tot_} if c['LOOK_SHARE'] else T.srcs      # the detectors that gave this track a real share of its evidence
                    looking = not c['look'] or bool(big & {'seg', 'hole', 'dino'}) or ('far' in big and far_lo <= z <= far_hi)      # is one of them still looking at the place?
                    if inview: T.cam += (c['A_MIN'] if not looking else max(c['A_HOLD'], 1.0 / (1.0 / a_ + c['K_HOLD'] * T.nown)) if c['K_HOLD'] else c['A_HOLD']) * (max(0.0, c['CAM_MAX'] * dd) - T.cam)                         # flat things are found, a miss is the detector's (the segmenter paints low things as rail), so the mean barely moves
                elif inview or c['CAM_MAX'] * dd > T.cam: T.cam += (c['A_UP'] if c['A_UP'] and c['CAM_MAX'] * dd > T.cam else a_) * (c['CAM_MAX'] * dd - T.cam)      # A_UP: evidence rises faster than it falls
                T.pos += a_ * (max(dd, 0.0) - T.pos); T.cl += a_ * ((1.0 if flat else 0.0) - T.cl)
                mine = h is not None or (dn is not None and dn['hit'] and dp > 0) or (b is not None and pi >= 0.5)      # evidence that is this track's own (not a share of a body that several echoes could own)
                f_mine = bool(mine and dd > 0)
                T.mine = k if mine and dd > 0 else T.mine; T.nown += 1 if mine and dd > 0 else 0
                if mine and dd > 0:
                    new_ = ({b['src']} if b is not None and pi >= 0.5 else set()) | ({'hole'} if h is not None else set()) | ({'dino'} if dn is not None and dn['hit'] and dp > 0 else set()); T.srcs |= new_
                    for q in new_: T.nsrc[q] = T.nsrc.get(q, 0) + 1
                T.own += a_ * ((dd if mine and dd > 0 else 0.0) - T.own); T.was = T.was or (T.own >= c['WAS'] if c['WAS_OWN'] else T.cam >= c['WAS'])
                ps = 0.0
                if b is not None: ps = d['pp'] if 'pp' in d else pi if isp(b, T, z) else -0.5 * pi if not b['person'] else 0.0
                if inview or ps > T.pl: T.pl += (c['A_HOLD'] if c['merge'] and c['hold'] and T.was and b is None and not (c['p_res'] and s_px >= c['S_NEG']) else a_) * (ps - T.pl)                    # below the picture's edge the class evidence is held (a cut piece can only raise it)
                T.sg += a_ * ((pi if b is not None and b['src'] == 'seg' else 0.0) - T.sg)
                if dn is not None and dn['hit'] and dn['q'] is not None: T.q = dn['q']; T.qn = dn['n']
                wide = cues is not None and cues['width_ratio'] is not None and cues['width_ratio'] >= c['I_WIDE'] and z <= cues['reach_m']
                kf = dn is not None and dn['hit'] and dn['knn'] is not None and not dn['knn'][2] and dn['knn'][0] not in Store30.NOT_INFRA and dn['knn'][1] >= 0.5
                if c['imap']:
                    T.ik = c['FORGET_I'] * T.ik + (c['I_KNN'] if kf else 0.0); cells = range(int((T.s - c['I_NEAR']) // c['I_CELL']), int((T.s + c['I_BEYOND']) // c['I_CELL']) + 1)
                    T.il = min(c['I_MAX'], c['I_STEP'] * max((self.IW.get(q, 0) for q in cells), default=0) + T.ik)
                else: T.il = min(c['I_MAX'], c['FORGET_I'] * T.il + (c['I_STEP'] if wide else 0.0) + (c['I_KNN'] if kf else 0.0))
            elif hit or clear or (inview and not cues['occluded']):                               # the place is in the picture: the sums forget; below the picture or hidden they are held
                T.cam = min(c['CAM_MAX'], max(c['CAM_MIN'], c['FORGET'] * T.cam + e)); T.pos = c['FORGET'] * T.pos + max(e, 0.0)
                ps = 0.0
                if b is not None: ps = c['P_STEP'] if b['person'] and (b['src'] == 'far' or b.get('far') or b['h'] >= c['P_MIN_PX']) else c['P_NOT'] if not b['person'] else 0.0
                T.pl = min(c['P_MAX'], max(-c['P_MAX'], c['FORGET'] * T.pl + ps))
                wide = cues is not None and cues['width_ratio'] is not None and cues['width_ratio'] >= c['I_WIDE'] and z <= cues['reach_m']
                kf = dn is not None and dn['hit'] and dn['knn'] is not None and not dn['knn'][2] and dn['knn'][0] not in Store30.NOT_INFRA and dn['knn'][1] >= 0.5
                T.il = min(c['I_MAX'], c['FORGET_I'] * T.il + (c['I_STEP'] if wide else 0.0) + (c['I_KNN'] if kf else 0.0))
            if hit and (not c['prob'] or b is None or d.get('pi', 1.0) >= 0.3 or h is not None or dn is not None): T.last = k
            T.hits.append(hit); T.oev.append((bool(hit), f_mine, f_dino))
            if b is not None: T.lat = b['lat'] if T.lat is None else T.lat + 0.3 * (b['lat'] - T.lat)
            elif h is not None and T.lat is None: T.lat = h['lat']
            if c['prob'] and b is not None and d.get('pi', 1.0) < 0.5: b = None                 # a body that is probably another track's does not move this one
            if T.tid is None and (b is not None or h is not None or dn is not None):          # a camera-only place: Kalman on the foot-row ranges (a still thing)
                if (b is not None or h is not None) and not (c['dfoot'] and dn is not None and dn['hit'] and (c['dfoot'] != 'person' or (b is not None and b['person']))):      # dfoot (agent D): where a strip region stands on the track its FOOT range is taken, not the lower edge of a segmenter piece (4-7 % long)
                    a = b if b is not None else h; v = a['v'] if b is not None else a['_v']; zz = FF / max(v - beta - view.v_h, 0.5); r = (((sh * sh + (b['sig'] if b is not None else c['LOC_HOLE']) ** 2) ** 0.5) * zz * zz / FF) ** 2; m = odo_exp + zz
                    if b is not None and b['cut']: m = None
                else: m = dn['_s']; r = dn['_sd'] ** 2
                if m is not None:
                    g = T.var / (T.var + r); T.s += g * (m - T.s); T.var = (1 - g) * T.var + 0.02
                    if dn is None or b is not None or h is not None: T.ms.append((odo_exp, m, r ** 0.5))
                if c['still'] and not self.still(T): T.bad += 1
                else: T.bad = 0
            if not T.conf:
                rec = list(T.hits)[-c['WIN']:]; tol = max(3.0, 0.15 * max(z, 1.0)); st = list(T.hits)[-c['STAND']:]
                if T.bad == 0 and ((sum(rec) >= c['HITS'] and odo - T.odo0 >= c['MOVE'] * tol) or (len(st) >= c['STAND'] and all(st) and odo - T.odo0 < 0.3)): T.conf = True
            # classes, with hysteresis
            if c['prob']:
                T.person = T.pl >= c['PP_ON'] or (T.person and T.pl >= c['PP_OFF'])
                if c['name'] and not T.person and T.mine == k:                          # step 2, the name of a track that has camera evidence of its own in this picture
                    if self.txt is not None and inview and s_px >= c['TXT_MIN_S'] and (k + T.k0) % c['TXT_EVERY'] == 0:
                        v_ = b['v'] if b is not None else view.row_of(z); u_ = b['u'] if b is not None else view.centre_at(v_)[0] + (T.lat or 0.0) * s_px; todo.append((T, v_, u_, s_px))
                    elif self.txt is None and dn is not None and dn['hit'] and dn['knn'] is not None: T.nh.append(dn['knn'][0] if dn['knn'][2] and dn['knn'][1] >= c['KNN_NAME'] and T.qn >= c['Q_N'] and T.q >= c['Q_ON'] else None); T.nall.update([T.nh[-1]] if T.nh[-1] else [])
                T.expl = not T.person and not T.was and ((T.il >= c['I_ON'] and T.cl >= 0.5 and T.cam <= c['I_CAM']) or (T.expl and T.il >= c['I_OFF'] and T.cam <= 0.0))      # the echo is explained by infrastructure seen at its place: the confidence falls
                if c['sw_safe'] and T.tid is not None and T.rad['listed'] and T.rad['ok']: T.expl = False      # v38c: an echo the radar still reports is never explained away by clear looks (the cameras miss thin things: a branch)
                T.infra = (T.expl and (not c['infra_pos'] or T.ik >= c['I_ON'])) or (T.gc and not T.was and len(T.nh) >= c['GC_VOTES'])                 # the CLASS says 'infrastructure' only when the camera itself named an infrastructure part there (the store's classes)
            else:
                T.person = T.pl >= c['P_ON'] or (T.person and T.pl >= c['P_OFF'])
                T.infra = (T.il >= c['I_ON'] and T.cam <= c['I_CAM'] and not T.person) or (T.infra and T.il >= c['I_OFF'] and T.cam <= 0.0 and not T.person)
            T.cls = 'person' if T.person else 'infrastructure' if T.infra else 'object'
        if todo:                                                                           # dino.txt on the plain crops, one batched call. Agent D's 'either' rule (dino18.two_step, RESULTS 18.5):
            t_ = time.perf_counter(); from variants import dtxt30                              # a thing name if the one softmax over things and backgrounds names a thing, OR the k-NN 'a thing' share
            crops = [dtxt30.cut(f['image'], u_, v_, s_) for _, v_, u_, s_ in todo]; S = self.txt(crops)       # of the track's regions is persistent and at least Q_ON (then the best thing prompt); else no name
            for j, ((T, _, _, s_), sc) in enumerate(zip(todo, S)):
                T.tx.append(sc); m_ = np.mean(T.tx, 0); lo, kb = self.txt.read(m_); one = self.txt.NAMES[kb] if lo > 0 and kb < self.txt.nc else None
                vote = one or (self.txt.NAMES[int(np.argmax(m_[:self.txt.nc]))] if T.q is not None and T.qn >= c['Q_N'] and T.q >= c['Q_ON'] else None)
                if c['nmap'] and vote and vote != 'person' and s_ >= c['NM_MIN_S']:              # nmap (v39): the name must agree with dino.txt's own patch map of that name in this crop (location and shape)
                    if self.nmap is None:
                        from variants import nmap39
                        self.nmap = nmap39.NameMap(self.txt.NAMES, (self.pk.get('sim') or {}).get('src'))
                    P_ = self.txt.patches([crops[j]])[0]; ok, _ = self.nmap.check(P_, vote, s_); self.nm['asked'] += 1
                    if ok is False:
                        alt = self.nmap.other(P_, vote, s_); self.nm['swapped' if alt else 'refused'] += 1; T.nmv.append((k, vote, alt))
                        vote = alt if alt else (None if c['nmap'] == 'strict' else vote)         # 'strict': an unconfirmed name is no vote (the row stays 'object'); 'swap': it is replaced only by a name whose map does agree
                T.nh.append(vote); T.nall.update([T.nh[-1]] if T.nh[-1] else [])
            self.ms['a30_txt'] = 1e3 * (time.perf_counter() - t_); self.ms['a30_txt_crops'] = len(todo)
        if c['name']:
            for T in self.T:
                if T.person: continue
                cnt = collections.Counter(x for x in T.nh if x); top = cnt.most_common(1)
                if top and top[0][1] >= c['NAME_N'] and (not c['name_keep'] or top[0][0] == T.name or all(T.nall[top[0][0]] > n_ for q_, n_ in T.nall.items() if q_ != top[0][0])): T.name = top[0][0]      # name_keep: a name is taken (or replaces an earned one) only when it leads the votes of the WHOLE track
                elif T.name is not None and cnt.get(T.name, 0) == 0 and len(T.nh) == T.nh.maxlen and not (c['name_keep'] and top): T.name = None      # (name_keep: an earned name is not dropped while another name merely challenges it)
                if T.name == 'person': T.cls = 'person'                                          # (a lying person is named by dino.txt, not by the segmenter's standing-person pieces)
                elif T.name and not T.infra: T.cls = T.name
        return self.publish(odo, view, frame)

    def associate(self, cand, vis, view, sh0):
        """bodies and holes of this picture -> tracks. Returns ({(track index, kind): candidate}, taken candidate indices, the picture's common row offset).
        own=False (v30a): each candidate alone, nearest track in sigmas of one picture.
        own=True: ownership of a body in metres, smoothed over pictures and decided for all bodies of the picture together:
          * every track keeps the foot-row residuals of its nearest body over the last HIST pictures; their median m has the uncertainty
            1.25 x shake / sqrt(n) + localisation (variants/order11.py's rule), plus the track's own place uncertainty and OFF_M metres of unmeasured
            radar / camera offset, both turned into rows at its range
          * the horizon error of a picture is common to all its bodies: one offset beta per picture (prior: the recording's running offset b0, SIG_B rows)
            is searched together with the one-to-one assignment that minimises the sum of squared smoothed residuals (in sigmas) + the prior on beta
            + CB per body left without a track; a body is allowed on a track within K_OWN sigmas
          * b0 follows beta in pictures where two or more bodies were assigned (their gaps anchor it)
          * shake = the calibration's figure until 10 assigned bodies have been seen, then the recording's own: 1.4826 x MAD of (residual - its track's median)"""
        c = self.c; FF = self.V.P.F_FOOT; got = {}; ui = set(); lat_ok = lambda T, a: not (T.lat is not None and T.tid is None and abs(a['lat'] - T.lat) > 1.0)
        if not c['own']:
            pairs = []
            for i, a in enumerate(cand):
                for j, (T, r, sr, z) in enumerate(vis):
                    if not lat_ok(T, a): continue
                    if a['cut']:
                        if r >= view.H - 2: pairs.append((0.0, i, j))
                        continue
                    e = abs(a['v'] - r) / (sh0 * sh0 + a['sig'] ** 2 + sr * sr) ** 0.5
                    if e <= c['GATE']: pairs.append((e, i, j))
            for e, i, j in sorted(pairs, key=lambda x: x[0]):
                key = (j, cand[i]['kind'])
                if i in ui or key in got: continue
                ui.add(i); got[key] = cand[i]
            return got, ui, 0.0, {}
        self.near_echo = set(); self.echo_j = set(); d_ = np.array(self.dev); sh = max(0.5, 1.4826 * float(np.median(np.abs(d_ - np.median(d_))))) if len(d_) >= 10 else sh0; self.sh = sh
        bodies = [(i, a) for i, a in enumerate(cand) if a['kind'] == 'body' and not a['cut']]; info = []; so = {}; com = []
        for j, (T, r, sr, z) in enumerate(vis):
            so[j] = (sr * sr + (c['OFF_M'] * FF / (z * z)) ** 2 + (c['FOOT_M'] * self.V.P.F_PX / z) ** 2) ** 0.5; ok = [(abs(a['v'] - r), a) for i, a in bodies if lat_ok(T, a)]
            if not ok: continue
            d, nb = min(ok, key=lambda x: x[0])
            wide = 3 * (sh0 * sh0 + nb['sig'] ** 2 + so[j] ** 2) ** 0.5
            if T.tid is not None: self.near_echo.update(i for i, a in bodies if abs(a['v'] - r) <= wide); self.echo_j.add(j)
            if d > wide: continue
            T.res.append((self.k, nb['v'] - r)); h = [x[1] for x in T.res if self.k - x[0] < c['HIST']]; n = len(h)
            m = float(np.median(h)) if n >= c['MIN_N'] else nb['v'] - r
            if c['split']: sig = nb['sig'] / (n ** 0.5 if n >= c['MIN_N'] else 1.0); com.append(1.25 * sh / n ** 0.5 if n >= c['MIN_N'] else sh)      # the shake is common to the picture's bodies: it belongs to the offset, not to each pair
            else: sig = (1.25 * sh / n ** 0.5 + nb['sig']) if n >= c['MIN_N'] else (sh * sh + nb['sig'] ** 2) ** 0.5
            info.append((j, m, (sig * sig + so[j] ** 2) ** 0.5, nb['v'], n))
        best = (c['CB'] * len(bodies), self.b0, []); alls = [best]; sb2 = (c['SIG_B'] or sh0) ** 2 + (min(com) ** 2 if com else 0.0)
        for beta in sorted(np.arange(-8.0, 8.01, 0.5) + self.b0, key=lambda x: abs(x - self.b0)):
            P_ = []
            for j, m, sig, vnb, _ in info:
                for i, a in bodies:
                    if not lat_ok(vis[j][0], a): continue
                    d = m + (a['v'] - vnb) - beta
                    if abs(d) <= c['K_OWN'] * sig: P_.append((abs(d) / sig, i, j))
            a_ = set(); b_ = set(); cost = (beta - self.b0) ** 2 / sb2; g = []
            for e, i, j in sorted(P_):
                if i in a_ or j in b_: continue
                a_.add(i); b_.add(j); cost += e * e; g.append((i, j))
            cost += c['CB'] * (len(bodies) - len(a_))
            alls.append((cost, float(beta), g))
            if cost < best[0] - 1e-9: best = (cost, float(beta), g)
        _, beta, g = best; M = {j: (m, n) for j, m, _, _, n in info}; PI = {}; W = sum(math.exp(-0.5 * (x[0] - best[0])) for x in alls)
        for cost, _, gg in alls:                                                            # the probability that body i is track j's: the assignments of all offsets, weighted by their likelihood
            for ij in gg: PI[ij] = PI.get(ij, 0.0) + math.exp(-0.5 * (cost - best[0])) / W
        for i, j in g:
            got[(j, 'body')] = cand[i]; ui.add(i)
            if M[j][1] >= c['MIN_N']: self.dev.append((cand[i]['v'] - vis[j][1]) - M[j][0])
        sure = sum(math.exp(-0.5 * (x[0] - best[0])) for x in alls if sorted(x[2]) == sorted(g)) / W
        if len(g) >= 2 and sure >= c['SURE']: self.b0 += 0.2 * (beta - self.b0)
        else: beta = self.b0 if not g else beta
        pairs = []
        for i, a in enumerate(cand):
            if a['kind'] == 'body' and not a['cut']: continue
            for j, (T, r, sr, z) in enumerate(vis):
                if not lat_ok(T, a): continue
                if a['cut']:                                                              # a piece cut by the picture's lower edge has no foot row: only for a track that is below the edge and stood in that column
                    if r >= view.H - 2 and T.lat is not None and abs(a['lat'] - T.lat) <= 1.0: pairs.append((0.0, i, j))
                    continue
                e = abs(a['v'] - r - beta) / (sh * sh + a['sig'] ** 2 + so[j] ** 2) ** 0.5
                if e <= c['GATE']: pairs.append((e, i, j))
        for e, i, j in sorted(pairs, key=lambda x: x[0]):
            key = (j, cand[i]['kind'])
            if i in ui or key in got: continue
            ui.add(i); got[key] = cand[i]
        return got, ui, beta, PI

    def human_bodies(self, view, P, fb, far, bod):
        """v41j round 2 (hconf): RailSem19 'human' pieces of the whole frame as person bodies, ONLY where the far crop's Mapillary person map confirms them:
        the piece's foot range within sigma = max(5 m, 2 Z^2 / F) of a far-crop person peak above HC_FAR (0.025, the far crop's external level; this or the
        previous picture) whose column is within 0.35 x the larger height (the existing seg/far merge rule), or a far-crop person-map value above HC_FAR inside
        the piece's box (the far crop's maps exist only for echoes at 200-700 m). Nearer than HC_ZMIN (200 m, the far crop's lower limit) a piece would need
        RailSem19's own external level, which was not measured: there it never counts (the whole-frame RailSem19 'human' is off below 200 m)."""
        import cv2
        rs = sys.modules.get('rs19_seg'); L = getattr(rs, 'LAST', {}) if rs is not None else {}; hm = L.get('human')
        prev = getattr(self, '_fb_prev', []); self._fb_prev = [(b['Z'], b['u'], b['h']) for b in fb if b.get('score', 0.0) >= self.c['HC_FAR']]
        if hm is None or not hm.any(): return []
        n, lab, st, _ = cv2.connectedComponentsWithStats(hm.astype(np.uint8), connectivity=8); out = []
        rec = far.past[-1] if (far is not None and getattr(far, 'past', None)) else None
        import crop25 as C
        for k in range(1, n):
            x0, y0, w, h, area = [int(q) for q in st[k]]
            if area < 4: continue
            v = float(y0 + h - 1); Z = view.range_of_row(v)
            if not np.isfinite(Z) or Z < self.c['HC_ZMIN']: continue
            u = x0 + 0.5 * w; uc, on = view.centre_at(v); lat = (u - uc) * Z / P.F_PX
            if abs(lat) > P.CORRIDOR_HALF_M or h * Z / P.F_PX > self.c['MAX_H_M']: continue
            sig = max(5.0, 2.0 * Z * Z / P.F_PX)
            ok = any(abs(Z - Zf) <= sig and abs(u - uf) < 0.35 * max(h, hf) for Zf, uf, hf in self._fb_prev + prev)
            if not ok and rec is not None:
                for f, m in rec['maps'].values():
                    if m is None: continue
                    xa, xb = int(x0 - f[0] + C.FX), int(x0 + w - f[0] + C.FX); ya, yb = int(y0 - f[1] + C.FY), int(y0 + h - f[1] + C.FY)
                    xa, ya = max(xa, 0), max(ya, 0); xb, yb = min(xb, m.shape[1]), min(yb, m.shape[0])
                    if xb > xa and yb > ya and float(m[ya:yb, xa:xb].max()) > self.c['HC_FAR']: ok = True; break
            if not ok: continue
            out.append(dict(u=float(u), v=v, top=float(y0), h=float(h), w=float(w), Z=float(Z), lat=float(lat), person=True, src='seg', cut=False, sig=self.c['LOC_SEG'], on=bool(on), rs19h=True))
        self.nh_conf = getattr(self, 'nh_conf', 0) + len(out)
        return out

    def cuts_rails(self, h, blob):
        """v41j round 2 (hole_rails): a hole cuts BOTH running rails when, on at least half of its foot rows (the lower quarter, at least 2 rows), the RailSem19
        rail-head class (3) is below 0.5 at both rail lines, +-RAIL_HALF_M (0.7535 m = half the 1.435 m gauge + half a 72 mm head; standard gauge) from the
        followed centre, read in a +-max(2 px, 5 cm) window. Only the track fill missing (a crossover rail, a ballast edge) is not enough."""
        rs = sys.modules.get('rs19_seg'); rc = getattr(rs, 'LAST', {}).get('railc') if rs is not None else None
        if rc is None or blob is None or getattr(blob, 'ax', None) is None or not h.get('reg'): return True
        ax = blob.ax; rr = sorted(h['reg']); b = rr[-1]; foot = [r for r in rr if r >= b - max(2, len(rr) // 4)]; W = rc.shape[1]; cut = 0
        for r in foot:
            k = self.V.P.F_PX / ax.Z[r]; d = max(2, int(round(0.05 * k))); both = True
            for sgn in (-1, 1):
                x = int(round(ax.u[r] + sgn * self.c['RAIL_HALF_M'] * k))
                if not (0 <= x < W): both = False; break
                if rc[r, max(0, x - d):min(W, x + d + 1)].max() >= 128: both = False; break
            cut += both
        return cut >= 0.5 * len(foot)

    def infra_map(self, view, odo):
        """infrastructure seen in the rail mask, kept on the LINE (cells of I_CELL m): our own piece of rail mask is at least I_WEDGE x one track wide in the cell
        and at least I_GROW m narrower somewhere within I_SPAN m (a wedge: a rail pair joining or leaving; a parallel track keeps its width). A cell counts
        the pictures in which it was seen so. Read by a track from I_NEAR m before its place to I_BEYOND m beyond it (a turnout's echo is its blade end;
        the rails part beyond it)."""
        c = self.c; P = self.V.P; w = view.width; ok = np.isfinite(w) & (w >= c['I_MINPX']); rows = np.nonzero(ok)[0]; rows = rows[rows > view.v_h + 2]
        if len(rows) < 10: return
        dv = rows - view.v_h; z = P.F_TIMES_H / dv; wm = np.maximum(w[rows] - c['EDGE_PX'], 0.0) * z / P.F_PX;      # EDGE_PX (v41j): the band's constant mask-edge width (px), measured label-free per segmenter
        cell = ((odo + z) // c['I_CELL']).astype(int); W = {}
        for q, x in zip(cell, wm): W.setdefault(int(q), []).append(float(x))
        W = {q: float(np.median(x)) for q, x in W.items()}; qs = sorted(W)
        if len(qs) > 1:                                                                    # a far row covers several cells: the cells between two rows take the nearer row's width
            for a, b in zip(qs, qs[1:]):
                for q in range(a + 1, b): W[q] = W[a]
        n = int(c['I_SPAN'] // c['I_CELL']); lim = c['I_WEDGE'] * P.RAIL_BAND_W
        for q, x in W.items():
            if x >= lim and min(W.get(q + k, x) for k in range(-n, n + 1)) <= x - c['I_GROW']: self.IW[q] = self.IW.get(q, 0) + 1

    def still(self, T):
        """a thing on the ground keeps its place on the line while the train moves: the camera's range measurements of a camera-only track, first third
        against last third; a piece above the ground (the upper part of something nearer) or fixed in the picture drifts with the train"""
        ms = T.ms[-45:]; n = len(ms)
        if n < 6 or ms[-1][0] - ms[0][0] < 3.0: return True
        q = n // 3; a = float(np.median([x[1] for x in ms[:q]])); b = float(np.median([x[1] for x in ms[-q:]])); span = float(np.mean([x[0] for x in ms[-q:]]) - np.mean([x[0] for x in ms[:q]]))
        return abs(b - a) <= self.c['STILL'] * span + 2.0 * float(np.median([x[2] for x in ms[-q:]])) / q ** 0.5

    def publish(self, odo, view, frame):
        c = self.c; k = self.k; rows = []; keep = []
        for T in self.T:
            rng = T.s - odo; base = T.R if T.tid is not None else c['CAM_PRIOR']; L = base + T.cam - (c['INFRA_PEN'] if (T.infra or T.expl) else 0.0)
            if T.tid is None: L = min(L, lg(c['CAP_CAM']))
            elif c['echo_cap'] and T.il >= c['I_CTX'] and not T.was and not T.owner: L = min(L, lg(c['CAP_SW']))      # the middle form: an echo where the line shows a switch stays just under the alarm line until the camera has evidence of its own
            dn_ = c['DOWN']
            if c['stab'] and T.Lp is not None:                                              # stab (v38s/v38h): the fall rate slows with stability, DOWN / (1 + n_stable / STAB_N); rises unchanged
                dn_ = c['DOWN'] / (1.0 + getattr(T, 'nst', 0) / c['STAB_N'])
            T.Lp = L if T.Lp is None else T.Lp + min(c['UP'], max(-dn_, L - T.Lp)); pr = sg(T.Lp)
            if c['stab']:                                                                   # n_stable: pictures the confidence stayed within +-STAB_BAND of its anchor level; reset (new anchor) on a larger change
                if getattr(T, 'anc', None) is not None and abs(pr - T.anc) <= c['STAB_BAND']: T.nst = getattr(T, 'nst', 0) + 1
                else: T.anc = pr; T.nst = 0
            step = max(c['S_STEP_M'], c['S_STEP_R'] * max(rng, 0.0)); T.sp = T.s if T.sp is None else T.sp + min(step, max(-step, T.s - T.sp))
            gone = (T.tid is None or not T.rad['listed']) and (k - T.last) * 0.2 >= c['END_S']
            T.low = T.low + 1 if pr < c['REPORT_MIN'] else 0
            if rng <= 0 or (gone and pr < c['REPORT_MIN']) or (not T.conf and k - T.last > 5) or (T.tid is None and T.bad >= c['BAD']):
                if T.tid is not None and self.by.get(T.tid) is T and rng > 0: pass                       # an echo the radar still knows keeps its track (it may be listed again)
                else:
                    if T.tid is not None and rng <= 0: self.by[T.tid] = T; T.dead = True
                    continue
            keep.append(T)
            if getattr(T, 'dead', False) or not T.conf or pr < c['REPORT_MIN'] or T.sp - odo <= 0: continue
            if c['prob'] and view is not None and T.sp - odo < c['NEAR_M'] and view.row_of(max(T.s - odo, 1.0)) >= view.H and T.cam <= c['I_CAM']: T.mute = True      # under the picture's lower edge, and the camera's last looks at the place were clear: nothing more can be said about it
            if T.mute:
                T.mute = c['did_fix']; continue                                             # (did_fix: once silent it stays silent; v30j's switch-2 row came back for two pictures at 1.4 m)
            cam_on = T.pos >= (c['PP_SRC'] if c['prob'] else c['POS_SRC']) or T.infra or T.expl; src = ('radar+camera' if cam_on else 'radar') if (T.tid is not None and T.R > c['CAM_PRIOR'] + 1e-6) else 'camera'
            cls_ = T.cls; sp_ = None
            if c['swname'] and T.tid is not None:                                           # v38: the class WORD of an echo at a switch. The confidence is not touched by it
                sp_ = self.span.inside(T.s, before=c['I_BEYOND'], beyond=c['I_NEAR']) if self.span is not None else None      # a span from I_NEAR m before the echo to I_BEYOND m beyond it (the infrastructure map's window)
                T.atsw = T.atsw or sp_ is not None or T.il >= c['I_CTX']                    # once at a switch, always (the switch does not go away)
                if T.cls in ('object', 'infrastructure') and T.atsw:
                    T.swc = 'switch' if ((T.expl or T.infra) and not T.was) else None if T.was else T.swc      # 'switch' only by the clear-look rule (explained); kept, unless the track earns camera evidence of its own
                    cls_ = T.swc or 'object at switch'
                    if c['sw2']:                                                            # v41j: exactly two switch words; 'object on switch' once a foot-matched high-confidence detection holds on SW2_K of the last SW2_N pictures (kept)
                        rec_ = list(T.fq)[-c['SW2_N']:]; T.onw = T.onw or (self.mdsw_on(T, odo) if c['mdsw'] else sum(rec_) >= c['SW2_K'])      # v42 (mdsw): the masked-DINOv3 in-rails score instead of the detection count
                        cls_ = 'object on switch' if T.onw else 'empty switch'
                    if c['swword'] and not c['sw2'] and cls_ == 'object at switch':                              # v38f: the camera had a close, clear look at the place and saw nothing there (the confidence is not touched)
                        rec_ = list(T.clr)[-c['SWW_N']:]
                        T.swn = T.swn or (T.sp - odo <= c['SWW_R'] and len(rec_) == c['SWW_N'] and sum(rec_) >= c['SWW_K'] and not T.was and not cam_on)
                        if T.swn: cls_ = 'switch (nothing seen)'
                    if c['swword_foot'] and not c['sw2'] and cls_ in ('object at switch', 'switch (nothing seen)'):    # v38g: no foot-matched camera evidence (best w < FOOT_W) on SWW_K of the last SWW_N pictures in which the camera resolves the place (sigma <= FOOT_SMAX)
                        rec_ = list(T.fw)[-c['SWW_N']:]
                        if not T.fswn and self.foot_sig(T.s - odo) <= c['FOOT_SMAX'] and len(rec_) == c['SWW_N'] and sum(1 for r_, w_ in rec_ if r_ and w_ < c['FOOT_W']) >= c['SWW_K']: T.fswn = True
                        if T.fswn:
                            cls_ = 'switch (nothing seen)'
                            if sum(1 for r_, w_ in rec_ if w_ >= c['FOOT_W']) >= c['ONSW_K']: T.onw = True      # foot-matched evidence appears later: the word moves forward
                    if c['onsw'] and not c['sw2'] and cls_ in ('object at switch', 'switch (nothing seen)'):    # v38f: the camera has object evidence of its own at the echo's place on ONSW_K of the last ONSW_N pictures (wins over 'switch (nothing seen)')
                        qi_ = ('hit', 'mine', 'dino').index(c['ONSW_Q']); rec_ = [x[qi_] for x in list(T.oev)[-c['ONSW_N']:]]
                        T.onw = T.onw or (len(rec_) == c['ONSW_N'] and sum(rec_) >= c['ONSW_K'])
                        if T.onw: cls_ = 'object on switch'
            if c['swname']:                                                                 # the class word never steps back: object -> object at switch -> person / a thing name / switch. A final word is replaced only
                rk_ = 0 if cls_ == 'object' else 1 if cls_ == 'object at switch' else 1.5 if cls_ in ('switch (nothing seen)', 'object on switch') else 1 if cls_ == 'empty switch' else 2          # by another final word (the side data keeps this picture's own class as cls_now). Only 'switch' is given up, when the track
                if rk_ < T.rk and not (T.pcls == 'switch' and T.was):                             # earns camera evidence of its own (a thing is never left as 'switch')
                    T.lown += 1
                    if c['BACK_N'] and T.nback == 0 and T.lown >= c['BACK_N'] and self.V.P.F_PX / max(T.s - odo, 1.0) >= c['S_NEG']: T.nback = 1; T.rk, T.pcls = rk_, cls_      # BACK_N: ONE withdrawal per track, after BACK_N pictures in a row without the word's evidence, at a range where the camera resolves a thing
                    else: cls_ = T.pcls
                else: T.lown = 0; T.rk, T.pcls = rk_, cls_
            row = {'id': T.id, 'class': cls_, 'range_m': round(T.sp - odo, 2), 'confidence': round(pr, 3), 'sources': src}
            if T.lat is not None and cam_on and not T.infra: row['lateral_m'] = round(T.lat, 2)
            row['_ctx'] = dict(sigma_m=round(float((T.var + (c['SIG_CAM'] * max(T.sp - odo, 0.0)) ** 2) ** 0.5 if T.tid is None else T.var ** 0.5), 1), at_switch=bool(T.atsw or T.il >= c['I_CTX']), cls_now=T.cls, span=None if sp_ is None else [round(sp_['s0'] - odo, 1), round(sp_['s1'] - odo, 1), sp_['points']], explained=bool(T.expl), infra=round(T.il, 2), cam=round(T.cam, 2), person=round(T.pl, 2), radar=None if T.tid is None else round(T.R, 2), echo=T.tid, knn=T.knn and list(T.knn[:2]), thing=None if T.q is None else round(T.q, 2), infra_kind='ground change' if T.gc else T.knn[3] if T.knn and not T.knn[2] else None,
                               seen=[n for n, kk in T.seen.items() if kk == k])
            if c['nmap']: row['_ctx']['nmap'] = [len(T.nmv), T.nmv[-1][1] if T.nmv else None, T.nmv[-1][2] if T.nmv else None]      # votes the name map refused so far; the last refused name and what it became
            if c['oevlog'] and T.tid is not None: row['_ctx']['oev5'] = [sum(x[i] for x in list(T.oev)[-5:]) for i in range(3)] + [bool(T.was)]      # counts over the last 5 pictures: any hit, own evidence, k-NN thing region; was
            rows.append(row)
        dead = [T for T in self.T if getattr(T, 'dead', False)]; self.T = keep + [T for T in dead if T not in keep]
        rows.sort(key=lambda r: -r['confidence']); return rows[:10]


def install(V, **kw):
    """the layer on a loaded v29-family variant (its rows are thrown away: only its radar bookkeeping, its segmenter view, its far crop and its rail holes are read)"""
    c = {**DEF, **kw}
    for a, b in os.environ.items():                                                            # A30_NAME=value: a sweep without a new file (part of the variant's version)
        if a.startswith('A30_') and a[4:] in c: c[a[4:]] = json.loads(b)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    import camera
    i0 = camera.FrameView.__init__

    def init(self, *a, **k): i0(self, *a, **k); V._view = self
    camera.FrameView.__init__ = init
    V.P.STALE_DROP_S = 1e9                                                                     # no fixed stale timeout: the layer ends a track
    V.needs_image = True
    if c['dino']:
        from variants import dino16 as D
        if c['dino_spec']:
            from variants import dino18
            V._dn = dino18.Dino18()
        else: V._dn = D.Dino()
        V._dT = json.load(open(os.path.join(root, c['dino_table']), encoding='utf-8')); sp = os.environ.get('A30_STORE', os.path.join(root, c['dino_store'])); c['_store'] = sp if os.path.exists(sp) else None
        assert c['_store'], 'k-NN store missing: ' + sp
        assert V._dT.get('model', D.MODEL) == D.MODEL, f"the strip model is {D.MODEL} but the evidence fit is for {V._dT.get('model')}: variants.dino16 was imported before the variant's environment was set"
    if c['name'] and c['txt']:
        from variants import dtxt30
        V._txt = dtxt30.Txt()
    s0 = V.start

    def start(pk):
        s0(pk); p = V.p; g0 = p.on_frame; V._dbg = None; V._view = None

        def on_frame(fr):
            V._dbg = None; V._view = None; rows = g0(fr); V._dbg = p.debug[-1] if p.debug else None; return rows
        p.on_frame = on_frame; V._a30 = Layer(V, c, pk)
        if c['SEG_EVERY'] > 1:                                                                # SEG_EVERY=2 (latency test): the whole-frame pass runs on every 2nd picture only; the others reuse the
            s_ = p.seg; st = dict(n=0, last=None)                                              # last masks as they are (the far crop, the strip detector and dino.txt still read every picture)
            def seg(fr):
                if st['n'] % c['SEG_EVERY'] == 0 or st['last'] is None: st['last'] = s_(fr)
                st['n'] += 1; return st['last']
            p.seg = seg; V._segst = st
    V.start = start; f0 = V.frame

    def frame(f):
        L_ = getattr(V, '_a30', None)
        if L_ is not None and c.get('par_strip') and c['dino'] and L_.det is not None and L_.uc is not None and f.get('image') is not None and f['image'].shape[0] >= 100: L_._pre = L_.prestrip(f['image'])
        _, ms = f0(f)
        if c['SEG_EVERY'] > 1 and getattr(V, '_segst', None) and V._segst['last'] is not None and f.get('rail') is not None: f = dict(f, labels=V._segst['last'][0], rail=V._segst['last'][1])      # the strip detector's axis reads the same (reused) mask
        t0 = time.perf_counter(); rows = V._a30.step(f, V._dbg, V._view); d = 1e3 * (time.perf_counter() - t0); ms['all30'] = round(d, 2); ms.update({a: round(b, 2) for a, b in V._a30.ms.items()}); ms['total'] = round(ms['total'] + d, 2); return rows, ms
    V.frame = frame
