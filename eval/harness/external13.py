"""Step 13 on external data (RailGoerl24, OSDaR23): the contrast / segmentation / classifier chain on the clean calibration set of step 8, by size.
    python external13.py run S8_DIR OUT_DIR [MAX_PER_CELL]      (GPU)        python external13.py table OUT_DIR
SINGLE PICTURE only: the samples of calib8_set.py are places in single pictures, so nothing is accumulated and no tracker runs here.
The radar is SIMULATED: these recordings have none. The echo is put at the label's foot point (positives) or at the clean negative's point, at the
sample's own pixels per metre, and then moved by a fixed pseudo-random offset of up to +-1.5 m sideways and +-0.4 m in height, as the system's
far track centre is off on the ride. Everything else is contrast13.py / cls13.py unchanged (same constants; none was set on these data).
Groups: persons and non-person objects on our band (RailGoerl24), poles and persons beside the band (OSDaR23, HELD), clean negatives (clear,
parallel, switch, branch). Size bins = pixels per metre, as in calib8. Never reads evaluate.py."""
import collections, json, os, pickle, random, sys

import cv2
import numpy as np

import contrast13 as C
import ride13 as R13

NEG = ('clear', 'parallel', 'switch', 'branch'); TAU = 0.5


def run(s8, od, cap=120):
    import calib8_set as C8, cls13
    M = json.load(open(os.path.join(s8, 'calib8_meta.json'), encoding='utf-8')); N = cls13.Nets(); rnd = random.Random(13); cnt = collections.Counter(); out = []; cur = (None, None); order = list(range(len(M))); rnd.shuffle(order); pick = []
    for j in order:
        x = M[j]; pos = x['cat'] in ('positive', 'pole')
        if not (pos or x['cat'] in NEG) or (x['cat'] == 'positive' and x['src'] == 'rg' and x.get('assoc') != 'band'): continue
        key = (x['split'], x['cat'] if not pos else ('person' if x['cls'] == 'person' else x['cat'] if x['cat'] == 'pole' else 'object') + x['src'], x['bin'])
        if cnt[key] >= cap: continue
        cnt[key] += 1; pick.append(j)
    if os.environ.get('B13_ONLY'): pick = [int(j) for j in os.environ['B13_KEEP'].split(',')]                 # only the samples for the picture -> external13_keep.pkl
    pick.sort(key=lambda j: M[j]['img']); print(len(pick), 'samples', flush=True)
    for n, j in enumerate(pick):
        x = M[j]; r_ = random.Random(1000 + j); du, dv = r_.uniform(-1.5, 1.5), r_.uniform(-0.4, 0.4)
        if cur[0] != x['img']: cur = (x['img'], C8.read(x['img']))
        img = cur[1]; s = float(x['s']); u = float(x.get('u_track', x['u'])) + du * s; v = float(x['v']) + dv * s
        o = C.Echo().step(img, u, v, s); P = C.pieces(o['z1'], 'c'); rec = dict(j=j, n=len(P), pk=C.peak(o['z1'], 'c')[0], pkc=max(C.peak(o['z1'], 'l')[0], C.peak(o['z1'], 'r')[0]), nctl=len(C.pieces(o['z1'], 'l')) + len(C.pieces(o['z1'], 'r')))
        V = {}; AL = {}
        def add(name, cx, cy, sd, alpha=None, rbox=None):
            c, Mx = cls13.view(o['crop'], cx, cy, sd)
            if rbox is not None: c = cls13.ring(c, Mx, rbox)
            V[name] = c
            if alpha is not None: AL[name] = cls13.warp_mask(alpha, Mx)
        add('sys', C.col(0.0), C.row(0.9), cls13.SD)
        if 'box' in x:
            b = R13.to_metric(x['box'], o['place']); rec['lab_h'] = (b[3] - b[1]) / C.G; rec['lab_w'] = (b[2] - b[0]) / C.G; on = [R13.on_box(p, b) for p in P]; rec['any_on'] = any(on); rec['best_on'] = bool(on and on[0]); rec['false'] = sum(not q for q in on)
            k = next((i for i, q in enumerate(on) if q), None)
            if k is not None: rec['iou'] = R13.iou_box(P[k]['mask'], b); rec['h'] = P[k]['h']; g = C.grabcut(o['crop'], P[k]['mask']); rec['iou_gc'] = R13.iou_box(g, b)
            zb = cv2.blur(o['z1'], (max(1, int(C.BOX_W * C.G)), max(1, int(C.BOX_H * C.G)))); wm = R13.box_mask(b, 0.1) & C.HM['c']; bg = C.HM['c'] & ~R13.box_mask(b, 0.4)
            if wm.any() and bg.any(): rec['zo'] = float(zb[wm].max()); rec['zbg'] = float(zb[bg].max())
            cx, cy = 0.5 * (b[0] + b[2]), 0.5 * (b[1] + b[3])
            for c2, sd in (('', cls13.SD), ('_2', 2 * cls13.SD)): add('lab_pc' + c2, cx, cy, sd); add('lab_ring' + c2, cx, cy, sd, rbox=b); add('lab_a' + c2, cx, cy, sd, R13.box_mask(b))
        else: rec['false'] = len(P)
        if P:
            p = P[0]; bx = p['box']; cx, cy = 0.5 * (bx[0] + bx[2]), 0.5 * (bx[1] + bx[3])
            for c2, sd in (('', cls13.SD), ('_2', 2 * cls13.SD)): add('pc' + c2, cx, cy, sd); add('ring' + c2, cx, cy, sd, rbox=bx); add('a_thr' + c2, cx, cy, sd, p['mask'])
        res = {}; pl = [k for k in V if k not in AL]; al = list(AL)
        for k, pr in zip(pl, N.probs(N.plain([V[k] for k in pl]))): res[k] = pr.astype(np.float16)
        if al:
            for k, pr in zip(al, N.probs(N.alpha('b16', [V[k] for k in al], [AL[k] for k in al]))): res[k] = pr.astype(np.float16)
        rec['P'] = res; out.append(rec)
        if os.environ.get('B13_KEEP') and str(j) in os.environ['B13_KEEP'].split(','): rec['keep'] = dict(o, pieces=P)
        if n % 200 == 0: print(n, flush=True)
    pickle.dump(dict(rec=out, names=N.names, meta={r['j']: M[r['j']] for r in out}), open(os.path.join(od, 'external13_keep.pkl' if os.environ.get('B13_ONLY') else 'external13.pkl'), 'wb'))


def table(od):
    D = pickle.load(open(os.path.join(od, 'external13.pkl'), 'rb')); names = D['names']; isbg = np.array([n.startswith('_') for n in names]); M = D['meta']; R = D['rec']; out = []; L = ['8-12', '12-20', '20-40', '40-80', '80+']; md = lambda v: f'{np.median(v):.1f}' if len(v) else '-'
    grp = (('person on our band (RailGoerl24)', lambda x: x['cat'] == 'positive' and x['cls'] == 'person' and x['src'] == 'rg'), ('non-person object on our band (RailGoerl24)', lambda x: x['cat'] == 'positive' and x['cls'] != 'person' and x['src'] == 'rg'),
           ('person beside the band (OSDaR23)', lambda x: x['cat'] == 'positive' and x['src'] == 'osdar'), ('pole (OSDaR23)', lambda x: x['cat'] == 'pole'))
    for sp in ('DEV', 'HELD'):
        out.append(f'\n{sp}, single picture, simulated radar place. Per px per metre ({" | ".join(L)}).\n'); out.append('| group | n | thing z above the zone\'s clutter | a standing piece on the thing: any / the best | IoU with the label box: threshold piece / GrabCut | piece height / label height (median) | false standing pieces per picture |'); out.append('|---|---|---|---|---|---|---|')
        for gn, f in grp:
            cells = [[] for _ in range(6)]; any_ = False
            for b in range(1, 6):
                X = [r for r in R if M[r['j']]['split'] == sp and M[r['j']]['bin'] == b and f(M[r['j']])]
                if not X: [c.append('-') for c in cells]; continue
                any_ = True; g = lambda k: [r[k] for r in X if k in r]; zz = [r['zo'] > r['zbg'] for r in X if 'zo' in r]
                cells[0].append(str(len(X))); cells[1].append(f'{100 * np.mean(zz):.0f} %' if zz else '-'); cells[2].append(f"{100 * np.mean([r.get('any_on', False) for r in X]):.0f} / {100 * np.mean([r.get('best_on', False) for r in X]):.0f} %")
                cells[3].append(f"{md(g('iou'))} / {md(g('iou_gc'))}"); cells[4].append(md([r['h'] / max(r['lab_h'], 1e-3) for r in X if 'h' in r])); cells[5].append(f"{np.mean(g('false')):.1f}")
            if any_: out.append(f'| {gn} | ' + ' | '.join(' / '.join(c) if i != 3 else ' ; '.join(c) for i, c in enumerate(cells)) + ' |')
        for cat in NEG:
            c = []
            for b in range(1, 6):
                X = [r for r in R if M[r['j']]['split'] == sp and M[r['j']]['bin'] == b and M[r['j']]['cat'] == cat]; c.append(f"{len(X)}: {100 * np.mean([r['false'] > 0 for r in X]):.0f} %, {np.mean([r['false'] for r in X]):.1f}" if X else '-')
            out.append(f'| nothing there: {cat} (n: pictures with >= 1 standing piece, pieces per picture) | ' + ' / '.join(c) + ' | | | | | |')
        views = sorted({k for r in R for k in r['P']}); out.append(f'\n{sp}: named right, % of all samples of the cell (a view on a segmented piece counts as not named when there is no piece; in brackets: of the samples whose best piece sits on the thing). Negatives: named anything.\n'); out.append('| view | ' + ' | '.join(g[0] for g in grp) + ' | clear | switch + branch |'); out.append('|---|' + '---|' * (len(grp) + 2))
        for v in views:
            row = []
            for gn, f in grp:
                c = []
                for b in range(1, 6):
                    X = [r for r in R if M[r['j']]['split'] == sp and M[r['j']]['bin'] == b and f(M[r['j']])]
                    if not X: c.append('-'); continue
                    ok = [v in r['P'] and names[int(r['P'][v].argmax())] == M[r['j']]['cls'] and float(r['P'][v].max()) >= TAU for r in X]; on = [o_ for o_, r in zip(ok, X) if r.get('best_on')]
                    c.append(f'{100 * np.mean(ok):.0f}' + (f' ({100 * np.mean(on):.0f})' if on and not v.startswith(('lab', 'sys')) else ''))
                row.append(' / '.join(c))
            for cats in (('clear',), ('switch', 'branch')):
                c = []
                for b in range(1, 6):
                    X = [r for r in R if M[r['j']]['split'] == sp and M[r['j']]['bin'] == b and M[r['j']]['cat'] in cats]
                    c.append(f"{100 * np.mean([v in r['P'] and (not isbg[int(r['P'][v].argmax())]) and float(r['P'][v].max()) >= TAU for r in X]):.0f}" if X else '-')
                row.append(' / '.join(c))
            out.append(f'| {v} | ' + ' | '.join(row) + ' |')
    s = '\n'.join(out); print(s); open(os.path.join(od, 'external13_table.md'), 'w', encoding='utf-8').write(s + '\n')


if __name__ == '__main__':
    if sys.argv[1] == 'run': run(sys.argv[2], sys.argv[3], *[int(a) for a in sys.argv[4:5]])
    else: table(sys.argv[2])
