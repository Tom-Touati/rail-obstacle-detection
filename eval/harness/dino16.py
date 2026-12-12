"""Step 16: the class-agnostic DINOv2 detector of variants/dino16.py as a study (detector table, false regions, ellipse quality, CLIP naming
with the region's ring, the evidence table, the picture). Packages: the far versions of simx.py (x_*: '_A' the source's own pixels, '_B'
SIMULATED by downscaling) and the ride. Distances are our-lens metres. Never reads evaluate.py. HELD packages are not read unless split=HELD.
    python dino16.py feat OUT PACKAGE...            (GPU) the continuity anomaly map of every picture -> OUT/a_<package>.npz; ms per picture
    python dino16.py table OUT [split=DEV] [pk=..]  detector + tracks on the stored maps -> detector table, false regions, ellipse quality; OUT/tr_<package>.json
    python dino16.py store OUT STORE.npz [model=v2] the k-NN store of labelled region embeddings (external DEV), after emb
    python dino16.py llr OUT TABLE.json [model=v2]  the evidence term (logistic fit on mean Z, pictures seen, k-NN share for a thing), from the DEV tracks, after emb
    python dino16.py names OUT [split=DEV]          (GPU) CLIP on the tracks' crops: plain / ring from the region / ring from the label -> OUT/names_<split>.json + table
    python dino16.py emb OUT [split=DEV]            (GPU, D16_MODEL=v2|v3) region-mean DINO embeddings of the tracks' regions and of the label boxes -> OUT/emb_<model>_<split>.npz
    python dino16.py knn OUT model=v2 test=DEV,ride k-NN / prototype namer on those embeddings against CLIP (store = external DEV; DEV leave-one-recording-out)
    python dino16.py system OUT VARIANT... [split=DEV] [thr=0.44,0.30]   the stored rows of quickx.py runs: per thing detection / classification distance, false-alarm seconds by source
    python dino16.py tiles OUT ZOOM15_DIR [split=DEV]   (GPU) the same second stage on step 15's zoomed-tile pieces (zoom15.py candidates, read-only)
    python dino16.py timing OUT PACKAGE...          milliseconds per stage of the branch on this machine
    python dino16.py picture OUT OUT.jpg            the grid: strip | anomaly + region | ellipse in the picture | the crop CLIP gets + its answer
Settings of the detector by environment (D16_ZT, D16_HITS, D16_WIN, D16_MOVE, D16_MINP, D16_BUF, D16_SIG0, D16_CLEAR)."""
import collections, glob, json, os, sys, time

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import package, load, save, DATA
from variants import dino16 as D
from variants import region as RG
from variants.naming import sbin

RIDE_G = dict(V_H=355.3, U_VP=670.3, F_PX=4655.0, F_FOOT=10994.0)
EXTRA = {'ride': [dict(name='motor_cover', cls='motor cover', kind='infrastructure', s=1031.0, lat=0.0, h=0.4, w=1.7)]}      # RESULTS.md step 8: the cover of the ride's switch 2
RIDE_ZONES = [(790, 820, 'switch'), (930, 1005, 'switch'), (1035, 1095, 'switch')]                                      # switch_labels.json; a parallel track runs all along
CROSS = {'rg46': (21, 38), 'rg48': (21, 26)}                                                                               # source pictures (labelled 'plain') in which a paved level crossing lies ahead in view: by eye from a contact sheet, step 16
BANDS = [(30, 60), (60, 100), (100, 150), (150, 200), (200, 300), (300, 450), (450, 1e9)]
band = lambda z: next((k for k, (a, b) in enumerate(BANDS) if a <= z < b), None)
tol = lambda z: max(5.0, 0.15 * z)                                    # 'at the thing': the region's foot is known to one patch row (15 % of the distance)
SPLIT = lambda pn: 'DEV' if pn == 'ride' else package(pn)['sim']['split']


def stem(f): return f.get('stem') or os.path.splitext(os.path.basename(f['img']))[0]


def mask(f):
    p = os.path.join(DATA, 'masks', 'own', 'rail', stem(f) + '.png'); m = cv2.imread(p, 0) if os.path.exists(p) else cv2.imread(f.get('rail') or '', 0)
    return None if m is None else m > 127


def truth(pk, pn, f, g, uc=None):
    """the labelled things of this picture: dict(name, cls, kind, z, box in the picture or None)"""
    out = []; vh, F, FF = g['V_H'], g['F_PX'], g['F_FOOT']
    for o in list(pk['objects']) + EXTRA.get(pn, []):
        z = o['z'].get(str(f['i'])) if 'z' in o else o['s'] - f['odo']
        if z is None or z <= 3: continue
        v = vh + FF / z; s = F / z; bx = None
        if uc is not None and v < 719: u = float(uc[int(v)]) + o.get('lat', 0.0) * s; bx = (u - o['w'] * s / 2, v - o['h'] * s, u + o['w'] * s / 2, v)
        out.append(dict(name=o['name'], cls=o['cls'], kind=o.get('kind', 'person' if o['cls'] == 'person' else 'object'), z=float(z), box=bx, flat=o['w'] > 1.5 * o['h']))
    return out + [dict(name='bystander', cls='person', kind='people', z=float(z), box=None, flat=False) for z in f.get('people', [])]


def zone(pn, pk, f, z):
    if pn == 'ride': return next((k for a, b, k in RIDE_ZONES if a - 10 <= f['odo'] + z <= b + 10), 'parallel')
    c = CROSS.get(pk['sim']['src'])
    return 'crossing' if c and c[0] <= f.get('src', -1) <= c[1] else f.get('zone', 'unlabelled')


def feat(od, names):
    Dn = D.Dino()
    for pn in names:
        pk = package(pn); g = pk.get('geometry') or RIDE_G; geo = D.geometry(g); out = []; ms = []; prev = None
        for f in pk['frames']:
            im = cv2.imread(f['img']); m = mask(f)
            if im is None or m is None: continue
            if im.shape[1] != 1280: im = cv2.resize(im, (1280, 720))
            uc = prev if prev is not None else D.centre(m, g); prev = D.centre(m, g)          # the PREVIOUS picture's axis (the first picture: its own)
            if prev is None: prev = uc
            if uc is None: continue
            t0 = time.perf_counter(); st = D.strip(im, uc, g, geo); t1 = time.perf_counter(); A = Dn(st)
            if Dn.dev == 'cuda': Dn.t.cuda.synchronize()
            ms.append((1e3 * (t1 - t0), 1e3 * (time.perf_counter() - t1))); out.append(dict(i=f['i'], A=A.astype(np.float16), uc=uc.astype(np.float32)))
        np.savez_compressed(os.path.join(od, f'a_{pn}.npz'), frames=np.array(out, dtype=object), g=json.dumps(g)); ms = np.array(ms[5:] or ms)
        print(pn, len(out), 'pictures; warp', f'{np.median(ms[:, 0]):.1f} ms, model + continuity {np.median(ms[:, 1]):.1f} ms median ({np.percentile(ms[:, 1], 95):.1f} p95); strip {st.shape[1]} x {st.shape[0]}', flush=True)


def tracks(od, pn):
    """the detector over one package's stored maps -> per picture: dict(i, odo, z0 (nearest visible m), th (truth), tr (confirmed tracks, with the ellipse and what they are on))"""
    z = np.load(os.path.join(od, f'a_{pn}.npz'), allow_pickle=True); g = json.loads(str(z['g'])); pk = package(pn); F = {f['i']: f for f in pk['frames']}; det = D.Detector(g); out = []; z0 = g['F_FOOT'] / (717.0 - g['V_H'])
    for fr in z['frames']:
        f = F[fr['i']]; uc = fr['uc']; th = truth(pk, pn, f, g, uc); T = det.step(fr['A'].astype(np.float32), f['odo']); rows = []
        for t in T:                                                    # 'on': a labelled thing first (the bystander list repeats labelled persons)
            on = min((h for h in th if abs(h['z'] - t['z']) <= tol(h['z'])), key=lambda h: (h['kind'] == 'people', abs(h['z'] - t['z'])), default=None); near = any(abs(h['z'] - t['z']) <= 2 * tol(h['z']) for h in th)
            el = det.ellipse(t['reg'], uc) if t['reg'] is not None else None
            rows.append(dict(id=t['id'], z=round(t['z'], 1), lat=round(t['lat'], 2), zs=round(t['zs'], 2), s=round(t['s'], 1), n=t['n'], w_m=round(t['w_m'], 2), h_m=round(t['h_m'], 2), el=el, on=on and on['name'], near=near, zone=zone(pn, pk, f, t['z']),
                             cells=t['reg']['cells'].tolist() if t['reg'] is not None else None))
        sc = f.get('scale', 1.0); zmin = z0 if sc >= 0.9 else 1.15 * z0 / sc                      # a downscaled picture is real only above its lower edge: nearer than that the frame is filler (simx.py), nothing there is counted
        for t in rows: t['sim'] = t['z'] < zmin
        out.append(dict(i=f['i'], odo=f['odo'], kind=f.get('kind', 'real'), zone=zone(pn, pk, f, 60.0), zmin=zmin, th=th, tr=rows))
    return dict(pn=pn, g=g, z0=z0, frames=out)


def lasting(hit, z, last=0.9):
    """the ride metric's rule: the first distance from which at least 90 % of all later pictures hit"""
    n = len(hit); c = np.cumsum(hit[::-1])[::-1] if n else []
    return next((z[k] for k in range(n) if hit[k] and c[k] >= last * (n - k)), None)


def table(od, names):
    R = {pn: tracks(od, pn) for pn in names}
    for pn, r in R.items(): save(os.path.join(od, f'tr_{pn}.json'), r)
    found = collections.OrderedDict(); fz = collections.Counter(); fid = collections.defaultdict(set); mins = collections.Counter(); fb = collections.Counter(); elq = collections.defaultdict(list); bias = []
    for pn, r in R.items():
        src = 'ride' if pn == 'ride' else package(pn)['sim']['src']; pre = 'ride ' if pn == 'ride' else 'walk ' if package(pn)['sim']['kind'] != 'drive' else ''      # a walk's camera stands: its approach is the scale alone, so only the walker moves like a thing on the line
        for fr in r['frames']:
            mins[pre + fr['zone']] += 0.2 / 60
            for h in fr['th']:
                if h['kind'] == 'people' or not fr['zmin'] <= h['z'] or band(h['z']) is None: continue
                key = (f"{src} {h['cls']}" + (' lying' if h['flat'] and h['cls'] == 'person' else '') + (f" ({h['name']})" if src == 'ride' and h['cls'] == 'person' else ''), 'simulated' if fr['kind'] != 'real' else 'real')
                d = found.setdefault(key, dict(b=collections.defaultdict(lambda: [0, 0]), z=[], hit=[])); t = [t for t in fr['tr'] if t['on'] == h['name']]
                d['b'][band(h['z'])][0] += 1; d['b'][band(h['z'])][1] += bool(t); d['z'].append(h['z']); d['hit'].append(bool(t))
                for q in t:
                    bias.append((q['z'] - h['z']) / h['z'])
                    if q['el'] is not None and h['box'] is not None: elq[key].append(D.el_iou(q['el'], h['box']))
            for t in fr['tr']:
                if t['near'] or t['sim']: continue
                zk = pre + t['zone']; fz[zk] += 0.2; fid[zk].add((pn, t['id'])); fb[(zk, band(t['z']))] += 0.2
    print(f'== detector (mean of {D.AVG}, ZT {D.ZT}, {D.HITS} of {D.WIN}, moved {D.MOVE} x tolerance, >= {D.MIN_PATCH} patches): pictures with a confirmed track at the thing / pictures in view, by our-lens metres')
    print(f"{'thing':34s}{'pixels':10s}" + ''.join(f'{a}-{b if b < 1e8 else ""}'.rjust(10) for a, b in BANDS) + '   appears  lasting   ellipse: centre in label box, median IoU')
    for (k, px), d in sorted(found.items(), key=lambda kv: (kv[0][1] != 'real', kv[0][0])):
        o = np.argsort(-np.array(d['z'])); zz = [d['z'][j] for j in o]; hh = [d['hit'][j] for j in o]; ap = next((zz[j] for j in range(len(zz)) if hh[j]), None); la = lasting(hh, zz); e = elq.get((k, px))
        print(f'{k:34s}{px:10s}' + ''.join((f"{d['b'][b][1]}/{d['b'][b][0]}" if d['b'][b][0] else '-').rjust(10) for b in range(len(BANDS))) + f"   {'never' if ap is None else f'{ap:.0f} m':>7s}  {'never' if la is None else f'{la:.0f} m':>7s}   " + (f'{np.mean([x[0] for x in e]):.2f}, {np.median([x[1] for x in e]):.2f} (n {len(e)})' if e else '-'))
    if bias: print(f'range of a track at a thing against the label: median {100 * np.median(bias):+.1f} %, half of them within {100 * np.median(np.abs(np.array(bias) - np.median(bias))):.1f} % of that; within max(5 m, 3 %): {100 * np.mean([abs(b) <= 0.03 for b in bias]):.0f} % (short ranges not counted apart)')
    print('false confirmed tracks (on no labelled thing, person or bystander), by kind of track: minutes | events per min | seconds per min | seconds per min at ' + ' / '.join(f'{a}-{b if b < 1e8 else ""}' for a, b in BANDS) + ' m')
    for zk in sorted(mins): print(f'   {zk:18s} {mins[zk]:5.1f} | {len(fid[zk]) / max(mins[zk], 1e-6):5.2f} | {fz[zk] / max(mins[zk], 1e-6):5.2f} | ' + ' / '.join(f'{fb[(zk, b)] / max(mins[zk], 1e-6):.2f}' for b in range(len(BANDS))))
    for nm, sel in (('external drives', lambda k: not k.startswith(('ride', 'walk'))), ('ride', lambda k: k.startswith('ride')), ('walks', lambda k: k.startswith('walk'))):
        tm = sum(v for k, v in mins.items() if sel(k))
        if tm: print(f'   = {nm:16s} {tm:5.1f} | {sum(len(v) for k, v in fid.items() if sel(k)) / tm:5.2f} | {sum(v for k, v in fz.items() if sel(k)) / tm:5.2f}')
    return R


def store(ods, model, out):
    """the k-NN store as a file: the external DEV regions with a class (things from tracks and label boxes; false tracks as 'track furniture' / 'clear track').
    Several folders (comma-separated) = the tracks of several detectors embedded with the same model; label-box entries are taken from the first only."""
    X = []; y = []; src = []
    for n_, od in enumerate(ods.split(',')):
        z = np.load(os.path.join(od, f'emb_{model}_DEV.npz')); R = json.loads(str(z['recs'])); keep = [n for n, r in enumerate(R) if r['src'] != 'ride' and klabel(r) and (n_ == 0 or r['kind'] == 'track')]
        X.append(z['X'][keep][:, :384].astype(np.float16)); y += [KCLS.index(klabel(R[n])) for n in keep]; src += [R[n]['src'] for n in keep]
    np.savez_compressed(out, X=np.concatenate(X), y=np.array(y), src=np.array(src)); print(out, len(y), 'entries:', dict(collections.Counter(KCLS[k] for k in y)))


def fit_llr(od, out, model='v2', store=None):
    """the evidence term: logistic regression of thing / false track on a confirmed track's (mean Z, log pictures seen, k-NN share for 'a thing'), external DEV only.
    Positives: track-pictures at a labelled thing or person (drives and walks). Negatives: track-pictures on nothing, DRIVES only (a walk's camera stands, so
    its false tracks are made by the simulated approach). The k-NN share of every region comes from a store WITHOUT its own recording. Classes weighted
    equal, Newton steps, no seed. Prints the leave-one-recording-out AUC of the fit and of each number alone."""
    R = [r for r in knn(od, model, 'DEV', store=store) if r['kind'] == 'track']; X = []; y = []; src = []
    for r in R:
        if r['cls'] and r['cls'] != 'motor cover': X.append(D.feats(r['zs'], r['n'], r['thing'])); y.append(1); src.append(r['src'])
        elif not r['cls'] and not r['near'] and not r['sim'] and package(r['pn'])['sim']['kind'] == 'drive': X.append(D.feats(r['zs'], r['n'], r['thing'])); y.append(0); src.append(r['src'])
    X = np.array(X); y = np.array(y); src = np.array(src)
    def fit(X, y):
        A = np.c_[X, np.ones(len(X))]; w = np.zeros(A.shape[1]); sw = np.where(y == 1, 0.5 / max(y.sum(), 1), 0.5 / max((1 - y).sum(), 1)) * len(y)
        for _ in range(50):
            p = 1 / (1 + np.exp(-A @ w)); H = (A * (sw * p * (1 - p))[:, None]).T @ A + 1e-3 * np.eye(len(w)); w = w + np.linalg.solve(H, A.T @ (sw * (y - p)) - 1e-3 * w)
        return w
    fit0 = fit
    def fit(X, y):
        """more evidence may never lower the term: a number whose weight comes out negative is left out (weight 0) and the rest fitted again"""
        on = list(range(X.shape[1])); w = fit0(X, y)
        while len(on) and w[:-1].min() < 0: on.pop(int(np.argmin(w[:-1]))); w = fit0(X[:, on], y) if on else np.zeros(1)
        full = np.zeros(X.shape[1] + 1); full[on] = w[:-1]; full[-1] = w[-1]; return full
    def auc(s, y):
        o = np.argsort(s); r = np.empty(len(s)); r[o] = np.arange(len(s)); return float((r[y == 1].mean() - (y.sum() - 1) / 2) / max((1 - y).sum(), 1))
    sc = np.zeros(len(y)); sc2 = np.zeros(len(y))
    for q in sorted(set(src)):
        w = fit(X[src != q], y[src != q]); sc[src == q] = np.c_[X[src == q], np.ones((src == q).sum())] @ w; w = fit(X[src != q][:, :2], y[src != q]); sc2[src == q] = np.c_[X[src == q][:, :2], np.ones((src == q).sum())] @ w
    w = fit(X, y); T = dict(note='variants/dino16.py evidence term: LLR = w . (mean Z capped at 15, ln pictures seen capped at 100, k-NN share for a thing) + b; logistic fit, equal class weights; positives = track-pictures (every 3rd) at a labelled thing or person, negatives = on nothing (drives only); external DEV far packages of simx.py (real and simulated pixels), no ride, no HELD; k-NN share from a store without the own recording',
                        model=model, w=[round(float(x), 4) for x in w[:-1]], b=round(float(w[-1]), 4), n=[int(y.sum()), int((1 - y).sum())], auc_leave_one_recording_out=round(auc(sc, y), 3), auc_without_knn=round(auc(sc2, y), 3), auc_Z_alone=round(auc(X[:, 0], y), 3), auc_pictures_alone=round(auc(X[:, 1], y), 3), auc_knn_alone=round(auc(X[:, 2], y), 3))
    save(out, T, indent=1); print(json.dumps(T, indent=1))


def crops(od, names, every=3):
    """the crops CLIP gets for every `every`-th picture of a confirmed track with a region: plain, ring from the region, ring from the label box (if at a thing)"""
    from variants import highlight as HL
    for pn in names:
        r = load(os.path.join(od, f'tr_{pn}.json')); pk = package(pn); F = {f['i']: f for f in pk['frames']}
        for fr in r['frames']:
            T = [t for t in fr['tr'] if t['el'] is not None and (fr['i'] + t['id']) % every == 0]
            if not T: continue
            im = cv2.imread(F[fr['i']]['img']); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im
            for t in T:
                bx = D.crop_box(t['el'], t['s']); c = HL.cut(im, bx); th = next((h for h in fr['th'] if h['name'] == t['on']), None)
                yield pn, fr, t, th, bx, c, D.ring(c, bx, t['el']), (D.ring_box(c, bx, th['box']) if th is not None and th['box'] is not None else None)


def names(od, split, pkgs):
    """CLIP (the system's Namer: same prompts, tau 0.5, size-weighted mean embedding per track) on the three crops"""
    from variants.naming import Namer
    from variants.veto import SWITCH, CROSS as XC
    N = Namer(res=1.0, tau=0.5, fast=True, extra_bg=SWITCH + XC); mem = {}; out = []
    for pn, fr, t, th, bx, c, cr, cl in crops(od, pkgs):
        E = N.encode([c, cr] + ([cl] if cl is not None else [])); rec = dict(pn=pn, i=fr['i'], id=t['id'], z=t['z'], s=t['s'], zs=t['zs'], on=t['on'], near=t['near'], sim=t['sim'], zone=t['zone'], cls=th and th['cls'])
        for k, v in enumerate(('plain', 'ring', 'label')[:len(E)]):
            st = mem.setdefault((pn, t['id'], v), dict(e=np.zeros(512, np.float32))); st['e'] += E[k] * max(t['s'], 1.0); a = st['e'] / np.linalg.norm(st['e'])
            for tag, e in (('', a), ('1', E[k])):                                          # the track's running mean (as in the system) and this picture alone
                p = np.exp(100 * N.T @ e); p /= p.sum(); j = int(np.argmax(p)); rec[v + tag] = N.names[j] if p[j] >= N.tau and j < N.ncls else None
                if v == 'plain' and tag == '': rec['o'] = float(np.log(p[:N.ncls].sum() + 1e-9) - np.log(p[N.ncls:].sum() + 1e-9))
        out.append(rec)
    save(os.path.join(od, f'names_{split}.json'), out); names_table(out)


def names_table(out):
    B = ['4-8', '8-12', '12-20', '20-40', '40-80', '80+']
    print('== CLIP name of a confirmed track (running mean per track; in brackets: this picture alone). right class / track-pictures at a labelled thing, by px per metre')
    for nm, sel in (('persons', lambda r: r['cls'] == 'person'), ('non-person objects', lambda r: r['cls'] not in (None, 'person', 'motor cover', 'tripod'))):
        for v in ('plain', 'ring', 'label'):
            print(f'{nm:18s} {v:6s} ' + '  '.join(f"{B[b]}: {sum(r[v] == r['cls'] for r in R)}/{len(R)} ({sum(r[v + '1'] == r['cls'] for r in R)})" for b in range(6) for R in [[r for r in out if r['on'] and sel(r) and 'label' in r and sbin(r['s']) == b]] if R))
    for c in sorted({r['cls'] for r in out if r['cls']}):
        R = [r for r in out if r['cls'] == c and 'label' in r]
        if R: print(f"   {c:12s} n {len(R):4d}: plain {sum(r['plain'] == c for r in R)}, ring from the region {sum(r['ring'] == c for r in R)}, ring from the label {sum(r['label'] == c for r in R)}; wrong name: plain {sum(r['plain'] not in (None, c) for r in R)}, region {sum(r['ring'] not in (None, c) for r in R)}, label {sum(r['label'] not in (None, c) for r in R)}")
    print('false tracks (on nothing): track-pictures given a class name (they should stay unknown), by kind of track')
    for zk in sorted({r['zone'] for r in out if not r['near'] and not r.get('sim')}):
        R = [r for r in out if not r['near'] and not r.get('sim') and r['zone'] == zk]; print(f"   {zk:10s} n {len(R):4d}: plain {sum(r['plain'] is not None for r in R)}, ring {sum(r['ring'] is not None for r in R)}; names with the ring: {dict(collections.Counter(r['ring'] for r in R if r['ring']))}")
    R = [r for r in out if r['on'] == 'motor_cover']
    if R: print(f"   motor cover n {len(R)}: plain {dict(collections.Counter(str(r['plain']) for r in R))}, ring {dict(collections.Counter(str(r['ring']) for r in R))}")


if __name__ == '__main__':
    cmd, od = sys.argv[1], sys.argv[2]; os.makedirs(od, exist_ok=True); kw = dict(a.split('=', 1) for a in sys.argv[3:] if '=' in a); rest = [a for a in sys.argv[3:] if '=' not in a]
    have = sorted(os.path.basename(p)[2:-4] for p in glob.glob(os.path.join(od, 'a_*.npz'))); split = kw.get('split', 'DEV')
    pk = kw['pk'].split(',') if 'pk' in kw else [n for n in have if SPLIT(n) == split]



def falses(od, pk):
    """debugging: every false track (package, id): pictures, distances, evidence, lateral, size, zone"""
    for pn in pk:
        d = collections.OrderedDict()
        for fr in load(os.path.join(od, f'tr_{pn}.json'))['frames']:
            for t in fr['tr']:
                if not t['near'] and not t['sim']: d.setdefault(t['id'], []).append((fr['i'], t))
        for k, v in d.items(): print(f"{pn} #{k}: pictures {v[0][0]}-{v[-1][0]} ({len(v)}), {v[0][1]['z']:.0f}-{v[-1][1]['z']:.0f} m, Z {np.mean([t['zs'] for _, t in v]):.1f}, lat {v[0][1]['lat']:+.1f}, {v[0][1]['w_m']:.1f} x {v[0][1]['h_m']:.1f} m, {v[0][1]['zone']}")


def tile(od, pn, i, tid=None, namer=None, hw=320):
    """one row of the picture: strip | Z map with the hot patches of the tracks' regions | the picture around the region with the ellipse (label box green) | the crop CLIP gets with the ring + CLIP's answer"""
    from variants import highlight as HL
    r = load(os.path.join(od, f'tr_{pn}.json')); g = r['g']; fr = next(f for f in r['frames'] if f['i'] == i); pk = package(pn); f = next(q for q in pk['frames'] if q['i'] == i)
    z = np.load(os.path.join(od, f'a_{pn}.npz'), allow_pickle=True); a = next(q for q in z['frames'] if q['i'] == i); im = cv2.imread(f['img']); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im
    det = D.Detector(g)
    for q in z['frames']:
        det.step(q['A'].astype(np.float32), next(x for x in pk['frames'] if x['i'] == q['i'])['odo'])
        if q['i'] == i: break
    st = D.strip(im, a['uc'], g); Z = det.Z; hm = cv2.applyColorMap(np.clip(np.kron(Z / (2 * D.ZT), np.ones((D.P, D.P))) * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_INFERNO)
    T = [t for t in fr['tr'] if t['el'] is not None and (tid is None or t['id'] == tid)]; t = T[0] if T else None
    for q in T:
        for ci, cj in q['cells']: cv2.rectangle(hm, (cj * D.P, ci * D.P), (cj * D.P + D.P - 1, ci * D.P + D.P - 1), (0, 255, 0) if q is t else (255, 255, 255), 1)
    sc = hw / st.shape[0]; A = cv2.resize(st, None, fx=sc, fy=sc); B = cv2.resize(hm, None, fx=sc, fy=sc, interpolation=cv2.INTER_NEAREST); C = np.zeros((hw, hw, 3), np.uint8); E = np.zeros((hw, hw, 3), np.uint8); txt = 'no region'
    th = next((h for h in fr['th'] if t is not None and h['name'] == t['on']), None) or next((h for h in fr['th'] if h['box'] is not None and h['kind'] != 'people' and h['z'] >= r['z0']), None)
    if t is not None or th is not None:
        s = t['s'] if t is not None else g['F_PX'] / th['z']; cu, cv_ = t['el'][0] if t is not None else ((th['box'][0] + th['box'][2]) / 2, th['box'][3] - s); sd = max(60.0, 7.0 * s); bx = (cu - sd / 2, cv_ - sd / 2, sd); k = hw / sd
        C = cv2.warpAffine(im, np.float32([[k, 0, -bx[0] * k], [0, k, -bx[1] * k]]), (hw, hw), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        if th is not None and th['box'] is not None: b = th['box']; cv2.rectangle(C, (int((b[0] - bx[0]) * k), int((b[1] - bx[1]) * k)), (int((b[2] - bx[0]) * k), int((b[3] - bx[1]) * k)), (0, 255, 0), 1)
        if t is not None:
            (eu, ev), (ea, eb), ang, _, _ = t['el']; cv2.ellipse(C, (int((eu - bx[0]) * k), int((ev - bx[1]) * k)), (int(max(3, D.RING * ea * k)), int(max(3, D.RING * eb * k))), ang, 0, 360, (0, 0, 255), 2, cv2.LINE_AA)
            cb = D.crop_box(t['el'], t['s']); c = D.ring(HL.cut(im, cb), cb, t['el']); E = cv2.resize(c, (hw, hw), interpolation=cv2.INTER_CUBIC); txt = f"Z {t['zs']:.1f}"
            if namer is not None:
                e = namer.encode([HL.cut(im, cb), c]); o = []
                for x in e: p = np.exp(100 * namer.T @ x); p /= p.sum(); j = int(np.argmax(p)); o.append(f"{namer.names[j] if j < namer.ncls else 'background'} {p[j]:.2f}")
                txt = f'CLIP ring: {o[1]} | plain: {o[0]}'
    lab = f"DINO{D.MODEL} {pn} {i}: {th['cls'] + f' {th[chr(122)]:.0f} m' if th else 'nothing labelled'}{'' if t is None else f', track {t[chr(122)]:.0f} m ' + t['zone']}"
    out = np.concatenate([np.pad(x, ((0, 0), (0, 4), (0, 0))) for x in (A, B, C, E)], 1); out = np.pad(out, ((18, 0), (0, 0), (0, 0)))
    cv2.putText(out, lab, (3, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA); cv2.putText(out, txt, (A.shape[1] + B.shape[1] + hw + 14, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (120, 255, 255), 1, cv2.LINE_AA); return out


def picture(od, dst, specs, clip=True):
    N = None
    if clip:
        from variants.naming import Namer
        from variants.veto import SWITCH, CROSS as XC
        N = Namer(res=1.0, tau=0.5, fast=True, extra_bg=SWITCH + XC)
    rows = []
    for sp in specs:
        a = sp.split(':'); rows.append(tile(od, a[0], int(a[1]), int(a[2]) if len(a) > 2 else None, N))
    w = max(r.shape[1] for r in rows); cols = 2 if len(rows) > 4 else 1; rows = [np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in rows]; rows += [np.zeros_like(rows[0])] * (-len(rows) % cols)
    cv2.imwrite(dst, np.concatenate([np.concatenate(rows[k::cols], 0) for k in range(cols)], 1), [cv2.IMWRITE_JPEG_QUALITY, 88])


# ---------------------------------------------------------------- a second namer: nearest neighbours on frozen DINO features (no training)
KCLS = D.KCLS


def box_cells(bx, uc, g, geo):
    """the strip patches whose middle lies inside a picture box (grown by half a patch); the nearest one if none does"""
    v, s, nr = geo; ii, jj = np.mgrid[0:nr, 0:D.NC]; y = (ii + 0.5) * D.P; pv = v[np.clip(y.astype(int), 0, len(v) - 1)]; ps = s[np.clip(y.astype(int), 0, len(s) - 1)]
    pu = np.interp(pv, np.arange(len(uc)), uc) + ((jj + 0.5) * D.P - D.NC * D.P / 2) / D.RES * ps; h = 0.5 * D.PM * ps
    ok = (pu >= bx[0] - h) & (pu <= bx[2] + h) & (pv >= bx[1] - h) & (pv <= bx[3] + h)
    if not ok.any(): k = np.argmin((pu - (bx[0] + bx[2]) / 2) ** 2 + (pv - (bx[1] + bx[3]) / 2) ** 2); ok.flat[k] = True
    return np.stack(np.nonzero(ok), 1)


def emb(od, split, pkgs, every=3, lab_every=5):
    """per candidate region: mean of the patch embeddings inside it and the strip's class token (model = D16_MODEL) -> OD/emb_<model>_<split>.npz.
    kind 'track' = a confirmed track's region (every 3rd picture); kind 'label' = the patches of a labelled thing's box (every 5th picture): store entries for things the detector does not mark"""
    Dn = D.Dino(); X = []; recs = []; nrm = lambda x: x / max(float(np.linalg.norm(x)), 1e-9)
    for pn in pkgs:
        r = load(os.path.join(od, f'tr_{pn}.json')); g = r['g']; geo = D.geometry(g); pk = package(pn); F = {f['i']: f for f in pk['frames']}; U = {q['i']: q['uc'] for q in np.load(os.path.join(od, f'a_{pn}.npz'), allow_pickle=True)['frames']}
        src = 'ride' if pn == 'ride' else pk['sim']['src']
        for fr in r['frames']:
            it = [(np.array(t['cells']), dict(kind='track', id=t['id'], on=t['on'], near=t['near'], sim=t['sim'], zone=t['zone'], z=t['z'], s=t['s'], zs=t['zs'], n=t['n'])) for t in fr['tr'] if t['cells'] is not None and (fr['i'] + t['id']) % every == 0]
            if fr['i'] % lab_every == 0:
                it += [(box_cells(h['box'], U[fr['i']], g, geo), dict(kind='label', id=-1, on=h['name'], near=True, sim=False, zone=fr['zone'], z=h['z'], s=g['F_PX'] / h['z'])) for h in fr['th'] if h['box'] is not None and h['kind'] != 'people' and h['z'] >= fr['zmin'] and g['F_PX'] / h['z'] >= 8]
            if not it: continue
            im = cv2.imread(F[fr['i']]['img']); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im; Fq = Dn.feats(D.strip(im, U[fr['i']], g, geo)).cpu().numpy(); c = nrm(Dn.cls.cpu().numpy())
            for cells, m in it:
                th = next((h for h in fr['th'] if h['name'] == m['on']), None)
                X.append(np.concatenate([nrm(Fq[cells[:, 0], cells[:, 1]].mean(0)), c])); recs.append(dict(m, pn=pn, src=src, i=fr['i'], pix=fr['kind'], cls=th and th['cls']))
    np.savez_compressed(os.path.join(od, f'emb_{D.MODEL}_{split}.npz'), X=np.array(X, np.float16), recs=json.dumps(recs)); print(D.MODEL, split, len(recs), 'regions')


def klabel(r):
    """the store's class of a region: the labelled thing's class; a false track is 'track furniture' in a switch zone, else 'clear track'"""
    if r['cls']: return r['cls'] if r['cls'] in KCLS else None
    if r['kind'] == 'track' and not r['near'] and not r['sim']: return 'track furniture' if 'switch' in r['zone'] else 'clear track'
    return None


def knn(od, model, test='DEV', k=10, feat='mean', store=None):
    """k nearest neighbours (cosine, similarity-weighted votes) and one prototype per class, on the region mean ('mean') or region mean + class token
    ('both'). Store = the external DEV regions. DEV is judged leave-one-recording-out (the source recording and its simulated copy leave together);
    HELD and the ride against the whole DEV store."""
    def get(split):
        z = np.load(os.path.join(od, f'emb_{model}_{split}.npz')); X = z['X'].astype(np.float32); R = json.loads(str(z['recs']))
        X = X[:, :384] if feat == 'mean' else X / np.sqrt(2); return X, R
    Xs, Rs = get('DEV'); keep = [n for n, r in enumerate(Rs) if r['src'] != 'ride' and klabel(r)]; Xs = Xs[keep]; Rs = [Rs[n] for n in keep]; ys = np.array([KCLS.index(klabel(r)) for r in Rs]); srcs = np.array([r['src'] for r in Rs])
    if test == 'DEV': Xt, Rt = Xs, Rs
    else:
        Xt, Rt = get('DEV' if test == 'ride' else test); sel = [n for n, r in enumerate(Rt) if (r['src'] == 'ride') == (test == 'ride') and r['kind'] == 'track']; Xt = Xt[sel]; Rt = [Rt[n] for n in sel]
    if store: z = np.load(store, allow_pickle=True); Xs = z['X'].astype(np.float32); ys = z['y']; srcs = z['src']      # a store file (region mean only) instead of this folder's own DEV regions
    out = []
    for src in sorted({r['src'] for r in Rt}):
        te = [n for n, r in enumerate(Rt) if r['src'] == src]; tr = srcs != src if test == 'DEV' else np.ones(len(ys), bool); S = Xt[te] @ Xs[tr].T; yy = ys[tr]
        P = np.stack([Xs[tr][yy == c].mean(0) if (yy == c).any() else np.zeros(Xs.shape[1]) for c in range(len(KCLS))]); P /= np.maximum(np.linalg.norm(P, axis=1, keepdims=True), 1e-9); pr = (Xt[te] @ P.T).argmax(1)
        for q, n in enumerate(te):
            o = np.argsort(-S[q])[:k]; w = np.zeros(len(KCLS)); np.add.at(w, yy[o], np.maximum(S[q, o], 0)); c = int(w.argmax())
            out.append(dict(Rt[n], knn=KCLS[c], share=float(w[c] / max(w.sum(), 1e-9)), thing=float(w[:-2].sum() / max(w.sum(), 1e-9)), proto=KCLS[pr[q]]))
    return out


def knn_table(od, model, test, clip=None):
    """right class by size bin, persons and non-person objects apart; what false regions and switch parts get. clip = names_<split>.json rows for the CLIP-with-ring column"""
    B = ['4-8', '8-12', '12-20', '20-40', '40-80', '80+']; C = {(r['pn'], r['i'], r['id']): r for r in (clip or [])}
    for feat in ('mean', 'both'):
        R = knn(od, model, test, feat=feat); T = [r for r in R if r['kind'] == 'track']; print(f'== {model}, {test}, feature = region {feat}: {len(R)} regions ({len(T)} of confirmed tracks)')
        for nm, sel in (('persons', lambda r: r['cls'] == 'person'), ('non-person objects', lambda r: r['cls'] not in (None, 'person', 'motor cover', 'tripod'))):
            for b in range(6):
                Q = [r for r in T if sel(r) and sbin(r['s']) == b]
                if not Q: continue
                cq = [C[(r['pn'], r['i'], r['id'])] for r in Q if (r['pn'], r['i'], r['id']) in C]
                print(f"   {nm:18s} {B[b]:6s} n {len(Q):4d}: k-NN {100 * np.mean([r['knn'] == r['cls'] for r in Q]):3.0f} %, k-NN sure (share >= 0.5) {100 * np.mean([r['knn'] == r['cls'] and r['share'] >= 0.5 for r in Q]):3.0f} %, prototype {100 * np.mean([r['proto'] == r['cls'] for r in Q]):3.0f} %" + (f" | CLIP ring {100 * np.mean([c['ring'] == c['cls'] for c in cq]):3.0f} %, CLIP plain {100 * np.mean([c['plain'] == c['cls'] for c in cq]):3.0f} % (n {len(cq)})" if cq else ''))
        for nm, sel in (('false, switch zone', lambda r: not r['cls'] and not r['near'] and not r['sim'] and 'switch' in r['zone']), ('false, elsewhere', lambda r: not r['cls'] and not r['near'] and not r['sim'] and 'switch' not in r['zone']), ('motor cover', lambda r: r['cls'] == 'motor cover'), ('tripod', lambda r: r['cls'] == 'tripod')):
            Q = [r for r in T if sel(r)]
            if not Q: continue
            cq = [C[(r['pn'], r['i'], r['id'])] for r in Q if (r['pn'], r['i'], r['id']) in C]
            print(f"   {nm:18s} n {len(Q):4d}: k-NN {dict(collections.Counter(r['knn'] for r in Q).most_common(4))}; given a THING class: k-NN {100 * np.mean([r['knn'] not in KCLS[-2:] for r in Q]):.0f} %, sure {100 * np.mean([r['knn'] not in KCLS[-2:] and r['share'] >= 0.5 for r in Q]):.0f} %, prototype {100 * np.mean([r['proto'] not in KCLS[-2:] for r in Q]):.0f} %" + (f" | CLIP ring names {100 * np.mean([c['ring'] is not None for c in cq]):.0f} %, plain {100 * np.mean([c['plain'] is not None for c in cq]):.0f} %" if cq else ''))
        if feat == 'mean' and test == 'DEV':
            L = [r for r in R if r['kind'] == 'label']; print('   label-box regions (things the detector need not mark), k-NN right: ' + ', '.join(f"{c} {100 * np.mean([r['knn'] == c for r in L if r['cls'] == c]):.0f} % (n {sum(r['cls'] == c for r in L)})" for c in KCLS[:7] if any(r['cls'] == c for r in L)))


# ---------------------------------------------------------------- in the system: rows of quickx.py runs (X11_OUT/x/<variant>/<package>.json)
def sys_score(variant, pn, thr):
    """one package of a quickx.py run, read at a threshold -> (things, false-alarm seconds by (zone, source), minutes by zone). As quickx.score, plus:
    nothing nearer than a downscaled picture's lower edge is counted (filler), the false alarms are split by the row's source (core / dino / tile),
    and a thing's first alarm picture is given beside the lasting distance."""
    import quickx as Q
    import ride_person_metric as M
    from common import TOL, WIDE
    R = load(os.path.join(Q.XO, variant, pn + '.json')); pk = package(pn); F = pk['frames']; g = pk['geometry']; z0 = g['F_FOOT'] / (717.0 - g['V_H']); zt = lambda o, i: o['z'].get(str(i))
    zmin = [z0 if f.get('scale', 1.0) >= 0.9 else 1.15 * z0 / f['scale'] for f in F]; fa = collections.defaultdict(set); mins = collections.Counter(); things = []
    src_of = lambda r: 'dino' if r['id'][0] == 'd' and '_d16' in r else 'tile' if r['id'][0] == 'z' and '_d16' in r else 'core'
    for i, rows in enumerate(R):
        f = F[i]; zn = zone(pn, pk, f, 60.0); mins[zn] += 0.2 / 60; real = [zt(o, i) for o in pk['objects']] + list(f.get('people', [])) + [zt(e, i) for e in pk.get('echoes', [])]
        for r in rows:
            if r['confidence'] < thr or r['range_m'] < zmin[i]: continue
            if not any(z is not None and abs(r['range_m'] - z) <= WIDE(z) for z in real): fa[(zn, src_of(r))].add(i); fa[(zn, 'all')].add(i)
    for o in pk['objects']:
        idx = [i for i in range(len(F)) if zt(o, i) is not None and zt(o, i) >= max(40.0, zmin[i])]
        if not idx: continue
        z = [zt(o, i) for i in idx]; best = []
        for i, zz in zip(idx, z):
            rr = [r for r in R[i] if abs(r['range_m'] - zz) <= TOL(zz)]; m = max(rr, key=lambda r: r['confidence']) if rr else None; best.append((m['confidence'], m['class'], src_of(m)) if m else (0.0, '', ''))
        det = [c >= thr for c, _, _ in best]; cl = [c >= thr and k == o['cls'] for c, k, _ in best]; d = M.lasting(det, z)[0]; lost = False; run = 0
        for zz, h in zip(z, det):
            if d is None or zz > d: continue
            run = 0 if h else run + 1; lost = lost or (run > 5 and zz <= 200.0)
        things.append(dict(pn=pn, name=o['name'], cls=o['cls'], kind=o['kind'], flat=o['w'] > 1.5 * o['h'], pix='real' if all(F[i].get('kind', 'real') == 'real' for i in idx) else 'simulated', first_m=round(z[0]), det=d, det_first=next((round(zz) for h, zz in zip(det, z) if h), None), cls_m=M.lasting(cl, z)[0],
                           cls_first=next((round(zz) for h, zz in zip(cl, z) if h), None), share=round(float(np.mean(det)), 2), by=dict(collections.Counter(s_ for (c, _, s_) in best if c >= thr)), lost200=lost, named=dict(collections.Counter(k for c, k, _ in best if c >= thr))))
    return things, {k: 0.2 * len(v) for k, v in fa.items()}, mins


def system(variants, split, thrs, conds=('', '~n')):
    import quickx as Q
    f = lambda x: 'never' if x is None else f'{x:.0f}'
    for thr in thrs:
        S = {}
        for v in variants:
            T = []; FA = collections.Counter(); MN = collections.Counter()
            for pn in Q.packages(split, conds):
                if not os.path.exists(os.path.join(Q.XO, v, pn + '.json')): print(f'   {v} {pn}: not run'); continue
                t, fa, mn = sys_score(v, pn, thr); T += t
                for k, x in fa.items(): FA[(k[0] if package(pn)['sim']['kind'] == 'drive' else 'walk', k[1], '~n' in pn)] += x
                for k, x in mn.items(): MN[(k if package(pn)['sim']['kind'] == 'drive' else 'walk', '~n' in pn)] += x
            S[v] = (T, FA, MN)
        print(f'\n== {split}, threshold {thr}: per thing, lasting detection m (first alarm m) [share of its pictures alarmed]; then lasting classification; one column per version')
        print('| package | thing | pixels | from m | ' + ' | '.join(f'{v}: detected' for v in variants) + ' | ' + ' | '.join(f'{v}: classified (names)' for v in variants) + ' | rows that carry the alarm in the last version |'); print('|---' * (5 + 2 * len(variants)) + '|')
        for n, t0 in enumerate(S[variants[0]][0]):
            row = [next((t for t in S[v][0] if (t['pn'], t['name']) == (t0['pn'], t0['name'])), None) for v in variants]
            print(f"| {t0['pn']} | {t0['cls']}{' lying' if t0['flat'] and t0['cls'] == 'person' else ''} | {t0['pix']} | {t0['first_m']} | " + ' | '.join('not run' if t is None else f"{f(t['det'])} ({f(t['det_first'])}) [{t['share']:.2f}]" for t in row) + ' | ' + ' | '.join('not run' if t is None else f"{f(t['cls_m'])} ({f(t['cls_first'])}) {t['named']}" for t in row) + f" | {row[-1]['by'] if row[-1] else ''} |")
        for radar in (False, True):
            print(f"false-alarm seconds per minute ({'no radar (~n)' if radar else 'simulated radar'}), nothing nearer than a downscaled picture's edge counted; by kind of track (minutes): " + ' / '.join(variants) + ' [of which rows of the new sources]')
            for zn in sorted({k[0] for v in variants for k in S[v][2] if k[1] == radar}):
                mn = S[variants[0]][2][(zn, radar)]; print(f'   {zn:10s} ({mn:5.1f} min)  ' + ' / '.join(f"{S[v][1][(zn, 'all', radar)] / max(mn, 1e-6):.2f} [{(S[v][1][(zn, 'dino', radar)] + S[v][1][(zn, 'tile', radar)]) / max(mn, 1e-6):.2f}]" for v in variants))
            mn = sum(x for k, x in S[variants[0]][2].items() if k[1] == radar and k[0] != 'walk'); print(f'   = drives   ({mn:5.1f} min)  ' + ' / '.join(f"{sum(x for k, x in S[v][1].items() if k[1] == 'all' and k[2] == radar and k[0] != 'walk') / max(mn, 1e-6):.2f}" for v in variants))
        for v in variants: print(f"   {v}: persons or things lost within 200 m after their first lasting detection: {sum(t['lost200'] for t in S[v][0])} of {len(S[v][0])}")


# ---------------------------------------------------------------- step 15's zoomed-tile pieces as a second candidate source (read-only), same second stage
INFRA15, Z_FAR15 = {44, 45, 46, 47, 48, 49, 50}, 1000.0                 # zoom15.py's own rule, repeated here: line-side furniture labels, farthest foot row with a range
TOLD15 = lambda z, F: max(5.0, 0.10 * z, 3.0 * z * z / F); FAR15 = lambda z, F: max(15.0, 0.20 * z, 5.0 * z * z / F)


def tile_cands(zd, pn, pk):
    """zoom15.py's confirmed any-object pieces of the TILES (zoom > 1; same place of the line in 3 of the last 4 pictures), with an event id per place -> per picture [(event, cand)]"""
    C = load(os.path.join(zd, pn.split('~')[0], 'cands.json')); F = pk['geometry']['F_TIMES_H']; hist = []; out = []; ev = []; nid = 0
    for fc, fr in zip(C, pk['frames']):
        cs = [c for c in (fc['cands'] if fc else []) if c['k'] > 1 and c['kind'] == 'piece' and c['top'] not in INFRA15 and 30 <= c['z_row'] <= Z_FAR15]; pl = [fr['odo'] + c['z_row'] for c in cs]; row = []
        for c, q in zip(cs, pl):
            if sum(any(abs(q - x) <= TOLD15(c['z_row'], F) for x in h) for h in hist[-3:]) < 2: continue
            e = next((e for e in ev if abs(e[1] - q) <= TOLD15(c['z_row'], F) and fr['i'] - e[2] <= 5), None)
            if e is None: nid += 1; e = [nid, q, fr['i']]; ev.append(e)
            e[1], e[2] = q, fr['i']; row.append((e[0], c))
        out.append(row); hist.append(pl)
    return out


def tiles(od, zd, split, pkgs, every=3):
    """second stage on the tile pieces, offline: CLIP on the crop with a ring around the piece's box (and the plain crop's object score), and the k-NN
    'thing' share of the strip patches inside the box (store without the own recording) -> OD/tiles_<split>.json and the table"""
    from variants import highlight as HL
    from variants.naming import Namer
    from variants.veto import SWITCH, CROSS as XC
    N = Namer(res=1.0, tau=0.5, fast=True, extra_bg=SWITCH + XC); Dn = D.Dino(); out = []; mins = collections.Counter(); sp = os.path.join(HERE, 'out', 'step16', f'store_{D.MODEL}.npz')
    for pn in pkgs:
        if pn == 'ride' or not os.path.exists(os.path.join(zd, pn, 'cands.json')): continue
        pk = package(pn); g = pk['geometry']; geo = D.geometry(g); FT = g['F_TIMES_H']; K = tile_cands(zd, pn, pk); U = {q['i']: q['uc'] for q in np.load(os.path.join(od, f'a_{pn}.npz'), allow_pickle=True)['frames']}
        ST = D.Store(sp, leave=pk['sim']['src']); z0 = g['F_FOOT'] / (717.0 - g['V_H']); pre = '' if pk['sim']['kind'] == 'drive' else 'walk '
        for f, row in zip(pk['frames'], K):
            mins[pre + zone(pn, pk, f, 60.0)] += 0.2 / 60
            if not row or f['i'] not in U: continue
            uc = U[f['i']]; th = truth(pk, pn, f, g, uc); zmin = z0 if f.get('scale', 1.0) >= 0.9 else 1.15 * z0 / f['scale']; im = None
            pm = mask(pk['frames'][max(0, pk['frames'].index(f) - 1)]); raw = RG.centre_line(pm, g['V_H'], g['U_VP'], g['F_PX'] / g['F_FOOT']) if pm is not None else np.full(720, np.nan)      # where the PREVIOUS mask itself shows our whole track
            for e, c in row:
                z = c['z_row']; on = min((h for h in th if abs(h['z'] - z) <= TOLD15(h['z'], FT)), key=lambda h: (h['kind'] == 'people', abs(h['z'] - z)), default=None); near = any(abs(h['z'] - z) <= FAR15(h['z'], FT) for h in th)
                rec = dict(pn=pn, i=f['i'], ev=e, z=z, s=g['F_PX'] / z, k=c['k'], top=c['top'], on=on and on['name'], cls=on and on['cls'], near=near, sim=z < zmin, zone=pre + zone(pn, pk, f, z))
                vf = int(np.clip(c['box'][1] + c['box'][3], 0, 719)); sf = g['F_PX'] * max(vf - g['V_H'], 1e-3) / g['F_FOOT']; rec['lat16'] = float((c['box'][0] + c['box'][2] / 2 - uc[vf]) / sf); rec['sup'] = bool(np.isfinite(raw[max(0, vf - 3):vf + 4]).any())      # the foot's metres from our axis of the previous picture; is the axis seen there or only carried on
                if (f['i'] + e) % every == 0:
                    if im is None: im = cv2.imread(f['img']); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im; Fq = Dn.feats(D.strip(im, uc, g, geo)).cpu().numpy()
                    x, y, w, h = c['box']; el = ((x + w / 2, y + h / 2), (0.7071 * w, 0.7071 * h), 0.0, y + h, (x, y, x + w, y + h)); bx = D.crop_box(el, rec['s']); cr = HL.cut(im, bx); E = N.encode([cr, D.ring(cr, bx, el)])
                    p = np.exp(100 * N.T @ E[0]); p /= p.sum(); rec['o'] = float(np.log(p[:N.ncls].sum() + 1e-9) - np.log(p[N.ncls:].sum() + 1e-9)); p = np.exp(100 * N.T @ E[1]); p /= p.sum(); j = int(np.argmax(p)); rec['ring'] = N.names[j] if j < N.ncls and p[j] >= N.tau else None
                    cl = box_cells((x, y, x + w, y + h), uc, g, geo); rec['knn'], rec['share'], rec['q'] = ST(Fq[cl[:, 0], cl[:, 1]].mean(0))
                out.append(rec)
    save(os.path.join(od, f'tiles_{split}.json'), dict(recs=out, mins=dict(mins))); tiles_table(out, mins)


def tiles_table(out, mins):
    S = [r for r in out if 'q' in r]; print(f'== tile pieces of zoom15.py (confirmed, tiles only): {len(out)} candidate pictures, {len(S)} put through the second stage (every 3rd)')
    print('at a labelled thing or person: pictures | k-NN says a thing (share >= 0.5) | CLIP plain object score > 0 | CLIP ring names the class | k-NN names the class')
    for c in sorted({r['cls'] for r in S if r['cls']}):
        R = [r for r in S if r['cls'] == c and r['on'] != 'bystander']
        if R: print(f"   {c:11s} {len(R):4d} | {100 * np.mean([r['q'] >= 0.5 for r in R]):3.0f} % | {100 * np.mean([r['o'] > 0 for r in R]):3.0f} % | {100 * np.mean([r['ring'] == c for r in R]):3.0f} % | {100 * np.mean([r['knn'] == c for r in R]):3.0f} %")
    print('false candidates (farther than max(15 m, 20 %, 5 rows) from every labelled thing and person), by kind of track: minutes | events per min, seconds per min before | events per min left when the event\'s mean k-NN thing share >= 0.5 | left when its mean CLIP object score > 0 | left when both | events the ring names as a thing')
    Fa = [r for r in out if not r['near'] and not r['sim']]
    for zk in sorted(mins):
        R = [r for r in Fa if r['zone'] == zk]; ev = collections.defaultdict(list)
        for r in R: ev[(r['pn'], r['ev'])].append(r)
        sec = 0.2 * len({(r['pn'], r['i']) for r in R}); m = max(mins[zk], 1e-6); kq = lambda v: np.mean([r['q'] for r in v if 'q' in r] or [1.0]) >= 0.5; ko = lambda v: np.mean([r['o'] for r in v if 'o' in r] or [1.0]) > 0
        print(f"   {zk:16s} {mins[zk]:5.1f} | {len(ev) / m:5.2f}, {sec / m:5.2f} | {sum(kq(v) for v in ev.values()) / m:5.2f} | {sum(ko(v) for v in ev.values()) / m:5.2f} | {sum(kq(v) and ko(v) for v in ev.values()) / m:5.2f} | {sum(any(r.get('ring') for r in v) for v in ev.values()) / m:5.2f}")
    print("'on our track' test with the previous picture's axis: the piece's foot within half a band (0.85 m) + margin of the axis; 'seen' = and the previous mask shows our whole track at that row.")
    print('margin | false events per min left on drives (seconds per min) | the same, axis seen | pictures of true candidates kept: ' + ', '.join(sorted({r['cls'] for r in out if r['cls'] and r['on'] != 'bystander'})))
    md = sum(v for k, v in mins.items() if not k.startswith('walk')); Fd = [r for r in Fa if not r['zone'].startswith('walk')]; Tr = [r for r in out if r['cls'] and r['on'] != 'bystander']
    for mg in (None, 0.8, 0.4, 0.0):
        ok = (lambda r: True) if mg is None else (lambda r: abs(r['lat16']) <= 0.85 + mg); line = []
        for seen in (False, True):
            R = [r for r in Fd if ok(r) and (r['sup'] or not seen or mg is None)]; line.append(f"{len({(r['pn'], r['ev']) for r in R}) / md:5.2f} ({0.2 * len({(r['pn'], r['i']) for r in R}) / md:5.2f})")
        print(f"   {'none' if mg is None else f'{mg:.1f} m':6s} | {line[0]} | {line[1]} | " + ', '.join(f"{c} {100 * np.mean([ok(r) for r in Tr if r['cls'] == c]):.0f} % / seen {100 * np.mean([ok(r) and (r['sup'] or mg is None) for r in Tr if r['cls'] == c]):.0f} % (n {sum(r['cls'] == c for r in Tr)})" for c in sorted({r['cls'] for r in Tr})))


def timing(od, pn):
    """milliseconds per stage of the branch on this machine, one package, every picture (median, p95): axis from the previous mask, strip warp, DINO + continuity,
    level + regions + tracks, ellipse + k-NN, CLIP on the two crops of the tracks that are named in this picture (every 3rd picture per track)"""
    from variants import highlight as HL
    from variants.naming import Namer
    from variants.veto import SWITCH, CROSS as XC
    pk = package(pn); g = pk.get('geometry') or RIDE_G; geo = D.geometry(g); Dn = D.Dino(); det = D.Detector(g); N = Namer(res=1.0, tau=0.5, fast=True, extra_bg=SWITCH + XC); ST = D.Store(os.path.join(HERE, 'out', 'step16', f'store_{D.MODEL}.npz'))
    T = collections.defaultdict(list); prev = None; sync = (lambda: Dn.t.cuda.synchronize()) if Dn.dev == 'cuda' else (lambda: None)
    for f in pk['frames']:
        im = cv2.imread(f['img']); m = mask(f)
        if im is None or m is None: continue
        im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im; t = [time.perf_counter()]; uc = prev; prev = D.centre(m, g); t.append(time.perf_counter())
        if uc is None: continue
        st = D.strip(im, uc, g, geo); t.append(time.perf_counter()); A = Dn(st); sync(); t.append(time.perf_counter()); TR = det.step(A, f['odo']); t.append(time.perf_counter()); cr = []
        for q in TR:
            if q['reg'] is None: continue
            el = det.ellipse(q['reg'], uc); c = q['reg']['cells']; ST(Dn.F[c[:, 0], c[:, 1]].mean(0).cpu().numpy())
            if (f['i'] + q['id']) % 3 == 0: bx = D.crop_box(el, q['s']); x = HL.cut(im, bx); cr += [x, D.ring(x, bx, el)]
        t.append(time.perf_counter())
        if cr: N.encode(cr); sync()
        t.append(time.perf_counter())
        for k, nm in enumerate(('axis of the previous mask', 'strip warp', 'DINO + continuity', 'level, regions, tracks', 'ellipse + k-NN', 'CLIP, two crops per named track')): T[nm].append(1e3 * (t[k + 1] - t[k]))
        T['whole branch'].append(1e3 * (t[-1] - t[0])); T['tracks per picture'].append(len(TR)); T['CLIP crops per picture'].append(len(cr))
    print(f'{pn}, {D.MODEL}, {Dn.dev}: ' + '; '.join(f'{k} {np.median(v[5:]):.1f} / {np.percentile(v[5:], 95):.1f}' for k, v in T.items()) + ' (median / p95, ms or count)')


if __name__ == '__main__':
    if cmd == 'feat': feat(od, rest)
    elif cmd == 'table': table(od, pk)
    elif cmd == 'llr': fit_llr(od, rest[0], kw.get('model', 'v2'), kw.get('store'))
    elif cmd == 'store': store(kw.get('from', od), kw.get('model', 'v2'), rest[0])
    elif cmd == 'names': names(od, split, pk)
    elif cmd == 'names_table': names_table(load(os.path.join(od, f'names_{split}.json')))
    elif cmd == 'falses': falses(od, pk)
    elif cmd == 'timing':
        for n in rest: timing(od, n)
    elif cmd == 'tiles': tiles(od, os.path.expanduser(rest[0]), split, pk)
    elif cmd == 'tiles_table': q = load(os.path.join(od, f'tiles_{split}.json')); tiles_table(q['recs'], collections.Counter(q['mins']))
    elif cmd == 'system': system(rest, split, [float(x) for x in kw.get('thr', '0.44,0.30').split(',')], tuple(kw.get('conds', ',~n').split(',')))
    elif cmd == 'picture': picture(od, rest[0], rest[1:], kw.get('clip', '1') == '1')
    elif cmd == 'emb': emb(od, split, pk)
    elif cmd == 'knn':
        for t in kw.get('test', 'DEV').split(','): knn_table(od, kw.get('model', 'v2'), t, load(os.path.join(od, f"names_{'DEV' if t == 'ride' else t}.json")) if os.path.exists(os.path.join(od, f"names_{'DEV' if t == 'ride' else t}.json")) else None)
