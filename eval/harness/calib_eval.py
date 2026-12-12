"""Step 7.2 / 7.4 on the cached calibration crops (calib_set.py): highlight styles, the clear-track 'unusual' score and naming the residual.
    python calib_eval.py DIR [SPLIT]   -> DIR/calib_eval_<SPLIT>.json and a printed table
Names: v29_s6x's prompts (14 classes, 4 background, switch furniture, level crossing). A name = best prompt is a class with p >= TAU.
object score o = log(sum p classes / sum p background). unusual u = 1 - cos(crop, clear-track memory of the same size bin);
memory = median of the clear crops of the same split and bin from OTHER recordings (leave one recording out; the system keeps its own, causally).
Residual: the memory direction (and at switches also the switch-side memory) projected out, then named with the class prompts only."""
import collections, json, os, sys

import numpy as np

TAU = 0.5
NEG = ('clear', 'parallel', 'switch', 'switch_side')


def auc(pos, neg):
    if not len(pos) or not len(neg): return None
    a = np.concatenate([pos, neg]); r = a.argsort().argsort().astype(float) + 1; return float((r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def unit(x): return x / np.linalg.norm(x, axis=-1, keepdims=True)


REC = lambda x: x['rec'] if x['src'] != 'rg' else ''.join(c for c in x['rec'] if c.isdigit())[:2]       # RailGoerl24 recording number (rg05a, '05', rgs17 -> 05, 17)
MODE = os.environ.get('MEM', 'same')


def memories(M, E, split, cats=('clear', 'clear_u')):
    """(rec, frame, bin) -> memory. MEM=same: median of the same recording's clear crops of that bin from other frames (what the system keeps,
    but not causal here); MEM=loo: median of the other recordings' clear crops of the split"""
    idx = collections.defaultdict(list)
    for i, x in enumerate(M):
        if x['cat'] in cats and (MODE == 'same' or x['split'] == split): idx[(REC(x) if MODE == 'same' else 'all', x['bin'])].append(i)
    out = {}
    for x in M:
        k = (REC(x), x.get('frame'), x['bin'])
        if k in out: continue
        ii = [i for i in idx.get((REC(x) if MODE == 'same' else 'all', x['bin']), []) if (M[i].get('frame') != x.get('frame') if MODE == 'same' else REC(M[i]) != REC(x))]
        out[k] = unit(np.median(E[ii], 0)) if len(ii) >= 5 else None
    return out


def evaluate(M, E, T, names, split):
    ncls = sum(not n.startswith('_') for n in names); isbg = np.array([n.startswith('_') for n in names])
    P = np.exp(100 * E @ T.T); P /= P.sum(1, keepdims=True); k = P.argmax(1); named = (~isbg[k]) & (P.max(1) >= TAU)
    o = np.log(P[:, ~isbg].sum(1) + 1e-9) - np.log(P[:, isbg].sum(1) + 1e-9)
    mem = memories(M, E, split); msw = memories(M, E, split, ('switch_side',))
    u = np.full(len(M), np.nan); u2 = np.full(len(M), np.nan); rname = np.full(len(M), -1); rp = np.zeros(len(M)); rname2 = np.full(len(M), -1); rp2 = np.zeros(len(M))
    for i, x in enumerate(M):
        m = mem.get((REC(x), x.get('frame'), x['bin']))
        if m is None: continue
        e = E[i]; u[i] = 1 - float(e @ m); r = unit(e - (e @ m) * m); q = np.exp(100 * T[:ncls] @ r); q /= q.sum(); rname[i] = q.argmax(); rp[i] = q.max()
        m2 = msw.get((REC(x), x.get('frame'), x['bin']))
        if m2 is not None:
            b2 = unit(m2 - (m2 @ m) * m); u2[i] = 1 - max(float(e @ m), float(e @ m2)); r2 = unit(e - (e @ m) * m - (e @ b2) * b2); q = np.exp(100 * T[:ncls] @ r2); q /= q.sum(); rname2[i] = q.argmax(); rp2[i] = q.max()
    res = {}
    for b in range(6):
        I = [i for i, x in enumerate(M) if x['split'] == split and x['bin'] == b]
        pos = [i for i in I if M[i]['cat'] == 'positive']; neg = [i for i in I if M[i]['cat'] in NEG]
        if not pos and not neg: continue
        d = dict(n_pos=len(pos), n_neg=len(neg))
        if pos:
            d['right'] = float(np.mean([named[i] and names[k[i]] == M[i]['cls'] for i in pos])); d['wrong_pos'] = float(np.mean([named[i] and names[k[i]] != M[i]['cls'] for i in pos]))
            ok = [i for i in pos if rname[i] >= 0]
            if ok: d['n_pos_mem'] = len(ok); d['right_mem'] = float(np.mean([named[i] and names[k[i]] == M[i]['cls'] for i in ok])); d['resid_right'] = float(np.mean([names[rname[i]] == M[i]['cls'] for i in ok])); d['resid_right_tau'] = float(np.mean([rp[i] >= TAU and names[rname[i]] == M[i]['cls'] for i in ok]))
        for c in NEG:
            J = [i for i in I if M[i]['cat'] == c]
            if J: d[f'named_{c}'] = float(np.mean(named[J])); d[f'n_{c}'] = len(J)
        d['auc_clip'] = auc(o[pos], o[neg]); pu = [i for i in pos if not np.isnan(u[i])]; nu = [i for i in neg if not np.isnan(u[i])]
        d['auc_unusual'] = auc(u[pu], u[nu]); pu2 = [i for i in pos if not np.isnan(u2[i])]; nu2 = [i for i in neg if not np.isnan(u2[i])]; d['auc_unusual_sw'] = auc(u2[pu2], u2[nu2])
        if pu and nu:                                           # combined: rank average of the two scores
            z = lambda a, J: (a[J] - np.nanmean(a[pu + nu])) / (np.nanstd(a[pu + nu]) + 1e-9); d['auc_both'] = auc(z(o, pu) + z(u, pu), z(o, nu) + z(u, nu))
            thr = np.quantile(u[nu], 0.9)                        # residual named only when unusual (above 90 % of negatives)
            d['resid_named_neg_at_u90'] = float(np.mean([(u[i] > thr) and rp[i] >= TAU for i in nu])); d['resid_right_pos_at_u90'] = float(np.mean([(u[i] > thr) and rp[i] >= TAU and names[rname[i]] == M[i]['cls'] for i in pu]))
            swn = [i for i in nu if M[i]['cat'] in ('switch', 'switch_side') and rname2[i] >= 0]
            if swn: d['resid_sw_named_switch'] = float(np.mean([(u2[i] > np.nanquantile(u2[nu2], 0.9)) and rp2[i] >= TAU for i in swn]))
        res[b] = {a: (round(v, 3) if isinstance(v, float) else v) for a, v in d.items()}
    return res, dict(o=o, u=u, u2=u2, P=P)


if __name__ == '__main__':
    D = sys.argv[1]; split = sys.argv[2] if len(sys.argv) > 2 else 'DEV'; M = json.load(open(os.path.join(D, 'calib_meta.json'), encoding='utf-8')); Z = np.load(os.path.join(D, 'calib_emb.npz'))
    names = list(Z['names']); T = Z['T']; out = {}
    for st in ('plain', 'ell', 'blur', 'both'):
        E = Z[st].astype(np.float32); out[st], _ = evaluate(M, E, T, names, split)
        print(f'== {st} ({split})')
        for b, d in out[st].items(): print(' bin', b, json.dumps(d))
    json.dump(out, open(os.path.join(D, f'calib_eval_{split}_{MODE}.json'), 'w', encoding='utf-8'), indent=1)
