"""N20 DEV and CHECK sets in N6's sample format (160 px patches + matrices, so v25's crop, N2's DINOv2 squares and the new network read the same pixels). CPU.
    python eval_build.py --rg D --osdar D --ride D --seg D --split dev|check|ride --out DIR
groups: real (unpasted persons), clear (nobody in the search region), object (N2's hand-labelled real objects), ontrack (pasted objects and empty pastes ON the track), ridetrack (report: clear places on the ride's own track)."""
import argparse, collections, json, math, os, pickle
import cv2
import numpy as np
from PIL import Image
import common as C
from common import HK
import build as B
import v25_far_set as FS
import labels_n2 as L
import render as R
import rail_build as RB
FS.NF = 3
PERSON_LAB = (19, 20, 21, 22)


def main():
    ap = argparse.ArgumentParser()
    for k in ('rg', 'osdar', 'ride', 'seg', 'split', 'out'):
        ap.add_argument('--' + k, required=True)
    ap.add_argument('--cuts'); a = ap.parse_args(); cv2.setNumThreads(1); sp = a.split; rng = np.random.RandomState(dict(dev=201, check=202, ride=203)[sp]); S = []; n_ = dict(dev=(500, 300, 900), check=(1000, 1000, 1000), ride=(0, 0, 0))[sp]
    logu = lambda lo, hi: math.exp(rng.uniform(math.log(lo), math.log(hi)))
    def add(w, **k):
        if w is not None:
            s = dict(k, split=sp, frames=w['frames'], M=w['M'] if isinstance(w['M'], list) else w['M']['klt']); s['ring'] = B.ring(s['frames'][0], s['M'][0], HK / s['Z']); S.append(s)
    # ---------- ride ----------
    if sp in ('check', 'dev', 'ride'):
        ride = B.Ride(a.ride, a.seg); labs = json.load(open(os.path.join(os.path.dirname(C.HERE), 'labels', 'objects.json'), encoding='utf-8'))['objects']
        def touches(i, foot, Z):                                           # N6's rule, with the whole view of the network instead of v25's gate only
            hp = HK / Z; gl = 1.6 * 4655 / Z; l, u, d = gl + 1.75 * hp + 3, 11 + 2.45 * hp + 3, 11 + 1.1 * hp + 3
            for o in labs:
                D = o['s_label_m'] - ride.st[i]['odo']
                if D > 5:
                    f = ride.foot(i, D); h = HK / D; hw = (2.5 if 'turnout' in o['name'] else .8) * 4655 / D + 5
                    if abs(f[0] - foot[0]) < hw + l and foot[1] - u < f[1] + 8 and foot[1] + d > f[1] - 1.5 * h - 8:
                        return True
            return False
        if sp == 'ride':
            for i in range(4, len(ride.st), 6):
                for Z in (300, 350, 400, 450, 500, 550, 600, 650, 700, 750, 800):
                    if ride.st[i]['v'] >= 1 and ride.st[i]['odo'] + Z < 1500:    # the far figures are in every such view: their projected bodies (crop px: x, foot row, height, width) are blanked when the score is read
                        p0 = ride.foot(i, Z); bod = [(ride.foot(i, o['s_label_m'] - ride.st[i]['odo']) - p0 + [48, 70], HK / (o['s_label_m'] - ride.st[i]['odo']), (2.5 if 'turnout' in o['name'] else .8)) for o in labs if o['s_label_m'] - ride.st[i]['odo'] > 5]
                        add(ride.window(i, Z), group='ridetrack', kind='clear', src='ride', name=f'ride@{i}', place='ride_track', where='track', Z=float(Z), bodies=[(float(q[0]), float(q[1]), h, w * h / 1.7) for q, h, w in bod])
        else:
            f0, f1, s0, s1 = C.RIDE[sp]; n = tries = 0; fr = [i for i in range(max(4, f0), f1) if ride.st[i]['v'] >= 1]
            while n < n_[2] and tries < 200000:
                tries += 1; i = fr[rng.randint(len(fr))]; Z = logu(450, 800) if n % 6 else logu(250, 450)
                if not s0 <= ride.st[i]['odo'] + Z <= s1 and not (sp == 'check' and Z < 450 and ride.st[i]['odo'] + Z > 1000):
                    continue
                off = (1 if rng.randint(2) else -1) * (55 + 1.14 * HK / Z + rng.uniform(0, 330)); foot = ride.foot(i, Z) + [off, 0]
                if not 50 < foot[0] < 1230 or touches(i, foot, Z):
                    continue
                w = ride.window(i, Z, off=off)
                if w is not None:
                    add(w, group='clear', kind='clear', src='ride', name=f'ride@{i}{off:+.0f}', place='ride', where='beside', Z=Z); n += 1
            print('ride', n, 'tries', tries, flush=True)
        ride.cache.clear(); ride.mem.clear()
    if sp == 'ride':
        pickle.dump(S, open(os.path.join(a.out, 'ride.pkl'), 'wb')); print(len(S)); return
    # ---------- OSDaR23 ----------
    err = {}
    for r in json.load(open(os.path.join(os.path.dirname(C.HERE), 'out', 'v25_align_error.json')))['rows']:
        if not r['fail'] and r.get('e_chain') is not None:
            err.setdefault(r['win'], {})[r['age']] = r
    err = [w for w in err.values() if all(k in w for k in range(1, 9))]; seqs = [s for s in sorted(os.listdir(a.osdar)) if C.SPLIT_O.get(s.split('_')[0]) == sp and os.path.exists(os.path.join(a.osdar, s, 'truth.json'))]
    for s in seqs:
        Q = FS.Osdar(a.osdar, s); best = {}; fr = Q.t['frames']
        for k in range(3, len(fr)):
            for b in fr[k]['boxes2d']:
                x0, y0, x1, y1 = b['box']
                if b['type'] == 'person' and b['pose'] == 'upright' and b['occlusion'] == '0-25 %' and not b['clipped']:
                    best[b['id']] = (k, ((x0 + x1) / 2, y1), y1 - y0)
        for pid, (k, foot, h) in best.items():
            for Z in (300, 450, 525, 600, 675, 750):
                if 1.05 <= h * Z / HK <= 14:
                    add(Q.window(k, foot, h, HK / Z, rng, err), group='real', kind='person', src='osdar', name=f'{s}/{pid}', place='o' + s.split('_')[0], where='', Z=float(Z))
        if any(f['ego_centre'] for f in fr):
            n = tries = 0; want = n_[1] // sum(1 for q in seqs)
            while n < want and tries < 6000:
                tries += 1; k = rng.randint(3, len(fr)); F = fr[k]; ec = F['ego_centre']
                if not ec:
                    continue
                ec = np.array(ec); X = logu(42, 190); kk = np.polyfit(ec[-8:, 0], ec[-8:, 1], 1); Y = float(np.interp(X, ec[:, 0], ec[:, 1])) if X <= ec[-1, 0] else float(np.polyval(kk, X)); on = (n if tries % 40 else n + 1) % 2 == 0 if tries < 1500 or n else bool(rng.randint(2)); Y += 0 if on else rng.uniform(-12, 12)
                foot = (670.3 - 4655 * Y / X, 355.3 + 4655 * Q.t['cam_h_m'] / X); h = HK / X; Z = logu(450, 800) if n % 6 else logu(250, 450); hp = HK / Z; r = h / hp
                if r < 1.05 or r > 14 or not 20 < foot[0] < 1260 or foot[1] > 700:
                    continue
                l, u, d = [v * r for v in B.need(Z)]
                if any(b['type'] in ('person', 'crowd') and b['box'][0] < foot[0] + l and b['box'][2] > foot[0] - l and b['box'][1] < foot[1] + d and b['box'][3] > foot[1] - u for b in F['boxes2d']):
                    continue
                add(Q.window(k, foot, h, hp, rng, err), group='clear', kind='clear', src='osdar', name=f'{s}/{k}/X{X:.0f}Y{Y:+.0f}', place='o' + s.split('_')[0], where='track' if on else 'beside', Z=Z); n += 1
            print(s, 'persons', len(best), 'clear', n, flush=True)
        for r in L.OSDAR.get(s, []):
            b = RB.full(r, L.OSDAR_TOP); img = Q.im[-1]
            if r[0] != 'vehicle':
                for lo, hi in ((250, 450), (450, 800), (450, 800)):
                    Z = logu(lo, hi); q = r[6] * Z / HK
                    if 1.05 <= q <= 14:
                        add(B.shrunk(img, ((b[0] + b[2]) / 2, b[3]), r[6], HK / Z, rng), group='object', kind=r[0], src='osdar', name=f'{s}/{r[1]}', place='o' + s.split('_')[0], where='', Z=Z)
        del Q
    # ---------- RailGoerl24 ----------
    T = json.load(open(os.path.join(a.rg, 'truth.json'), encoding='utf-8')); by = collections.defaultdict(list); rd = lambda f: cv2.imread(os.path.join(a.rg, 'frames', f['stem'] + '.jpg'))
    for f in T:
        if C.SPLIT_R[C.RGP[int(f['stem'][:2])]] == sp:
            by[int(f['stem'][:2])].append(f)
    for c, fs in by.items():
        P = [(f, b) for f in fs for b in f['boxes'] if C.rg_flag(b, f['tags']) == 1 and 18.5 <= b['box'][3] - b['box'][1] <= 220 and 5 < b['box'][0] and b['box'][2] < 1275 and b['box'][3] < 700]
        # half hidden behind another person: not a test of size
        P = [(f, b) for f, b in P if not any(o is not b and max(0, min(b['box'][2], o['box'][2]) - max(b['box'][0], o['box'][0])) * max(0, min(b['box'][3], o['box'][3]) - max(b['box'][1], o['box'][1])) > .3 * (b['box'][2] - b['box'][0]) * (b['box'][3] - b['box'][1]) for o in f['boxes'])]
        for j, i in enumerate(rng.permutation(len(P))[:12]):
            f, b = P[i]; x0, y0, x1, y1 = b['box']; h = y1 - y0; im = rd(f); Zmin = max(450, 1.05 * HK / h)
            if Zmin < 790:
                Z = logu(Zmin, 800); add(B.shrunk(im, ((x0 + x1) / 2, y1), h, HK / Z, rng), group='real', kind='person', src='rg', name=f"{f['stem']}/{x0:.0f}", place=f'rg{c:02d}', where='', Z=Z)
            if j < 6 and h > 1.05 * HK / 440:
                Z = logu(max(250, 1.05 * HK / h), 450); add(B.shrunk(im, ((x0 + x1) / 2, y1), h, HK / Z, rng), group='real', kind='person', src='rg', name=f"{f['stem']}/{x0:.0f}", place=f'rg{c:02d}', where='', Z=Z)
    cl = sorted(by); n = tries = 0; flagged = []
    while n < n_[0] and tries < 100000:
        tries += 1; on = n % 2 == 0; pool = [c for c in cl if c not in C.TILT and C.RGP[c] in C.CENTRE] if on else cl; c = pool[rng.randint(len(pool))]; f = by[c][rng.randint(len(by[c]))]; v = rng.uniform(240, 430) if on else rng.uniform(215, 470); h = C.rg_hp(v); u0 = C.CENTRE.get(C.RGP[c], 640) + rng.uniform(-.3, .3) * h if on else rng.uniform(60, 1220); Z = logu(450, 800) if n % 6 else logu(250, 450); hp = HK / Z; r = h / hp
        if r < 1.05 or r > 14:
            continue
        l, u, d = [x * r for x in B.need(Z)]; bx = (u0 - l, v - u, u0 + l, v + d)
        if any(b['box'][0] < bx[2] and b['box'][2] > bx[0] and b['box'][1] < bx[3] and b['box'][3] > bx[1] for b in f['boxes']):
            continue
        lab = np.array(Image.open(os.path.join(a.rg, 'seg', 'labels', f['stem'] + '.png'))); pp = np.isin(lab[int(max(0, bx[1])):int(bx[3]) + 1, int(max(0, bx[0])):int(bx[2]) + 1], PERSON_LAB).sum(); im = rd(f)
        if pp > 12:                                                         # the full-size picture may hold an unlabelled person here: looked at by eye before any score
            x0, y0, x1, y1 = [int(q) for q in (max(0, bx[0]), max(0, bx[1]), min(1280, bx[2]), min(720, bx[3]))]; flagged.append((len(S), cv2.resize(im[y0:y1, x0:x1], (160, 160), interpolation=cv2.INTER_AREA)))
        add(B.shrunk(im, (u0, v), h, hp, rng), group='clear', kind='clear', src='rg', name=f"{f['stem']}/{u0:.0f},{v:.0f}", place=f'rg{c:02d}', where='track' if on else 'beside', Z=Z, flag=int(pp > 12)); n += 1
    print('rg clear', n, 'flagged for the eye', len(flagged), flush=True); stems = {f['stem']: f for c in by for f in by[c]}; cuts = []
    for stem, recs in L.RG.items():
        if stem in stems:
            im = rd(stems[stem])
            for r in recs:
                b = RB.full(r, L.RG_TOP); h = C.rg_hp(b[3])
                if r[0] == 'vehicle' or any(q['box'][0] < b[2] + h and q['box'][2] > b[0] - h and q['box'][3] > b[3] - 1.2 * h and q['box'][1] < b[3] + .4 * h for q in stems[stem]['boxes']):
                    continue
                if b[3] - b[1] > 18 and not r[1].startswith(('gravel', 'sand', 'stones', 'crossing')):
                    k = RB.grabcut(im, b); cuts += [(r[1], k[:2], k[2] / h * 1.7)] if k else []
                for lo, hi in ((250, 450), (450, 800), (450, 800)):
                    Z = logu(lo, hi)
                    if 1.05 <= h * Z / HK <= 14:
                        add(B.shrunk(im, ((b[0] + b[2]) / 2, b[3]), h, HK / Z, rng), group='object', kind=r[0], src='rg', name=f'{stem}/{r[1]}', place=f'rg{int(stem[:2]):02d}', where='', Z=Z)
    # shortcut check: pasted real objects and empty pastes ON the track (cut-outs and hosts of this split only; COCO cut-outs of held-out pictures)
    ext = [(nm, c, None) for nm, i, c in pickle.load(open(a.cuts, 'rb'))['cuts'] if int(i) % 10 == 0 and nm != 'person' and c[1].shape[0] >= 40 and (int(i) // 10) % 2 == (sp == 'check')]; tr = [c for c in cl if c not in C.TILT and C.RGP[c] in C.CENTRE]
    for k in range(200):
        while True:
            c = tr[rng.randint(len(tr))]; f = by[c][rng.randint(len(by[c]))]; v = rng.uniform(262, 400); h = C.rg_hp(v); u0 = C.CENTRE[C.RGP[c]]; Z = logu(450, 800); r = h * Z / HK
            if 1.3 <= r <= 14 and not any(b['box'][0] < u0 + 1.5 * h and b['box'][2] > u0 - 1.5 * h and b['box'][1] < v + .5 * h and b['box'][3] > v - 1.2 * h for b in f['boxes']):
                break
        im = rd(f); q = dict(R.SETTINGS, s0=.3, sr=.1, match=.2, shadow=.15, feather=.2); import paste_real as PR; rr = np.random.default_rng(k)
        if k % 2:
            t = rd(by[cl[rng.randint(len(cl))]][0]); ct = R.blob(t[:200], rng); hh = rng.uniform(.4, 1.1) * h; nm = 'empty'
        else:
            pool = cuts if cuts and k % 4 == 0 else ext; nm, ct, hm = pool[rng.randint(len(pool))]; hh = (hm / 1.7 if hm else rng.uniform(.4, 1.2)) * h
        PR.paste_real(im, ct, u0, v, min(hh, 1.5 * h), q, rr); add(B.shrunk(im, (u0, v), h, HK / Z, rng), group='ontrack', kind='empty' if k % 2 else 'object', src='rg', name=f'{nm}@{f["stem"]}', place=f'rg{c:02d}', where='track', Z=Z)
    pickle.dump(S, open(os.path.join(a.out, sp + '.pkl'), 'wb')); print(len(S), sorted(collections.Counter((s['group'], s['src'], s['kind'], 'far' if s['Z'] >= 450 else 'near') for s in S).items()))
    if flagged:
        t = [cv2.putText(p.copy(), str(i), (2, 12), 0, .45, (0, 255, 255), 1) for i, p in flagged]; t += [t[0] * 0] * (-len(t) % 10); cv2.imwrite(os.path.join(a.out, f'flag_{sp}.png'), np.vstack([np.hstack(t[i:i + 10]) for i in range(0, len(t), 10)]))


if __name__ == '__main__':
    main()
