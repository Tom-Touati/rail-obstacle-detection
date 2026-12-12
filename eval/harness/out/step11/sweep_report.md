default (v29_s10bh): 649 / 576 m

| part | number | default | set on | values tried: near / far at 1 x (FA s/min at 0.30; * = 'switch' on a worker or the tripod) | holds over |
|---|---|---|---|---|---|
| far crop | Z_MAX (m) | 700 | v25, reasoning (the radar range where a body is 4-12 rows high) | 490: 477 / 465 (0.20); 560: 536 / 479 (0.20) | 700 to 700 |
| far crop | Z_MIN (m) | 200 | v25, reasoning | 140: 649 / 576 (0.20); 160: 649 / 576 (0.20); 240: 649 / 576 (0.20); 260: 649 / 576 (0.20) | 140 to 260 (all tried) |
| far crop | score threshold | 0.00294488 | v25 table: DEV half of its far set | 0.00206: 671 / 580 (0.20); 0.00236: 654 / 576 (0.20); 0.00353: 646 / 576 (0.20); 0.00383: 646 / 576 (0.20); 0.0088: 541 / 538 (0.20); 0.029: 556 / 502 (0.20) | 0.00206 to 0.00294488 |
| far crop | term (factor on the table) | 1 | v25 table: DEV half of its far set | 0.7: 499 / 492 (0.20); 0.8: 646 / 573 (0.20); 1.2: 649 / 576 (0.20); 1.3: 659 / 576 (0.20) | 1 to 1.3 |
| far crop | person label trusted from (rows) | 14 | v16, reasoning + ride | 10: 646 / 571 (0.20); 11: 646 / 571 (0.20); 17: 649 / 576 (0.20); 18: 649 / 576 (0.20) | 14 to 18 |
| far crop | HK = f x 1.7 m: the body box (px m) | 7913.5 | reasoning: an adult | 5540: 677 / 635 (0.20); 6330: 677 / 576 (0.20); 9500: 551 / 448 (0.20); 10290: 509 / 430 (0.20) | 5540 to 7913.5 |
| order rule | REL (second body at least this share of the best) | 0.3 | ride | 0.2: 666 / 576 (0.20); 0.24: 652 / 576 (0.20); 0.36: 617 / 576 (0.20); 0.4: 575 / 571 (0.20) | 0.2 to 0.3 |
| order rule | PEAKS (bodies per crop) | 3 | reasoning (two workers + one) | 1: 551 / 427 (0.20); 2: 649 / 576 (0.20); 4: 649 / 576 (0.20) | 2 to 4 |
| order rule | CLUSTER (same column, body heights) | 0.35 | v25's person box width | 0.25: 649 / 576 (0.20); 0.28: 649 / 576 (0.20); 0.42: 649 / 576 (0.20); 0.46: 649 / 576 (0.20) | 0.25 to 0.46 (all tried) |
| order rule | HIST (pictures) | 15 | ride | 10: 659 / 576 (0.20); 12: 659 / 576 (0.20); 18: 647 / 571 (0.20); 20: 647 / 563 (0.20) | 10 to 15 |
| order rule | MIN_N (pictures) | 5 | ride | 3: 649 / 576 (0.20); 4: 649 / 576 (0.20); 6: 649 / 576 (0.20); 7: 649 / 576 (0.20) | 3 to 7 (all tried) |
| order rule | ABOVE (rows) | 2 | ride | 1: 607 / 643 (0.20); 1.4: 657 / 637 (0.20); 1.6: 657 / 576 (0.20); 2.4: 649 / 576 (0.20); 2.6: 649 / 573 (0.20); 3: 647 / 526 (0.20) | 1.4 to 2.4 |
| order rule | GATE_K (row tolerances) | 2 | v25's tolerance doubled: reasoning | 1.4: 649 / 576 (0.20); 1.6: 649 / 576 (0.20); 2.4: 649 / 576 (0.20); 2.6: 649 / 576 (0.20) | 1.4 to 2.6 (all tried) |
| hold | far_hold (share of recent pictures) | 0.4 | ride | 0.1: 667 / 576 (0.20); 0.2: 667 / 576 (0.20); 0.28: 666 / 576 (0.20); 0.32: 657 / 576 (0.20); 0.48: 649 / 576 (0.20); 0.52: 649 / 576 (0.20); 0.6: 649 / 573 (0.20); 0.7: 551 / 563 (0.20) | 0.1 to 0.52 |
| hold | EMA (memory per picture) | 0.8 | reasoning (1 s = the continuity gap) | 0.7: 649 / 576 (0.20); 0.75: 649 / 576 (0.20); 0.85: 649 / 576 (0.20); 0.9: 649 / 576 (0.20) | 0.7 to 0.9 (all tried) |
| switch class | ROW_M (m of track per row) | 20 | ride (sweep) | 5: 649 / 453 (0.20); 8: 649 / 453 (0.20); 10: 649 / 453 (0.20); 13: 649 / 453 (0.20); 14: 649 / 453 (0.20); 16: 649 / 475 (0.20); 17: 649 / 475 (0.20); 18: 649 / 475 (0.20); 19: 649 / 479 (0.20); 21: 649 / 576 (0.20); 22: 649 / 576 (0.20); 23: 444 / 576 (0.20*); 24: 444 / 576 (0.20*); 26: 444 / 576 (0.20*); 28: 444 / 576 (0.20*); 30: 444 / 489 (0.20*) | 20 to 22 |
| switch class | OBJ_WIN (pictures) | 20 | ride (sweep) | 14: 649 / 576 (0.20); 16: 649 / 576 (0.20); 24: 649 / 576 (0.20); 26: 649 / 576 (0.20) | 14 to 26 (all tried) |
| switch class | OBJ_N (pictures) | 2 | ride | 1: 649 / 576 (0.20); 3: 649 / 576 (0.20) | 1 to 3 (all tried) |
| switch class | OBJ_KEEP (pictures) | 5 | ride | 3: 649 / 576 (0.20); 4: 649 / 576 (0.20); 6: 649 / 576 (0.20); 7: 649 / 576 (0.20) | 3 to 7 (all tried) |
| switch class | OFF (rows) | 3.4 | ride: the workers' own lowest row | 0: 649 / 576 (0.20); 1: 649 / 576 (0.20); 1.7: 649 / 576 (0.20); 2.4: 649 / 576 (0.20); 2.7: 649 / 576 (0.20); 4.1: 649 / 576 (0.20); 4.4: 649 / 576 (0.20); 5.1: 649 / 576 (0.20*); 6: 397 / 576 (0.20*) | 0 to 4.4 |
| switch class | ROW_TOL (rows) | 2 | ride: the workers' spread | 1.4: 649 / 576 (0.20); 1.6: 649 / 576 (0.20); 2.4: 649 / 576 (0.20); 2.6: 649 / 576 (0.20) | 1.4 to 2.6 (all tried) |
| switch class | SIG_R (rows) | 1 | ride | 0.7: 649 / 576 (0.20); 0.8: 649 / 576 (0.20); 1.2: 649 / 576 (0.20); 1.3: 649 / 576 (0.20) | 0.7 to 1.3 (all tried) |
| switch class | SIG_D (rows) | 3 | ride (picture jump 3-8 rows) | 2.1: 649 / 576 (0.20); 2.4: 649 / 576 (0.20); 3.6: 649 / 576 (0.20); 3.9: 649 / 576 (0.20) | 2.1 to 3.9 (all tried) |
| switch class | FREE (cost of an unpaired piece) | 4 | ride | 2.8: 649 / 576 (0.20); 3.2: 649 / 576 (0.20); 4.8: 649 / 576 (0.20); 5.2: 649 / 576 (0.20) | 2.8 to 5.2 (all tried) |
| switch class | PIECE_P (person probability) | 0.5 | reasoning (0.5), 0.2 tried on the ride | 0.35: 649 / 576 (0.20); 0.4: 649 / 576 (0.20); 0.6: 649 / 576 (0.20*); 0.65: 410 / 576 (0.20*) | 0.35 to 0.5 |
| switch class | CORR (m) | 1.6 | v16's corridor | 1.1: 649 / 576 (0.20); 1.3: 649 / 576 (0.20); 1.9: 649 / 576 (0.20); 2.1: 649 / 576 (0.20) | 1.1 to 2.1 (all tried) |
| switch class | NEAR (m) | 15 | ride + RailGoerl24 DEV | 10.5: 649 / 459 (0.20); 12: 649 / 459 (0.20); 18: 649 / 576 (0.20); 19.5: 649 / 576 (0.20) | 15 to 19.5 |
| switch class | BEYOND (m) | 60 | ride + RailGoerl24 DEV | 42: 649 / 576 (0.20); 48: 649 / 576 (0.20); 72: 649 / 576 (0.20); 78: 649 / 576 (0.20) | 42 to 78 (all tried) |
| switch class | WIDE (track widths) | 1.35 | ride + RailGoerl24 DEV | 0.95: 649 / 576 (0.20); 1.08: 649 / 576 (0.20); 1.62: 649 / 475 (0.20); 1.76: 649 / 453 (0.20) | 0.95 to 1.35 |
| switch class | GROW (m) | 0.5 | ride + RailGoerl24 DEV | 0.35: 649 / 576 (0.20); 0.4: 649 / 576 (0.20); 0.6: 649 / 576 (0.20); 0.65: 649 / 576 (0.20) | 0.35 to 0.65 (all tried) |
| switch class | GAP_NEAR (m) | 1 | ride + RailGoerl24 DEV | 0.7: 649 / 576 (0.20); 0.8: 649 / 576 (0.20); 1.2: 649 / 576 (0.20); 1.3: 649 / 576 (0.20) | 0.7 to 1.3 (all tried) |
| switch class | GAP_GROW (m) | 0.8 | ride + RailGoerl24 DEV | 0.56: 649 / 576 (0.20); 0.64: 649 / 576 (0.20); 0.96: 649 / 576 (0.20); 1.04: 649 / 576 (0.20) | 0.56 to 1.04 (all tried) |
| switch class | KV (of 9 crops) | 6 | ride + RailGoerl24 DEV | 4: 649 / 576 (0.20); 5: 649 / 576 (0.20); 7: 649 / 576 (0.20); 8: 649 / 576 (0.20) | 4 to 8 (all tried) |
| switch class | CELL (m) | 5 | step 4 (forks.py) | 3.5: 649 / 479 (0.20); 4: 649 / 479 (0.20); 6: 649 / 576 (0.20); 6.5: 649 / 479 (0.20) | 5 to 6 |
| switch class | NEED (pictures) | 3 | step 4 (forks.py) | 2: 649 / 576 (0.20); 4: 649 / 479 (0.20) | 2 to 3 |
| switch class | MIN_BAND_PX (px) | 6 | RailGoerl24 DEV | 4.2: 649 / 576 (0.20); 4.8: 649 / 576 (0.20); 7.2: 649 / 576 (0.20); 7.8: 649 / 576 (0.20) | 4.2 to 7.8 (all tried) |
