"""Step 7.5: size-binned log-likelihood-ratio tables for CLIP's object score o and the unusual score u, fitted on the DEV calibration crops.
H1 = real persons and objects (RailGoerl24 DEV); H0 = clear track, parallel track, switch centre and switch side crops (RailGoerl24 DEV).
Per size bin: 5 cells at the quantiles of H0+H1, LLR = log((n1 + 1) / (N1 + 5)) - log((n0 + 1) / (N0 + 5)), clipped to +-2.5, then shrunk
by min(1, min(N0, N1) / 50) and set to 0 when the bin's AUC is within 0.5 +- 0.05: where CLIP cannot separate, its weight goes to about zero.
Also: the class-confidence reliability of the named crops (stated p of the best class against right), per split.
    python calib_llr.py DIR STYLE OUT.json [KEEP.json [OLD_TABLE.json]]
KEEP = indices of calib_meta.json to use (step 8.1, calib8_clean.py: negatives that are on the track); OLD_TABLE: print what changes against it."""
import json, os, sys

import numpy as np

import calib_eval as C

if __name__ == '__main__':
    D, style, out = sys.argv[1:4]; M = json.load(open(os.path.join(D, 'calib_meta.json'), encoding='utf-8')); Z = np.load(os.path.join(D, 'calib_emb.npz'))
    names = list(Z['names']); T = Z['T']; E = Z[style].astype(np.float32)
    if len(sys.argv) > 4: keep = json.load(open(sys.argv[4], encoding='utf-8')); M = [M[i] for i in keep]; E = E[keep]
    _, S = C.evaluate(M, E, T, names, 'DEV')
    tab = dict(style=style, bins=[list(b) for b in [(4, 8), (8, 12), (12, 20), (20, 40), (40, 80), (80, 1e9)]], o={}, u={}, note=__doc__.split('\n')[0])
    for feat in ('o', 'u'):
        x = S[feat]
        for b in range(6):
            I1 = [i for i, m in enumerate(M) if m['split'] == 'DEV' and m['bin'] == b and m['cat'] == 'positive' and not np.isnan(x[i])]
            I0 = [i for i, m in enumerate(M) if m['split'] == 'DEV' and m['bin'] == b and m['cat'] in C.NEG and not np.isnan(x[i])]
            if len(I1) < 2 or len(I0) < 2: tab[feat][b] = dict(edges=[], llr=[0.0], n1=len(I1), n0=len(I0), auc=None); continue
            a = C.auc(x[I1], x[I0]); e = list(np.quantile(x[I1 + I0], [0.2, 0.4, 0.6, 0.8])); c1 = np.bincount(np.searchsorted(e, x[I1]), minlength=5); c0 = np.bincount(np.searchsorted(e, x[I0]), minlength=5)
            llr = np.clip(np.log((c1 + 1) / (len(I1) + 5)) - np.log((c0 + 1) / (len(I0) + 5)), -2.5, 2.5) * min(1.0, min(len(I0), len(I1)) / 50)
            if abs(a - 0.5) <= 0.05: llr = llr * 0
            tab[feat][b] = dict(edges=[round(float(v), 4) for v in e], llr=[round(float(v), 3) for v in llr], n1=len(I1), n0=len(I0), auc=round(a, 3))
    P = S['P']; isbg = np.array([n.startswith('_') for n in names]); rel = {}
    for sp in ('DEV', 'HELD'):
        I = [i for i, m in enumerate(M) if m['split'] == sp and m['cat'] == 'positive']; k = P[I].argmax(1); pk = P[I].max(1); ok = np.array([names[j] == M[i]['cls'] for i, j in zip(I, k)])
        rel[sp] = [dict(stated=f'{lo:.1f}-{hi:.1f}', n=int(((pk >= lo) & (pk < hi)).sum()), mean_p=round(float(pk[(pk >= lo) & (pk < hi)].mean()), 3) if ((pk >= lo) & (pk < hi)).any() else None,
                        right=round(float(ok[(pk >= lo) & (pk < hi)].mean()), 3) if ((pk >= lo) & (pk < hi)).any() else None) for lo, hi in ((0, .3), (.3, .5), (.5, .7), (.7, .9), (.9, 1.01))]
    tab['class_reliability_single_crop'] = rel
    # class-confidence curve fitted on DEV (stated p of the best class -> share right; points = the DEV bins, made non-decreasing), checked on HELD
    xs = [b['mean_p'] for b in rel['DEV'] if b['n'] >= 20]; ys = list(np.maximum.accumulate([b['right'] for b in rel['DEV'] if b['n'] >= 20])); tab['class_curve'] = dict(x=xs, y=[round(float(v), 3) for v in ys])
    I = [i for i, m in enumerate(M) if m['split'] == 'HELD' and m['cat'] == 'positive']; k = P[I].argmax(1); q = np.interp(P[I].max(1), xs, ys); ok = np.array([names[j] == M[i]['cls'] for i, j in zip(I, k)])
    cb = [(lo, hi) for lo, hi in ((0, .5), (.5, .7), (.7, .9), (.9, .95), (.95, 1.01))]; R2 = []
    for lo, hi in cb:
        w = (q >= lo) & (q < hi)
        if w.any(): R2.append(dict(stated=f'{lo:.2f}-{hi:.2f}', n=int(w.sum()), mean_stated=round(float(q[w].mean()), 3), right=round(float(ok[w].mean()), 3)))
    tab['class_reliability_HELD_after_curve'] = dict(bins=R2, gap=round(float(sum(b['n'] * abs(b['mean_stated'] - b['right']) for b in R2) / max(1, sum(b['n'] for b in R2))), 3),
                                                     gap_before=round(float(sum(b['n'] * abs(b['mean_p'] - b['right']) for b in rel['HELD'] if b['n']) / max(1, sum(b['n'] for b in rel['HELD']))), 3))
    json.dump(tab, open(out, 'w', encoding='utf-8'), indent=1)
    if len(sys.argv) > 5:
        old = json.load(open(sys.argv[5], encoding='utf-8'))
        for feat in ('o', 'u'):
            for b in range(6):
                a, n = old[feat][str(b)], tab[feat][b]; print(f"{feat} bin {b}: n0 {a['n0']} -> {n['n0']}, AUC {a['auc']} -> {n['auc']}, LLR {a['llr']} -> {n['llr']}, edges {a['edges']} -> {n['edges']}")
    else: print(json.dumps(tab, indent=None)[:3000])
