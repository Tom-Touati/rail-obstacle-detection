"""A person standing ON a switch (experiment N1's cases SA, SF, SG, SI: the person's own echo is replaced by a copy of switch 2's echo, a false echo stands 30 m behind), each also
with the place marked as mapped.    python eval/v28_switch.py <dir with SA SF SG SI> <N1 crops dir> <scene crop maps dir> <rot dir> <out dir> tag=parts ... > table"""
import csv, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.join(ROOT, 'tools', 'dashboard'))
from build_data import load_ins   # noqa: E402
pk, px, maps, rot, out = sys.argv[1:6]; TAGS = [t.split('=', 1) for t in sys.argv[6:]]; ins, *_ = load_ins(); TI, OD = np.array(ins['t'], float), np.array(ins['odo']); PLACE = dict(SA=600., SF=593.5, SG=560., SI=800.)


def one(j):
    (tag, parts), c, m = j; o = os.path.join(out, f'{tag}__{c}{"_mapped" if m else ""}'); sol = os.path.join(ROOT, parts[1:] if parts[:1] == '@' else 'solution_v28')
    if not os.path.exists(o + '.csv'):
        r = subprocess.run([sys.executable, os.path.join(ROOT, 'eval', 'v28_replay.py'), sol, os.path.join(pk, c), o, '--maps', os.path.join(maps, f'scen{c[1]}.npz'), '--rot', rot, '--pixels', px, '--gone', '70,71,11,13,31,32,42,56',
                            '--mapped', str(PLACE[c]) if m else ''], env=dict(os.environ, V28_PARTS='' if parts[:1] == '@' else parts, OMP_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1'), capture_output=True, text=True)
        if r.returncode:
            return j, r.stderr[-700:]
    al = {}
    for r in csv.DictReader(open(o + '.csv', encoding='utf-8')):
        if float(r['confidence']) >= .3: al.setdefault(int(r['time_ms']), []).append(float(r['range_m']))
    q = [(PLACE[c] - np.interp(int(r['time_ms']), TI, OD), al.get(int(r['time_ms']), [])) for r in csv.DictReader(open(os.path.join(pk, c, 'frames.csv'), encoding='utf-8'))]; q = [x for x in q if x[0] > 0]
    on = [any(abs(a - z) <= max(5., .03 * z) for a in A) for z, A in q]; near = [any(abs(a - z) <= 45 for a in A) for z, A in q]; k = next((i for i in range(len(on) - 4) if on[i] and sum(on[i:i + 5]) >= 4), None)
    return j, dict(first=q[k][0] if k is not None else 0., total=.2 * sum(on), inside=.2 * sum(x for x, (z, _) in zip(on, q) if z <= 200), n_inside=.2 * sum(z <= 200 for z, _ in q), near=100 * np.mean([x for x, (z, _) in zip(near, q) if 200 < z <= 700]), share=100 * np.mean([x for x, (z, _) in zip(on, q) if 200 < z <= 700]))


J = [(t, c, m) for t in TAGS for c in PLACE for m in (0, 1)]; os.makedirs(out, exist_ok=True)
one((TAGS[0], 'SA', 0)); R = {}
with ThreadPoolExecutor(7) as ex:
    for (t, c, m), r in ex.map(one, J):
        R[t[0], c, m] = r
        if isinstance(r, str): print('FAIL', t, c, m, r)
json.dump({'|'.join(map(str, k)): v for k, v in R.items()}, open(os.path.join(out, 'switch.json'), 'w', encoding='utf-8'))
print('| version | map | ' + ' | '.join(PLACE) + ' | inside 200 m, all |\n|---|---|' + '---|' * 5)
for t, _ in TAGS:
    for m in (0, 1):
        print(f"| {t} | {'mapped' if m else 'no map'} | " + ' | '.join(f"{R[t, c, m]['first']:.0f} m, {R[t, c, m]['total']:.1f} s, {R[t, c, m]['share']:.0f} / {R[t, c, m]['near']:.0f} %" for c in PLACE) + f" | {' / '.join('%.1f' % R[t, c, m]['inside'] for c in PLACE)} s |")
print('\nPer case: first steady alarm, alarm time on the person, share of frames at 200-700 m with an alarm on the person / within 45 m of him.')
