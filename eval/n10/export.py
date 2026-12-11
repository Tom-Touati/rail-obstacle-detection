"""N10: confidence over distance of chosen echoes, for the picture.  python eval/n10/export.py <base> '<json cfg>' <pkl name:tid:s> ... > curves.json"""
import json, os, pickle, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import replay as Q  # noqa: E402
base, cfg = sys.argv[1], json.loads(sys.argv[2]); out = []
for a in sys.argv[3:]:
    n, t, s = a.rsplit(':', 2); R = pickle.load(open(f'{base}/{n}.pkl', 'rb')); X = [Q.replay(R, c) for c in (None, cfg)]; t, s = int(t), float(s)
    out.append(dict(name=a, pts=[(r['index'], r['time_ms'], round(s - r['odo'], 1), round(float(x.get(t, (0, ''))[0]), 3), x.get(t, (0, ''))[1], round(float(y.get(t, (0, ''))[0]), 3), y.get(t, (0, ''))[1], *next(((round(o['cues']['u0'], 1), round(o['cues']['v0'], 1)) for o in r['objects'] if o['id'] == f'r{t}' and o['cues']), (None, None))) for r, x, y in zip(R, *X) if 0 < s - r['odo'] < 760]))
json.dump(out, sys.stdout)
