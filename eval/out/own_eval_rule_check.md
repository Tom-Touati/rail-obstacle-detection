# own_eval first-sustained rule check (DECISIONS #51)

Command: `python eval/own_eval.py results.csv --tag <scratch>` (default, legacy rule) and the same with `--fixed-sustained`;
results.csv = submitted v15; conf >= 0, as_person; scratch outputs deleted afterwards.

| rule | person | first detection m | first sustained m |
|---|---|---|---|
| legacy (window start), default | near | 437.0 | 438.7 |
| legacy (window start), default | far | 426.6 | 428.3 |
| first matched frame (#51), --fixed-sustained | near | 437.0 | 437.0 |
| first matched frame (#51), --fixed-sustained | far | 426.6 | 426.6 |

Mean of the two people's first sustained range: legacy 433.5 m (the cited ~434), fixed 431.8 m.
