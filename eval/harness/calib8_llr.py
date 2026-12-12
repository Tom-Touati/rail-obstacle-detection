"""Step 8: the size-binned LLR tables of variants/conf7.py refitted on the clean set (calib8_set.py), same recipe as calib_llr.py:
H1 = positives associated with our band (DEV), H0 = clean clear / parallel / switch / branch crops (DEV); 5 quantile cells per size bin,
Laplace counts, clipped to +-2.5, shrunk by min(1, n / 50), zero where the bin's AUC is within 0.5 +- 0.05 or a side has < 2 crops.
    python calib8_llr.py DIR OUT.json [O_VIEW[:norm]] [U_SCORE] [OLD_TABLE]
  O_VIEW   view whose object score o is tabled (default plain1; 'diff' = the logit-difference score; ':norm' = normalised logits, means from DIR/norm8.json)
  U_SCORE  column of DIR/calib8_scores_same.npz for the 'u' table (default u_med = step 7's median memory; u_nn, pr_same, ...;
           u_med@VIEW or u_nn@VIEW = the bank score computed on that view's embeddings)
  the class curve and reliability blocks are copied from OLD_TABLE (default out/llr_plain_v2.json): they do not depend on the negatives."""
import json, os, sys

import numpy as np

import calib8_eval as C

if __name__ == '__main__':
    D, out = sys.argv[1:3]; ov = sys.argv[3] if len(sys.argv) > 3 else 'plain1'; us = sys.argv[4] if len(sys.argv) > 4 else 'u_med'; oldp = sys.argv[5] if len(sys.argv) > 5 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'llr_plain_v2.json')
    M = json.load(open(os.path.join(D, 'calib8_meta.json'), encoding='utf-8')); Z = dict(np.load(os.path.join(D, 'calib8_emb.npz')))
    if os.path.exists(os.path.join(D, 'calib8_long.npz')): Z.update(np.load(os.path.join(D, 'calib8_long.npz')))
    names = [str(n) for n in Z['names']]; T = Z['T'].astype(np.float32); isbg = np.array([n.startswith('_') for n in names]); view, _, nrm = ov.partition(':')
    SC = np.load(os.path.join(D, 'calib8_scores_same.npz'))
    if view == 'head': o = np.load(os.path.join(D, 'head8_scores.npz'))['head_A']       # leave-one-recording-out scores of the trained head (head8.py)
    elif view == 'diff': o = SC['o_diff']                           # the logit-difference score of calib8_eval.baseline
    else:
        L = 100 * Z[view].astype(np.float32) @ T.T
        if nrm: mu = C.norm_means(M, L); L = L - np.stack([mu[x['bin']] for x in M]) + L.mean()
        P = C.probs(L); o = np.log(P[:, ~isbg].sum(1) + 1e-9) - np.log(P[:, isbg].sum(1) + 1e-9)
    if '@' in us:                                                 # u_med@VIEW / u_nn@VIEW: the bank score on that view's own embeddings (what the system keeps when the view is on)
        kind, uv = us.split('@'); E = Z[uv].astype(np.float32); bank = C.bank_of(M); u = np.full(len(M), np.nan)
        for i in range(len(M)):
            B = bank(i)
            if len(B) >= 5: med = np.median(E[B], 0); u[i] = 1 - (float(E[i] @ med / np.linalg.norm(med)) if kind == 'u_med' else float((E[B] @ E[i]).max()))
    else: u = SC[us]
    S = dict(o=o, u=u); old = json.load(open(oldp, encoding='utf-8'))
    tab = dict(style=ov, u_score=us, bins=old['bins'], o={}, u={}, note='Step 8: LLR tables refitted on negatives that are on the track (calib8_set.py, calib8_llr.py)')
    for feat in ('o', 'u'):
        x = S[feat]
        for b in range(6):
            I1 = [i for i, m in enumerate(M) if m['split'] == 'DEV' and m['bin'] == b and m['cat'] == 'positive' and m.get('assoc') == 'band' and np.isfinite(x[i])]
            I0 = [i for i, m in enumerate(M) if m['split'] == 'DEV' and m['bin'] == b and m['cat'] in C.NEG and np.isfinite(x[i])]
            if len(I1) < 2 or len(I0) < 2: tab[feat][b] = dict(edges=[], llr=[0.0], n1=len(I1), n0=len(I0), auc=None); continue
            a = C.auc(x[I1], x[I0]); e = list(np.quantile(x[I1 + I0], [0.2, 0.4, 0.6, 0.8])); c1 = np.bincount(np.searchsorted(e, x[I1]), minlength=5); c0 = np.bincount(np.searchsorted(e, x[I0]), minlength=5)
            llr = np.clip(np.log((c1 + 1) / (len(I1) + 5)) - np.log((c0 + 1) / (len(I0) + 5)), -2.5, 2.5) * min(1.0, min(len(I0), len(I1)) / 50)
            if abs(a - 0.5) <= 0.05: llr = llr * 0
            tab[feat][b] = dict(edges=[round(float(v), 4) for v in e], llr=[round(float(v), 3) for v in llr], n1=len(I1), n0=len(I0), auc=a)
            q = old[feat].get(str(b), {}); print(f"{feat} bin {b}: n1 {q.get('n1')} -> {len(I1)}, n0 {q.get('n0')} -> {len(I0)}, AUC {q.get('auc')} -> {a}\n    LLR   {q.get('llr')} -> {tab[feat][b]['llr']}\n    edges {q.get('edges')} -> {tab[feat][b]['edges']}")
    for k in ('class_reliability_single_crop', 'class_curve', 'class_reliability_HELD_after_curve'):
        if k in old: tab[k] = old[k]
    json.dump(tab, open(out, 'w', encoding='utf-8'), indent=1)
