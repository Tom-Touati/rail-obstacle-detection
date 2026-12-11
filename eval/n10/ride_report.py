"""N10: the ride, report only. Reads two row files and prints the agreed measures with v25's own rules (a row belongs to the nearest labelled object within max(5 m, 3 %)).
    python eval/n10/ride_report.py <ride package> <name=rows.csv[@alarm level, 0.3]> ..."""
import csv, json, os, sys
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); sys.path.insert(0, ROOT + '/solution_n10')
from tracking import Ego  # noqa: E402
pk = sys.argv[1]; ego = Ego(); [ego.add(r) for r in csv.DictReader(open(pk + '/ins.csv'))]; T = [int(r['time_ms']) for r in csv.DictReader(open(pk + '/frames.csv'))]; L = {o['name']: o for o in json.load(open(pk + '/labels.json'))['objects']}
steady = lambda on: next((k + next(j for j in range(5) if on[k + j]) for k in range(len(on) - 4) if sum(on[k:k + 5]) >= 4), None)
print('| version | object | first steady alarm m | alarm share 400-700 m % | from first steady alarm to 100 m % | 0-400 m % | switch-offs to 100 m | false-alarm frames | rows with class person |\n|' + '---|' * 9)
for a in sys.argv[2:]:
    nm, f = a.split('=', 1); f, th = (f.split('@') + ['0.3'])[:2]; th = float(th); R = {}
    for r in csv.DictReader(open(f)): R.setdefault(int(r['time_ms']), []).append(r)
    H = {n: [] for n in L}; none = npers = 0
    for t in T:
        o = ego.odo_at(t); tr = {n: x['s_label_m'] - o for n, x in L.items()}; best = {n: (0., '') for n in L}
        for r in R.get(t, []):
            z, p = float(r['range_m']), float(r['confidence']); q = [(abs(z - v), n) for n, v in tr.items() if v > 0 and abs(z - v) <= max(5, .03 * v)]
            if not q: none += p >= th; npers += r['class'] == 'person'; continue
            n = min(q)[1]; best[n] = max(best[n], (p, r['class']))
        for n in L: H[n].append((tr[n],) + best[n])
    for n in ('person_near', 'person_far', 'tripod', 'turnout_2', 'turnout_1'):
        q = [h for h in H[n] if h[0] > 0]; on = [h[1] >= th for h in q]; k = steady(on); sh = lambda lo, hi: 100 * np.mean([x for h, x in zip(q, on) if lo <= h[0] < hi] or [np.nan]); w = [x for h, x in list(zip(q, on))[k:] if h[0] >= 100] if k is not None else []
        print(f"| {nm} | {n} | {'-' if k is None else round(q[k][0])} | {sh(400, 700):.0f} | {100 * np.mean(w) if w else float('nan'):.0f} | {sh(0, 400):.0f} | {sum(a and not b for a, b in zip(w, w[1:]))} | {'-' if L[n]['hazard'] else sum(on)} | {sum(h[2] == 'person' for h in q)} |")
    print(f'| {nm} | rows that match nothing | | | | | | {none} | {npers} |')
