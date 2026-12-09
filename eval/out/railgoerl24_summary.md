RailGoerl24: 5993 frames, 16490 person boxes (resized to 1280x720)

| box height px | n | recall (person pixels on >= 50 % of the box rows; lying: rows or columns) |
|---|---|---|
| 0-14 | 602 | 0.11 |
| 14-30 | 3723 | 0.58 |
| 30-60 | 7482 | 0.77 |
| 60-120 | 2451 | 0.99 |
| 120-2000 | 1914 | 1.00 |

| scenario tag | n boxes (untruncated, >= 14 px) | recall | median box height px |
|---|---|---|---|
| backlight | 720 | 0.91 | 58 |
| beside_track | 64 | 0.64 | 40 |
| children | 7367 | 0.75 | 37 |
| costume | 252 | 0.93 | 90 |
| crossing | 1725 | 0.83 | 44 |
| crouching | 498 | 0.84 | 41 |
| d10 | 683 | 0.99 | 154 |
| d40 | 2051 | 0.78 | 40 |
| d80 | 1477 | 0.69 | 25 |
| d? | 10971 | 0.79 | 37 |
| dmix | 388 | 0.94 | 60 |
| group | 9025 | 0.79 | 37 |
| hivis | 1263 | 0.96 | 38 |
| lying | 510 | 0.61 | 40 |
| objects | 79 | 0.99 | 103 |
| train_moving | 444 | 0.91 | 40 |

person blobs >= 14 px tall matching no annotated person: 1923 in 5993 frames (0.321 per frame; the annotation is "partial", so some may be real people)

| bicycle scenario | n boxes | non-background on >= 50 % of box rows | mean share of box labelled Rail Track | median box height px |
|---|---|---|---|---|
| Fuzzy-KinderMenschengruppeBallspielen | 1 | 1.00 | 0.01 | 16 |
| Gegenstaende auf Gleis2 | 82 | 0.77 | 0.68 | 47 |
| Gegenstaende auf Gleis3 | 65 | 0.11 | 0.91 | 31 |
