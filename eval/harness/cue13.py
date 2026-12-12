"""Step 13: the per-echo cue file for variants/bg13.py from the stored classifier outputs of cls13.py (causal: a forgetting sum over the pictures so far).
    python cue13.py OUT_DIR VIEW OUT.json [NAME]       VIEW = a view of cls13.py, e.g. 'fc_a_2|b16' (Alpha-CLIP on the far crop's piece) or 'a_thr_2|b16'
Per picture and echo with the view: the best non-background class k and its probability p. Evidence +1 for class k when p >= 0.5, otherwise -MISS for
every class; no region = nothing. Per echo and class S = FORGET * S + evidence (floor 0, cap 8). Cue = (S of the leading class, that class, the same S).
Class-agnostic: every one of the 14 classes can win; nothing here is special to 'person'."""
import json, os, pickle, sys

import numpy as np

FORGET, MISS = 0.9, 0.3

if __name__ == '__main__':
    od, view, outp = sys.argv[1:4]; name = sys.argv[4] if len(sys.argv) > 4 else 'ride13'
    K = pickle.load(open(os.path.join(od, name + '_cls.pkl'), 'rb')); names = K['names']; isbg = np.array([n.startswith('_') for n in names]); S = {}; out = {}
    for (i, eid) in sorted(K['P']):
        p = K['P'][(i, eid)].get(view); s = S.setdefault(eid, np.zeros(len(names)))
        s *= FORGET
        if p is not None:
            p = p.astype(np.float32); k = int(p.argmax())
            if not isbg[k] and p[k] >= 0.5: s[k] += 1.0
            else: s -= MISS
        np.clip(s, 0, 8, out=s); k = int(s.argmax())
        out.setdefault(str(i), {})[eid] = dict(S=round(float(s[k]), 3), cls=names[k] if s[k] > 0 else None, Sc=round(float(s[k]), 3))
    json.dump(out, open(outp, 'w', encoding='utf-8')); print(len(out), 'pictures', view)
