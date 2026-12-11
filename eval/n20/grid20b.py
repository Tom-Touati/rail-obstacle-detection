"""runs/night/n20b_grid.png: python grid20b.py <solution> <scenes dir> <ride pkg> <out csv dir> <crop cache> <n20 cache> <table.json> out.png
Rule: scenes A-J and the plain ride; per radar object the seconds at 200-700 m in which the alarm (confidence 0.3) differs between N9 and N20b; the five objects with the longest difference per row, picture from the middle of the longest stretch."""
import csv, json, os, sys
import cv2
import numpy as np
sol, scen, ride, cs, cc, nc, tab, out = sys.argv[1:]; sys.path.insert(0, sol)
import params as P, tiny20  # noqa: E402
from tracking import Ego  # noqa: E402
HK = P.F_PX * P.PERSON_H_M; W, T, NC = 1600, 150, 5; GREEN, RED, GREY, INK = (70, 150, 30), (40, 40, 205), (110, 110, 110), (30, 30, 30); E = []


def text(im, s, x, y, sc=.5, c=INK, b=1):
    cv2.putText(im, s, (int(x), int(y)), cv2.FONT_HERSHEY_SIMPLEX, sc, c, b, cv2.LINE_AA)


def stretch(m):
    best = (0, 0); k = 0
    while k < len(m):
        if m[k]:
            j = k
            while j < len(m) and m[j]:
                j += 1
            best = max(best, (j - k, (j + k) // 2)); k = j
        else:
            k += 1
    return best


for n, pk in [('scen' + s, f'{scen}/scen{s}') for s in 'ABCDEFGHIJ'] + [('ride', ride)]:
    ego = Ego(); ins = list(csv.DictReader(open(pk + '/ins.csv'))); fr = [(int(r['time_ms']), r['file']) for r in csv.DictReader(open(pk + '/frames.csv'))]; i = 0; odo = {}
    for t, _ in fr:
        while i < len(ins) and int(ins[i]['time_ms']) <= t:
            ego.add({k: (v if k == 'fix_quality' else float(v)) for k, v in ins[i].items()}); i += 1
        odo[t] = ego.odo_at(t) if ego.ready() else None
    L = json.load(open(pk + '/labels.json', encoding='utf-8'))['objects']; C = {}
    for v in ('v25', 'n9', 'n20'):
        f = f'{cs}/{v}__{n}.csv'; f = f if os.path.exists(f) else os.path.expanduser(f'~/v25/suite/runs/suite/{v}__{n}.csv'); C[v] = {(int(r['time_ms']), r['object_id']): (float(r['confidence']), float(r['range_m'])) for r in csv.DictReader(open(f))}
    c = np.load(f'{cc}/{n}.npz'); z = np.load(f'{nc}/{n}.npz'); ix = {(int(a), int(b)): j for j, (a, b) in enumerate(zip(c['time_ms'], c['track']))}; files = dict(fr)
    for tid in sorted({k[1] for k in ix}):
        ts = [t for t, _ in fr if (t, tid) in ix and odo[t] is not None]; g = {v: np.array([C[v].get((t, f'r{tid}'), (0, 0))[0] for t in ts]) for v in C}; s = np.median([C['n9'][(t, f'r{tid}')][1] + odo[t] for t in ts if (t, f'r{tid}') in C['n9']] or [0]); lab = min(L, key=lambda o: abs(o['s_label_m'] - s)); ok = abs(lab['s_label_m'] - s) < 20
        kind = 'person' if ok and lab['hazard'] and lab['class'] == 'person' else 'object' if ok and lab['hazard'] else 'false'; a, b = g['n9'] >= .3, g['n20'] >= .3; front = kind == 'person' and not any(o['hazard'] and o['class'] == 'person' and 0 < lab['s_label_m'] - o['s_label_m'] < 400 for o in L)
        for cat, m in (('lost', a & ~b), ('gained', ~a & b), ('both', a & b)):
            q, j = stretch(m)
            if m.sum():
                E.append(dict(pkg=n, tid=tid, kind=kind, name=(lab['name'] if ok else 'nothing'), cat=cat, sec=float(m.sum()) * .2, t=ts[j], conf={v: float(g[v][j]) for v in g}, i=ix[(ts[j], tid)], file=f'{pk}/{files[ts[j]]}', Z=float(c['z_cam'][ix[(ts[j], tid)]]), u=float(c['foot_u'][ix[(ts[j], tid)]]), v=float(c['foot_v'][ix[(ts[j], tid)]]), s25=float(c['score'][ix[(ts[j], tid)]]), z=float(z['z'][ix[(ts[j], tid)]]), front=front))
json.dump(E, open(out + '.json', 'w'), indent=0)


def cell(e):
    w = W // NC; im = np.full((T + 12, w, 3), 255, np.uint8); hp = HK / e['Z']; a = T / (3.5 * hp); im[6:6 + T, 5:5 + T] = cv2.warpAffine(cv2.imread(e['file']), np.float64([[a, 0, T / 2 - a * e['u']], [0, a, T * .7 - a * e['v']]]), (T, T), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); x = T + 12; cv2.drawMarker(im, (5 + T // 2, 6 + int(T * .7)), (0, 255, 255), cv2.MARKER_CROSS, 9, 1)
    text(im, f"{e['pkg'].replace('scen', 'scene ')}, {e['Z']:.0f} m", x, 22, .46); text(im, e['name'][:20], x, 40, .42, GREY); text(im, f"{e['sec']:.0f} s", x, 58, .46)
    for k, (lab, key) in enumerate((('v25', 'v25'), ('N9', 'n9'), ('N20b', 'n20'))):
        on = e['conf'][key] >= .3; good = on == (e['kind'] != 'false'); text(im, f"{lab} {100 * e['conf'][key]:.0f} % {'alarm' if on else 'quiet'}", x, 84 + 24 * k, .46, GREEN if good else RED, 2)
    return im


def band(s, sub=''):
    im = np.full((34 + (22 if sub else 0), W, 3), 245, np.uint8); text(im, s, 10, 24, .64, INK, 2); text(im, sub, 10, 46, .46, GREY) if sub else None; return im


J = json.load(open(tab, encoding='utf-8')); B = [band(J['title'], J['sub'])]
for l in J['lines']:
    im = np.full((27, W, 3), 255, np.uint8); [text(im, s, x, 19, .5, INK, 2 if l is J['lines'][0] else 1) for s, x in zip(l, (10, 330, 560, 800, 1180, 1400))]; B.append(im)
for nm, kind, cat in (('Persons: alarm lost by N20b (200-700 m)', 'person', 'lost'), ('Persons: alarm gained by N20b', 'person', 'gained'), ('Nothing dangerous there: false alarm gone with N20b', 'false', 'lost'), ('Nothing dangerous there: false alarm that stays', 'false', 'both'), ('Nothing dangerous there: new false alarm', 'false', 'gained')):
    q = sorted([e for e in E if e['kind'] == kind and e['cat'] == cat], key=lambda e: -e['sec']); B.append(band(f"{nm}: {sum(e['sec'] for e in q):.0f} s on {len(q)} objects, the longest {min(NC, len(q))} shown")); r = [cell(e) for e in q[:NC]]; r += [np.full((T + 12, W // NC, 3), 255, np.uint8)] * (NC - len(r)); B.append(np.hstack(r))
im = np.vstack(B); cv2.imwrite(out, im, [cv2.IMWRITE_PNG_COMPRESSION, 9]); print(im.shape, os.path.getsize(out))
f = lambda **k: round(sum(e['sec'] for e in E if all(e[a] == b for a, b in k.items()))); print({(k, c, fr): f(kind=k, cat=c, front=fr) for k in ('person', 'false', 'object') for c in ('lost', 'gained', 'both') for fr in (True, False)})
