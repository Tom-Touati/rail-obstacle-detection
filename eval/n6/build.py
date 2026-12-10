"""N6/N7 sample set (eval/out/n6n7_plan.md). CPU, one core, no network score is read here.
    python eval/n6/build.py --ride D --seg D --osdar D --rg D --far far_set.pkl --out n6_set.pkl
Sample: dict(group, split, kind, src, name, place, Z, frames=[160 x 160 patch, ...newest first], M=[patch px -> crop px of the newest frame, foot at (48, 70)], ring=(median, p5-p95 range) of the surroundings).
groups: far = the v25 FAR set, fresh = new clear places, dark = persons in front of dark vegetation, real = every visible upright OSDaR23 person at 300 / 450 / 600 / 750 m, ride = the ride's two persons (report only)."""
import argparse, collections, csv, json, math, os, pickle, re, sys
import cv2
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import v25_far_set as FS  # noqa: E402
from v25_far_set import P, FOOT, HK, shift, ap_, patch, degrade  # noqa: E402
from camera import FrameView  # noqa: E402
FS.NF = 3                                                              # a decision frame and the two before it (what v25 stacks)
BINS = [(250, 350), (350, 450), (450, 600), (600, 800)]; R_MAX = 8.0
OS_SPLIT = {'3': 'dev', '14': 'dev', '16': 'dev', '7': 'dev', '18': 'dev', '1': 'check', '9': 'check', '13': 'check', '15': 'check', '19': 'check', '20': 'check'}
YARD = list(range(6, 17)) + list(range(38, 43)) + [49, 50, 51, 52, 56, 58, 59]      # RailGoerl24 clips by location (the N2 list): yard = DEV, everything else = CHECK
RG_ROW, RG_HP = [200, 237, 262, 300, 362, 412, 512, 562, 612], [12, 36, 55, 95, 152, 180, 243, 279, 310]
VEG, PERSON = [25, 30], 19; VEG_MIN, GREY_MAX, PER_CLIP = .5, 90, 6                # Mapillary ids Mountain, Vegetation


class Ride(FS.Ride):
    """the v25 ride geometry, computed only for the frames that are asked for"""
    def __init__(self, ride, seg):
        self.d, self.seg = ride, seg; ins = list(csv.DictReader(open(os.path.join(ride, 'ins.csv')))); fr = list(csv.DictReader(open(os.path.join(ride, 'frames.csv')))); ego = FS.Ego(); ii = 0; yt, yw = [], []; self.st = []
        for fi, f in enumerate(fr):
            t = int(f['time_ms'])
            while ii < len(ins) and int(ins[ii]['time_ms']) <= t:
                ego.add({k: (v if k == 'fix_quality' else float(v)) for k, v in ins[ii].items()}); yt.append(int(ins[ii]['time_ms'])); yw.append(float(ins[ii]['heading_deg'])); ii += 1
            te = t - P.FRAME_LATENCY_MS
            self.st.append(dict(odo=ego.odo_at(te), v=ego.speed(), vh=P.V_H + P.PITCH_ROW_A + P.PITCH_ROW_B * ego.pitch_at(te), yaw=float(np.interp(te, yt, np.unwrap(np.radians(yw)))), stem=f"{int(f.get('index', fi)):04d}_{t}"))
        self.mem = {}; self.cache = {}
        outer = self
        class Lazy:
            def __init__(s, k): s.k = k
            def __getitem__(s, i):
                if i not in outer.mem:
                    outer.mem[i] = FS.ride_frame((outer.d, outer.seg, outer.st, i))
                return outer.mem[i][s.k]
        self.view, self.rot = Lazy(0), Lazy(1)


def need(Z):
    """the image region (left, right, up, down of the foot, px) that a score at range Z looks at, plus 3 px"""
    hp = HK / Z; tv, tu = FrameView.row_tol(Z), P.CORRIDOR_HALF_M * P.F_PX / Z
    return tu + .175 * hp + 3, tv + .9 * hp + 3, tv + 3


def ring(pt, M, hp):
    g = cv2.cvtColor(pt, cv2.COLOR_BGR2GRAY); x, y = ap_(np.linalg.inv(M), FOOT); x0, x1, y0, y1 = [int(round(v)) for v in (x - 1.2 * hp, x + 1.2 * hp, y - 1.15 * hp, y)]
    m = np.zeros(g.shape, bool); m[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True; m[max(0, y0 + int(.15 * hp)):max(0, y1), max(0, int(round(x - .25 * hp))):int(round(x + .25 * hp)) + 1] = False; v = g[m]
    return (float(np.median(v)), float(np.percentile(v, 95) - np.percentile(v, 5))) if v.size else (255.0, 255.0)


def shrunk(img, foot, hp_full, hp, rng, err=True):
    """one frame, whole image shrunk so that 1.7 m = hp px, v25 blur / noise / JPEG and placement error"""
    r = hp_full / hp; W, H = int(round(1280 / r)), int(round(720 / r)); rx, ry = 1280 / W, 720 / H; jit = rng.uniform(-.5, .5, 2)
    low = cv2.resize(cv2.warpAffine(img, np.float64([[1, 0, jit[0] * rx], [0, 1, jit[1] * ry]]), (1280, 720), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), (W, H), interpolation=cv2.INTER_AREA)
    low = degrade(low, rng); e = np.array([rng.normal(0, FS.PLACE_SD[0]), rng.normal(0, FS.PLACE_SD[1])]) if err else np.zeros(2); f = np.array([(foot[0] + .5) / rx - .5 + jit[0], (foot[1] + .5) / ry - .5 + jit[1]]) - e
    pt, B = patch(low, f); return dict(frames=[pt], M=[shift(*(FOOT - f)) @ B], shrink=round(r, 2), true=(FOOT + e).tolist())


def dark_persons(a, T, clip, rd, rng, logu):
    """persons in front of dark vegetation: surroundings at native size >= VEG_MIN vegetation, median grey <= GREY_MAX; at most PER_CLIP per clip"""
    S = []
    for split in ('dev', 'check'):                                     # by clip, even / odd: nearly all such persons stand at one location
        Ts = [f for f in T if clip(f) % 2 == (split == 'check')]
        C = []
        for k in rng.permutation(len(Ts)):
            f = Ts[k]
            if any(t in f['tags'] for t in ('lying', 'crouching', 'costume')):
                continue
            for b in f['boxes']:
                x0, y0, x1, y1 = b['box']; h = y1 - y0; w_ = x1 - x0
                if b['cls'] != 'person' or b['truncated'] or not 14 <= h <= 110 or not 1.8 < h / max(w_, 1) < 4.5 or x0 < 30 or x1 > 1250:
                    continue
                if any(o is not b and o['box'][0] < x1 + 2.2 * h and o['box'][2] > x0 - 2.2 * h and o['box'][1] < y1 + h and o['box'][3] > y0 - h for o in f['boxes']):
                    continue
                C.append((f, b, h))
        used = collections.Counter(); got = []
        for f, b, h in C:
            c = clip(f)
            if used[c] >= PER_CLIP:
                continue
            x0, y0, x1, y1 = b['box']; lab = np.array(Image.open(os.path.join(a.rg, 'seg', 'labels', f['stem'] + '.png'))); im = rd(f); g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
            Y0, Y1, X0, X1 = int(max(0, y0 - .2 * h)), int(y0 + .75 * h), int(max(0, (x0 + x1) / 2 - h)), int((x0 + x1) / 2 + h); m = np.zeros(g.shape, bool); m[Y0:Y1, X0:X1] = True; m[int(y0) - 1:Y1, int(x0) - 1:int(x1) + 2] = False
            pm = lab[int(y0):int(y1) + 1, int(x0):int(x1) + 1] == PERSON; rw = np.where(pm.any(1))[0]
            if pm.mean() < .35 or rw[-1] - rw[0] < .85 * h - 1:       # visible from head to foot at native size (the same test v25 used for its cut-outs)
                continue
            if np.isin(lab[m], VEG).mean() >= VEG_MIN and np.median(g[m]) <= GREY_MAX:
                got.append((f, b, h)); used[c] += 1
        print('dark persons', split, 'candidates', len(C), 'kept', len(got), dict(used), flush=True)
        for k, (f, b, h) in enumerate(got):
            for lo, hi in ((450, 800), (250, 450)):
                Z = logu(lo, hi); hp = HK / Z
                if 1.05 <= h / hp <= R_MAX:
                    x0, y0, x1, y1 = b['box']; w = shrunk(rd(f), ((x0 + x1) / 2, y1), h, hp, rng); S.append(dict(group='dark', split=split, kind='person', src='rg', name=f"{f['stem']}/{x0:.0f}", place=f'rg{clip(f):02d}', Z=Z, **w))
    return S


def finish(S, a):
    for s in S:
        s['ring'] = ring(s['frames'][0], s['M'][0], HK / s['Z'])
    pickle.dump(S, open(a.out, 'wb')); print(len(S), collections.Counter((s['group'], s['split'], s['kind'], s['src']) for s in S))


def main():
    ap = argparse.ArgumentParser()
    for k in ('ride', 'seg', 'osdar', 'rg', 'far', 'out'):
        ap.add_argument('--' + k, required=True)
    ap.add_argument('--n', type=int, default=1000); ap.add_argument('--only-dark', action='store_true', help='replace the dark group of an existing set'); a = ap.parse_args(); cv2.setNumThreads(1); rng = np.random.RandomState(67); S = []
    logu = lambda lo, hi: math.exp(rng.uniform(math.log(lo), math.log(hi)))
    T = json.load(open(os.path.join(a.rg, 'truth.json'), encoding='utf-8')); clip = lambda f: int(f['stem'][:2]); spl = lambda f: 'dev' if clip(f) in YARD else 'check'; rd = lambda f: cv2.imread(os.path.join(a.rg, 'frames', f['stem'] + '.jpg'))
    if a.only_dark:
        S = [s for s in pickle.load(open(a.out, 'rb')) if s['group'] != 'dark'] + dark_persons(a, T, clip, rd, rng, logu); return finish(S, a)
    for w in pickle.load(open(a.far, 'rb')):
        if w['split'] != 'report':
            S.append(dict(group='far', split=w['split'], kind=w['kind'], src=w['src'], name=w['name'], place=w['name'].split('@')[0].split('/')[0], Z=w['Z'], frames=w['frames'][:3], M=w['M']['klt'][:3], true=np.array(w.get('true', FOOT)).tolist()))
    print('far', len(S), flush=True)
    # ---------- ride ----------
    R = Ride(a.ride, a.seg); labs = {o['name']: o for o in json.load(open(os.path.join(os.path.dirname(HERE), 'labels', 'objects.json'), encoding='utf-8'))['objects']}
    mv = [i for i in range(4, len(R.st)) if R.st[i]['v'] >= 1]; mid = .5 * (R.st[mv[0]]['odo'] + R.st[mv[-1]]['odo']); nq = a.n // 2
    def touches(i, foot, Z):
        l, u, d = need(Z)
        for o in labs.values():                                         # every labelled person, tripod and switch at ANY distance ahead
            D = o['s_label_m'] - R.st[i]['odo']
            if D > 5:
                f = R.foot(i, D); h = HK / D; hw = (2.5 if 'turnout' in o['name'] else 0.8) * P.F_PX / D + 5
                if abs(f[0] - foot[0]) < hw + l and foot[1] - u < f[1] + d + 8 and foot[1] + d > f[1] - 1.5 * h - 8:
                    return True
        return False
    for split in ('dev', 'check'):
        fr = [i for i in mv if (R.st[i]['odo'] < mid) == (split == 'dev')]; n = 0; tries = 0; rej = 0
        while n < nq:
            tries += 1; b = n % 4; i = fr[rng.randint(len(fr))]; Z = logu(*BINS[b]); sg = 1 if rng.randint(2) else -1; off = sg * (55 + 1.14 * HK / Z + rng.uniform(0, 160)); foot = R.foot(i, Z) + [off, 0]
            if not (50 < foot[0] < 1230) or touches(i, foot, Z):
                rej += 1; continue
            w = R.window(i, Z, off=off)
            if w is None:
                continue
            S.append(dict(group='fresh', split=split, kind='clear', src='ride', name=f'ride@{i}{off:+.0f}', place='ride_' + split, Z=Z, frames=w['frames'], M=w['M']['klt'])); n += 1
        print('ride', split, n, 'frames', len(fr), 'rejected', rej, 'odo', R.st[fr[0]]['odo'], R.st[fr[-1]]['odo'], flush=True)
    for nm in ('person_near', 'person_far'):
        s = labs[nm]['s_label_m']; last = 1e9
        for i in mv:
            D = s - R.st[i]['odo']
            if 295 <= D <= 905 and last - D >= 8:
                last = D; w = R.window(i, D)
                if w:
                    S.append(dict(group='ride', split='report', kind='person', src='ride', name=f'{nm}@{i}', place=nm, Z=D, frames=w['frames'], M=w['M']['klt']))
    R.cache.clear(); R.mem.clear()
    # ---------- OSDaR23 ----------
    err = {}
    for r in json.load(open(os.path.join(os.path.dirname(HERE), 'out', 'v25_align_error.json')))['rows']:
        if not r['fail'] and r.get('e_chain') is not None:
            err.setdefault(r['win'], {})[r['age']] = r
    err = [w for w in err.values() if all(k in w for k in range(1, 9))]
    seqs = {s: FS.Osdar(a.osdar, s) for s in sorted(os.listdir(a.osdar)) if os.path.isdir(os.path.join(a.osdar, s)) and s.split('_')[0] in OS_SPLIT}
    for split in ('dev', 'check'):
        names = [s for s in seqs if OS_SPLIT[s.split('_')[0]] == split and seqs[s].t['frames'][9]['ego_centre']]; n = tries = 0
        while n < nq // 2 and tries < 20000:
            tries += 1; s = names[n % len(names)]; Q = seqs[s]; fr = rng.randint(4, 10); F = Q.t['frames'][fr]; ec = F['ego_centre']
            if not ec:
                continue
            ec = np.array(ec); X = rng.uniform(55, 190); k = np.polyfit(ec[-8:, 0], ec[-8:, 1], 1); Y = float(np.interp(X, ec[:, 0], ec[:, 1])) if X <= ec[-1, 0] else float(np.polyval(k, X)); Y += 0.0 if rng.randint(3) == 0 else rng.uniform(-12, 12)
            f = Q.t['f_px']; foot = (P.U_VP - f * Y / X, P.V_H + f * Q.t['cam_h_m'] / X); h = HK / X; Z = logu(*BINS[n % 4]); hp = HK / Z; r = h / hp
            if r < 1.05 or r > R_MAX or not 20 < foot[0] < 1260 or foot[1] > 700:
                continue
            l, u, d = [x * r for x in need(Z)]
            if any(b['type'] in FS.BAD and b['box'][0] < foot[0] + l and b['box'][2] > foot[0] - l and b['box'][1] < foot[1] + d and b['box'][3] > foot[1] - u for b in F['boxes2d']):
                continue
            w = Q.window(fr, foot, h, hp, rng, err)
            if w is None:
                continue
            S.append(dict(group='fresh', split=split, kind='clear', src='osdar', name=f'{s}/{fr}/X{X:.0f}Y{Y:+.0f}', place=s, Z=Z, frames=w['frames'], M=w['M']['klt'])); n += 1
        print('osdar', split, n, flush=True)
        for s in [x for x in seqs if OS_SPLIT[x.split('_')[0]] == split]:
            best = {}
            for fr in range(3, 10):
                for b in seqs[s].t['frames'][fr]['boxes2d']:
                    x0, y0, x1, y1 = b['box']
                    if b['type'] == 'person' and b['pose'] == 'upright' and b['occlusion'] == '0-25 %' and not b['clipped']:
                        best[b['id']] = (fr, ((x0 + x1) / 2, y1), y1 - y0)
            for pid, (fr, foot, h) in best.items():
                for Z in (300, 450, 600, 750):
                    if 1.05 <= h * Z / HK <= 14:
                        w = seqs[s].window(fr, foot, h, HK / Z, rng, err)
                        if w:
                            S.append(dict(group='real', split=split, kind='person', src='osdar', name=f'{s}/{pid}', place=s, Z=float(Z), frames=w['frames'], M=w['M']['klt'], true=w['true'].tolist()))
    del seqs
    # ---------- RailGoerl24 ----------
    for split in ('dev', 'check'):
        Ts = [f for f in T if spl(f) == split]; cl = sorted({clip(f) for f in Ts}); by = {c: [f for f in Ts if clip(f) == c] for c in cl}; n = 0
        while n < a.n - nq - nq // 2:
            c = cl[rng.randint(len(cl))]; f = by[c][rng.randint(len(by[c]))]; v = rng.uniform(215, 470); u0 = rng.uniform(60, 1220); h = float(np.interp(v, RG_ROW, RG_HP)); Z = logu(*BINS[n % 4]); hp = HK / Z; r = h / hp
            if r < 1.05 or r > R_MAX:
                continue
            l, u, d = [x * r for x in need(Z)]
            if any(b['box'][0] < u0 + l and b['box'][2] > u0 - l and b['box'][1] < v + d and b['box'][3] > v - u for b in f['boxes']):
                continue
            S.append(dict(group='fresh', split=split, kind='clear', src='rg', name=f"{f['stem']}/{u0:.0f},{v:.0f}", place=f'rg{c:02d}', Z=Z, **shrunk(rd(f), (u0, v), h, hp, rng))); n += 1
        print('rg clear', split, n, flush=True)
    S += dark_persons(a, T, clip, rd, rng, logu)
    finish(S, a)


if __name__ == '__main__':
    main()
