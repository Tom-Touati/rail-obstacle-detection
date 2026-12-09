# Leave-one-person-out

Cue table recalibrated on one person, scored on the other (conf >= 0.3 unless noted).

| table calibrated on | scored person | first det. m (any) | first as person m | first conf>=0.3 m | cov 200-400 (any) | cov 200-400 (>=0.3) | cov 400-700 (>=0.3) | FA frames >=0.3 |
|---|---|---|---|---|---|---|---|---|
| both (submitted) | person_far | 946.3 | 426.6 | 426.6 | 146/146 | 146/146 | 17/179 | 27 |
| near person only | person_far | 946.3 | 426.6 | 426.6 | 146/146 | 146/146 | 17/179 | 15 |
| both (submitted) | person_near | 802.0 | 437.0 | 443.7 | 144/144 | 144/144 | 27/179 | 27 |
| far person only | person_near | 802.0 | 437.0 | 440.3 | 144/144 | 144/144 | 24/179 | 34 |

Reading: holding one person out of the recalibration leaves the held-out person's first detection, first person row and 200-400 m coverage unchanged; alarm false-alarm frames move 15-34 (submission 27). The in-sample step (#18) is not what makes the people detectable.
