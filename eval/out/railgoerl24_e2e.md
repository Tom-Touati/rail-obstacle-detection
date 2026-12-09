RailGoerl24 end-to-end camera check: 60 scenarios with a measurable band; f calibrated on NSZ10_* = 913 px (n = 55, IQR 909-915) at 1280x720

band-derived camera height per scenario: median 2.59 m (range 1.27-2.79); horizon row median 111
scenarios whose band-derived height is > 0.3 m from the median (band merged with a second track or a switch; geometry unusable): Fuzzy-Betrunkene, Fuzzy-KinderMenschengruppe1, Fuzzy-KinderMenschengruppe2, Fuzzy-KinderMenschengruppeBallspielen, Gegenstaende auf Gleis, Gegenstaende auf Gleis2, Gegenstaende auf Gleis3, Gegenstaende auf Gleis4, NSZ_10und40-Kinder, NSZ_10und40und80-Kinder, NSZ_10und40und80-Kleinkind, NSZ_80-Kinder, NSZ_Romy_liegend_statisch, Person-Liegend2_laengs, Person-Liegend_gestuerzt, Person-Liegend_laengs, Person-Liegend_nebenGleis, Person-Liegend_quer, Random Gegenlicht, Vorbeifahren-bei-Gruppen, Weichenstellung

### all scenarios

| nominal distance (test) | n frames | median range from foot row | IQR | |error| <= 10 % | median with far-row horizon (post-hoc diagnostic) |
|---|---|---|---|---|---|
| 10 m | 112 | 10.1 m | 9.8-10.3 | 0.98 | 11.0 m |
| 40 m | 286 | 32.8 m | 30.1-33.9 | 0.03 | 32.2 m |
| 80 m | 729 | 46.3 m | 33.2-52.5 | 0.00 | 47.3 m |

| on-track person, box height px | n | seen on the corridor as a person | as any object |
|---|---|---|---|
| 14-30 | 803 | 0.28 | 0.31 |
| 30-60 | 1641 | 0.44 | 0.48 |
| 60-120 | 576 | 0.67 | 0.68 |
| 120-2000 | 449 | 0.75 | 0.75 |

| scenario tag (on-track persons >= 14 px) | n | seen on the corridor as a person |
|---|---|---|
| backlight | 83 | 0.95 |
| children | 1573 | 0.32 |
| costume | 132 | 0.86 |
| crossing | 450 | 0.58 |
| crouching | 149 | 0.51 |
| d10 | 168 | 0.99 |
| d40 | 286 | 0.69 |
| d80 | 694 | 0.46 |
| d? | 2114 | 0.47 |
| dmix | 207 | 0.02 |
| group | 1654 | 0.45 |
| hivis | 191 | 0.90 |
| lying | 137 | 0.01 |
| objects | 3 | 0.00 |
| train_moving | 16 | 0.12 |

persons 2.5-8 m beside the measured band (>= 14 px, nobody within 2.5 m of the band inside the cue foot-row tolerance): 1400; wrongly put on the corridor: 11 (0.008)

### clean-geometry scenarios only

| nominal distance (test) | n frames | median range from foot row | IQR | |error| <= 10 % | median with far-row horizon (post-hoc diagnostic) |
|---|---|---|---|---|---|
| 10 m | 112 | 10.1 m | 9.8-10.3 | 0.98 | 11.0 m |
| 40 m | 286 | 32.8 m | 30.1-33.9 | 0.03 | 32.2 m |
| 80 m | 727 | 46.3 m | 33.2-52.6 | 0.00 | 47.4 m |

| on-track person, box height px | n | seen on the corridor as a person | as any object |
|---|---|---|---|
| 14-30 | 599 | 0.32 | 0.36 |
| 30-60 | 629 | 0.84 | 0.90 |
| 60-120 | 232 | 0.97 | 0.99 |
| 120-2000 | 226 | 0.99 | 0.99 |

| scenario tag (on-track persons >= 14 px) | n | seen on the corridor as a person |
|---|---|---|
| backlight | 83 | 0.95 |
| costume | 132 | 0.86 |
| crossing | 450 | 0.58 |
| crouching | 149 | 0.51 |
| d10 | 168 | 0.99 |
| d40 | 286 | 0.69 |
| d80 | 692 | 0.46 |
| d? | 540 | 0.90 |
| group | 274 | 0.92 |
| hivis | 191 | 0.90 |

persons 2.5-8 m beside the measured band (>= 14 px, nobody within 2.5 m of the band inside the cue foot-row tolerance): 965; wrongly put on the corridor: 9 (0.009)
