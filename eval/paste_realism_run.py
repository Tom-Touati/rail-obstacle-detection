"""Paste-realism study driver (eval/out/paste_realism_prereg.md). Work files go to --work (outside the repository).

    python eval/paste_realism_run.py --data <railgoerl24> --work <dir> search            # 40 random settings on FIT (S1a AUC)
    python eval/paste_realism_run.py ... render <tag> <FIT|HOLD>                         # tag = old | <settings name>
    python eval/paste_realism_run.py ... score <tag> <FIT|HOLD>                          # S1 AUC (+F1/F2 if seg exists)
"""
import argparse, json, os, shutil, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paste_real as PR
import paste_realism_metrics as M

RANGES = dict(feather=(0.0, 1.2), opacity=(0.75, 1.0), s0=(0.0, 1.4), sr=(0.0, 2.0), motion=(0.0, 1.5), noise=(0.0, 1.5),
              match=(0.0, 1.0), shadow=(0.0, 0.35), contrast=(0.8, 1.8), sharpen=(0.0, 2.5))
SEED = 20261210


class Ctx:
    def __init__(self, a):
        self.data, self.work = a.data, a.work
        S = json.load(open(os.path.join(self.work, 'subset.json'), encoding='utf-8'))
        self.inst = S['instances']
        self._img, self._lab, self._cut, self._real = {}, {}, {}, {}

    def frame(self, stem):
        if stem not in self._img:
            self._img[stem] = cv2.imread(os.path.join(self.data, 'frames', stem + '.jpg'))
        return self._img[stem]

    def labels(self, stem):
        if stem not in self._lab:
            from PIL import Image
            self._lab[stem] = np.array(Image.open(os.path.join(self.data, 'seg', 'labels', stem + '.png')))
        return self._lab[stem]

    def cut(self, c):
        k = c['stem'] + str(c['box'])
        if k not in self._cut:
            self._cut[k] = PR.make_cut(self.frame(c['stem']), self.labels(c['stem']), c['box'])
        return self._cut[k]


def render(ctx, method, settings, split, outdir):
    os.makedirs(outdir, exist_ok=True)
    meta = []
    for ins in ctx.inst:
        if ins['split'] != split:
            continue
        cut = ctx.cut(ins['cut'])
        if cut is None:
            continue
        host = ctx.frame(ins['host']).copy()
        x0, y0, x1, y1 = ins['box']
        h = y1 - y0
        u, v = (x0 + x1) / 2.0, y1 - 1.0
        path = os.path.join(outdir, ins['id'] + '.jpg')
        hp_path = os.path.join(ctx.data, 'frames', ins['host'] + '.jpg')
        if method == 'old':
            ok = PR.paste_old(host, PR.to_bgra_old(cut), u, v, h)
            cv2.imwrite(path, host, [cv2.IMWRITE_JPEG_QUALITY, 90])
        else:
            rng = np.random.default_rng(ins['seed'])
            ok = PR.paste_real(host, cut, u, v, h, settings, rng)
            PR.write_jpeg_like(path, host, hp_path)
        meta.append(dict(id=ins['id'], ok=bool(ok)))
    json.dump(meta, open(os.path.join(outdir, 'meta.json'), 'w'))
    return meta


def feats_for(ctx, split, imgdir):
    """Feature matrices (X paste, X real, pixel paste, pixel real, groups, tiers) for the rendered instances."""
    Xp, Xr, Pp, Pr, G, T, ids = [], [], [], [], [], [], []
    for ins in ctx.inst:
        if ins['split'] != split:
            continue
        p = os.path.join(imgdir, ins['id'] + '.jpg')
        if not os.path.exists(p):
            continue
        im = cv2.imread(p)
        real = ctx.frame(ins['stem'])
        Xp.append(M.features(im, ins['box'])); Pp.append(M.pixel_vec(im, ins['box']))
        rk = ins['id']
        if rk not in ctx._real:
            ctx._real[rk] = (M.features(real, ins['box']), M.pixel_vec(real, ins['box']))
        Xr.append(ctx._real[rk][0]); Pr.append(ctx._real[rk][1])
        G.append(ins['scenario']); T.append(ins['tier']); ids.append(ins['id'])
    return np.array(Xp), np.array(Xr), np.array(Pp), np.array(Pr), np.array(G), np.array(T), ids


def cv_auc(ctx, split, imgdir, kind='gb'):
    Xp, Xr, Pp, Pr, G, T, ids = feats_for(ctx, split, imgdir)
    if kind == 'gb':
        X = np.vstack([Xr, Xp])
    else:
        X = np.vstack([Pr, Pp])
    y = np.r_[np.ones(len(Xr)), np.zeros(len(Xp))]
    return M.auc_grouped_cv(X, y, np.r_[G, G], kind), len(Xr)


_CTX = None


def _init(data, work):
    global _CTX
    _CTX = Ctx(argparse.Namespace(data=data, work=work))


def _score_one(item):
    name, st = item
    d = os.path.join(_CTX.work, 'render', 'tmp_' + name, 'FIT')
    render(_CTX, 'new', st, 'FIT', d)
    auc, n = cv_auc(_CTX, 'FIT', d, 'gb')
    shutil.rmtree(os.path.dirname(d), ignore_errors=True)     # disk: keep only the score
    return auc, n


def auc_grouped_cv_wrap(Xr, Xp, Pr, Pp, G, kind):
    X = np.vstack([Xr, Xp]) if kind == 'gb' else np.vstack([Pr, Pp])
    return M.auc_grouped_cv(X, np.r_[np.ones(len(Xr)), np.zeros(len(Xp))], np.r_[G, G], kind)


GROUPS = {'tiers 0-2': (0, 1, 2), 'tiers 3-4': (3, 4), 'tiers 5-7': (5, 6, 7)}


def func_table(out):
    rows = out['rows']
    L = [f"{out['tag']} {out['split']}: n={len(rows)}", '| group | n | F1 real | F1 paste | F2 real | F2 paste |', '|---|---|---|---|---|---|']
    for g, ts in list(GROUPS.items()) + [('all', tuple(range(8)))]:
        rr = [r for r in rows if r['tier'] in ts]
        if not rr:
            continue
        n = len(rr)
        f = lambda k, i: sum(r[k][i] for r in rr)
        cell = lambda k, i: f'{f(k, i) / n:.2f} {M.wilson(f(k, i), n)}'
        L.append(f"| {g} | {n} | {cell('real', 0)} | {cell('paste', 0)} | {cell('real', 1)} | {cell('paste', 1)} |")
    return chr(10).join(L)


def sample_settings(n, seed=SEED):
    r = np.random.default_rng(seed)
    return [{k: round(float(r.uniform(*v)), 3) for k, v in RANGES.items()} for _ in range(n)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True); ap.add_argument('--work', required=True)
    ap.add_argument('cmd'); ap.add_argument('args', nargs='*')
    a = ap.parse_args()
    ctx = Ctx(a)
    if a.cmd in ('search', 'resume'):
        from concurrent.futures import ProcessPoolExecutor
        res = []
        nproc = 6

        def run_all(named):
            with ProcessPoolExecutor(nproc, initializer=_init, initargs=(a.data, a.work)) as ex:
                out = list(ex.map(_score_one, named))
            for (name, st), (auc, n) in zip(named, out):
                res.append(dict(name=name, settings=st, auc_fit_gb=auc, n=n, stage='random' if name.startswith('cand') else 'coord'))
            json.dump(res, open(os.path.join(a.work, 'search.json'), 'w', encoding='utf-8'), indent=1)
            return out
        first_round = 0
        if a.cmd == 'resume':                      # after a crash: a.args = [first round, cur.json]
            res.extend(json.load(open(os.path.join(a.work, 'search.json'), encoding='utf-8')))
            first_round = int(a.args[0])
            cur = json.load(open(a.args[1], encoding='utf-8'))
            cur_auc = min(r['auc_fit_gb'] for r in res if r['settings'] == cur)
        else:
            run_all([(f'cand{i:02d}', st) for i, st in enumerate(sample_settings(40))])
            best = min(res, key=lambda r: r['auc_fit_gb'])
            cur, cur_auc = dict(best['settings']), best['auc_fit_gb']
        print('random best', round(cur_auc, 3), cur, flush=True)
        for rnd, frac in list(enumerate((0.2, 0.1, 0.05, 0.025)))[first_round:]:
            moves = []
            for k, (lo, hi) in RANGES.items():
                for sgn in (1, -1):
                    st = dict(cur); st[k] = round(float(np.clip(cur[k] + sgn * frac * (hi - lo), lo, hi)), 3)
                    if st[k] != cur[k]:
                        moves.append((f'coord{rnd}_{k}_{"+" if sgn > 0 else "-"}', st))
            out = run_all(moves)
            k = int(np.argmin([o[0] for o in out]))
            if out[k][0] < cur_auc:
                cur, cur_auc = moves[k][1], out[k][0]
            print('round', rnd, 'best', round(cur_auc, 3), cur, flush=True)
        json.dump(cur, open(os.path.join(a.work, 'best_auc.json'), 'w', encoding='utf-8'))
    elif a.cmd == 'render':
        tag, split = a.args
        if tag == 'old':
            render(ctx, 'old', None, split, os.path.join(a.work, 'render', 'old', split))
        else:
            S = {x['name']: x['settings'] for x in json.load(open(os.path.join(a.work, 'search.json'), encoding='utf-8')) if x['settings']}
            if os.path.exists(os.path.join(a.work, 'chosen.json')):
                S['chosen'] = json.load(open(os.path.join(a.work, 'chosen.json'), encoding='utf-8'))
            render(ctx, 'new', S[tag], split, os.path.join(a.work, 'render', tag, split))
    elif a.cmd == 'func':                          # F1/F2 of real and pasted instances (needs <dir>/seg/labels)
        tag, split = a.args
        d = os.path.join(a.work, 'render', tag, split)
        out = dict(tag=tag, split=split, tiers={}, rows=[])
        from PIL import Image
        for ins in ctx.inst:
            if ins['split'] != split or not os.path.exists(os.path.join(d, 'seg', 'labels', ins['id'] + '.png')):
                continue
            lp = np.array(Image.open(os.path.join(d, 'seg', 'labels', ins['id'] + '.png')))
            r1, r2 = M.f1_f2(ctx.labels(ins['stem']), ins['box'])
            p1, p2 = M.f1_f2(lp, ins['box'])
            out['rows'].append(dict(id=ins['id'], tier=ins['tier'], real=[r1, r2], paste=[p1, p2]))
        json.dump(out, open(os.path.join(a.work, f'func_{tag}_{split}.json'), 'w'), indent=0)
        print(func_table(out))
    elif a.cmd == 'holdauc':                       # S1: train on FIT (real vs paste), AUC on HOLD; per tier group on HOLD
        tag = a.args[0]
        dF, dH = (os.path.join(a.work, 'render', tag, sp) for sp in ('FIT', 'HOLD'))
        res = {}
        for kind in ('gb', 'lr'):
            XpF, XrF, PpF, PrF, GF, TF, _ = feats_for(ctx, 'FIT', dF)
            XpH, XrH, PpH, PrH, GH, TH, _ = feats_for(ctx, 'HOLD', dH)
            Xtr = np.vstack([XrF, XpF]) if kind == 'gb' else np.vstack([PrF, PpF])
            Xte = np.vstack([XrH, XpH]) if kind == 'gb' else np.vstack([PrH, PpH])
            ytr = np.r_[np.ones(len(XrF)), np.zeros(len(XpF))]; yte = np.r_[np.ones(len(XrH)), np.zeros(len(XpH))]
            auc = M.auc_train_test(Xtr, ytr, Xte, yte, kind)
            rng = np.random.default_rng(0); n = len(yte); boots = []
            idx_r, idx_p = np.arange(len(XrH)), np.arange(len(XpH))
            for _ in range(300):                                 # paired bootstrap over instances
                b = rng.integers(0, len(XrH), len(XrH))
                yy = np.r_[np.ones(len(b)), np.zeros(len(b))]
                XX = np.vstack([Xte[:len(XrH)][b], Xte[len(XrH):][b]])
                m = M._fit_gb() if kind == 'gb' else M._fit_lr()
                m.fit(Xtr, ytr); boots.append(M.roc_auc_score(yy, m.predict_proba(XX)[:, 1]))
            res[kind] = dict(auc_hold=round(auc, 3), ci95=[round(float(np.percentile(boots, 2.5)), 3), round(float(np.percentile(boots, 97.5)), 3)],
                             auc_fit_cv=round(auc_grouped_cv_wrap(XrF, XpF, PrF, PpF, GF, kind), 3), n_hold=int(len(XrH)))
        json.dump(res, open(os.path.join(a.work, f'holdauc_{tag}.json'), 'w'))
        print(tag, json.dumps(res))
    elif a.cmd == 'score':
        tag, split = a.args
        d = os.path.join(a.work, 'render', tag, split)
        print(tag, split, 'AUC gb', cv_auc(ctx, split, d, 'gb'), 'AUC lr', cv_auc(ctx, split, d, 'lr'))


if __name__ == '__main__':
    main()
