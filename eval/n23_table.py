"""python eval/n23_table.py <tag> ..."""
import sys
from n23_score import *
report('A INS (v25)', B[:, 2], '-v' in sys.argv)
for t in [x for x in sys.argv[1:] if x != '-v']:
    z = np.load(os.path.join(OUT, f'run_{t}.npz')); q = list(z['Z']); report(t, np.array([z['H'][:, q.index(Z)] for Z in ZS]), '-v' in sys.argv)
