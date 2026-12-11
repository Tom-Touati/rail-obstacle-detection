# N1 (shadow check) and N9 (one body, two echoes): results

Plan and pass rules: `n1_plan.md` (frozen before the first run). Picture: `runs/night/n1_grid.png`. `evaluate.py` was not read or run. Code: `solution_n1/` = `solution_v25/` + `shadow.py` +
about 30 lines in `perception.py` and `crop25.py`. Switches: `N1_SHADOW`, `N9_SIZE` (both 0 = v25: identical rows on scenes A, E, J and the ride with the crop, on A-J without it).

## 1. The mechanism is right
Every blob was compared with the known paste positions ("whose body is it?").
* Scene A, echo on empty track: 21 of 21 whole-frame credits and 146 of 146 far-crop credits were the body of the worker in front of it. After that the echo is hidden and only its old,
  wrong evidence fades: 95 of 151 traced frames. That is why the alarm lasts so long.
* Scene A, switch 2: 42 of 45 whole-frame credits were the bodies of the two nearer persons (37 of them person P2, of whom only the upper body shows).
* Scenes A-J with v25: **38 % of whole-frame credits and 56 % of far-crop credits go to the wrong object**. Three quarters of the wrong far-crop credits are a body nearer than the echo, one
  quarter a body behind it. Switch 2 on the scenes: about 406 nearer bodies, 272 farther ones (mostly the ride's own two persons), 162 background. On the ride: only bodies behind it.

## 2. Whole-frame part, DEV and CHECK variants (false echo behind a person)
| | v25 (whole frame) | N1 | perfect check (true positions) |
|---|---|---|---|
| DEV, 5 variants, seconds of false alarm on the echo | 124.0 | 7.8 | 7.8 |
| CHECK, 5 variants | 109.4 | 47.0 | 4.2 |
N9 alone changes nothing here (123.6 / 109.8 s): the whole-frame matching already uses foot row and size. With the echo in FRONT (6 variants): v25 9.6 DEV / 53.2 CHECK s, N9 9.4 / 53.2, both 0 / 23.2.
The far crop was not run on these 16 variants: no cached crops exist for an added echo, about 1 h of CPU.

Iterations on DEV: 57.2, 46.4, 30.2, 7.8, 7.8 (5 kept), 7.8 s (6 rejected, no gain).
Even the perfect check removes a third of the alarm time of true objects behind others (A-J 270 -> 181 s): those alarms were borrowed from somebody else's body.
N1 fails the no-loss rule: scene D drum 9.0 -> 0.2 s inside 200 m, scene I person 7.8 -> 0 s, scene B person P4 14.0 -> 12.2 s, scene E small block.

## 3. Wider check with the far crop: scenes A-J and the ride
v25's own GPU crop maps were replayed; the replay gives v25's rows exactly (11 of 11 packages, 100 %).

| | v25 | N1 | N9 | N1 + N9 |
|---|---|---|---|---|
| A-J false-alarm seconds | 176.0 | 146.4 | 149.6 | 118.8 |
| of these on switch 2 | 125.2 | 106.4 | 97.4 | 80.4 |
| of these on scene A's empty echo | 42.8 | 16.8 | 39.4 | 15.6 |
| A-J alarm seconds on true objects | 783 | 655 | **837** | 724 |
| A-J wrong person rows | 1332 | 970 | 1250 | 960 |
| ride: switch 2 false-alarm seconds (report only) | 3.6 | **34.6** | 1.0 | 1.0 |
| ride: wrong person rows | 35 | 190 | 46 | 44 |
| ride: first steady alarm near / far person, m | 686 / 657 | 686 / 657 | 686 / 677 | 686 / 677 |
| ride: alarm seconds near / far person | 79.4 / 71.6 | 71.4 / 52.2 | 79.4 / 72.8 | 79.4 / **44.2** |
| ride: tripod alarm seconds | 31.2 | 30.8 | 35.8 | 35.2 |

* **N1 is rejected.** A nearer echo that collected a few credits becomes the "owner" and takes the bodies of real persons behind it: alone it puts switch 2 under alarm for 34.6 s on the ride; with N9 the
  second real person, 25 m behind the first, still falls from 98 % to 24 % at 203 m.
* **N9 alone helps.** Credits to an echo in front of the body: 479 -> 241 in A-J (-49.7 %, the mark was "at least halved"), ride 121 -> 84 (the ride's boxes are only roughly placed).
  Losses of N9: first steady alarm of person P1 in scene A 542 -> 310 m and of person R2 in scene F 549 -> 482 m (alarm time -1.0 and +1.6 s), person_near in I 642 -> 487 m and in G none; gains: the ride's second person in
  C, D, H, I, J 17-158 m earlier (in E 17 m later). So the strict no-loss rule is not met either.

## 4. Is a real person standing ON the switch ever explained away?
Four packages (`SW` in `eval/n1/make_variants.py`), with the far crop: the person's radar track is replaced by a copy of what the radar did for switch 2, and a false echo 30 m behind tries to take
the body. First steady alarm (m) and alarm time (s) of the person:

| person on the switch | v25 | N9 | N1 + N9 | inside 200 m, all versions |
|---|---|---|---|---|
| scene A, person | 568 m, 32.6 s | **280 m**, 29.6 s | 280 m, 29.6 s | 23.8 s, unchanged |
| scene G, person | 518 m, 49.4 s | 502 m, 49.2 s | 507 m, 64.8 s | 23.8 s, unchanged |
| scene F, person | 549 m, 59.6 s | 482 m, 60.4 s | 482 m, 60.4 s | 23.8 s, unchanged |
| scene I, child | 676 m, 19.6 s | 676 m, **14.2 s** | 676 m, 14.2 s | 3.8 s, unchanged |

Never inside 200 m. Between 200 and 600 m, yes at times: the body then goes to the echo 30 m behind (worst for the child, who looks like an adult farther away). An alarm at the person or within 45 m of
him does not become rarer: 42 -> 43, 85 -> 84, 78 -> 82, 63 -> 66 % of the frames. So the alarm moves, it does not vanish; with no second echo nothing can take the body.

## 5. Slow row offset (idea from N14): checked, not built
The offset is systematic. On the ride the body's foot is +4 to +5 px low at 85-285 m (80 % of the pairs have the same sign), about 0 inside 80 m, +0.6 to +1.5 px at 340-500 m. In the pasted
scenes it is -2 to -7 px. But pairs that are safe without the truth (one blob, right size, no second echo) exist on the ride only from about 250 m, after the contest with switch 2 at 340-500 m. At long range in
scenes A and F the "safe" pairs were wrong ones (0 of 7 and 0 of 6 right): the method would learn its own mistakes. Next step: take the offset from the track itself (slope from the INS, rail band), not from the pairs.

## 6. Recommendation
* Do not take N1. It removes real alarms (second person on the ride, drum in scene D), which is worse than the false alarms it removes.
* N9 is a candidate behind its switch for v27, not a pass: it cuts A-J false alarms by 15 % and switch 2 by 22 %, adds 7 % alarm time on true objects and takes the ride's switch-2 alarm from 3.6 to 1.0 s, but two
  single first alarms come later and wrong person rows on the ride rise from 35 to 46.
* With both switches 52 of the remaining 80 s on switch 2 lie in scenes A, B and J. There most of its credits came from a nearer body whose own radar echo is missing or weak (P2, P3, the child, the pole). Deciding between echoes alone cannot solve
  that. Next: let the camera keep its own bodies over time (place on the track, size growth), and let an echo only take a body that is not already one of those.
