"""Step 8: the calibration set again, with negatives that are on the track and with crops directed by the rail mask.
Same size axis and bins as calib_set.py (s = pixels per metre at the thing's distance). What changes:
  negatives   our track's centre is the middle of the mask's own band (variants/region.centre_line), and a crop is kept only if the gauge
              check passes at its foot row (region.gauge_ok). A frame's labelled persons and objects must not be inside the widest crop
              (3 x today's): a 2.8 m crop with its foot on the ground reaches the horizon, so it shows everything standing farther along.
              clear     plain / parallel frames (switch_labels.json), our track         clear_u   the other recordings (memory only)
              parallel  the other track's band on parallel frames (found in the mask)   switch    our track on switch frames
              branch    the diverging rail's band beside ours on switch frames, from the mask (replaces the fixed 2 m 'switch_side')
  positives   as before (calib_set.positives). Region = the labelled box associated with our band (region.region_box; assoc = 'band').
              Where the frame has no mask or the box is beside the band: assoc = 'none' (region = the box; reported apart).
              A lying person's scale is its length / 1.75 (calib_set.py took its height, which made the crop far too tight).
  region mode 'o' = object: positives the box, negatives the band's stretch at that distance (1.8 m tall)
              'b' = band:   positives drawn like a radar-only row would be: the band's stretch at their foot row, as the negatives
  views       plain1/2/3 (today's crop and 2 x, 3 x context), bandc (narrow veto crop), ell1/ell2, dim1/2/3, blur2, both2 (highlight.py),
              mar1/2/3 and mab1/2/3 (class-token attention on the region / on band + region), each with region mode o and b
  references  ref_far = our track beyond the thing, same crop construction, the nearest factor of (1.25, 1.6, 2, 2.5, 3.2) whose crop shows
              nothing of the region (negatives: of a 0.6 m tall stretch); obj_low = the thing's own crop at that reference's pixel size;
              ref_br = the branch rail's crop at the same distance (switch frames). Flags has_ref, has_br.
  patches     unit patch tokens of plain2 (pt2.npy, float16) with the patch masks of the region (o, b) and of our band
    python calib8_set.py OUT_DIR [look]      (GPU; 'look' = no model, only OUT_DIR/calib8_crops.jpg: the crops CLIP gets, per view)"""
import collections, os, random, sys

import cv2
import numpy as np

import bench_naming as B
import calib_set as C0
from common import load, save, package, HERE, DATA
from variants import highlight as HL
from variants import region as R

S_NEG = C0.S_NEG; MAXF = 30; CTX = (1, 2, 3)
DRAWN = ('ell1', 'ell2', 'dim1', 'dim2', 'dim3', 'blur2', 'both2')
VIEWS = ['plain1', 'plain2', 'plain3', 'bandc'] + [f'{v}{rm}' for v in DRAWN for rm in 'ob'] + [f'{k}{c}{rm}' for k in ('mar', 'mab') for c in CTX for rm in 'ob'] + ['ref_far', 'obj_low', 'ref_br']


def box1(u, v, s):
    sd = max(24.0, 2.8 * s); return (u - sd / 2, v - s - sd / 2, sd)


def inter(b, q):
    return min(b[0] + b[2], q[2]) > max(b[0], q[0]) and min(b[1] + b[2], q[3]) > max(b[1], q[1])


def mask_of(stem):
    p = os.path.join(DATA, 'masks', 'band', 'rail', stem + '.png'); return (cv2.imread(p, 0) > 127) if os.path.exists(p) else None


def index():
    """stem -> (package, frame) for every real recording; truth boxes per stem"""
    REAL = load(os.path.join(HERE, 'real.json')); I = {}
    for n in dict.fromkeys(q['package'] for q in REAL['sequences'] + REAL['static']):
        if n == 'ride': continue
        pk = package(n)
        for f in pk['frames']: I.setdefault(f['stem'], (pk, f))
    T = {e['stem']: [b['box'] for b in e['boxes']] for e in load(B.RGT)}
    return REAL, I, T


def things(pk, f, g):
    """frame boxes of the labelled non-person objects of the package in this picture (on our track: a column band around the centre is not known here, so rows only)"""
    out = []
    for o in pk['objects']:
        if o['cls'] == 'person' or not o.get('frames') or not o['frames'][0] <= f['i'] <= o['frames'][1]: continue
        z = o['s'] - f['odo']
        if z <= 1: continue
        v = g['V_H'] + g['F_FOOT'] / z; out.append((-1e9, v - o['h'] * g['F_PX'] / z - 4, 1e9, v + 4))
    return out


def negatives(REAL, I, T):
    SL = load(os.path.join(HERE, 'switch_labels.json')); out = []; rnd = random.Random(7); st = collections.Counter(); jobs = []
    for rec, lab in SL.items():
        if rec in ('note', 'ride'): continue
        try: pk = package(rec)
        except FileNotFoundError: continue
        for a, b, kind in lab['frames']:
            fr = [f for f in pk['frames'] if a <= f['i'] <= b]; rnd.shuffle(fr); jobs += [(pk, f, kind, lab['split'], rec) for f in fr[:MAXF]]
    done = set(SL)
    for q in REAL['sequences'] + REAL['static']:
        rec = q['package']
        if rec in done or rec == 'ride': continue
        done.add(rec); pk = package(rec); fr = list(pk['frames']); rnd.shuffle(fr); jobs += [(pk, f, 'unlabelled', q['split'], rec) for f in fr[:MAXF]]
    for pk, f, kind, split, rec in jobs:
        g = pk['geometry']; vh, F, FF = g['V_H'], g['F_PX'], g['F_FOOT']; m = mask_of(f['stem'])
        if m is None or not os.path.exists(f['img']): continue
        uc = R.centre_line(m, vh, g['U_VP'], F / FF); busy = [tuple(b) for b in T.get(f['stem'], [])] + things(pk, f, g)
        for s in S_NEG:
            v = vh + FF / (F / s)
            if v > m.shape[0] - 4 or v < vh + 3: continue
            base = dict(src='rg', rec=rec, split=split, img=f['img'], stem=f['stem'], frame=f['i'], s=float(s), eq=4655 / s, v=float(v), cam=FF / F)
            free = lambda u: not any(inter(HL.ctx_box(box1(u, v, s), 3), q) for q in busy)
            u = uc[int(v)]; st['asked', kind] += 1
            if np.isfinite(u) and not free(u): st['person or object in the crop', kind] += 1
            elif np.isfinite(u) and kind in ('plain', 'parallel', 'unlabelled') and R.gauge_ok(m, u, v, s): out.append(dict(base, cat='clear' if kind != 'unlabelled' else 'clear_u', u=float(u)))
            elif kind == 'switch':
                u2 = u if np.isfinite(u) else next((uc[r] for r in range(int(v), min(m.shape[0], int(v) + int(3 * s) + 2)) if np.isfinite(uc[r])), np.nan)   # in the merged part: our side, carried from below
                if np.isfinite(u2) and free(u2) and R.gauge_ok(m, u2, v, s, switch=True):
                    out.append(dict(base, cat='switch', u=float(u2))); ub = R.branch_at(m, u2, v, s)
                    if ub is not None and abs(ub - u2) >= 0.5 * R.BAND_W * s and free(ub): out.append(dict(base, cat='branch', u=float(ub), u_ours=float(u2)))
                    out[-1 if ub is None else -2]['u_br'] = None if ub is None else float(ub)
                else: st['no track at the row', kind] += 1
            else: st['no track at the row', kind] += 1
            if kind == 'parallel' and np.isfinite(u):
                ub = R.branch_at(m, u, v, s)
                if ub is not None and abs(ub - u) >= 1.5 * R.BAND_W * s and R.gauge_ok(m, ub, v, s) and free(ub): out.append(dict(base, cat='parallel', u=float(ub)))
    print('negatives:', dict(st)); return out


def positives(I):
    out = []; mc = {}
    for x in C0.positives():
        stem = os.path.splitext(os.path.basename(x['img']))[0]; x.update(stem=stem, assoc='none', cam=2.271); pkf = I.get(stem); x0, y0, x1, y1 = x['box']
        if x['cls'] == 'person' and x['src'] == 'rg' and (x1 - x0) > 1.5 * (y1 - y0): x['s'] = float((x1 - x0) / 1.75); x['eq'] = 4655 / x['s']; x['lying'] = 1      # a lying person: its length, not its height, gives the scale
        if x['src'] == 'rg' and pkf is not None:
            pk, f = pkf; g = pk['geometry']; x['cam'] = g['F_FOOT'] / g['F_PX']
            if stem not in mc: mc = {stem: mask_of(stem)}
            m = mc[stem]
            if m is not None:
                uc = R.centre_line(m, g['V_H'], g['U_VP'], g['F_PX'] / g['F_FOOT']); v = int(min(m.shape[0] - 1, x['v'] + 1)); rows = [r for r in range(v, min(m.shape[0], v + int(4 * x['s']) + 3)) if np.isfinite(uc[r])]
                if len(rows) >= 2:                                           # the thing hides the band at its foot: the centre comes from the rows just below it
                    rr = np.array(rows[:max(2, int(1.5 * x['s']))]); A = np.polyfit(rr, uc[rr], 1) if len(rr) >= 4 else (0.0, uc[rr[0]]); x['u_track'] = float(np.polyval(A, x['v']) if len(rr) >= 4 else uc[rr[0]])
                    if R.region_box(x['box'], x['u_track'], x['s']) is not None: x['assoc'] = 'band'
        out.append(x)
    return out


def geometry(x, m):
    """regions, band and boxes of one sample"""
    u = x.get('u_track', x['u']) if x['cat'] in ('positive', 'pole') else x['u']; v, s = x['v'], x['s']; b1 = box1(x['u'], v, s) if x['cat'] not in ('positive', 'pole') else box1(x['u'], v, s)
    rb = R.region_band(u, v, s)
    ro = (R.region_box(x['box'], u, s) if x.get('assoc') == 'band' else tuple(x['box'])) if 'box' in x else rb
    y0, y1 = b1[1] - b1[2], b1[1] + 2 * b1[2]
    band = R.band_rows(m, u, v, s, x['cam'], max(0, y0), min(719, y1)) if m is not None else None
    return dict(u=u, b1=b1, ro=ro, rb=rb, band=band)


def crops(im, m, x, uc=None):
    """every view of one sample -> {view: crop}, {name: 14 x 14 patch mask}, flags"""
    G = geometry(x, m); b1 = G['b1']; out, fg = {}, {}; bx = {c: HL.ctx_box(b1, c) for c in CTX}
    for c in CTX: out[f'plain{c}'] = HL.cut(im, bx[c])
    out['bandc'] = HL.cut(im, HL.band_box(G['u'], x['v'], x['s']))
    for rm, reg in (('o', G['ro']), ('b', G['rb'])):
        for v in DRAWN: c = int(v[-1]); out[v + rm] = HL.draw(out[f'plain{c}'], bx[c], reg, G['band'], v[:-1])[0]
        for c in CTX: fg[f'mar{c}{rm}'] = HL.fg_region(bx[c], reg); fg[f'mab{c}{rm}'] = HL.fg_band(bx[c], reg, G['band'])
    fg['band2'] = HL.patch_mask(HL.keep_mask(bx[2], None, G['band']), 'mean')
    flags = dict(has_ref=0, has_br=0, ref_f=0.0); z = np.zeros((224, 224, 3), np.uint8); out.update(ref_far=z, obj_low=z, ref_br=z)
    if uc is not None:
        reg = G['ro'] if 'box' in x else R.region_band(G['u'], x['v'], x['s'], 0.6)
        rf = R.refs(box1, lambda r: uc[int(r)] if 0 <= int(r) < len(uc) else np.nan, x['v'], x['s'], x['cam'], reg, im.shape[0], factors=(1.25, 1.6, 2.0, 2.5, 3.2))
        if rf: f, rb = rf[0]; out['ref_far'] = HL.cut(im, rb); out['obj_low'] = HL.cut(im, b1, res=rb[2]); flags.update(has_ref=1, ref_f=f, ref_box=[float(q) for q in rb])
    ub = x.get('u_br')
    if ub is not None and R.overlap(box1(ub, x['v'], x['s']), G['ro']) < 0.5: out['ref_br'] = HL.cut(im, box1(ub, x['v'], x['s'])); flags['has_br'] = 1
    return out, fg, flags, G


def read(p):
    im = cv2.imread(p); return cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im


def picture(S, path, per=5):
    """the crops CLIP gets: one row per sample (positive non-person, positive person, clear, switch, branch), one column per view"""
    cols = ['plain1', 'plain2', 'plain3', 'bandc', 'ell1o', 'ell2o', 'ell2b', 'dim1o', 'dim2o', 'dim3o', 'blur2o', 'both2o', 'mar2o', 'mab2o', 'ref_far', 'obj_low', 'ref_br']; rnd = random.Random(5); rows = []
    for name, pick in (('object', lambda x: x['cat'] == 'positive' and x['cls'] != 'person' and x.get('assoc') == 'band'), ('person', lambda x: x['cat'] == 'positive' and x['cls'] == 'person' and x.get('assoc') == 'band' and x['bin'] in (1, 2, 3)),
                       ('clear', lambda x: x['cat'] == 'clear' and x['bin'] in (1, 2, 3, 4)), ('switch', lambda x: x['cat'] == 'switch' and x['bin'] in (2, 3, 4)), ('branch', lambda x: x['cat'] == 'branch' and x['bin'] in (2, 3, 4))):
        P = [x for x in S if pick(x)]; rnd.shuffle(P)
        for x in P[:per]:
            im = read(x['img']); m = mask_of(x['stem']); uc = line(x, m); out, fg, fl, G = crops(im, m, x, uc); t = []
            for c in cols:
                a = out[c if c[:2] != 'ma' else 'plain' + c[3]].copy()
                if c[:2] == 'ma':                                  # masked attention: show the patches the class token may look at
                    k = cv2.resize(fg[c].astype(np.uint8), (224, 224), interpolation=cv2.INTER_NEAREST).astype(bool); a[~k] = (0.35 * a[~k]).astype(np.uint8)
                cv2.putText(a, c, (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1); t.append(a)
            cv2.putText(t[0], f"{name} {x.get('cls', '')} {x['rec']} s{x['s']:.0f}", (3, 218), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1); rows.append(np.concatenate(t, 1))
    if rows: cv2.imwrite(path, np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 80])


_I = {}


def line(x, m):
    if m is None: return None
    pkf = _I.get(x['stem'])
    if pkf is None: return None
    g = pkf[0]['geometry']; return R.centre_line(m, g['V_H'], g['U_VP'], g['F_PX'] / g['F_FOOT'])


if __name__ == '__main__':
    od = sys.argv[1]; os.makedirs(od, exist_ok=True); REAL, I, T = index(); _I.update(I)
    S = [x for x in positives(I) + negatives(REAL, I, T) if C0.sbin(x['s']) is not None]
    for x in S: x['bin'] = C0.sbin(x['s'])
    print(len(S), 'crops'); print(sorted(collections.Counter((x['split'], x['cat'], x.get('assoc', '')) for x in S).items())); print(sorted(collections.Counter((x['split'], x['cat'], x['bin']) for x in S if x['cat'] != 'positive').items()))
    picture(S, os.path.join(od, 'calib8_crops.jpg'))
    if len(sys.argv) > 2 and sys.argv[2] == 'look': save(os.path.join(od, 'calib8_meta_look.json'), [{k: v for k, v in x.items()} for x in S]); sys.exit()
    from variants import naming as N
    from variants.veto import SWITCH, CROSS
    nm = N.Namer(res=1.0, fast=True, extra_bg=SWITCH + CROSS); E = {v: [] for v in VIEWS}; PT = np.lib.format.open_memmap(os.path.join(od, 'pt2.npy'), mode='w+', dtype=np.float16, shape=(len(S), 196, 768)); FG = {k: [] for k in ('mar2o', 'mar2b', 'band2')}
    S.sort(key=lambda x: x['img']); cur = (None, None, None, None)
    for i in range(0, len(S), 48):
        bat = {}; fgs = collections.defaultdict(list)
        for x in S[i:i + 48]:
            if cur[0] != x['img']: im = read(x['img']); m = mask_of(x['stem']); cur = (x['img'], im, m, line(x, m))
            out, fg, fl, G = crops(cur[1], cur[2], x, cur[3]); x.update(fl)
            for k, c in out.items(): bat.setdefault(k, []).append(c)
            for k, a in fg.items(): fgs[k].append(a)
        for k in FG: FG[k].append(np.stack(fgs[k]))
        for c in CTX:
            ks = [f'{a}{c}{rm}' for a in ('mar', 'mab') for rm in 'ob']; e, mm, P = HL.clip_full(nm, bat[f'plain{c}'], [np.stack(fgs[k]) for k in ks], patches=c == 2); E[f'plain{c}'].append(e.astype(np.float16))
            for k, a in zip(ks, mm): E[k].append(a.astype(np.float16))
            if c == 2: PT[i:i + len(e)] = P
        for k in VIEWS:
            if k[:5] != 'plain' and k[:2] != 'ma': E[k].append(nm.encode(bat[k]).astype(np.float16))
        if i % 960 == 0: print(i, flush=True)
    PT.flush(); np.savez_compressed(os.path.join(od, 'calib8_emb.npz'), names=np.array(nm.names), T=nm.T, **{k: np.concatenate(v) for k, v in E.items()}, **{'fg_' + k: np.concatenate(v) for k, v in FG.items()})
    save(os.path.join(od, 'calib8_meta.json'), S); print('done')
