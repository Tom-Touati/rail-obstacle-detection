# Synthetic turnouts (mask level), eval/turnout_synth.py

150 constructions, ride frames 60-340, branch 1:9, seed 23.

* SY1 branch pixels outside the own overlap: mean 0.945, share of constructions >= 0.9: 0.99 (n 150); own band retained: mean 0.991, share >= 0.9: 0.97
* SY4 zone recall, switch point 60-100 m: 0.72 (n 39)
* SY4 zone recall, switch point 100-150 m: 0.03 (n 34)
* SY4 zone recall, switch point 150-250 m: 0.00 (n 44)
* SY4 zone recall, switch point 250-400 m: 0.03 (n 33)
* SY4 zone recall overall: 0.20 (n 150); false zones on the unmodified frames: 0.013 per frame
* SY2 person on own track inside the zone found (person cue > 0, |lat| <= 1.6 m): v16 1.000 (n 150)
* SY2 person on own track inside the zone found (person cue > 0, |lat| <= 1.6 m): v23 1.000 (n 150)
* SY3 person on the branch counted as on-track (false): v16 0.007 (n 150)
* SY3 person on the branch counted as on-track (false): v23 0.000 (n 150)
* SY3 person 3 m beside counted as on-track (false): v16 0.000 (n 150)
* SY3 person 3 m beside counted as on-track (false): v23 0.000 (n 150)
