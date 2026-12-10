"""Second eye check of the set: far persons at the track end stood just above some clear places, inside v25's row gate at 10-14 px. Drops RailGoerl24 non-person crops
with an annotated person whose feet are within 1.6 heights above / 0.4 below and 1.3 beside the place. python filter_set.py n2_set.pkl truth.json out.pkl"""
import collections, json, pickle, re, sys
from build_set import CENTRE
import labels_n2  # noqa: F401
S = pickle.load(open(sys.argv[1], 'rb')); T = {f['stem']: [b['box'] for b in f['boxes'] if b['cls'] == 'person'] for f in json.load(open(sys.argv[2], encoding='utf-8'))}; out = []; n = collections.Counter()
for s in S:
    if s['src'] == 'rg' and s['cls'] != 'person':
        hp = s['hp']
        if s['box']:
            u, v = (s['box'][0] + s['box'][2]) / 2, s['box'][3]
        else:
            m = re.search(r'clear(\d+)/(-?\d+)$', s['obj']); v = float(m[1]); u = CENTRE[s['place'][3:]] + float(m[2]) * hp / 1.7
        if any(b[0] < u + 1.3 * hp and b[2] > u - 1.3 * hp and v - 1.6 * hp < b[3] < v + .4 * hp for b in T[s['frame'][:-4]]):
            n[s['split'], s['cls']] += 1; continue
    out.append(s)
pickle.dump(out, open(sys.argv[3], 'wb')); print('dropped', n, 'left', len(out), collections.Counter((s['split'], s['cls']) for s in out if s['size'] == 20))
