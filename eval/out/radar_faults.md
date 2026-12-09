Radar faults on the real ride (v15, dev segmentation cache; own_eval against eval/labels)

| condition | near person: first row / first alarm / first person m | far person: same | tripod first alarm m | FA s >= 0.3 | FA s all rows |
|---|---|---|---|---|---|
| none | 802 / 444 / 437 | 946 / 427 / 427 | 1100 | 0.0 | 16.8 |
| drop50 | 797 / 444 / 437 | 940 / 427 / 427 | 1100 | 0.0 | 16.8 |
| outage | 802 / 439 / 437 | 946 / 427 / 427 | 1100 | 0.0 | 16.8 |
| clock+500 | 799 / 460 / 460 | 943 / 427 / 427 | 1100 | 0.4 | 17.4 |
| clock-500 | 807 / 457 / 437 | 951 / 448 / 422 | 1100 | 0.0 | 34.8 |
| clutter | 802 / 444 / 437 | 946 / 427 / 422 | 1100 | 14.0 | 143.2 |
| idswap | 802 / 425 / 425 | 946 / 427 / 422 | 1100 | 0.0 | 16.8 |
