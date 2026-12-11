"""DEV: frame by frame, is the object's blob there, and where is it placed?  python eval/v26c_look.py RUN.json TRUTH.json"""
import collections, json, sys
import numpy as np
R = json.load(open(sys.argv[1])); T = json.load(open(sys.argv[2])); by = collections.defaultdict(list)
for r in R: by[r['seq']].append(r)
for seq, obs in T.items():
    for o in obs:
        L = []
        for r in by[seq]:
            z = o['s'] - r['odo']
            if 4.2 < z < 39:
                c = [b for b in r['blobs'] if b['kind'] != 'behind nearer body' and abs(b['z_foot'] - z) < max(2.0, .12 * z)]; b = max(c, key=lambda b: b['score'], default=None)
                a = [x for x in r['alone'] if abs(x['range_m'] - z) < max(2.5, .1 * z)]
                L.append(f"{z:.0f}:" + ('-' if b is None else f"{'E' if b['kind'] == 'mask ends' else ''}{b['score']:.2f}/{b.get('hits', 0)}({b['z_foot'] - z:+.1f})") + ('*' if a else '') + ('' if r['z_judge'] > z else '!'))
        print(seq, o['name'], o['s'], ' '.join(L))
