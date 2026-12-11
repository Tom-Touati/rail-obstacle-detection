"""Pictures from a finished run.   python picture.py grid v29 OUT.png          the overview (7 rows, chosen by the rule in ROWS)
                                python picture.py look v29 OUT.jpg id:picture[=words] ...   zoomed tiles: picture | stored rail mask, every row drawn"""
import sys

import cv2
import numpy as np

import run as R
from run import *

sys.path.insert(0, os.path.join(REPO, 'solution_v16'))
from tracking import Ego  # noqa: E402

PRM = load(os.path.join(REPO, 'solution_v16', 'pitch_row_model.json')); _v = {}
GREEN, RED, WHITE, GREY, AMBER = (60, 190, 60), (60, 60, 235), (255, 255, 255), (190, 190, 190), (40, 170, 250)


def horizon(pk, n):
    if 'geometry' in pk: return pk['geometry']['V_H']
    if pk['name'] not in _v:
        e = Ego()
        with open(pk['ins'], newline='') as f: [e.add(r) for r in csv.DictReader(f)]
        _v[pk['name']] = e
    return 355.3 + PRM['a_px'] + PRM['b_px_per_deg'] * _v[pk['name']].pitch_at(pk['frames'][n]['t'] - 175)


def spot(pk, n, z, lat=0., foot=True):
    g = pk.get('geometry', dict(U_VP=670.3, F_FOOT=10994., F_TIMES_H=10572.)); return g['U_VP'] + lat * pk['f'] / z, horizon(pk, n) + g['F_FOOT' if foot else 'F_TIMES_H'] / z


def crop(pk, n, z, h, w, lat, side, foot, rows=(), mask=False, base=0.):
    fr = pk['frames'][n]; im = cv2.imread(fr['img']) if not mask else cv2.applyColorMap(cv2.imread(fr['rail'], 0), cv2.COLORMAP_VIRIDIS); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im
    u, v = spot(pk, n, z, lat, foot); s = pk['f'] / z; half = max(30., 1.5 * max(h, w, .9) * s); cy = v - base * s - h * s / 2; k = side / (2 * half)
    M = np.float32([[k, 0, side / 2 - k * u], [0, k, side / 2 - k * cy]]); t = cv2.warpAffine(im, M, (side, side), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC, borderValue=(40, 40, 40)); P = lambda a, b: (int(round(k * (a - u) + side / 2)), int(round(k * (b - cy) + side / 2)))
    if rows:
        for r in rows:
            uu, vv = spot(pk, n, max(2., r['range_m']), lat); y = P(uu, vv)[1]; c = GREEN if r['confidence'] >= CFG['alarm'] else GREY; cv2.line(t, (0, y), (side // 6, y), c, 2); cv2.putText(t, f"{r['id']} {100 * r['confidence']:.0f}", (2, max(12, min(side - 4, y - 3))), 0, .4, c, 1, cv2.LINE_AA)
    return t


def text(im, s, xy, size=.8, c=WHITE, w=2): cv2.putText(im, s, xy, cv2.FONT_HERSHEY_SIMPLEX, size, c, w, cv2.LINE_AA)


def grid(name, out):
    v = load(f'{RES}/{name}.json'); Q = {q['id']: q for q in subset()['sequences']}; D = {s['id']: s for s in v['sequences']}; pick = []
    for sp in ('tune', 'heldout_reused', 'heldout_clean'):                                       # the rule: first person and first object of every split
        pick += [next(q for q in subset()['sequences'] if q['split'] == sp and (q['class'] == 'person') == p) for p in (True, False)]
    if all(D[q['id']]['detect']['hit_m'] is not None for q in pick): pick.append(next(q for q in subset()['sequences'] if D[q['id']]['detect']['hit_m'] is None))
    S, L, N = 190, 270, 7; W = L + N * S; T = np.full((92, W, 3), 30, np.uint8); text(T, f'How far away does {name} find things?  green = found, red = not found', (14, 36), .95); text(T, 'Each tile: 4 pictures in a row, found = alarm on the right spot in at least 3. Far on the left, near on the right.', (14, 74), .68, GREY)
    rows = [T]; plain = dict(tune='used for tuning', heldout_reused='kept back, seen before', heldout_clean='kept back, clean'); what = dict(A_person='Person', C_tripod='Tripod', B_person_noradar='Person, no radar', F_barrier_rain='Barrier in rain', rg02_person='Real person', T1_beam='Beam, no radar')
    for q in pick:
        s = D[q['id']]['detect']; pk = pkg(q['package']); o = next(x for x in pk['objects'] if x['name'] == q['object']); sm = s['samples']; keep = {k for k, x in enumerate(sm) if x[0] in (s['miss_frame'], s['hit_frame'])}
        rest = [k for k in range(len(sm)) if k not in keep]; need = N - len(keep); keep |= {rest[int(round(x))] for x in np.linspace(0, len(rest) - 1, min(need, len(rest)))}; B = np.full((S + 8, W, 3), 30, np.uint8); a = np.full((S, L, 3), 46, np.uint8); f = pk['f'] / 4655.0
        text(a, what.get(q['id'], q['id']), (10, 34), .78); text(a, plain[q['split']], (10, 64), .58, GREY); hit_, miss = s['hit_m'], s['miss_m']
        good = [x[1] for x in sm if x[2]]
        if hit_ is None and good: text(a, 'LOST', (10, 112), 1.0, RED, 3); text(a, f'found at {max(good):.0f} - {min(good):.0f} m,', (10, 144), .58, GREY); text(a, 'then gone again', (10, 172), .58, GREY)
        elif hit_ is None: text(a, 'NEVER', (10, 112), 1.0, RED, 3); text(a, 'found', (10, 148), .8, RED)
        else: text(a, f'{hit_:.0f} - {miss:.0f} m' if miss is not None and round(hit_) != round(miss) else f'{hit_:.0f} m', (10, 112), 1.0, GREEN, 3); text(a, 'found from here on', (10, 144), .6, GREEN)
        if f != 1: text(a, f'our lens: {hit_ / f:.0f} m' if hit_ else 'other lens', (10, 174), .58, GREY)
        B[4:4 + S, :L] = a
        for j, k in enumerate(sorted(keep)):
            i, z, ok = sm[k]; n = i + CFG['burst'] - 1; foot = 'geometry' in pk or pk['name'][0] == 'T' and o['cls'] != 'beam'; t = crop(pk, n, z, o['h'], min(o['w'], 1.8), o['lat'], S - 6, foot, base=o['base']); c = GREEN if ok else RED
            cv2.rectangle(t, (0, 0), (S - 7, S - 7), c, 6); cv2.rectangle(t, (6, 6), (96, 34), c, -1); text(t, f'{z:.0f} m', (10, 29), .72, WHITE, 2); B[7:7 + S - 6, L + j * S + 3:L + j * S + 3 + S - 6] = t
        rows.append(B)
    from score import near_real
    best = []
    for g in v['segments']:                                                                       # the longest alarm at a switch with nothing there
        pk = pkg(g['package']); fa = {}
        for n, (rw, _) in enumerate(g['rows']):
            fr = pk['frames'][g['frames'][0] + n]
            for r in rw:
                if r['confidence'] >= CFG['alarm'] and near_real(pk, fr, r) == 'nothing' and at_switch(pk, fr['odo'] + r['range_m']): fa.setdefault(r['id'], []).append((g['frames'][0] + n, r))
        best += [(len(x), g['package'], x) for x in fa.values()]
    if best:
        n_, p, x = max(best, key=lambda b: b[0]); pk = pkg(p); x = [a for a in x if a[1]['range_m'] >= 30] or x      # nearer than that the spot is below the picture
        B = np.full((S + 8, W, 3), 30, np.uint8); a = np.full((S, L, 3), 46, np.uint8); text(a, 'False alarm', (10, 34), .78, AMBER); text(a, 'at a railway switch', (10, 64), .62); text(a, f'{.2 * n_:.0f} seconds', (10, 112), 1.0, AMBER, 3); text(a, 'a motor cover, no obstacle', (10, 146), .6, GREY); text(a, {'ride__rain': 'our ride, rain added', 'ride__night': 'our ride, made dark'}.get(p, 'our ride'), (10, 174), .58, GREY); B[4:4 + S, :L] = a
        for j, k in enumerate(np.round(np.linspace(0, len(x) - 1, N)).astype(int)):
            n, r = x[k]; t = crop(pk, n, max(8., r['range_m']), .6, 1.6, 0., S - 6, True); cv2.rectangle(t, (0, 0), (S - 7, S - 7), AMBER, 6); cv2.rectangle(t, (6, 6), (96, 34), AMBER, -1); text(t, f"{r['range_m']:.0f} m", (10, 29), .72, (0, 0, 0), 2); B[7:7 + S - 6, L + j * S + 3:L + j * S + 3 + S - 6] = t
        rows.append(B)
    G = np.clip((np.vstack(rows).astype(int) + 2) // 4 * 4, 0, 255).astype(np.uint8); cv2.imwrite(out, G, [cv2.IMWRITE_PNG_COMPRESSION, 9]); print(out, np.vstack(rows).shape, os.path.getsize(out) // 1024, 'kB', [q['id'] for q in pick])


def look(name, out, items):
    v = load(f'{RES}/{name}.json'); Q = {q['id']: q for q in subset()['sequences']}; T = []
    for it in items:
        it, _, words = it.partition('='); sid, n = it.split(':'); n = int(n); q = Q[sid]; pk = pkg(q['package']); o = next(x for x in pk['objects'] if x['name'] == q['object']); z = dist(pk, o, pk['frames'][n]); rw = v['dense'][q['package']][n][0]; rw = [r for r in rw if abs(row_error(o, z, r)) < WIDE(z) * 1.5]; foot = 'geometry' in pk or pk['name'][0] == 'T' and o['cls'] != 'beam'
        t = np.hstack([crop(pk, n, z, o['h'], min(o['w'], 1.8), o['lat'], 230, foot, rw, m, o['base']) for m in (False, True)]); b = np.full((40, 460, 3), 30, np.uint8); text(b, f"{sid} #{n} {z:.0f} m {px(o, z, pk['f']):.0f} px", (4, 16), .5, WHITE, 1); text(b, (words + ' ' if words else '') + ' '.join(f"{r['id']}@{r['range_m']:.0f}/{100 * r['confidence']:.0f}" for r in rw)[:60], (4, 34), .42, GREEN if hit(o, z, rw) else GREY, 1); T.append(np.vstack([b, t]))
    while len(T) % 4: T.append(np.zeros_like(T[0]))
    cv2.imwrite(out, np.vstack([np.hstack(T[i:i + 4]) for i in range(0, len(T), 4)]), [cv2.IMWRITE_JPEG_QUALITY, 85])


def pair(a, b, out, ids, title=''):
    """one row per sequence: the picture where A starts to find it, and where B does (step pictures for step 2)"""
    V = {n: {s['id']: s for s in load(f'{RES}/{n}.json')['sequences']} for n in (a, b)}; Q = {q['id']: q for q in subset()['sequences']}; R = []; S = 230
    for sid in ids:
        q = Q[sid]; pk = pkg(q['package']); o = next(x for x in pk['objects'] if x['name'] == q['object']); T = []
        for n in (a, b):
            d = V[n][sid][os.environ.get('PAIR_KEY', 'detect')]; i = d['hit_frame']; k = 4.655 / (pk['f'] / 1000)
            if i is None: t = np.full((S, S, 3), 40, np.uint8); text(t, f'{n}: never', (8, 30), .6, RED)
            else:
                i += CFG['burst'] - 1; z = dist(pk, o, pk['frames'][i]); foot = 'geometry' in pk
                t = crop(pk, i, z, o['h'], min(o['w'], 1.8), o['lat'], S, foot, base=o['base']); cv2.rectangle(t, (0, 0), (S - 1, 26), (30, 30, 30), -1); text(t, f"{n}: {'named' if os.environ.get('PAIR_KEY') == 'identify' else 'found'} from {z * k:.0f} m", (6, 19), .55, GREEN)
            T.append(t)
        lab = np.full((S, 200, 3), 46, np.uint8); text(lab, sid[:18], (6, 30), .55); text(lab, q['split'], (6, 58), .5, GREY); R.append(np.hstack([lab] + T))
    head = np.full((40, R[0].shape[1], 3), 30, np.uint8); text(head, title or f'{a} against {b}: where each starts to find it (our lens metres)', (8, 27), .6)
    cv2.imwrite(out, np.vstack([head] + R), [cv2.IMWRITE_PNG_COMPRESSION, 9]); print(out)


if __name__ == '__main__':
    if sys.argv[1] == 'pair': pair(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:])
    else: grid(*sys.argv[2:4]) if sys.argv[1] == 'grid' else look(sys.argv[2], sys.argv[3], sys.argv[4:])
