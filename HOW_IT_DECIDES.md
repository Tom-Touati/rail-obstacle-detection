# How the submitted system (v16) combines its sources, in plain words

Written for a reader who knows basic statistics but not computer vision or radar. Every rule below is in the
code (measured results cite their files): `solution/params.py`, `solution/confidence.py`, `solution/perception.py`, `solution/cue_llr.json`.

## The short version

Nothing is reported unless the **radar** has found it. The radar says *something is at 400 m*; the **camera** is
then asked *what does the picture show at the spot where a thing 400 m away would stand?* Each answer nudges one
running score up or down. The **map** can lower the score near a known bridge. The score is turned into a
probability, and that probability is the confidence in the output. A separate, much stricter path lets the camera
report a **person** the radar has not seen.

So it is not a vote between equal sensors: **radar decides that something exists and how far away it is; the camera
decides how sure we are and whether it is a person; the map only ever lowers the score.**

## Who does what

| Source | What it gives | How it is used |
|---|---|---|
| Radar | A distance (no direction, no picture) to things on our track, every 0.8 s, with a track id | Creates every object, gives its distance, adds a capped amount of evidence |
| Train position (INS) | Speed, tilt, an odometer | Turns radar distances into a fixed position along the line; corrects the picture for tilt |
| Camera + one neural network (Mask2Former) | A class for every pixel: rail track, person, car, vegetation, sky… | Gives the camera evidence (below). There is **no separate object classifier**: "person" comes from the same pixel labels |
| OpenStreetMap | Positions of 3 mapped bridges | Lowers the score of a radar object close to one |
| Radar strength (RCS) | How strongly the object reflects | **Not used** |

## What happens every frame

1. **Radar objects.** A radar track becomes an *object* after 3 reports that agree on a still position. Its distance
   now = its fixed position minus how far the train has driven since.
2. **Where to look in the picture.** On flat ground, distance maps to a picture row (further away = higher up). So
   for each object we know which row its feet should be on, and roughly how tall a 1.7 m person would be there.
3. **Match picture blobs to objects.** Touching pixels with the same non-background label form a *blob*. Each object
   is paired with at most one blob, choosing the pairing with the smallest total mismatch (is the blob's bottom on
   the expected row, is its height plausible). A blob is the main match of at most one object; leftover blobs that fit can be attached to an already-matched object as extra parts (for example the legs of a split person).
4. **Read the camera's answer for this object** (one row of a lookup table):
   - what is there: nothing / a person blob / another-thing blob;
   - how much of the rail band directly behind it is hidden (low / mid / high / not measurable);
   - whether the rails look unusually wide there (a sign of a switch).
   The table is chosen by how many pixels tall a person would be at that distance, because far-away things are
   harder to see. If something nearer blocks the view of that spot, the camera gives **no** evidence (not "clear").
5. **Update the score** (next section), apply the map, apply the minimum, decide the class.
6. **Write the row** if the score is high enough.

## The score

The score is kept in *log-odds*, the scale logistic regression uses (0 = 50 %, −2 ≈ 12 %, +2 ≈ 88 %), so evidence
from different sources can simply be added.

    score = start + radar evidence + camera evidence (− map penalty)
    confidence = 1 / (1 + e^(−score))

- **Start:** −2 (12 %).
- **Radar evidence:** +0.35 at confirmation and +0.35 for each further agreeing report, at most +1 (reached at the 5th report: 0.35 × 3 capped at 1). While the radar stops measuring
  the object, −0.01 per second. **Radar alone therefore reaches at most −2 + 1 = −1, i.e. 27 %**, which is below the
  alarm level on purpose: radar cannot tell a person from a railway switch.
- **Camera evidence:** each frame, the table cell from step 4 gives a number: log P(this observation | object there)
  / P(this observation | clear track), positive if it looks like an object, negative if it looks like clear track.
  It is multiplied by 0.15 (consecutive frames are not independent) and capped at ±2 per frame. The running sum is
  multiplied by 0.97 before each new frame is added, so old frames fade (a memory of about 33 frames, 6.6 s), and is
  kept between −4 and +5.
- **Map penalty:** if the object is within max(8 m, 3 % of its distance) of a mapped bridge, −1.

Then three rules:

1. **Minimum:** a confirmed radar object never goes below 16 %, also for up to 60 s after the radar loses it. (The comment next to this value in `solution/params.py`, line 41, still says 'while the radar still measures it'; it predates v13 and the code is what is described here.) The
   camera can make it a low-confidence report, but cannot make it disappear. (Not at a mapped structure; candidate
   v18 changes this, PR #106.)
2. **Reported** if confidence ≥ 15 %. **Alarm** means confidence ≥ 30 %.
3. **Class:** `person` if confidence ≥ 30 % **and** a separate person score is above 2; otherwise `obstacle`. The
   person score adds +1 for each frame the matched blob is labelled person, −1 for another-thing blob, 0 for
   nothing, fades by 0.97 per frame, and only counts once a person would be at least 14 pixels tall there.

**Example.** A radar object with full radar evidence and no camera evidence: −2 + 1 = −1 → 27 % (reported, no
alarm). If the camera adds +2 over a few frames: −2 + 1 + 2 = +1 → 73 % (alarm). If the camera keeps seeing clear
track (−3): −4 → 2 %, but the minimum keeps it at 16 %.

## The camera-only path (no radar track)

Separate and strict. A blob labelled person, at least 20 pixels tall, within 1.5 m of the track, with its feet
visible, and not explained by any radar object, must be seen in 10 of the last 12 frames (about 2.4 s). Then it is
reported as `person` with a fixed confidence of 0.6 and a distance read from its foot row (less accurate than radar
beyond about 150 m).

## What is not combined today (known gaps, each has a GitHub issue)

- Radar reflection strength is ignored ("big objects first" was never built).
- Only one camera network; no second detector (the comparison of 11 candidates passed none, see #88, #121).
- The map only lowers scores; it never adds evidence, and it knows bridges only, not switches or signals.
- The camera's own distance estimate is used only on the camera-only path, never to correct a radar distance.
- There is no camera-health signal, and a blind camera is not treated as "no evidence": with no rail band every
  frame falls in the cue-table cell `none|na`, which counts against the object (e.g. -0.261 per frame at 20-25 px,
  before the 0.15 discount), so radar objects inside about 400 m sink to the 16 % minimum, as if the camera saw a
  clear track. The `sources` column still says `radar+camera` for them (#166).

Where each number comes from, and whether it was tuned on the ride: `eval/out/magic_numbers.md`.

## When the sources disagree or one of them is bad

There is **no explicit "these sources disagree" check and no per-frame quality flag**. Disagreements are handled
implicitly, by how the score is built. Case by case:

| Situation | What the system does | Measured effect | Weak point |
|---|---|---|---|
| Radar stops measuring an object (hidden, missed reports) | Keeps the object; distance keeps counting down with the odometer; −0.01 log-odds per second; the 16 % minimum holds for up to 60 s, then the object is dropped | Radar faults on the ride: half the reports dropped, an 8 s outage every 30 s, or two track ids swapped changed first alarms by at most 19 m and added no false alarms; a radar clock error of ±0.5 s moved alarms by up to 21 m, gave 0.4 s under alarm (+0.5 s) and doubled the low-confidence reports (−0.5 s) (eval/PRODUCTION_CONDITIONS.md, radar faults) | Dropped silently after 60 s (#125) |
| Radar sees something, camera sees clear track | Camera evidence goes negative and pulls the score down, but the 16 % minimum keeps a low-confidence report; no alarm | Turnout 1 stays at 0.16 on the ride | A real thin or camera-invisible obstacle stays a caution, never an alarm (tripod inside 100 m) |
| Radar sees something, camera sees an unrelated blob at the same picture row | Counted as support: the score goes up | Fake radar objects alarmed in 2 of 9 runs; six fakes 14 s of false alarm (eval/PRODUCTION_CONDITIONS.md section 5); which blob confirmed them was traced only in a few runs (eval/out/q_camera.md) | Main false-alarm cause (A2, A3) |
| Camera sees a person, radar sees nothing | Only the strict camera-only path: 10 of 12 frames, fixed 0.6 | Child from 126 m, adult from 199 m without radar | Range from the picture is up to 25 % off beyond ~150 m |
| A nearer object blocks the camera's view of the spot | Camera gives no evidence ("can't see", not "clear") | Never measured (#127) | A phantom behind a real person was confirmed by the person's body |
| Blob is at the wrong picture row or size for the radar distance | Not paired with that object; the camera reports "nothing there" for it | — | A real object at a slightly wrong row loses its camera support |
| One bad frame (glare, blur) | Limited damage: each frame counts at most ±2 after the 0.15 discount, and old frames fade by 0.97. A frame where the rail band is lost counts as mild "clear track" evidence, not as no evidence | Single-frame flickers rarely change an alarm | Long stretches of bad images are not detected at all (#166) |
| Camera degraded for a long time (dirt, fog, night) | Nothing special. Where the rail band is still found, the evidence is weaker or wrong; where it is lost, every frame counts *against* the object (cell `none\|na` of `solution/cue_llr.json`: -0.065 to -0.944 per frame from 16 px up, settling at about -0.3 to -4), so radar objects inside about 396 m are held at the 16 % minimum, as if the track were clear. `sources` still says `radar+camera` (`confidence.py` counts every frame with cue parts) | Person label 95-205 m under blur / fog / night; dirty lens fails the production test; a dead (black) camera was never tested | No camera-health signal; a blind camera reads as "clear track", not "no evidence" (#166) |
| Train tilts (pitch) or the camera mount drifts | Picture rows corrected by the INS tilt every frame; v16 also tracks a slow mount drift | A 0.25° drift: v15 breaks (95 m, 39.6 s false alarm), v16 recovers (430 m, 1.4 s) | Fast shake: 13.6 s of false alarm (C-issue on shake) |
| Radar object near a mapped bridge | −1 penalty and no 16 % minimum | A radar-only obstacle there never alarms and drops out over the last ~240 m (DECISIONS 55) | Fixed in candidate v18 (PR #106), alarm still missed |
| Camera frames arrive late | Each frame is matched to the train position from 175 ms earlier | The delay itself is uncertain (80-185 ms candidates) | Affects which blob is paired, not the reported distance |

In short: radar gaps are bridged for a while, a camera that disagrees can lower a radar object only to a
low-confidence report and never delete it, the camera alone needs a long consistent run, and single bad frames are
damped. What is missing is an explicit signal that one source is unhealthy and a check that the sources agree on
*where* the object is (beyond the picture row).
