# N6 / N7: tables as printed by eval/n6/score.py

### N7 DEV: samples above 0.05

| crop | persons 450-800 m | of these real video | 250-450 m | clear of 150 | drawn objects | dark background 450-800 m | 250-450 m | every real person 450 / 600 / 750 m |
|---|---|---|---|---|---|---|---|---|
| x4 | 10/24 | 8/10 | 20/24 | 0 (max 0.016) | 0/15 | 16/16 | 13/13 | 17/17 13/17 10/17 |
| x4p | 10/24 | 8/10 | 21/24 | 0 (max 0.017) | 0/15 | 15/16 | 13/13 | 16/17 14/17 10/17 |
| x4c | 11/24 | 8/10 | 21/24 | 0 (max 0.018) | 0/15 | 13/16 | 13/13 | 17/17 16/17 14/17 |
| x8 | 8/24 | 6/10 | 20/24 | 0 (max 0.038) | 0/15 | 16/16 | 13/13 | 17/17 13/17 9/17 |
| x8p | 8/24 | 6/10 | 21/24 | 0 (max 0.023) | 0/15 | 16/16 | 13/13 | 17/17 16/17 12/17 |
| x8c | 11/24 | 7/10 | 21/24 | 0 (max 0.025) | 0/15 | 13/16 | 13/13 | 17/17 15/17 13/17 |

persons median score 450-800 m: x4 0.018, x4p 0.023, x4c 0.030, x8 0.015, x8p 0.009, x8c 0.032

picked: x4c DEV part of the pass rule (+4, at most 1 clear): False

### N7 CHECK: samples above 0.05

| crop | persons 450-800 m | of these real video | 250-450 m | clear of 150 | drawn objects | dark background 450-800 m | 250-450 m | every real person 450 / 600 / 750 m |
|---|---|---|---|---|---|---|---|---|
| x4 | 13/24 | 8/10 | 22/24 | 0 (max 0.014) | 0/15 | 28/30 | 27/27 | 7/8 5/8 4/8 |
| x4c | 12/24 | 8/10 | 22/24 | 0 (max 0.008) | 0/15 | 24/30 | 27/27 | 7/8 6/8 4/8 |

persons median score 450-800 m: x4 0.092, x4c 0.084

### N6 DEV (x4)
x4 {"threshold": 0.3, "near": {"ln_score": [-7.4571, -6.3584, -5.2072, -4.2586, -3.4539, -2.6492, -1.956, -1.3296, -0.7032], "llr": [-3.882, -2.938, -0.856, 0.133, 0.133, 0.133, 0.789, 2.986, 5.067], "cap": 5.53, "n_person": 37, "n_clear": 1000, "person_bins": [0, 0, 1, 2, 1, 0, 0, 4, 29], "clear_bins": [587, 228, 85, 30, 38, 18, 5, 5, 4]}, "far": {"ln_score": [-7.4571, -6.3584, -5.2072, -4.2586, -3.4539, -2.6492, -1.956, -1.3296, -0.7032], "llr": [-1.654, -1.654, 0.303, 0.303, 0.382, 1.115, 2.328, 3.552, 4.287], "cap": 5.11, "n_person": 40, "n_clear": 1000, "person_bins": [5, 1, 5, 1, 2, 2, 2, 8, 14], "clear_bins": [587, 228, 85, 30, 38, 18, 5, 5, 4]}}

**x4**, 1000 fresh clear places

| rule | clear places firing | ride / OSDaR23 / RailGoerl24 | persons beyond 250 m | real video persons (far set) | dark background | every real person |
|---|---|---|---|---|---|---|
| v25 step, 0.0029 | 189 | 50 / 59 / 80 | 42/48 | 19/20 | 29/29 | 64/68 |
| 0.02 | 70 | 10 / 21 / 39 | 33/48 | 18/20 | 29/29 | 61/68 |
| N6 strong, 0.3 | 5 | 0 / 1 / 4 | 22/48 | 12/20 | 25/29 | 34/68 |
| 0.1 | 14 | 1 / 5 / 8 | 29/48 | 17/20 | 28/29 | 52/68 |
| 0.2 | 9 | 1 / 2 / 6 | 27/48 | 15/20 | 28/29 | 39/68 |

persons > threshold per range (250-350, 350-450, 450-600, 600-800): 10/12, 8/12, 3/12, 1/12
Cllr, far-set persons: v25 step 0.831, graded 0.487, graded with floor 0 0.725
Cllr, with dark background: v25 step 0.818, graded 0.379, graded with floor 0 0.661
evidence summed over the clear places (positive part): v25 342.4, graded 75.3
highest clear places: 12_00001890/609,241 Z 731 0.649; 50_00001740/1016,221 Z 442 0.399; 14_00001080/966,328 Z 518 0.384; 58_00005880/1067,223 Z 447 0.361; 3_fire_site_3.2/5/X159Y+4 Z 705 0.324; 15_00000660/763,230 Z 471 0.284; 40_00003390/352,294 Z 655 0.279; ride@146+95 Z 625 0.266
x4:3 {"threshold": 0.2, "near": {"ln_score": [-7.4571, -6.3584, -5.2072, -4.2586, -3.4539, -2.6492, -1.956, -1.3296, -0.7032], "llr": [-3.477, -2.703, -0.531, 0.332, 0.661, 1.81, 2.178, 5.15, 5.15], "cap": 5.15, "n_person": 24, "n_clear": 750, "person_bins": [0, 0, 1, 1, 1, 1, 1, 3, 16], "clear_bins": [428, 197, 67, 28, 20, 6, 4, 0, 0]}, "far": {"ln_score": [-7.4571, -6.3584, -5.2072, -4.2586, -3.4539, -2.6492, -1.956, -1.3296, -0.7032], "llr": [-1.28, -0.757, 0.317, 0.539, 0.539, 1.81, 3.477, 4.245, 4.245], "cap": 4.24, "n_person": 24, "n_clear": 750, "person_bins": [4, 3, 3, 3, 0, 1, 5, 3, 2], "clear_bins": [428, 197, 67, 28, 20, 6, 4, 0, 0]}}

**x4:3**, 750 fresh clear places

| rule | clear places firing | ride / OSDaR23 / RailGoerl24 | persons beyond 250 m | real video persons (far set) | dark background | every real person |
|---|---|---|---|---|---|---|
| v25 step, 0.0021 | 170 | 93 / 77 / 0 | 43/48 | 20/20 | 0/0 | 66/68 |
| 0.02 | 30 | 9 / 21 / 0 | 33/48 | 18/20 | 0/0 | 63/68 |
| N6 strong, 0.2 | 0 | 0 / 0 / 0 | 24/48 | 12/20 | 0/0 | 41/68 |
| 0.1 | 4 | 1 / 3 / 0 | 30/48 | 18/20 | 0/0 | 51/68 |
| 0.2 | 0 | 0 / 0 / 0 | 24/48 | 12/20 | 0/0 | 41/68 |

persons > threshold per range (250-350, 350-450, 450-600, 600-800): 10/12, 9/12, 4/12, 1/12
Cllr, far-set persons: v25 step 0.858, graded 0.433, graded with floor 0 0.689
Cllr, with dark background: v25 step 0.858, graded 0.433, graded with floor 0 0.689
evidence summed over the clear places (positive part): v25 312.6, graded 53.3
highest clear places: 3_fire_site_3.2/5/X159Y+4 Z 705 0.177; ride@146+95 Z 625 0.160; 18_vegetation_switch_18.1/8/X113Y+6 Z 671 0.129; 3_fire_site_3.2/9/X152Y+9 Z 289 0.111; ride@354-232 Z 304 0.096; 14_signals_station_14.1/7/X190Y-22 Z 455 0.077; ride@124-214 Z 375 0.075; ride@10+105 Z 720 0.073

### N6 CHECK (x4)

**x4**, 1000 fresh clear places

| rule | clear places firing | ride / OSDaR23 / RailGoerl24 | persons beyond 250 m | real video persons (far set) | dark background | every real person |
|---|---|---|---|---|---|---|
| v25 step, 0.0029 | 121 | 37 / 51 / 33 | 38/48 | 19/20 | 56/57 | 27/32 |
| 0.02 | 24 | 5 / 11 / 8 | 36/48 | 18/20 | 56/57 | 24/32 |
| 0.05 | 15 | 2 / 8 / 5 | 35/48 | 18/20 | 55/57 | 23/32 |
| N6 strong, 0.3 | 1 | 0 / 0 / 1 | 25/48 | 16/20 | 48/57 | 20/32 |
| 0.1 | 8 | 1 / 4 / 3 | 34/48 | 18/20 | 52/57 | 22/32 |
| 0.2 | 3 | 0 / 2 / 1 | 27/48 | 17/20 | 50/57 | 20/32 |

persons > threshold per range (250-350, 350-450, 450-600, 600-800): 12/12, 7/12, 4/12, 2/12
Cllr, far-set persons: v25 step 0.798, graded 0.476, graded with floor 0 0.669
Cllr, with dark background: v25 step 0.764, graded 0.314, graded with floor 0 0.606
evidence summed over the clear places (positive part): v25 217.3, graded 34.4
highest clear places: 17_00000450/134,283 Z 699 0.447; 15_construction_vehicle_15.1/6/X177Y-5 Z 421 0.267; 15_construction_vehicle_15.1/8/X84Y-0 Z 609 0.225; 37_00001320/65,292 Z 489 0.161; 15_construction_vehicle_15.1/9/X100Y-3 Z 655 0.146; 15_construction_vehicle_15.1/6/X120Y-3 Z 737 0.115; 32_00001680/134,301 Z 440 0.108; ride@356-210 Z 307 0.106

**x4:3**, 750 fresh clear places

| rule | clear places firing | ride / OSDaR23 / RailGoerl24 | persons beyond 250 m | real video persons (far set) | dark background | every real person |
|---|---|---|---|---|---|---|
| v25 step, 0.0021 | 115 | 53 / 62 / 0 | 42/48 | 20/20 | 0/0 | 29/32 |
| 0.02 | 21 | 7 / 14 / 0 | 38/48 | 20/20 | 0/0 | 27/32 |
| 0.05 | 12 | 3 / 9 / 0 | 36/48 | 20/20 | 0/0 | 24/32 |
| N6 strong, 0.2 | 1 | 0 / 1 / 0 | 31/48 | 18/20 | 0/0 | 21/32 |
| 0.1 | 5 | 0 / 5 / 0 | 34/48 | 18/20 | 0/0 | 24/32 |
| 0.2 | 1 | 0 / 1 / 0 | 31/48 | 18/20 | 0/0 | 21/32 |

persons > threshold per range (250-350, 350-450, 450-600, 600-800): 12/12, 9/12, 7/12, 3/12
Cllr, far-set persons: v25 step 0.797, graded 0.372, graded with floor 0 0.648
Cllr, with dark background: v25 step 0.797, graded 0.372, graded with floor 0 0.648
evidence summed over the clear places (positive part): v25 211.6, graded 42.7
highest clear places: 15_construction_vehicle_15.1/8/X114Y-0 Z 685 0.236; 15_construction_vehicle_15.1/6/X120Y-3 Z 737 0.177; 15_construction_vehicle_15.1/9/X100Y-3 Z 655 0.154; 13_station_ohlsdorf_13.1/5/X75Y-1 Z 597 0.124; 15_construction_vehicle_15.1/6/X177Y-5 Z 421 0.108; ride@356-210 Z 307 0.088; 15_construction_vehicle_15.1/8/X84Y-0 Z 609 0.082; 15_construction_vehicle_15.1/5/X152Y-1 Z 741 0.081

### N6 DEV (x4c)
x4c {"threshold": 0.3, "near": {"ln_score": [-7.4571, -6.3584, -5.2072, -4.2586, -3.4539, -2.6492, -1.956, -1.3296, -0.7032], "llr": [-3.714, -3.05, -1.256, -0.157, 0.022, 0.73, 1.429, 2.339, 4.997], "cap": 5.57, "n_person": 37, "n_clear": 1000, "person_bins": [0, 0, 1, 1, 1, 1, 2, 4, 27], "clear_bins": [496, 255, 127, 42, 35, 17, 14, 10, 4]}, "far": {"ln_score": [-7.4571, -6.3584, -5.2072, -4.2586, -3.4539, -2.6492, -1.956, -1.3296, -0.7032], "llr": [-1.109, -1.109, -0.815, 0.284, 0.464, 0.66, 2.314, 2.47, 4.138], "cap": 5.0, "n_person": 40, "n_clear": 1000, "person_bins": [7, 3, 2, 2, 2, 1, 6, 5, 12], "clear_bins": [496, 255, 127, 42, 35, 17, 14, 10, 4]}}

**x4c**, 1000 fresh clear places

| rule | clear places firing | ride / OSDaR23 / RailGoerl24 | persons beyond 250 m | real video persons (far set) | dark background | every real person |
|---|---|---|---|---|---|---|
| v25 step, 0.0029 | 250 | 102 / 67 / 81 | 40/48 | 19/20 | 27/29 | 67/68 |
| 0.02 | 80 | 22 / 19 / 39 | 35/48 | 18/20 | 26/29 | 67/68 |
| 0.05 | 45 | 13 / 8 / 24 | 32/48 | 18/20 | 26/29 | 64/68 |
| N6 strong, 0.3 | 5 | 1 / 0 / 4 | 24/48 | 11/20 | 19/29 | 35/68 |
| 0.1 | 28 | 8 / 2 / 18 | 30/48 | 17/20 | 26/29 | 60/68 |
| 0.2 | 14 | 2 / 1 / 11 | 26/48 | 13/20 | 22/29 | 45/68 |

persons > threshold per range (250-350, 350-450, 450-600, 600-800): 9/12, 8/12, 5/12, 2/12
Cllr, far-set persons: v25 step 0.904, graded 0.518, graded with floor 0 0.730
Cllr, with dark background: v25 step 0.894, graded 0.453, graded with floor 0 0.690
evidence summed over the clear places (positive part): v25 458.3, graded 93.2
highest clear places: 38_00000600/312,257 Z 535 0.564; 50_00001740/1016,221 Z 442 0.530; 12_00001890/609,241 Z 731 0.491; ride@34-153 Z 375 0.352; 38_00000750/292,329 Z 418 0.311; 15_00000660/763,230 Z 471 0.290; 40_00003390/352,294 Z 655 0.289; ride@58+106 Z 642 0.278

### N6 CHECK (x4c)

**x4c**, 1000 fresh clear places

| rule | clear places firing | ride / OSDaR23 / RailGoerl24 | persons beyond 250 m | real video persons (far set) | dark background | every real person |
|---|---|---|---|---|---|---|
| v25 step, 0.0029 | 135 | 44 / 51 / 40 | 41/48 | 20/20 | 54/57 | 29/32 |
| 0.02 | 40 | 4 / 24 / 12 | 39/48 | 20/20 | 52/57 | 28/32 |
| 0.05 | 19 | 2 / 11 / 6 | 34/48 | 18/20 | 51/57 | 25/32 |
| N6 strong, 0.3 | 3 | 0 / 1 / 2 | 32/48 | 18/20 | 46/57 | 19/32 |
| 0.1 | 13 | 1 / 7 / 5 | 34/48 | 18/20 | 50/57 | 23/32 |
| 0.2 | 6 | 0 / 2 / 4 | 33/48 | 18/20 | 49/57 | 21/32 |

persons > threshold per range (250-350, 350-450, 450-600, 600-800): 12/12, 9/12, 8/12, 3/12
Cllr, far-set persons: v25 step 0.788, graded 0.427, graded with floor 0 0.665
Cllr, with dark background: v25 step 0.773, graded 0.344, graded with floor 0 0.625
evidence summed over the clear places (positive part): v25 241.6, graded 43.7
highest clear places: 17_00000450/134,283 Z 699 0.432; 15_construction_vehicle_15.1/6/X177Y-5 Z 421 0.354; 37_00001320/65,292 Z 489 0.322; 32_00002370/759,303 Z 509 0.286; 15_construction_vehicle_15.1/8/X84Y-0 Z 609 0.260; 60_00001050/310,225 Z 357 0.230; ride@356-210 Z 307 0.198; 05_00002220/125,308 Z 527 0.159

### Ride look
```
person_near x4 share above 0.05 per 100 m: 800-900: 1/12 700-800: 0/12 600-700: 0/12 500-600: 2/12 400-500: 6/11 300-400: 12/12
person_near x4c share above 0.05 per 100 m: 800-900: 0/12 700-800: 0/12 600-700: 1/12 500-600: 2/12 400-500: 6/11 300-400: 12/12
person_far x4 share above 0.05 per 100 m: 800-900: 0/12 700-800: 0/12 600-700: 1/12 500-600: 2/12 400-500: 9/11 300-400: 12/12
person_far x4c share above 0.05 per 100 m: 800-900: 0/12 700-800: 0/12 600-700: 2/12 500-600: 3/12 400-500: 8/11 300-400: 12/12
```
### Set
```
far 450
ride dev 500 frames 352 rejected 0 odo 27.392015000000008 577.7054574999994
ride check 500 frames 399 rejected 339 odo 579.4125934999995 1128.4724729999946
osdar dev 250
chained 3 5 True
chained 5 7 True
chained 7 9 True
osdar check 250
vegetation ids [25, 30]
rg clear dev 250
dark persons dev candidates 522 kept 5 {9: 4, 58: 1}
rg clear check 250
dark persons check candidates 2167 kept 20 {1: 4, 33: 4, 31: 4, 36: 4, 32: 4}
2738 Counter({('fresh', 'dev', 'clear', 'ride'): 500, ('fresh', 'check', 'clear', 'ride'): 500, ('fresh', 'dev', 'clear', 'osdar'): 250, ('fresh', 'check', 'clear', 'osdar'): 250, ('fresh', 'dev', 'clear', 'rg'): 250, ('fresh', 'check', 'clear', 'rg'): 250, ('ride', 'report', 'person', 'ride'): 146, ('far', 'dev', 'clear', 'ride'): 100, ('far', 'check', 'clear', 'ride'): 100, ('real', 'dev', 'person', 'osdar'): 68, ('far', 'dev', 'clear', 'osdar'): 50, ('far', 'check', 'clear', 'osdar'): 50, ('far', 'dev', 'person', 'paste'): 35, ('far', 'check', 'person', 'paste'): 35, ('dark', 'check', 'person', 'rg'): 33, ('real', 'check', 'person', 'osdar'): 32, ('far', 'dev', 'person', 'osdar'): 25, ('far', 'check', 'person', 'osdar'): 25, ('far', 'dev', 'object', 'paste'): 15, ('far', 'check', 'object', 'paste'): 15, ('dark', 'dev', 'person', 'rg'): 9})
dark persons dev candidates 1164 kept 16 {32: 6, 36: 6, 58: 2, 30: 1, 2: 1}
dark persons check candidates 1525 kept 32 {1: 6, 33: 6, 31: 6, 9: 6, 5: 4, 35: 1, 55: 2, 3: 1}
2782 Counter({('fresh', 'dev', 'clear', 'ride'): 500, ('fresh', 'check', 'clear', 'ride'): 500, ('fresh', 'dev', 'clear', 'osdar'): 250, ('fresh', 'check', 'clear', 'osdar'): 250, ('fresh', 'dev', 'clear', 'rg'): 250, ('fresh', 'check', 'clear', 'rg'): 250, ('ride', 'report', 'person', 'ride'): 146, ('far', 'dev', 'clear', 'ride'): 100, ('far', 'check', 'clear', 'ride'): 100, ('real', 'dev', 'person', 'osdar'): 68, ('dark', 'check', 'person', 'rg'): 57, ('far', 'dev', 'clear', 'osdar'): 50, ('far', 'check', 'clear', 'osdar'): 50, ('far', 'dev', 'person', 'paste'): 35, ('far', 'check', 'person', 'paste'): 35, ('real', 'check', 'person', 'osdar'): 32, ('dark', 'dev', 'person', 'rg'): 29, ('far', 'dev', 'person', 'osdar'): 25, ('far', 'check', 'person', 'osdar'): 25, ('far', 'dev', 'object', 'paste'): 15, ('far', 'check', 'object', 'paste'): 15})
```
