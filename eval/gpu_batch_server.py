"""Server-side helpers for the GPU test batch (eval/inject_synth4.py packages). Never reads evaluate.py.

    python eval/gpu_batch_server.py solvariants                 -> sols/<v>, sols/<v>_nomap, sols/<v>_fakemap for v16 / v18 / v19
    python eval/gpu_batch_server.py pixels <pkg> ...            -> <pkg>/pixels.json  (share of each object's paste mask the
                                                                   segmenter labels Rail Track, class 12, per object)
    python eval/gpu_batch_server.py hidden <pkg> ...            -> <pkg>/hidden.json  (B5: visible fraction of each person per frame)
    python eval/gpu_batch_server.py cands <pkg> <soldir> <out>  -> per frame and radar object: range, p, n_blobs (did a blob
                                                                   reach the camera's candidates()), from the solution's debug
Map variants (B12, as eval/map_penalty_test.py on the v18 branch): nomap = no mapped structures; fakemap = the real map plus
fictitious bridges at odometer 600 m and 800 m (position from the INS track at that odometer).
"""
import csv, glob, json, os, shutil, sys
import numpy as np
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
VERSIONS = {'v16': 'solution', 'v18': 'solution_v18', 'v19': 'solution_v19'}
RAIL_TRACK = 12


def solvariants():
    sys.path.insert(0, os.path.join(PKG, 'tools', 'dashboard'))
    from build_data import load_ins
    ins, *_ = load_ins()
    T, ODO = np.array(ins['t'], float), np.array(ins['odo'], float)
    LAT, LON = np.array(ins['lat'], float), np.array(ins['lon'], float)
    for v, d in VERSIONS.items():
        for var in ('', '_nomap', '_fakemap'):
            dst = os.path.join(PKG, 'sols', v + var)
            shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(os.path.join(PKG, d), dst, ignore=shutil.ignore_patterns('__pycache__'))
            if not var:
                continue
            m = json.load(open(os.path.join(dst, 'osm_infra.json'), encoding='utf-8'))
            if var == '_nomap':
                m['features'] = []
            else:
                for s in (600.0, 800.0):
                    t = float(np.interp(s, ODO, T))
                    m['features'].append(dict(kind='bridge', osm_id=-int(s), tags={'note': f'fictitious, odometer {s:.0f} m'},
                                              lat=float(np.interp(t, T, LAT)), lon=float(np.interp(t, T, LON))))
            json.dump(m, open(os.path.join(dst, 'osm_infra.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('sols for', v)


def _masks(pkg):
    z = np.load(os.path.join(pkg, 'masks.npz'))
    out = {}
    for k in z.files:
        if k.endswith('|bits'):
            continue
        name, i = k.split('|'); x0, y0, w, h = z[k]
        m = np.unpackbits(z[k + '|bits'])[:w * h].reshape(h, w).astype(bool)
        out.setdefault(name, {})[int(i)] = (int(x0), int(y0), m)
    return out


def _stem(pkg, i):
    for r in csv.DictReader(open(os.path.join(pkg, 'frames.csv'), encoding='utf-8')):
        if int(r['index']) == i:
            return os.path.splitext(os.path.basename(r['file']))[0]


def pixels(pkg, min_px=20):
    from PIL import Image
    stems = {int(r['index']): os.path.splitext(os.path.basename(r['file']))[0]
             for r in csv.DictReader(open(os.path.join(pkg, 'frames.csv'), encoding='utf-8'))}
    res = {}
    for name, per in _masks(pkg).items():
        tot = rail = nf = 0
        for i, (x0, y0, m) in per.items():
            if m.sum() < min_px:
                continue
            lab = np.array(Image.open(os.path.join(pkg, 'seg', 'labels', stems[i] + '.png')))
            sub = lab[y0:y0 + m.shape[0], x0:x0 + m.shape[1]]
            tot += int(m.sum()); rail += int((sub[m] == RAIL_TRACK).sum()); nf += 1
        res[name] = dict(frames=nf, mask_px=tot, rail_px=rail, rail_share=round(rail / tot, 4) if tot else None)
    json.dump(res, open(os.path.join(pkg, 'pixels.json'), 'w', encoding='utf-8'), indent=1)
    print(os.path.basename(pkg), res)


def hidden(pkg):
    M = _masks(pkg); res = {}
    for name in M:
        if not name.startswith('B5_person_'):
            continue
        occ = M.get('B5_occ_' + name[len('B5_person_'):], {})
        for i, (x0, y0, m) in M[name].items():
            vis = m.copy()
            if i in occ:
                ox, oy, om = occ[i]
                H, W = m.shape
                xa, ya, xb, yb = max(x0, ox), max(y0, oy), min(x0 + W, ox + om.shape[1]), min(y0 + H, oy + om.shape[0])
                if xb > xa and yb > ya:
                    vis[ya - y0:yb - y0, xa - x0:xb - x0] &= ~om[ya - oy:yb - oy, xa - ox:xb - ox]
            res.setdefault(name, {})[i] = round(float(vis.sum()) / max(1, int(m.sum())), 4)
    json.dump(res, open(os.path.join(pkg, 'hidden.json'), 'w', encoding='utf-8'), indent=1)
    print(os.path.basename(pkg), {k: (min(v.values()), max(v.values())) for k, v in res.items()})


def cands(pkg, soldir, out):
    os.environ['PERCEPTION_DEV'] = '1'; os.environ['PERCEPTION_SEG'] = 'cache:' + os.path.join(pkg, 'seg')
    sys.path.insert(0, PKG); sys.path.insert(0, os.path.abspath(soldir))
    import inject
    from perception import Perception
    p = Perception(); res = []
    for t, _, _, kind, msg in inject.load_events(pkg):
        if kind == 'ins': p.on_ins(msg)
        elif kind == 'radar': p.on_radar(msg)
        else:
            n0 = len(p.debug)
            p.on_frame(dict(index=msg['index'], time_ms=msg['time_ms'], image=None))
            if len(p.debug) == n0:
                continue
            d = p.debug[-1]
            res.append(dict(t=msg['time_ms'], i=msg['index'],
                            obj=[dict(id=o['id'], range=round(o['range'], 1), p=round(o['p'], 3), confirmed=o['confirmed'],
                                      n_blobs=(o['cues'] or {}).get('n_blobs'), known_infra=o['known_infra']) for o in d['objects']]))
    json.dump(res, open(out, 'w', encoding='utf-8'))
    print('wrote', out, len(res))


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'solvariants':
        solvariants()
    elif c == 'pixels':
        [pixels(os.path.abspath(p)) for p in sys.argv[2:]]
    elif c == 'hidden':
        [hidden(os.path.abspath(p)) for p in sys.argv[2:]]
    elif c == 'cands':
        cands(os.path.abspath(sys.argv[2]), sys.argv[3], sys.argv[4])
