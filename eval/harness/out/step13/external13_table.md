
DEV, single picture, simulated radar place. Per px per metre (8-12 | 12-20 | 20-40 | 40-80 | 80+).

| group | n | thing z above the zone's clutter | a standing piece on the thing: any / the best | IoU with the label box: threshold piece / GrabCut | piece height / label height (median) | false standing pieces per picture |
|---|---|---|---|---|---|---|
| person on our band (RailGoerl24) | 100 / 96 / 100 / 49 / 100 | 53 % / 44 % / 27 % / 31 % / 47 % | 67 / 61 % / 64 / 61 % / 48 / 47 % / 33 / 33 % / 40 / 37 % | 0.4 / 0.4 ; 0.4 / 0.3 ; 0.7 / 0.5 ; 0.3 / 0.3 ; 0.6 / 0.3 | 0.9 / 0.9 / 1.0 / 1.0 / 1.0 | 2.3 / 2.5 / 2.0 / 1.8 / 1.2 |
| non-person object on our band (RailGoerl24) | - / - / - / 5 / 12 | - / - / - / 0 % / 0 % | - / - / - / 20 / 0 % / 0 / 0 % | - ; - ; - ; 0.6 / 0.5 ; - / - | - / - / - / 1.2 / - | - / - / - / 2.2 / 0.5 |
| nothing there: clear (n: pictures with >= 1 standing piece, pieces per picture) | - / 25: 100 %, 3.9 / 100: 93 %, 3.2 / 100: 83 %, 2.3 / 78: 86 %, 2.2 | | | | | |
| nothing there: parallel (n: pictures with >= 1 standing piece, pieces per picture) | - / - / 44: 91 %, 3.0 / 59: 95 %, 2.6 / 30: 0 %, 0.0 | | | | | |
| nothing there: switch (n: pictures with >= 1 standing piece, pieces per picture) | - / 69: 100 %, 4.1 / 100: 98 %, 2.8 / 100: 89 %, 2.2 / 57: 91 %, 2.4 | | | | | |
| nothing there: branch (n: pictures with >= 1 standing piece, pieces per picture) | - / 32: 97 %, 3.8 / 100: 93 %, 2.8 / 88: 93 %, 2.7 / 42: 36 %, 0.8 | | | | | |

DEV: named right, % of all samples of the cell (a view on a segmented piece counts as not named when there is no piece; in brackets: of the samples whose best piece sits on the thing). Negatives: named anything.

| view | person on our band (RailGoerl24) | non-person object on our band (RailGoerl24) | person beside the band (OSDaR23) | pole (OSDaR23) | clear | switch + branch |
|---|---|---|---|---|---|---|
| a_thr | 21 (34) / 19 (31) / 31 (66) / 0 (0) / 32 (86) | - / - / - / 0 / 0 | - / - / - / - / - | - / - / - / - / - | - / 0 / 6 / 6 / 3 | - / 8 / 8 / 8 / 4 |
| a_thr_2 | 31 (48) / 23 (37) / 38 (70) / 14 (0) / 30 (78) | - / - / - / 0 / 0 | - / - / - / - / - | - / - / - / - / - | - / 0 / 5 / 5 / 3 | - / 2 / 4 / 2 / 4 |
| lab_a | 23 / 24 / 70 / 47 / 68 | - / - / - / 0 / 0 | - / - / - / - / - | - / - / - / - / - | - / 0 / 0 / 0 / 0 | - / 0 / 0 / 0 / 0 |
| lab_a_2 | 59 / 33 / 71 / 47 / 63 | - / - / - / 0 / 0 | - / - / - / - / - | - / - / - / - / - | - / 0 / 0 / 0 / 0 | - / 0 / 0 / 0 / 0 |
| lab_pc | 48 / 52 / 76 / 65 / 87 | - / - / - / 0 / 0 | - / - / - / - / - | - / - / - / - / - | - / 0 / 0 / 0 / 0 | - / 0 / 0 / 0 / 0 |
| lab_pc_2 | 64 / 45 / 60 / 47 / 50 | - / - / - / 0 / 0 | - / - / - / - / - | - / - / - / - / - | - / 0 / 0 / 0 / 0 | - / 0 / 0 / 0 / 0 |
| lab_ring | 75 / 74 / 94 / 88 / 86 | - / - / - / 20 / 0 | - / - / - / - / - | - / - / - / - / - | - / 0 / 0 / 0 / 0 | - / 0 / 0 / 0 / 0 |
| lab_ring_2 | 60 / 70 / 91 / 78 / 70 | - / - / - / 20 / 8 | - / - / - / - / - | - / - / - / - / - | - / 0 / 0 / 0 / 0 | - / 0 / 0 / 0 / 0 |
| pc | 43 (59) / 27 (41) / 41 (72) / 10 (19) / 40 (92) | - / - / - / 0 / 0 | - / - / - / - / - | - / - / - / - / - | - / 4 / 5 / 6 / 6 | - / 3 / 4 / 5 / 11 |
| pc_2 | 48 (64) / 40 (42) / 41 (57) / 20 (0) / 32 (73) | - / - / - / 0 / 0 | - / - / - / - / - | - / - / - / - / - | - / 0 / 3 / 1 / 1 | - / 5 / 2 / 3 / 0 |
| ring | 42 (61) / 30 (44) / 42 (85) / 22 (62) / 37 (97) | - / - / - / 0 / 0 | - / - / - / - / - | - / - / - / - / - | - / 12 / 11 / 8 / 8 | - / 8 / 10 / 13 / 13 |
| ring_2 | 45 (54) / 38 (42) / 46 (70) / 22 (19) / 39 (95) | - / - / - / 0 / 0 | - / - / - / - / - | - / - / - / - / - | - / 8 / 9 / 4 / 4 | - / 3 / 4 / 5 / 4 |
| sys | 38 / 39 / 64 / 51 / 77 | - / - / - / 20 / 8 | - / - / - / - / - | - / - / - / - / - | - / 0 / 1 / 1 / 1 | - / 7 / 4 / 2 / 1 |

HELD, single picture, simulated radar place. Per px per metre (8-12 | 12-20 | 20-40 | 40-80 | 80+).

| group | n | thing z above the zone's clutter | a standing piece on the thing: any / the best | IoU with the label box: threshold piece / GrabCut | piece height / label height (median) | false standing pieces per picture |
|---|---|---|---|---|---|---|
| person on our band (RailGoerl24) | 34 / 69 / 100 / 28 / 44 | 94 % / 58 % / 25 % / 57 % / 66 % | 50 / 50 % / 74 / 71 % / 47 / 41 % / 21 / 18 % / 45 / 32 % | 0.5 / 0.5 ; 0.5 / 0.4 ; 0.6 / 0.4 ; 0.2 / 0.2 ; 0.4 / 0.2 | 1.1 / 1.0 / 0.9 / 0.5 / 0.8 | 3.2 / 2.9 / 2.3 / 1.9 / 2.0 |
| person beside the band (OSDaR23) | - / - / 100 / 86 / - | - / - / 34 % / 47 % / - | - / - / 49 / 20 % / 15 / 3 % / - | - ; - ; 0.1 / 0.0 ; 0.2 / 0.3 ; - | - / - / 0.4 / 0.4 / - | - / - / 2.3 / 1.0 / - |
| pole (OSDaR23) | - / 34 / 100 / 100 / 55 | - / 65 % / 4 % / 41 % / 24 % | - / 65 / 56 % / 20 / 9 % / 22 / 9 % / 5 / 5 % | - ; 0.0 / 0.0 ; 0.0 / 0.0 ; 0.1 / 0.0 ; 0.0 / 0.1 | - / 0.1 / 0.1 / 0.2 / 0.8 | - / 1.9 / 1.9 / 1.1 / 0.4 |
| nothing there: clear (n: pictures with >= 1 standing piece, pieces per picture) | - / - / 24: 42 %, 0.8 / 51: 65 %, 1.0 / 1: 0 %, 0.0 | | | | | |
| nothing there: parallel (n: pictures with >= 1 standing piece, pieces per picture) | - / - / - / - / - | | | | | |
| nothing there: switch (n: pictures with >= 1 standing piece, pieces per picture) | 16: 44 %, 0.4 / 25: 60 %, 1.0 / 30: 93 %, 1.9 / 21: 90 %, 2.2 / 12: 83 %, 1.5 | | | | | |
| nothing there: branch (n: pictures with >= 1 standing piece, pieces per picture) | 16: 100 %, 3.4 / 24: 83 %, 2.1 / 6: 100 %, 2.2 / 2: 100 %, 1.0 / 1: 100 %, 4.0 | | | | | |

HELD: named right, % of all samples of the cell (a view on a segmented piece counts as not named when there is no piece; in brackets: of the samples whose best piece sits on the thing). Negatives: named anything.

| view | person on our band (RailGoerl24) | non-person object on our band (RailGoerl24) | person beside the band (OSDaR23) | pole (OSDaR23) | clear | switch + branch |
|---|---|---|---|---|---|---|
| a_thr | 12 (24) / 33 (47) / 38 (93) / 7 (40) / 34 (100) | - / - / - / - / - | - / - / 0 (0) / 0 (0) / - | - / 0 (0) / 5 (0) / 3 (0) / 0 (0) | - / - / 4 / 2 / 0 | 0 / 4 / 6 / 4 / 8 |
| a_thr_2 | 24 (47) / 51 (69) / 38 (93) / 14 (60) / 30 (86) | - / - / - / - / - | - / - / 0 (0) / 0 (0) / - | - / 0 (0) / 0 (0) / 3 (0) / 0 (0) | - / - / 0 / 4 / 0 | 0 / 6 / 0 / 0 / 0 |
| lab_a | 18 / 45 / 90 / 96 / 91 | - / - / - / - / - | - / - / 0 / 1 / - | - / 0 / 0 / 6 / 27 | - / - / 0 / 0 / 0 | 0 / 0 / 0 / 0 / 0 |
| lab_a_2 | 50 / 61 / 90 / 96 / 89 | - / - / - / - / - | - / - / 0 / 0 / - | - / 0 / 7 / 15 / 38 | - / - / 0 / 0 / 0 | 0 / 0 / 0 / 0 / 0 |
| lab_pc | 56 / 86 / 97 / 100 / 95 | - / - / - / - / - | - / - / 0 / 2 / - | - / 0 / 0 / 3 / 9 | - / - / 0 / 0 / 0 | 0 / 0 / 0 / 0 / 0 |
| lab_pc_2 | 53 / 77 / 79 / 93 / 75 | - / - / - / - / - | - / - / 0 / 0 / - | - / 0 / 0 / 7 / 9 | - / - / 0 / 0 / 0 | 0 / 0 / 0 / 0 / 0 |
| lab_ring | 68 / 91 / 99 / 100 / 98 | - / - / - / - / - | - / - / 16 / 5 / - | - / 0 / 0 / 10 / 29 | - / - / 0 / 0 / 0 | 0 / 0 / 0 / 0 / 0 |
| lab_ring_2 | 65 / 78 / 89 / 100 / 93 | - / - / - / - / - | - / - / 14 / 2 / - | - / 0 / 0 / 16 / 36 | - / - / 0 / 0 / 0 | 0 / 0 / 0 / 0 / 0 |
| pc | 38 (76) / 65 (92) / 43 (98) / 25 (100) / 36 (100) | - / - / - / - / - | - / - / 0 (0) / 0 (0) / - | - / 0 (0) / 0 (0) / 0 (0) / 0 (0) | - / - / 0 / 8 / 0 | 0 / 0 / 8 / 0 / 15 |
| pc_2 | 38 (65) / 64 (82) / 40 (71) / 50 (100) / 30 (86) | - / - / - / - / - | - / - / 0 (0) / 0 (0) / - | - / 0 (0) / 0 (0) / 0 (0) / 0 (0) | - / - / 0 / 0 / 0 | 0 / 0 / 0 / 0 / 0 |
| ring | 29 (53) / 67 (94) / 41 (98) / 18 (80) / 34 (100) | - / - / - / - / - | - / - / 1 (0) / 0 (0) / - | - / 0 (0) / 0 (0) / 3 (0) / 0 (0) | - / - / 0 / 8 / 0 | 0 / 2 / 17 / 26 / 38 |
| ring_2 | 41 (71) / 68 (90) / 51 (93) / 29 (20) / 27 (79) | - / - / - / - / - | - / - / 1 (0) / 0 (0) / - | - / 0 (0) / 0 (0) / 0 (0) / 0 (0) | - / - / 0 / 4 / 0 | 0 / 4 / 3 / 4 / 15 |
| sys | 32 / 71 / 82 / 89 / 84 | - / - / - / - / - | - / - / 0 / 3 / - | - / 0 / 0 / 0 / 2 | - / - / 0 / 2 / 0 | 9 / 10 / 8 / 0 / 0 |
