"""Night 2, study 'name verify' (branch exp/name-verify): the PATCH-LEVEL map of dino.txt for a track's name, read as regions in metres.
The idea: once a track has a name, ask dino.txt where that name is in a crop around the track's place and check location, shape / size and count.
    run OUT            (GPU) crops at every labelled place of the ride and of the external DEV packages (every 3rd picture), the per-patch text
                       scores of every prompt for each crop form -> OUT/nm_<package>.npz (+ the crop-level scores the namer uses today)
    table OUT          the offline tables (namemap_tables.py)
  crop forms (W = metres across, N = network input px; the place's foot point sits OFF metres under the crop's centre)
    n28   2.8 m, 224   the namer's own crop (dtxt30.cut): its patch tokens come out of the forward pass the namer already makes -> no extra time
    w56   5.6 m, 224   2x context
    h56   5.6 m, 448   2x context at the namer's patch size (0.175 m per patch): 4x the tokens
    x4    56 px, 224   the far crop's 4x enlargement, only where the place is smaller than 20 px per metre
  score   cosine of the patch token (vision head output, normalised) with the patch-aligned half of the prompt's text embedding
          (out/step30/dtxt_text.npz: dinotxt16.py's 14 class prompts + 13 background / switch / crossing prompts; nothing new is prepared)
Places: ride = the package's objects, its two switch echoes, the motor cover; external = the package's objects and echoes (switch echoes; the competing
'ghost' echo of the ~g packages on the same pictures) and, in the two packages with nothing on the track, places every 150 m of line ('clear').
HELD recordings are refused. NM_IMG_DIR=dir reads the pictures of the same names from another folder (a changed copy of the ride: eval/stress.py's fog). The rows of v36b (eval30's row store) are attached to each place (class, confidence, id). Never reads evaluate.py."""
import json, os, sys, time

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import package, load, save

RIDE_G = dict(V_H=355.3, U_VP=670.3, F_PX=4655.0, F_FOOT=10994.0)                       # dino16.py's
FORMS = {'n28': (2.8, 224, 1.0), 'w56': (5.6, 224, 1.4), 'h56': (5.6, 448, 1.4), 'x4': (None, 224, 1.0)}
PK = ['ride', 'x_rg05a_A', 'x_rg05a_B', 'x_rg60_B', 'x_rgs29_B', 'x_rg11_A', 'x_rg12_A', 'x_rg13_A', 'x_rg14_A', 'x_rg46_A', 'x_rg48_A', 'x_rg57a_A', 'x_rg54_A', 'x_rg55_A']
GHOST = {'x_rg05a_B': 'x_rg05a_B~g', 'x_rg60_B': 'x_rg60_B~g'}
EVERY, COVER = 3, 1031.0


def box(u, v, s, form):
    """(x0, y0, side) in picture px of the crop of this form around the foot point (u, v); s = px per metre"""
    W, N, off = FORMS[form]; side = 56.0 if W is None else max(24.0, W * s); return u - side / 2, v - off * s - side / 2, side


def cut(img, bx, N):
    x0, y0, side = bx; k = N / side; M = np.array([[k, 0, -x0 * k], [0, k, -y0 * k]])
    return cv2.warpAffine(img, M, (N, N), flags=cv2.INTER_CUBIC if side < N else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)


class Net:
    def __init__(self):
        from variants import dtxt30
        T = dtxt30.Txt(); T.load(); self.T = T; t = T.t; h = T.Tc.shape[1] // 2
        self.Tp = t.nn.functional.normalize(T.Tc[:, h:], dim=-1); self.names = list(T.NAMES); self.text = list(T.TEXT)

    def __call__(self, crops):
        """BGR crops of one size -> (per-patch scores (B, n, n, prompts), crop-level scores (B, prompts): the namer's)"""
        T = self.T; t = T.t; x = t.from_numpy(np.ascontiguousarray(np.stack(crops)[..., ::-1])).to(T.dev).permute(0, 3, 1, 2).float() / 255.0; x = (x - T.mean) / T.std
        with t.no_grad():
            c, p = T.m.get_visual_class_and_patch_tokens(x.half() if T.dev == 'cuda' else x); c = c.float(); p = p.float()
        F = t.nn.functional; n = int(round(p.shape[1] ** 0.5)); e = F.normalize(t.cat([c, p.mean(1)], -1), dim=-1)
        return (F.normalize(p, dim=-1) @ self.Tp.T).reshape(len(crops), n, n, -1).cpu().numpy(), (e @ T.Tc.T).cpu().numpy()


def places(pn, pk):
    """[(name, kind, class, lat, h, w, z(frame) -> range or None)]"""
    out = []
    if pn == 'ride':
        zf = lambda s: (lambda f: s - f['odo'])
        out += [(o['name'], 'person' if o['cls'] == 'person' else 'object', o['cls'], o.get('lat', 0.0), o['h'], o['w'], zf(o['s'])) for o in pk['objects']]
        out += [(f'switch_echo_{k}', 'switch', 'switch echo', 0.0, 0.0, 0.0, zf(s)) for k, s in enumerate(pk['switches'])] + [('motor_cover', 'infra', 'motor cover', 0.0, 0.0, 0.0, zf(COVER))]
        return out
    assert pk['sim']['split'] == 'DEV', pn
    zd = lambda d: (lambda f: d.get(str(f['i'])))
    out += [(o['name'], o.get('kind', 'object'), o['cls'], o.get('lat', 0.0), o['h'], o['w'], zd(o['z'])) for o in pk['objects']]
    out += [(e['name'], e.get('kind', 'switch'), e['cls'], 0.0, 0.0, 0.0, zd(e['z'])) for e in pk.get('echoes', [])]
    if pn in GHOST: out += [(e['name'], e.get('kind'), e['cls'], 0.0, 0.0, 0.0, zd(e['z'])) for e in package(GHOST[pn]).get('echoes', [])]
    if not pk['objects']:
        o0 = pk['frames'][0]['odo']; o1 = pk['frames'][-1]['odo']
        out += [(f'{pn}_clear{k}', 'clear', 'clear', 0.0, 0.0, 0.0, (lambda s: (lambda f: s - f['odo']))(o0 + 150.0 * k)) for k in range(1, int((o1 - o0) / 150) + 5)]
    return out


def run(od):
    M = Net(); rows_dir = os.environ.get('NM_ROWS'); ax_dir = os.environ['NM_AXES']; os.makedirs(od, exist_ok=True); tms = {k: [] for k in FORMS}
    for pn in (sys.argv[3].split(',') if len(sys.argv) > 3 else PK):
        if os.path.exists(os.path.join(od, f'nm_{pn}.npz')): continue
        pk = package(pn); g = pk.get('geometry') or RIDE_G; PL = places(pn, pk); U = {q['i']: q['uc'] for q in np.load(os.path.join(ax_dir, f'a_{pn}.npz'), allow_pickle=True)['frames']}
        R = {}
        for nm in [pn] + ([GHOST[pn]] if pn in GHOST else []):
            p = os.path.join(rows_dir or '', nm + '.json')
            if rows_dir and os.path.exists(p): R[nm] = load(p)['rows']
        meta = []; todo = {k: [] for k in FORMS}; t0 = time.time()
        for f in pk['frames'][::EVERY]:
            if f['i'] not in U: continue
            im = None; cur = []
            for name, kind, cls, lat, h, w, zf in PL:
                z = zf(f)
                if z is None or not 30 <= z <= 950: continue
                s = g['F_PX'] / z; v = g['V_H'] + g['F_FOOT'] / z
                if v > 715: continue
                u = float(U[f['i']][int(min(v, 719))]) + lat * s; cur.append(dict(name=name, kind=kind, cls=cls, z=round(z, 2), s=round(s, 2), u=round(u, 1), v=round(v, 1), lat=lat, h=h, w=w))
            for a in cur:
                if im is None:
                    im = cv2.imread(os.path.join(os.environ['NM_IMG_DIR'], os.path.basename(f['img'])) if os.environ.get('NM_IMG_DIR') else f['img']); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im
                tol = max(5.0, 0.03 * a['z']); rr = {}
                for nm, rows in R.items():
                    c = [r for r in rows[f['i']] if abs(r['range_m'] - a['z']) <= tol] if f['i'] < len(rows) else []
                    if c: r = min(c, key=lambda r: abs(r['range_m'] - a['z'])); rr[nm] = dict(id=r['id'], cls=r['class'], conf=r['confidence'], range_m=r['range_m'], src=r['sources'], lat=r.get('lateral_m'))
                m = dict(a, pn=pn, i=f['i'], scale=f.get('scale'), rows=rr, others=[dict(name=b['name'], cls=b['cls'], z=b['z'], u=b['u'], v=b['v']) for b in cur if b is not a], forms={})
                for k, (W, N, off) in FORMS.items():
                    if k == 'x4' and a['s'] >= 20: continue
                    bx = box(a['u'], a['v'], a['s'], k); m['forms'][k] = [len(todo[k]), [round(float(x), 2) for x in bx]]; todo[k].append(cut(im, bx, N))
                meta.append(m)
        out = {}
        for k, C in todo.items():
            if not C: continue
            bs = 8 if FORMS[k][1] > 224 else 32; P = []; S = []
            for j in range(0, len(C), bs):
                t1 = time.perf_counter(); p, sc = M(C[j:j + bs]); M.T.t.cuda.synchronize() if M.T.dev == 'cuda' else None; tms[k].append(1e3 * (time.perf_counter() - t1) / len(C[j:j + bs])); P.append(p.astype(np.float16)); S.append(sc.astype(np.float16))
            out['p_' + k] = np.concatenate(P); out['c_' + k] = np.concatenate(S)
        np.savez(os.path.join(od, f'nm_{pn}.npz'), meta=json.dumps(meta), names=np.array(M.names, dtype=object), text=np.array(M.text, dtype=object), **out)
        print(pn, len(meta), 'places', {k: len(v) for k, v in todo.items()}, round(time.time() - t0), 's', flush=True)
    # time of one crop alone (batch 1), as the system would call it
    im = np.random.RandomState(0).randint(0, 255, (448, 448, 3), np.uint8); one = {}
    for N in (224, 448):
        for _ in range(3): M([im[:N, :N]])
        v = []
        for _ in range(30):
            t1 = time.perf_counter(); M([im[:N, :N]]); M.T.t.cuda.synchronize() if M.T.dev == 'cuda' else None; v.append(1e3 * (time.perf_counter() - t1))
        one[N] = [round(float(np.median(v)), 1), round(float(np.percentile(v, 95)), 1)]
    save(os.path.join(od, 'timing.json'), dict(batch1_ms_median_p95=one, batched_ms_per_crop={k: round(float(np.median(v)), 1) for k, v in tms.items() if v}, device=M.T.dev)); print('timing', one, flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'run': run(sys.argv[2])
    else:
        import namemap_tables as NT
        NT.main(sys.argv[1:])
