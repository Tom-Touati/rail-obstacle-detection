"""Step 8.5, the cheapest trained part: a logistic head on FROZEN CLIP embeddings of the calibration crops (calib8_set.py), 'thing vs nothing'.
Features: A = the crop's embedding (512);  B = A + (crop - mean of its 3 nearest bank crops) + [u_nn, o]  (bank = same recording, other pictures).
Judged leave-one-recording-out on DEV recordings only (never HELD, never the ride): every DEV crop is scored by a head that did not see its
recording. L2-regularised logistic regression (C = 0.5), class-balanced, features standardised on the training part, seed-free (LBFGS).
Printed per size bin: AUC of the zero-shot object score o, of o + u_nn, and of the heads, for non-person objects and persons against the
clean negatives; the same with only switch + branch negatives (what a switch motor cover looks like to it).
    python head8.py DIR   -> DIR/head8.json"""
import collections, json, os, sys

import numpy as np
from sklearn.linear_model import LogisticRegression

import calib8_eval as C

if __name__ == '__main__':
    D = sys.argv[1]; M = json.load(open(os.path.join(D, 'calib8_meta.json'), encoding='utf-8')); Z = np.load(os.path.join(D, 'calib8_emb.npz')); E = Z['plain1'].astype(np.float32); SC = np.load(os.path.join(D, 'calib8_scores_same.npz')); bank = C.bank_of(M)
    R = np.zeros_like(E); has = np.zeros(len(M), bool)
    for i in range(len(M)):
        B = bank(i)
        if len(B) >= 5: c = E[B] @ E[i]; R[i] = E[i] - E[np.array(B)[np.argsort(-c)[:3]]].mean(0); has[i] = True
    y = np.array([1 if C.GROUPS['object'](x) or C.GROUPS['person'](x) else 0 if x['cat'] in C.NEG else -1 for x in M]); dev = np.array([x['split'] == 'DEV' for x in M]); rec = np.array([C.REC(x) for x in M])
    FB = np.concatenate([E, R, np.nan_to_num(SC['u_nn'])[:, None], SC['o'][:, None]], 1); out = {}; S = dict(o=SC['o'], o_u=np.where(np.isfinite(SC['u_nn']), (SC['o'] - SC['o'].mean()) / SC['o'].std() + (SC['u_nn'] - np.nanmean(SC['u_nn'])) / np.nanstd(SC['u_nn']), np.nan))
    for name, X, ok in (('head_A', E, dev & (y >= 0)), ('head_B', FB, dev & (y >= 0) & has)):
        s = np.full(len(M), np.nan)
        for r in sorted(set(rec[ok])):
            tr = ok & (rec != r); te = ok & (rec == r)
            if len(set(y[tr])) < 2: continue
            mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-6; m = LogisticRegression(C=0.5, class_weight='balanced', max_iter=2000).fit((X[tr] - mu) / sd, y[tr]); s[te] = m.decision_function((X[te] - mu) / sd)
        S[name] = s
    for b in range(2, 6):
        I = [i for i, x in enumerate(M) if x['split'] == 'DEV' and x['bin'] == b]; d = {}
        for g in ('object', 'person'):
            pos = [i for i in I if C.GROUPS[g](M[i])]
            for tag, cats in (('all', C.NEG), ('switch', ('switch', 'branch'))):
                neg = [i for i in I if M[i]['cat'] in cats]
                if pos: d[f'{g} vs {tag}'] = {k: C.auc(a[pos], a[neg]) for k, a in S.items()}; d[f'{g} n'] = len(pos)
        out[b] = d; print('bin', b, json.dumps(d))
    json.dump(out, open(os.path.join(D, 'head8.json'), 'w', encoding='utf-8'), indent=1); np.savez_compressed(os.path.join(D, 'head8_scores.npz'), **S)
    # the artefact for the system: head A fitted on ALL DEV crops (positives on our band, clean negatives); its LLR table comes from the leave-one-recording-out scores above
    ok = dev & (y >= 0); mu, sd = E[ok].mean(0), E[ok].std(0) + 1e-6; m = LogisticRegression(C=0.5, class_weight='balanced', max_iter=2000).fit((E[ok] - mu) / sd, y[ok])
    json.dump(dict(note='Step 8.5 head A: logistic regression on frozen CLIP ViT-B/16 image embeddings (plain crop), thing vs nothing; trained on the DEV crops of calib8_set.py (RailGoerl24 DEV recordings only: %d positives on our band, %d clean negatives); C = 0.5, class-balanced, standardised features, LBFGS (no seed); head8.py' % (int((y[ok] == 1).sum()), int((y[ok] == 0).sum())),
                   w=[round(float(v), 5) for v in m.coef_[0]], b=round(float(m.intercept_[0]), 5), mu=[round(float(v), 5) for v in mu], sd=[round(float(v), 5) for v in sd]), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'head8.json'), 'w', encoding='utf-8'))
