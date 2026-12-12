"""Step 8.9 (the user's idea): a marker from where a contiguous area of OUR BAND differs from what is expected, with DINOv2 patch features.
Model: facebook/dinov2-small (ViT-S/14, Apache-2.0, Hugging Face, no training), fp16, on a strip of the picture: from 14 rows above the
horizon to the bottom edge, full width, native resolution (SCALE = 1; one patch = 14 x 14 picture pixels).
  band patches   patches whose centre lies on our band (region.centre_line of the rail mask, carried through holes and merged switch parts)
  expected       (a) a causal bank of band patches of EARLIER pictures at the same size (px per metre, steps of 25 %, +-1 step; last 400 per
                     step; a patch joins only if it was itself not unusual: at or below the step's running 80 % level)
                 (b) the picture's own band patches at least 3 patch rows away
  anomaly        1 - the largest cosine to any expected patch (AnomalyDINO's nearest-neighbour score)
  region         connected band patches above a level (8-neighbours), at least MIN_PATCH patches, seen at the same place on the line (odometer +
                 distance, within max(3 m, 10 %)) in at least 2 of the previous 3 pictures; its box gives the ellipse (the marker)
  level          the value that 99.5 % of the clear band patches of the OTHER recordings stay under, per size bin (leave one recording out)
The 'masked area inpainted by its surroundings' comparison of the idea is not built (a second pass per candidate).
    python dino8.py OUT_DIR PACKAGE...        (GPU) -> OUT_DIR/dino8_<package>.npz (anomaly maps), prints ms per picture
    python dino8.py OUT_DIR --table [OUT.jpg] -> per thing and size bin: pictures with a region on it, median IoU of the ellipse's box with the
                                                 label box; false regions per 100 pictures by kind of track and size bin; the picture grid
    SCORE=un: the same marker from the segmenter's 1 - largest class probability (rba8.py maps are not stored: recomputed here, GPU)"""
import collections, glob, json, os, sys, time

import cv2
import numpy as np

import calib8_set as S8
from common import package, load, HERE
from variants import region as R
from variants.naming import sbin

P, MIN_PATCH, SCORE = 14, 2, os.environ.get('SCORE', 'dino')
LEVEL = float(os.environ.get('LEVEL', '0.995'))
RIDE_G = dict(V_H=355.3, U_VP=670.3, F_PX=4655.0, F_FOOT=10994.0)
EXTRA = {'ride': [dict(name='motor_cover', cls='cover', s=1031.0, h=0.4, w=1.7)]}      # RESULTS.md: the cover of the ride's switch 2 lies at 1031 m


class Dino:
    def __init__(self):
        import torch
        from transformers import AutoModel
        self.t = torch; self.m = AutoModel.from_pretrained('facebook/dinov2-small').cuda().half().eval()
        self.mean = torch.tensor([0.485, 0.456, 0.406], device='cuda').view(1, 3, 1, 1); self.std = torch.tensor([0.229, 0.224, 0.225], device='cuda').view(1, 3, 1, 1)

    def __call__(self, strip):
        t = self.t; x = t.from_numpy(np.ascontiguousarray(strip[:, :, ::-1])).cuda().permute(2, 0, 1)[None].float() / 255.0; x = ((x - self.mean) / self.std).half()
        with t.no_grad(): h = self.m(pixel_values=x).last_hidden_state[0, 1:].float()
        return t.nn.functional.normalize(h, dim=-1).view(strip.shape[0] // P, strip.shape[1] // P, -1)


def truth(pk, f, g, uc, T):
    """label boxes of this picture: [(name, class, (x0, y0, x1, y1))]"""
    out = []; vh, F, FF = g['V_H'], g['F_PX'], g['F_FOOT']
    for o in list(pk['objects']) + EXTRA.get(pk['name'], []):
        if o['cls'] == 'person' and 'z' not in o and pk['name'] != 'ride': continue
        if o.get('frames') and not o['frames'][0] <= f['i'] <= o['frames'][1]: continue
        z = o['z'].get(str(f['i'])) if 'z' in o else o['s'] - f['odo']
        if z is None or not 3 < z < 0.2 * F: continue
        v = vh + FF / z; s = F / z; rows = [r for r in range(int(min(719, v)), 720) if np.isfinite(uc[r])]; u = (uc[rows[0]] if rows else g['U_VP']) + o.get('lat', 0.0) * s
        out.append((o['name'], o['cls'], (u - o['w'] * s / 2, v - o['h'] * s, u + o['w'] * s / 2, v)))
    for q in T.get(f.get('stem', ''), []): out.append(('person', 'person', tuple(q)))
    return out


def run(pn, od, T):
    pk = package(pn); g = pk.get('geometry') or RIDE_G; vh, F, FF = g['V_H'], g['F_PX'], g['F_FOOT']; D = Dino() if SCORE == 'dino' else None; ms = []
    if SCORE != 'dino':
        import rba8
        import segmenters as SG
        SEG = rba8.Seg(**SG.CFGS['band'], v_h=vh, u_vp=g['U_VP'])
    bank = collections.defaultdict(lambda: collections.deque(maxlen=400)); lvl = collections.defaultdict(lambda: collections.deque(maxlen=2000)); ytop = max(0, int(vh) - P); ytop += (720 - ytop) % P; out = []
    for f in pk['frames']:
        stem = f.get('stem') or os.path.splitext(os.path.basename(f['img']))[0]; m = S8.mask_of(stem)
        if m is None or not os.path.exists(f['img']): continue
        im = S8.read(f['img']); uc = R.centre_line(m, vh, g['U_VP'], F / FF); nr, nc = (720 - ytop) // P, 1274 // P; band = np.zeros((nr, nc), bool); S = np.zeros(nr, np.float32); last = np.nan
        for i in range(nr - 1, -1, -1):
            v = ytop + P * i + P // 2; u = uc[v] if np.isfinite(uc[v]) else last; s = F * (v - vh) / FF; S[i] = s
            if not np.isfinite(u) or R.BAND_W * s < 10: continue
            last = u; cj = (3 + P * np.arange(nc) + P // 2); band[i] = np.abs(cj - u) <= 0.5 * R.BAND_W * s
        A = np.zeros((nr, nc), np.float32)
        if SCORE == 'dino':
            t0 = time.perf_counter(); Fq = D(im[ytop:ytop + nr * P, 3:3 + nc * P]); D.t.cuda.synchronize(); ms.append(1e3 * (time.perf_counter() - t0)); Fq = Fq.cpu().numpy(); key = np.round(np.log(np.maximum(S, 1.0)) / np.log(1.25)).astype(int)
            for i in np.nonzero(band.any(1))[0]:
                q = Fq[i, band[i]]; far = band.copy(); far[max(0, i - 2):i + 3] = False; ref = [Fq[far]] + [np.stack(bank[k]) for k in (key[i] - 1, key[i], key[i] + 1) if len(bank[k])]
                ref = np.concatenate([r for r in ref if len(r)]) if any(len(r) for r in ref) else None
                A[i, band[i]] = 1 - (q @ ref.T).max(1) if ref is not None else 0.0
            for i in np.nonzero(band.any(1))[0]:                    # the bank learns after the picture is judged
                a = A[i, band[i]]; L = lvl[key[i]]; ok = a <= (np.quantile(L, 0.8) if len(L) >= 200 else 1.0)
                for e in Fq[i, band[i]][ok]: bank[key[i]].append(e)
                L.extend(a.tolist())
        else:
            rba, un = SEG.scores(im); sc = un if SCORE == 'un' else rba; A = sc[ytop:ytop + nr * P, 3:3 + nc * P].reshape(nr, P, nc, P).mean((1, 3)) * band
        out.append(dict(i=f['i'], stem=stem, odo=f.get('odo', 0.0), A=A.astype(np.float16), band=band, S=S, truth=truth(dict(pk, name=pn), dict(f, stem=stem), g, uc, T)))
    np.savez_compressed(os.path.join(od, f'dino8_{SCORE}_{pn}.npz'), frames=np.array(out, dtype=object), ytop=ytop, g=json.dumps(g)); print(pn, len(out), 'pictures', f'model {np.median(ms):.1f} ms median, {np.percentile(ms, 95):.1f} p95 per picture' if ms else '')


def regions(fr, thr, ytop, g):
    """connected band patches above their size bin's level -> [(box x0 y0 x1 y1, score, s, z)]"""
    A = fr['A'].astype(np.float32); hot = fr['band'] & (A > np.array([thr.get(sbin(s), 9.0) for s in fr['S']])[:, None]); n, lab, st, _ = cv2.connectedComponentsWithStats(hot.astype(np.uint8), connectivity=8); out = []
    for k in range(1, n):
        if st[k, cv2.CC_STAT_AREA] < MIN_PATCH: continue
        j0, i0, w, h = st[k, 0], st[k, 1], st[k, 2], st[k, 3]; s = float(fr['S'][i0 + h - 1])
        out.append(((3 + P * j0, ytop + P * i0, 3 + P * (j0 + w), ytop + P * (i0 + h)), float(A[lab == k].max()), s, g['F_PX'] / max(s, 1e-3)))
    return out


def iou(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0]); h = min(a[3], b[3]) - max(a[1], b[1]); i = max(0.0, w) * max(0.0, h); return i / max(1e-6, (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i)


TOL_M = 1.5       # the labelled places of the RailGoerl24 objects are by eye and assume the track's centre: a region counts as on the thing when it lies at
                  # the thing's distance within 1.5 m along the line, anywhere across our band (several of the things lie against one rail)


def touches(r, b, grow=0.5, geo=None):
    if geo is not None:                                            # geo = (v_h, F_PX, F_FOOT): rows of the thing's foot 1.5 m nearer / farther, and its height above
        vh, F, FF = geo; z = FF / max(1.0, b[3] - vh); lo = vh + FF / (z + TOL_M); hi = vh + FF / max(1.0, z - TOL_M); cy = (r[1] + r[3]) / 2
        return lo - (b[3] - b[1]) - P <= cy <= hi + P or (r[1] <= b[3] and r[3] >= b[1] - P and iou(r, (0, b[1], 1e4, b[3])) > 0 and lo - (b[3] - b[1]) <= r[3] <= hi + P)
    gx, gy = grow * (b[2] - b[0]) + P, grow * (b[3] - b[1]) + P; cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2; return iou(r, b) > 0 or (b[0] - gx <= cx <= b[2] + gx and b[1] - gy <= cy <= b[3] + gy)


if __name__ == '__main__':
    od = sys.argv[1]; os.makedirs(od, exist_ok=True)
    if sys.argv[2] != '--table':
        import bench_naming as B
        T = {e['stem']: [b['box'] for b in e['boxes']] for e in load(B.RGT)}
        for pn in sys.argv[2:]: run(pn, od, T)
        sys.exit()
    SL = load(os.path.join(HERE, 'switch_labels.json')); Z = {os.path.basename(p)[len(f'dino8_{SCORE}_'):-4]: np.load(p, allow_pickle=True) for p in sorted(glob.glob(os.path.join(od, f'dino8_{SCORE}_*.npz')))}
    clear = {}
    for pn, z in Z.items():                                        # clear band patches per size bin: pictures' patches that touch no label box
        d = collections.defaultdict(list)
        for fr in z['frames']:
            yt = int(z['ytop']); A = fr['A'].astype(np.float32)
            for i in np.nonzero(fr['band'].any(1))[0]:
                js = np.nonzero(fr['band'][i])[0]; v0 = yt + P * i; free = [j for j in js if not any(touches((3 + P * j, v0, 3 + P * j + P, v0 + P), b, 1.0) for _, _, b in fr['truth'])]
                d[sbin(fr['S'][i])] += A[i, free].tolist()
        clear[pn] = d
    tiles = []; found = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, []])); false = collections.defaultdict(lambda: [0, 0]); kind_of = lambda pn, i: next((k for a, b, k in SL.get(pn, {}).get('frames', []) if a <= i <= b), 'switch' if pn == 'ride' else 'unlabelled')
    for pn, z in Z.items():
        thr = {b: float(np.quantile(np.concatenate([np.array(c[b]) for n, c in clear.items() if n != pn and len(c[b])]), LEVEL)) for b in range(6) if any(len(c[b]) for n, c in clear.items() if n != pn)}
        g = json.loads(str(z['g'])); yt = int(z['ytop']); hist = collections.deque(maxlen=3); GEO = (g['V_H'], g['F_PX'], g['F_FOOT'])
        for fr in z['frames']:
            R0 = regions(fr, thr, yt, g); steady = [r for r in R0 if sum(any(abs((fr['odo'] + r[3]) - p) <= max(3.0, 0.1 * r[3]) for p in h) for h in hist) >= 2]; hist.append([fr['odo'] + r[3] for r in R0])
            for name, cls, b in fr['truth']:
                s = g['F_PX'] * (b[3] - g['V_H']) / g['F_FOOT']
                if name == 'person' or not 4 <= s: continue
                hit = [r for r in steady if touches(r[0], b, geo=GEO)]; c = found[f'{pn} {name}'][sbin(s)]; c[0] += 1; c[1] += bool(hit)
                if hit: c[2].append(max(iou(r[0], b) for r in hit))
                if name != 'person' and fr['i'] % 5 == 0 and sum(t[1] == pn + name for t in tiles) < 4:
                    x0, y0, sd = (b[0] + b[2]) / 2 - 2.8 * s, b[3] - 3.6 * s, 5.6 * s; im = S8.read(package(pn)['frames'][[q['i'] for q in package(pn)['frames']].index(fr['i'])]['img']); c0 = S8.HL.cut(im, (x0, y0, sd)); k = 224 / sd
                    heat = np.kron(fr['A'].astype(np.float32), np.ones((P, P), np.float32)); H = np.zeros((720, 1280), np.float32); H[yt:yt + heat.shape[0], 3:3 + heat.shape[1]] = heat
                    hm = cv2.applyColorMap(np.clip(S8.HL.cut(cv2.cvtColor(np.clip(H / max(1e-6, 2 * thr.get(sbin(s), 0.5)) * 255, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR), (x0, y0, sd))[:, :, 0], 0, 255), cv2.COLORMAP_INFERNO); c1 = c0.copy()
                    for r in steady:
                        ce = (int(((r[0][0] + r[0][2]) / 2 - x0) * k), int(((r[0][1] + r[0][3]) / 2 - y0) * k)); ax = (max(4, int(0.8 * (r[0][2] - r[0][0]) * k)), max(4, int(0.8 * (r[0][3] - r[0][1]) * k)))
                        if 0 <= ce[0] < 224 and 0 <= ce[1] < 224: cv2.ellipse(c1, ce, ax, 0, 0, 360, (0, 0, 255), 2, cv2.LINE_AA)
                    cv2.rectangle(c0, (int((b[0] - x0) * k), int((b[1] - y0) * k)), (int((b[2] - x0) * k), int((b[3] - y0) * k)), (0, 255, 0), 1); cv2.putText(c0, f'{pn} {name[-12:]} {fr["i"]} s{s:.0f}', (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (255, 255, 255), 1); tiles.append((np.concatenate([c0, hm, c1], 1), pn + name))
            kd = kind_of(pn, fr['i']); false[(kd, 'pictures')][0] += 1
            for r in steady:
                if not any(touches(r[0], b, 1.0, geo=None if n_ == 'person' else GEO) for n_, _, b in fr['truth']): false[(kd, sbin(r[2]))][0] += 1
    print(f'== marker from {SCORE}, level {LEVEL}: pictures with a steady region on the thing / pictures in view (median IoU of the region box with the label box), by px per metre')
    print(f"{'thing':28s}" + ''.join(f'{a:.0f}-{b:.0f}'.rjust(18) if b < 1e8 else '80+'.rjust(18) for a, b in [(4, 8), (8, 12), (12, 20), (20, 40), (40, 80), (80, 1e9)]))
    for t, d in sorted(found.items()): print(f'{t:28s}' + ''.join((f"{d[b][1]}/{d[b][0]} ({np.median(d[b][2]):.2f})" if d[b][2] else f"{d[b][1]}/{d[b][0]}" if d[b][0] else '-').rjust(18) for b in range(6)))
    print('false steady regions per 100 pictures, by kind of track (pictures) and size bin 8-12 / 12-20 / 20-40 / 40-80 / 80+:')
    for kd in sorted(set(k[0] for k in false)): n = false[(kd, 'pictures')][0]; print(f'   {kd:11s} ({n:4d})  ' + ' / '.join(f'{100 * false[(kd, b)][0] / max(1, n):.1f}' for b in range(1, 6)))
    if len(sys.argv) > 3 and tiles:
        tl = [t[0] for t in tiles]; tl += [np.zeros_like(tl[0])] * (-len(tl) % 3); cv2.imwrite(sys.argv[3], np.concatenate([np.concatenate(tl[k:k + 3], 1) for k in range(0, len(tl), 3)], 0), [cv2.IMWRITE_JPEG_QUALITY, 82])
