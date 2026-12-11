"""N30 report-only: ride persons' feet and nearest echo (as hour 7 ppl.py), and where pasted bodies change the horizon.   python eval/n30_feet.py <package>"""
import json, sys
from n23_score import *
from n23_score import _ok
p = np.load(OUT + '/people.npy'); S = [1141.96, 1166.45, 1221.92, 1091.49, 932.86]; th = np.nancumsum(ROT[:, 0, 1])
g = np.where(_ok, R[:, :, 0], np.nan) - th; g = np.array([[np.nanmedian(x[max(0, i - 5):i + 6]) for i in range(N)] for x in g]) + th
z = np.load(OUT + '/run_n30.npz'); h = {'INS (v25)': np.broadcast_to(B[:, 2], G.shape), 'bed afterwards': g, 'N30': z['H'][:, :9].T}
for lo, hi in ((85, 150), (150, 285), (85, 285), (285, 400)):
    for n, H in h.items():
        e, ok = [], 0
        for i, w, v, u in p:
            i = int(i); Z = S[int(w)] - odo[i]; c = H[:, i]; m = np.isfinite(c)
            if lo <= Z < hi and m.sum() > 1:
                r = lambda q: np.interp(q, ZS[m], c[m]) + F / q
                e.append(v - r(Z)); ok += int(np.argmin([abs(v - r(s - odo[i])) if s - odo[i] > 15 else 99 for s in S])) == int(w)
        if e: print(f'{lo}-{hi} m {n:15s} n {len(e)} feet lower by {np.median(e):+.1f} rows, sd {np.std(e):.1f}, nearest echo right {100 * ok / len(e):.0f} %')
c = np.load(OUT + '/run_n30_clean.npz')['H']; ZQ = z['Z']
for s in 'ABG':
    d = np.load(OUT + f'/run_n30_{s}.npz')['H'] - c; ob = json.load(open(f'{sys.argv[1]}/eval/synth/scen{s}/truth.json', encoding='utf-8'))['objects']; o = []
    for lo, hi in ((-250, -120), (-120, -40), (-40, 0), (0, 40), (40, 120)):
        e = [d[i, k] for i in range(0, 450) for k in range(3, 9) for q in ob[:1] if lo <= odo[i] + ZQ[k] - q['s'] < hi]; o.append(f'{lo}..{hi} m: {np.median(e):+.1f} ({np.percentile(np.abs(e), 95):.1f})' if e else '-')
    print('scene', s, 'change by place relative to the first body', ' | '.join(o), '| by frame', [round(float(np.median(np.abs(d[a:a + 50, 3:9]))), 1) for a in range(0, 450, 50)])
