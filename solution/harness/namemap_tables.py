"""The offline tables of the 'name verify' study (namemap.py run -> OUT/nm_<package>.npz). CPU only; never reads evaluate.py.
    python namemap.py explore OUT            zone maxima by group and size: is there a signal, and the levels from external place-free pictures
    python namemap.py table OUT [form=n28]   location / shape / count / range tables -> printed and OUT/tables.md
  map      d(name) = cosine(patch, name prompt) - best cosine(patch, background prompt), 3 x 3 patch mean. 'any' = the best of the 14 thing prompts.
  level    L(name): the 95th percentile of the map's maximum in the place's zone over EXTERNAL pictures of places with nothing on them (clear track,
           the empty switch echo of 54), taken from the other places than the one tested (place left out); the ride never sets it.
           The level 0 ('the name beats every background prompt') is printed beside it.
  zone     the columns within ZONE_U m of the place and the rows from ZONE_UP m above its foot row to ZONE_DN m below
  region   inside a connected set of at least 2 patches above the level: each connected part above half of the set's own peak height over the level
           (the half-maximum outline: the map of a clear body is above the level in the whole crop); foot = its lower edge; height / width = its
           box, in metres at the place's range
  located  a region whose columns come within LOC_U m of the place and whose foot is within the tolerance of the expected foot row:
           1.5 patches (the 3 x 3 mean) + 2 picture rows (horizon shake), in metres at the range
  shape    SHAPE[name]: (height low, high, width low, high) in metres, reasoned real sizes (the coordinator's list), each bound widened by one patch"""
import collections, glob, json, os, sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
BINS = [(0, 8), (8, 12), (12, 20), (20, 40), (40, 80), (80, 1e9)]; BN = ['<8', '8-12', '12-20', '20-40', '40-80', '80+']
sbin = lambda s: next(i for i, (a, b) in enumerate(BINS) if a <= s < b)
ZONE_U, ZONE_UP, ZONE_DN, LOC_U, HALF = 0.75, 2.2, 0.3, 0.6, 0.5
SHAPE = {'person': [(1.2, 2.2, 0.0, 1.2), (0.0, 0.9, 1.0, 2.2)], 'tripod': [(0.9, 2.0, 0.0, 1.4)], 'bicycle': [(0.3, 1.4, 0.8, 2.2)], 'box': [(0.0, 1.0, 0.0, 1.2)], 'gate': [(0.5, 2.5, 2.0, 99.0)],
         'ladder': [(0.0, 1.0, 1.5, 99.0), (1.5, 99.0, 0.0, 1.5)], 'wheelchair': [(0.6, 1.4, 0.4, 1.3)], 'branch': [(0.0, 1.0, 0.5, 3.0)]}
G = dict(V_H=355.3, U_VP=670.3, F_PX=4655.0, F_FOOT=10994.0)
PLACE = {'rg11': 'yard', 'rg12': 'yard', 'rg13': 'yard', 'rg14': 'yard', 'rg46': 'crossing', 'rg48': 'crossing', 'rg57a': 'crossing', 'rg05a': 'r05', 'rg60': 'r60', 'rgs29': 'r29', 'rg54': 'r54', 'rg55': 'r55', 'ride': 'ride'}
place_of = lambda pn: PLACE[pn.split('_')[1] if pn.startswith('x_') else pn]


def load_all(od):
    S = []; Z = {}
    for p in sorted(glob.glob(os.path.join(od, 'nm_*.npz'))):
        z = np.load(p, allow_pickle=True); pn = os.path.basename(p)[3:-4]; z = {k: z[k] for k in z.files}; Z[pn] = z
        for m in json.loads(str(z['meta'])): m['place'] = place_of(pn); m['group'] = group(m); S.append(m)
    names = [str(x) for x in z['names']]; return S, Z, names


def group(m):
    pn, c, k = m['pn'], m['cls'], m['kind']
    if pn == 'ride': return {'person_near': 'ride worker near', 'person_far': 'ride worker far', 'tripod': 'ride tripod', 'switch_echo_0': 'ride switch-2 echo', 'switch_echo_1': 'ride switch-1 echo', 'motor_cover': 'ride motor cover'}[m['name']]
    if k == 'ghost': return 'ghost echo'
    if k == 'clear': return 'clear track'
    if k == 'switch': return 'lever (switch echo of 11)' if pn == 'x_rg11_A' else 'empty switch echo (54)' if pn == 'x_rg54_A' else 'switch echo (yard 12-14)'
    if c == 'person': return 'lying person' if m['w'] > m['h'] else 'person standing (29)' if 'rgs' in pn else 'walker'
    if c == 'bicycle': return 'lying bicycle' if pn == 'x_rg13_A' else 'upright bicycle'
    return c


def geo(pn, Z):
    return G if pn == 'ride' else None


def dmap(P, q, names):
    nc = len(names); P = P.astype(np.float32); bg = (P[..., nc:] if BG_KEEP is None else P[..., [nc + i for i in BG_KEEP]]).max(-1); th = P[..., :nc].max(-1) if q == 'any' else P[..., names.index(q)]
    return cv2.blur(th - bg, (3, 3), borderType=cv2.BORDER_REPLICATE)


def frame_of(m, form):
    """the place in patch units of this form's crop: (fx, fy, metres per patch, patches per side, picture px per patch)"""
    k, (x0, y0, side) = m['forms'][form]; return k, x0, y0, side


def zone_max(d, m, form):
    k, x0, y0, side = frame_of(m, form); n = d.shape[0]; pp = side / n; mpp = pp / m['s']; fx = (m['u'] - x0) / pp; fy = (m['v'] - y0) / pp
    c0 = int(max(0, np.floor(fx - ZONE_U / mpp))); c1 = int(min(n, np.ceil(fx + ZONE_U / mpp))); r0 = int(max(0, np.floor(fy - ZONE_UP / mpp))); r1 = int(min(n, np.ceil(fy + ZONE_DN / mpp)))
    return float(d[r0:max(r1, r0 + 1), c0:max(c1, c0 + 1)].max())


def regions(d, L, m, form, fh=None):
    """regions above L: dv = foot below (+) / above (-) the expected foot row (m at the range), gap = columns' distance from the place (m), du = centre offset, h, w (m), z = the range its foot row reads"""
    k, x0, y0, side = frame_of(m, form); n = d.shape[0]; pp = side / n; mpp = pp / m['s']; fx = (m['u'] - x0) / pp; fy = (m['v'] - y0) / pp; out = []
    nl, lab, st, _ = cv2.connectedComponentsWithStats((d > L).astype(np.uint8), connectivity=8); ff, vh = fh or (m['_ff'], m['_vh'])
    for j in range(1, nl):
        if st[j][4] < 2: continue
        pk = float(d[lab == j].max()); hm = (lab == j) & (d > L + HALF * (pk - L))          # inside a set above the level: its parts above half of its own height over the level (one part per body)
        n2, lab2, st2, _ = cv2.connectedComponentsWithStats(hm.astype(np.uint8), connectivity=8)
        for i in range(1, n2):
            x, y, w, h, a = st2[i]; vf = y0 + (y + h) * pp
            out.append(dict(dv=(y + h - fy) * mpp, du=(x + w / 2 - fx) * mpp, gap=max(0.0, x - fx, fx - (x + w)) * mpp, h=h * mpp, w=w * mpp, a=int(a), peak=float(d[lab2 == i].max()), z=ff / max(vf - vh, 0.5), box=(int(x), int(y), int(w), int(h)), mpp=mpp, set=j))
    return out


def tol_v(m, form):
    k, x0, y0, side = frame_of(m, form); n = 16 if form != 'h56' else 32; return 1.5 * (side / n) / m['s'] + 2.0 / m['s']


def located(R, m, form):
    t = tol_v(m, form); c = [r for r in R if r['gap'] <= LOC_U and abs(r['dv']) <= t]; return max(c, key=lambda r: r['peak']) if c else None


def shape_ok(r, name):
    if name not in SHAPE: return None
    e = r['mpp']; return any(a - e <= r['h'] <= b + e and c - e <= r['w'] <= d + e for a, b, c, d in SHAPE[name])


def prep(S, Z):
    from common import package
    gg = {}
    for m in S:
        if m['pn'] not in gg: gg[m['pn']] = package(m['pn']).get('geometry') or G
        m['_ff'] = gg[m['pn']]['F_FOOT']; m['_vh'] = gg[m['pn']]['V_H']


BG_KEEP = None                                                                        # (a diagnostic only: indices of the background prompts that are used; None = all 13)
NEG = ('clear track', 'empty switch echo (54)')        # (not the ghost echoes: the walker 50 m behind stands inside their zone)


def levels(S, Z, names, form, qs, leave=None, pct=95):
    """per query name and size class (far: under 20 px per m; near): the pct-th percentile of the zone maximum over external nothing-there pictures, the tested place left out"""
    out = {}
    for q in qs:
        for far in (True, False):
            v = [zone_max(dmap(Z[m['pn']]['p_' + form][m['forms'][form][0]], q, names), m, form) for m in S if m['group'] in NEG and m['place'] not in (leave, 'ride') and form in m['forms'] and (m['s'] < 20) == far]
            out[(q, far)] = float(np.percentile(v, pct)) if len(v) >= 20 else None
    return out


def explore(od):
    S, Z, names = load_all(od); prep(S, Z); gs = collections.Counter(m['group'] for m in S); print(dict(gs))
    for form in ('n28', 'w56', 'h56', 'x4'):
        print(f'\n== {form}: zone maximum of the map (x100), median [10 %, 90 %] per group and size bin (px per m); n')
        for q_of, lab in ((lambda m: m['cls'] if m['cls'] in names else None, 'own name'), (lambda m: 'person', "'person'"), (lambda m: 'any', "'any thing'")):
            print(f'  -- map of {lab}')
            for g in sorted(gs):
                line = []
                for b in range(6):
                    v = [zone_max(dmap(Z[m['pn']]['p_' + form][m['forms'][form][0]], q_of(m), names), m, form) for m in S if m['group'] == g and sbin(m['s']) == b and form in m['forms'] and q_of(m)]
                    line.append(f'{100 * np.median(v):5.1f} [{100 * np.percentile(v, 10):5.1f},{100 * np.percentile(v, 90):5.1f}] {len(v):3d}' if v else ' ' * 23)
                if any(x.strip() for x in line): print(f'     {g:28s}' + ' | '.join(line))
        L = levels(S, Z, names, form, ['person', 'any', 'tripod', 'bicycle', 'box', 'gate']); print('  levels (95 % of external nothing-there zone maxima; far / near):', {f'{q}{"-far" if f else "-near"}': (None if v is None else round(100 * v, 1)) for (q, f), v in L.items()})


def write_levels(od):
    """out/step39/namemap_levels.json for variants/nmap39.py: form n28 (the namer's crop), every thing name, [smaller than 20 px per m, larger]; 'all' = every external
    nothing-there picture (used for the ride and every recording but 54 and 55), 'r54' / 'r55' = that recording's place left out"""
    S, Z, names = load_all(od); prep(S, Z); out = {}
    for key, leave in (('all', None), ('r54', 'r54'), ('r55', 'r55')):
        L = levels(S, Z, names, 'n28', names, leave=leave); out[key] = {q: [L[(q, True)], L[(q, False)]] for q in names}
    n = collections.Counter((m['pn'], m['group']) for m in S if m['group'] in NEG)
    p = os.path.join(HERE, 'out', 'step39', 'namemap_levels.json'); os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(dict(what="95th percentile of the name map's zone maximum (cosine difference) over external nothing-there place-pictures, namer crop (2.8 m, 224 px), by name, [under 20 px per m, 20 and more]", pictures={f'{a} {b}': c for (a, b), c in sorted(n.items())}, levels=out), open(p, 'w', encoding='utf-8'), indent=1); print(p, out['all'])


def main(a):
    if a[0] == 'levels': return write_levels(a[1])
    if a[0] == 'explore': explore(a[1])
    elif a[0] == 'table':
        import namemap_report as NR
        NR.table(a[1], *(a[2:]))
    elif a[0] == 'fog':
        import namemap_report as NR
        NR.fog(a[1], a[2])
    elif a[0] == 'bg':
        import namemap_report as NR
        NR.bg(a[1])
    elif a[0] == 'picture':
        import namemap_report as NR
        NR.picture(a[1], a[2])
