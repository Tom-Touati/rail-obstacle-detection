# v26 part B, iteration log (rules: v26_partB.md)

| it | change | DEV result (false blobs per 100 clear frames / found share of low and non-person objects) | kept |
|---|---|---|---|
| B0 | as drawn (0.5 mask, one blob per foot) | v25: 0.0 / 0.23. v26, every blob: 30.4 / 0.41. Nearly all false ones are thin slivers along the edge of the band | start |
| B1 | a row that shows one whole track, only shifted, hides nothing; score = silhouette area at least 0.15 m inside the band edge | slivers score below 0.06; what remains comes from one recording with very tight yard curves (R about 100 m) seen without history | changed in B2 |
