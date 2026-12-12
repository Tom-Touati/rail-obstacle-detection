"""Step 8 offline evaluation on the cached crops of calib8_set.py (+ calib8_long.py).   python calib8_eval.py DIR  -> DIR/calib8_eval.json, table
Per split (DEV first, then HELD), per size bin, NON-PERSON objects and persons apart (positives associated with our band; 'any' = all):
  highlight views (each raw and with normalised scores):
     AUC     object score o = log(sum p class prompts / sum p background prompts), positives against the clean negatives (clear, parallel,
             switch, branch) of the bin
     right   best prompt is the thing's class with p >= 0.5          named_clear / named_switch   share of clear / switch + branch crops named
     normalised = each prompt's logit minus its mean over the same view on DEV clear crops of that bin (bins with < 10: all bins pooled),
             as in the red-circle paper; the means are written to out/norm8.json for the system
  baseline to ignore (plain1 crop unless said):
     u_med   1 - cos to the median of the bank (step 7.4)            u_nn   1 - max cos to the bank (nearest neighbour)
     u_ref   1 - cos(the thing's crop at the reference's pixel size, ref_far: our track beyond it in the same picture)
     u_br    1 - cos to the branch rail's crop (switch frames)      u_any  1 - max cos over bank, ref_far, ref_br
     pr_same nearest-patch residual on CLIP patch tokens (plain2): for each patch of the region, 1 - max cos to the patches of OUR BAND in
             the same crop outside the region (clear rail just before and beyond it); mean of the top 3
     pr_bank the same with the region patches of up to 8 bank crops added to the reference patches
     diff    logit difference per prompt: T.crop - mean(T.refs) (refs = 3 nearest bank crops, ref_far, ref_br), softmax over ALL prompts
             (background kept), normal temperature -> o_diff (AUC), right / named as above
     o+u..   sum of z-scores
  bank = clear and clear_u crops of the same size bin: BANK=same (default) the same recording's other pictures (what the system keeps),
         BANK=loo the other recordings of the split."""
import collections, json, os, sys

import numpy as np

TAU = 0.5
NEG = ('clear', 'parallel', 'switch', 'branch')
BANK = os.environ.get('BANK', 'same')
REC = lambda x: ''.join(c for c in x['rec'] if c.isdigit())[:2] if x['src'] == 'rg' else x['rec']


def auc(pos, neg):
    pos, neg = np.asarray(pos, float), np.asarray(neg, float); pos, neg = pos[np.isfinite(pos)], neg[np.isfinite(neg)]
    if len(pos) < 2 or len(neg) < 2: return None
    a = np.concatenate([pos, neg]); o = a.argsort(); r = np.empty(len(a)); r[o] = np.arange(1, len(a) + 1)
    for v in np.unique(a[np.isin(a, a[np.nonzero(np.diff(np.sort(a)) == 0)[0]])]): r[a == v] = r[a == v].mean()        # ties share their rank
    return round(float((r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))), 3)


def norm_means(M, L, bins=6):
    """mean logit per prompt over DEV clear crops per bin"""
    out = {}; allc = [i for i, x in enumerate(M) if x['split'] == 'DEV' and x['cat'] == 'clear']
    for b in range(bins):
        I = [i for i in allc if M[i]['bin'] == b]; out[b] = L[I if len(I) >= 10 else allc].mean(0)
    return out


def probs(L):
    P = np.exp(L - L.max(1, keepdims=True)); return P / P.sum(1, keepdims=True)


def summary(M, P, names, score, groups, split, extra=None):
    isbg = np.array([n.startswith('_') for n in names]); k = P.argmax(1); named = (~isbg[k]) & (P.max(1) >= TAU); out = {}
    for b in range(6):
        neg = [i for i, x in enumerate(M) if x['split'] == split and x['bin'] == b and x['cat'] in NEG]; d = {}
        for g, sel in groups.items():
            pos = [i for i, x in enumerate(M) if x['split'] == split and x['bin'] == b and sel(x)]
            if pos: d[g] = dict(n=len(pos), auc=auc(score[pos], score[neg]), right=round(float(np.mean([named[i] and names[k[i]] == M[i]['cls'] for i in pos])), 3), wrong=round(float(np.mean([named[i] and names[k[i]] != M[i]['cls'] for i in pos])), 3))
        for c, cats in (('clear', ('clear',)), ('switch', ('switch', 'branch')), ('parallel', ('parallel',))):
            J = [i for i in neg if M[i]['cat'] in cats]
            if J: d['named_' + c] = round(float(named[J].mean()), 3); d['n_' + c] = len(J)
        if d: out[b] = d
    return out


GROUPS = {'object': lambda x: x['cat'] == 'positive' and x['cls'] != 'person' and x.get('assoc') == 'band', 'person': lambda x: x['cat'] == 'positive' and x['cls'] == 'person' and x.get('assoc') == 'band',
          'object_any': lambda x: x['cat'] == 'positive' and x['cls'] != 'person', 'person_any': lambda x: x['cat'] == 'positive' and x['cls'] == 'person'}


def bank_of(M):
    idx = collections.defaultdict(list)
    for i, x in enumerate(M):
        if x['cat'] in ('clear', 'clear_u'): idx[(REC(x) if BANK == 'same' else x['split'], x['bin'])].append(i)
    def f(i):
        x = M[i]
        return [j for j in idx.get((REC(x) if BANK == 'same' else x['split'], x['bin']), []) if (M[j]['stem'] != x['stem'] if BANK == 'same' else REC(M[j]) != REC(x))]
    return f


def baseline(M, Z, PT, names, T):
    """-> scores dict (arrays over samples, NaN where not defined), logit-difference logits"""
    E = Z['plain1'].astype(np.float32); n = len(M); bank = bank_of(M); S = {k: np.full(n, np.nan) for k in ('u_med', 'u_nn', 'u_ref', 'u_br', 'u_any', 'pr_same', 'pr_bank')}
    Lp = 100 * E @ T.T; Ld = np.full_like(Lp, np.nan); RF, OL, RB = (Z[k].astype(np.float32) for k in ('ref_far', 'obj_low', 'ref_br')); fr, fb = Z['fg_mar2o'].reshape(n, 196), Z['fg_band2'].reshape(n, 196)
    for i, x in enumerate(M):
        B = bank(i); refs = []; cs = []
        if len(B) >= 5:
            c = E[B] @ E[i]; med = np.median(E[B], 0); S['u_med'][i] = 1 - float(E[i] @ med / np.linalg.norm(med)); S['u_nn'][i] = 1 - float(c.max()); cs.append(float(c.max())); refs += [E[j] for j in np.array(B)[np.argsort(-c)[:3]]]
        if x.get('has_ref'): S['u_ref'][i] = 1 - float(OL[i] @ RF[i]); cs.append(float(OL[i] @ RF[i])); refs.append(RF[i])
        if x.get('has_br'): S['u_br'][i] = 1 - float(E[i] @ RB[i]); cs.append(float(E[i] @ RB[i])); refs.append(RB[i])
        if cs: S['u_any'][i] = 1 - max(cs)
        if refs: Ld[i] = Lp[i] - 100 * np.mean(refs, 0) @ T.T
        if PT is not None:
            q = fr[i]; r = fb[i] & ~q
            if q.any() and r.sum() >= 2:
                p = PT[i].astype(np.float32); d = 1 - (p[q] @ p[r].T).max(1); S['pr_same'][i] = float(np.sort(d)[-3:].mean())
                if len(B) >= 5:
                    rp = np.concatenate([p[r]] + [PT[j].astype(np.float32)[fr[j]] for j in B[:8]]); d = 1 - (p[q] @ rp.T).max(1); S['pr_bank'][i] = float(np.sort(d)[-3:].mean())
    return S, Ld


if __name__ == '__main__':
    D = sys.argv[1]; M = json.load(open(os.path.join(D, 'calib8_meta.json'), encoding='utf-8')); Z = dict(np.load(os.path.join(D, 'calib8_emb.npz')))
    if os.path.exists(os.path.join(D, 'calib8_long.npz')): Z.update(np.load(os.path.join(D, 'calib8_long.npz')))
    names = [str(n) for n in Z['names']]; T = Z['T'].astype(np.float32); isbg = np.array([n.startswith('_') for n in names]); PT = np.load(os.path.join(D, 'pt2.npy'), mmap_mode='r') if os.path.exists(os.path.join(D, 'pt2.npy')) else None
    views = [k for k in Z if k not in ('names', 'T', 'ref_far', 'obj_low', 'ref_br') and not k.startswith('fg_')]; out = {'views': {}, 'baseline': {}, 'counts': dict(collections.Counter(f"{x['split']} {x['cat']} {x.get('assoc', '')}" for x in M))}; NORM = {}
    osc = lambda P: np.log(P[:, ~isbg].sum(1) + 1e-9) - np.log(P[:, isbg].sum(1) + 1e-9)
    for v in views:
        L = 100 * Z[v].astype(np.float32) @ T.T; mu = norm_means(M, L); NORM[v] = {b: [round(float(a), 3) for a in m] for b, m in mu.items()}
        Ln = L - np.stack([mu[x['bin']] for x in M]) + L.mean()
        for tag, LL in (('raw', L), ('norm', Ln)):
            P = probs(LL); out['views'][f'{v} {tag}'] = {sp: summary(M, P, names, osc(P), GROUPS, sp) for sp in ('DEV', 'HELD')}
    S, Ld = baseline(M, Z, PT, names, T); P1 = probs(100 * Z['plain1'].astype(np.float32) @ T.T); o = osc(P1); ok = np.isfinite(Ld[:, 0]); Pd = np.zeros_like(P1); Pd[ok] = probs(Ld[ok]); od = np.where(ok, osc(Pd), np.nan)
    z = lambda a, I: (a - np.nanmean(a[I])) / (np.nanstd(a[I]) + 1e-9)
    for sp in ('DEV', 'HELD'):
        res = {}
        for b in range(6):
            I = [i for i, x in enumerate(M) if x['split'] == sp and x['bin'] == b]; neg = [i for i in I if M[i]['cat'] in NEG]; d = {}
            sc = dict(S, o=o, o_diff=od); sc.update({f'o+{k}': z(o, I) + z(S[k], I) for k in ('u_nn', 'u_any', 'pr_same', 'pr_bank')})
            for g in ('object', 'person'):
                pos = [i for i in I if GROUPS[g](M[i])]
                if not pos: continue
                d[g] = {k: (auc(a[pos], a[neg]), int(np.isfinite(a[pos]).sum()), int(np.isfinite(a[neg]).sum())) for k, a in sc.items()}
                pk = [i for i in pos if ok[i]]; kk = Pd.argmax(1)
                if pk: d[g]['diff_right'] = round(float(np.mean([(not isbg[kk[i]]) and Pd[i].max() >= TAU and names[kk[i]] == M[i]['cls'] for i in pk])), 3); d[g]['plain_right_same'] = round(float(np.mean([(not isbg[P1[i].argmax()]) and P1[i].max() >= TAU and names[P1[i].argmax()] == M[i]['cls'] for i in pk])), 3)
            for c, cats in (('clear', ('clear',)), ('switch', ('switch', 'branch'))):
                J = [i for i in neg if M[i]['cat'] in cats and ok[i]]
                if J: d[f'diff_named_{c}'] = round(float(np.mean([(not isbg[Pd[i].argmax()]) and Pd[i].max() >= TAU for i in J])), 3); d[f'plain_named_{c}'] = round(float(np.mean([(not isbg[P1[i].argmax()]) and P1[i].max() >= TAU for i in J])), 3); d[f'n_{c}'] = len(J)
            if d: res[b] = d
        out['baseline'][sp] = res
    json.dump(out, open(os.path.join(D, f'calib8_eval_{BANK}.json'), 'w', encoding='utf-8'), indent=1)
    json.dump(dict(names=names, note='mean logit (100 x cosine) per prompt over DEV clear crops, per view and size bin (calib8_eval.py)', views=NORM), open(os.path.join(D, 'norm8.json'), 'w', encoding='utf-8'))
    np.savez_compressed(os.path.join(D, f'calib8_scores_{BANK}.npz'), o=o, o_diff=od, **S)
    for sp in ('DEV', 'HELD'):
        print(f'\n===== {sp}: views. per bin: object n/AUC/right/wrong | person n/AUC/right | named clear / switch')
        for v, r in out['views'].items():
            line = []
            for b in ('1', '2', '3', '4', '5'):
                d = r[sp].get(int(b))
                if not d: continue
                f = lambda g: f"{d[g]['n']}/{d[g]['auc']}/{d[g]['right']:.2f}/{d[g]['wrong']:.2f}" if g in d else '-'
                line.append(f"b{b} O {f('object')} P {f('person')} c {d.get('named_clear', '-')} s {d.get('named_switch', '-')}")
            print(f'{v:14s}', ' | '.join(line))
        print(f'\n===== {sp}: baseline (bank = {BANK}). AUC (n pos, n neg)')
        for b, d in out['baseline'][sp].items(): print(' bin', b, json.dumps(d))
