"""Confidence terms of the wired system (V26_BLOB=1, far crop off) at chosen frames, for the picture.  python eval/v26b_conf.py OUT.json ride:680 scenH:360 ..."""
import collections, csv, json, os, subprocess, sys
import numpy as np
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if sys.argv[1] != '--one':
    want = collections.defaultdict(list)
    for a in sys.argv[2:]:
        want[a.split(':')[0]].append(a.split(':')[1])
    ps = [subprocess.Popen([sys.executable, '-W', 'ignore', __file__, '--one', p, *v], stdout=subprocess.PIPE) for p, v in want.items()]
    json.dump({k: v for p in ps for k, v in json.loads(p.communicate()[0].decode().splitlines()[-1]).items()}, open(sys.argv[1], 'w')); sys.exit()
p, fr = sys.argv[2], {int(x) for x in sys.argv[3:]}
D = os.path.join(os.environ.get('V26_DATA', os.path.expanduser('~/v23')), 'pk', 'ride' if p == 'ride' else 'synth/' + p)
os.environ.update(V26_BLOB='1', PERCEPTION_DEV='1', PERCEPTION_SEG=f'cache:{D}/seg'); sys.path.insert(0, PKG + '/solution_v26')
import perception as PC
S = PC.Perception(); J = json.load(open(D + '/radar.json')); J = J if isinstance(J, list) else J['reports']
ev = [(int(r['time_ms']), 0, r) for r in csv.DictReader(open(D + '/ins.csv'))] + [(int(r['time_ms']), 1, r) for r in J] + [(int(r['time_ms']), 2, r) for r in csv.DictReader(open(D + '/frames.csv'))]
out = {}; img = np.zeros((720, 1280, 3), np.uint8)
for t, k, r in sorted(ev, key=lambda e: (e[0], e[1])):
    if k == 0:
        S.on_ins({**{x: (v if x == 'fix_quality' else float(v)) for x, v in r.items()}, 'time_ms': t})
    elif k == 1:
        S.on_radar(r)
    else:
        i = int(r['index'])
        if i > max(fr): break
        S.on_frame(dict(index=i, time_ms=t, image=img))
        if i in fr:
            d = S.debug[-1]; o = [(f"{x['range']:.0f} m, radar object", x['terms']['radar'], x['terms']['blob'], x['terms']['identity'], x['p']) for x in d['objects'] if x['confirmed'] and 0 < x['range'] < 170 and x['p'] >= .15]
            o += [(f"{x['range_m']:.0f} m, blob only", 0.0, x['terms']['blob'], 0.0, x['confidence']) for x in d.get('alone', [])]; out[f'{p}:{i}'] = sorted(o, key=lambda x: -x[4])[:3]
print(json.dumps(out))
