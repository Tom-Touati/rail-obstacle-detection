"""Night 2: what an all-objects version (variants/all30.py) says about every labelled thing of the ride, and how clean its rows are.
    HARNESS_SET=real HARNESS_DATA=dir X11_OUT=dir python night30.py NAME...            NAME = a stored ride run of explain11.py (X11_OUT/NAME.json)
    ... python night30.py picture OUT.jpg NAME [pictures=60,150,...]                    the rows drawn over ride pictures
    ... python night30.py x VARIANT [split=DEV]                                          the stored quickx.py rows of a variant: classes given to every thing
Per thing (the two workers, the tripod, the two switch echoes, the motor cover of switch 2; ranges from the labels in the ride package and
common.CFG): the track ids on it (within max(5 m, 3 %)), first row, the range from which its row is lastingly 'person' / at least 0.5 confident
(ride_person_metric.lasting), the confidence at fixed ranges, classes and sources by picture count; cleanliness: class changes, the largest
confidence step between two pictures, id changes, pictures with two rows on it; rows on nothing (events, seconds, ids).
The labels are hindsight labels of development data. Never reads evaluate.py."""
import collections, json, os, sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import *
import explain11 as X
import ride_person_metric as M

COVER = 1031.0
AT = (900, 800, 700, 600, 500, 400, 300, 200, 100, 50, 20)


def things(pk):
    T = [dict(name=o['name'], s=o['s'], cls=o['cls'], hazard=True) for o in pk['objects']]
    T += [dict(name=f'switch echo {s:.0f}', s=s, cls='infrastructure', hazard=False) for s in pk['switches']] + [dict(name='motor cover', s=COVER, cls='infrastructure', hazard=False)]
    return T


def ride(name):
    import ride_person_metric as M
    pk = package('ride')
    if name.endswith('.csv'): R = M.from_csv(name, pk)                                     # NAME may be an inject.py results.csv of the ride (or of a stressed copy of it), or the path of eval30's ride.json
    else: R = load(name if name.endswith('.json') else os.path.join(X.OUT, name + '.json'))['rows']; R = R['ride'] if isinstance(R, dict) else R
    F = pk['frames']; N = len(F); TH = things(pk)
    out = [f'## {name} (ride, {N} pictures)', '',
        '| thing | ids | first row m | >= 0.3: first / lastingly from m; pictures | >= 0.5: first / lastingly from m; pictures | lastingly person from m | confidence at ' + ' / '.join(map(str, AT)) + ' m | classes (pictures) | sources | class changes | largest conf step up / down | two rows on it |', '|---' * 12 + '|']
    used = set()
    for th in TH:
        z = [th['s'] - f['odo'] for f in F]; idx = [i for i in range(N) if z[i] > 0]; best = []; ids = collections.Counter(); cls = collections.Counter(); src = collections.Counter(); dup = 0
        for i in idx:
            rr = [r for r in R[i] if abs(r['range_m'] - z[i]) <= TOL(z[i])]; dup += len(rr) > 1
            for r in rr: used.add((i, r['id']))
            m = max(rr, key=lambda r: r['confidence']) if rr else None; best.append(m)
            if m: ids[m['id']] += 1; cls[m['class']] += 1; src[m['sources']] += 1
        zz = [z[i] for i in idx]; first = next((zz[k] for k, m in enumerate(best) if m), None)
        d5 = M.lasting([bool(m and m['confidence'] >= 0.5) for m in best], zz)[0]; d3 = M.lasting([bool(m and m['confidence'] >= 0.3) for m in best], zz)[0]
        f3 = next((zz[k] for k, m in enumerate(best) if m and m['confidence'] >= 0.3), None); f5 = next((zz[k] for k, m in enumerate(best) if m and m['confidence'] >= 0.5), None); n3 = sum(1 for m in best if m and m['confidence'] >= 0.3); n5 = sum(1 for m in best if m and m['confidence'] >= 0.5); dp = M.lasting([bool(m and m['class'] == 'person') for m in best], zz)[0]
        at = []
        for a in AT:
            k = next((k for k, q in enumerate(zz) if q <= a), None); m = best[k] if k is not None and zz[0] >= a else None; at.append('-' if m is None else f"{m['confidence']:.2f}")
        ch = sum(1 for a, b in zip(best, best[1:]) if a and b and a['class'] != b['class']); st = [b['confidence'] - a['confidence'] for a, b in zip(best, best[1:]) if a and b and a['id'] == b['id']]
        f = lambda x: 'never' if x is None else f'{x:.0f}'
        out.append(f"| {th['name']} | {', '.join(f'{k}: {v}' for k, v in ids.most_common())} | {f(first)} | {f(f3)} / {f(d3)}; {n3} | {f(f5)} / {f(d5)}; {n5} | {f(dp)} | {' / '.join(at)} | {dict(cls)} | {dict(src)} | {ch} | {max(st, default=0):+.2f} / {min(st, default=0):+.2f} | {dup} |")
    # rows on nothing: not within max(15 m, 10 %) of any labelled thing
    ev = collections.OrderedDict()
    for i in range(N):
        for r in R[i]:
            if (i, r['id']) in used: continue
            if any(abs(r['range_m'] - (th['s'] - F[i]['odo'])) <= WIDE(max(th['s'] - F[i]['odo'], 1.0)) for th in TH if th['s'] - F[i]['odo'] > -5): k = 'misplaced'
            else: k = 'nothing'
            e = ev.setdefault((r['id'], k), dict(n=0, first=i, cls=collections.Counter(), cmax=0.0, r0=r['range_m'])); e['n'] += 1; e['last'] = i; e['cls'][r['class']] += 1; e['cmax'] = max(e['cmax'], r['confidence']); e['r1'] = r['range_m']; e['place'] = r['range_m'] + F[i]['odo']
    out += ['', '| rows off every labelled thing: id | kind | pictures (s) | first-last picture | range m | place on the line m | classes | highest confidence |', '|---' * 8 + '|']
    for (i, k), e in ev.items(): out.append(f"| {i} | {k} | {e['n']} ({0.2 * e['n']:.1f}) | {e['first']}-{e['last']} | {e['r0']:.0f} -> {e['r1']:.0f} | {e['place']:.0f} | {dict(e['cls'])} | {e['cmax']:.2f} |")
    tot = lambda k, c: sum(1 for i in range(N) if any((i, r['id']) not in used and r['confidence'] >= c and not any(abs(r['range_m'] - (th['s'] - F[i]['odo'])) <= WIDE(max(th['s'] - F[i]['odo'], 1.0)) for th in TH if th['s'] - F[i]['odo'] > -5) for r in R[i]))
    out += ['', f"pictures with a row on nothing: any confidence {tot(0, 0.0)}, >= 0.3: {tot(0, 0.3)}, >= 0.5: {tot(0, 0.5)} of {N}; rows per picture: max {max(len(r) for r in R)}, mean {np.mean([len(r) for r in R]):.2f}; "
            f"ids in the run: {len({r['id'] for rows in R for r in rows})}"]
    return '\n'.join(out)


def picture(out, name, pics):
    import cv2
    pk = package('ride'); R = M.from_csv(name, pk) if name.endswith('.csv') else load(name if name.endswith('.json') else os.path.join(X.OUT, name + '.json'))['rows']; R = R['ride'] if isinstance(R, dict) else R; F = pk['frames']; cal = load(os.path.join(REPO, 'solution_v26', 'calibration.json'))
    vh, uvp, ff, fpx = cal['vanishing_point_px']['v'], cal['vanishing_point_px']['u'], cal['f_times_h_four_foot_ballast']['value'], cal['f_px']['value']; tiles = []
    col = {'person': (60, 60, 255), 'object': (0, 200, 255), 'infrastructure': (200, 160, 60)}; LOG = [json.loads(l) for l in open(os.environ['A30_LOG'], encoding='utf-8')] if os.environ.get('A30_LOG') else None
    for i in pics:
        im = cv2.imread(os.path.join(os.environ['PIC_FRAMES'], sorted(os.listdir(os.environ['PIC_FRAMES']))[i]) if os.environ.get('PIC_FRAMES') else F[i]['img']); rows = R[i];      # PIC_FRAMES: the frames folder of a stressed copy of the ride  far = max([r['range_m'] for r in rows], default=0) > 250
        x0, y0, k = (uvp - 160, vh - 60, 4.0) if far else (0, 0, 1.0)
        t = cv2.resize(im[int(y0):int(y0 + 720 / k), int(x0):int(x0 + 1280 / k)], (1280, 720), interpolation=cv2.INTER_CUBIC) if far else im.copy()
        for b in (LOG[i]['bod'] if LOG else []):                                             # the picture's bodies (all30's log): box, and the id of the track that took it
            x1, y1 = int((b[4] - b[6] / 2 - x0) * k), int((b[0] - b[3] - y0) * k); x2, y2 = int((b[4] + b[6] / 2 - x0) * k), int((b[0] - y0) * k); cc = (255, 0, 255) if b[2] else (255, 255, 0)
            cv2.rectangle(t, (x1, y1), (x2, y2), cc, 1); cv2.putText(t, f"{b[1]}{'' if b[7] is None else '>' + b[7]}", (x1, y1 - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.5, cc, 1, cv2.LINE_AA)
        for n, r in enumerate(sorted(rows, key=lambda r: r['range_m'])):
            v = vh + ff / max(r['range_m'], 1.0); u = uvp + fpx * float(r.get('lateral_m') or 0.0) / max(r['range_m'], 1.0); c = col.get(r['class'], (0, 255, 0)); X_, Y_ = int((u - x0) * k), int((v - y0) * k)
            if 0 <= Y_ < 720: cv2.line(t, (X_ - 60, Y_), (X_ + 60, Y_), c, 2); cv2.putText(t, r['id'], (X_ + 66, Y_ + 6), cv2.FONT_HERSHEY_SIMPLEX, 0.7, c, 2, cv2.LINE_AA)
            s = f"{r['id']} {r['class']} {r['range_m']:.0f} m  {r['confidence']:.2f}  {r['sources']}" + ('  [at switch]' if r.get('_ctx', {}).get('at_switch') else '')
            cv2.putText(t, s, (12, 64 + 30 * n), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 5, cv2.LINE_AA); cv2.putText(t, s, (12, 64 + 30 * n), cv2.FONT_HERSHEY_SIMPLEX, 0.8, c, 2, cv2.LINE_AA)
        h = f"{os.environ.get('PIC_TITLE', '')}  picture {i}  t {0.2 * i:.0f} s" + ('  (x4 zoom at the track end)' if far else ''); cv2.putText(t, h, (12, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 5, cv2.LINE_AA); cv2.putText(t, h, (12, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)
        tiles.append(cv2.resize(t, (800, 450), interpolation=cv2.INTER_AREA))
    while len(tiles) % 3: tiles.append(np.zeros_like(tiles[0]))
    cv2.imwrite(out, np.vstack([np.hstack(tiles[j:j + 3]) for j in range(0, len(tiles), 3)]), [cv2.IMWRITE_JPEG_QUALITY, 88]); print(out)


def ext(variant, split):
    """stored quickx rows of a variant (X11_OUT/x/<variant>/<package>.json): per thing the classes of the best row on it by picture count, rows named
    'infrastructure' on a thing or person (must be 0), camera-only and radar-backed rows on nothing"""
    import quickx as Q
    out = [f'## {variant}, external {split}', '', '| package | thing | pictures in view | with a row | classes of its row | infrastructure on it | first row m | sources |', '|---' * 8 + '|']; tot = collections.Counter()
    for pn in Q.packages(split):
        p = os.path.join(Q.XO, variant, pn + '.json')
        if not os.path.exists(p): continue
        pk = package(pn); R = load(p); F = pk['frames']; zt = lambda o, i: o['z'].get(str(i)); ech = pk.get('echoes', []); tot['min'] += len(F) * 0.2 / 60
        for o in pk['objects']:
            idx = [i for i in range(len(F)) if zt(o, i) is not None and zt(o, i) >= 20.0]; cls = collections.Counter(); src = collections.Counter(); first = None; n = 0
            for i in idx:
                z = zt(o, i); rr = [r for r in R[i] if abs(r['range_m'] - z) <= TOL(z)]
                if rr: m = max(rr, key=lambda r: r['confidence']); cls[m['class']] += 1; src[m['sources']] += 1; n += 1; first = z if first is None else first
            tot['infra_on_real'] += cls.get('infrastructure', 0)
            out.append(f"| {pn} | {o['cls']} | {len(idx)} | {n} | {dict(cls)} | {cls.get('infrastructure', 0)} | {'never' if first is None else f'{first:.0f}'} | {dict(src)} |")
        for i, rows in enumerate(R):
            zs = [zt(o, i) for o in pk['objects']] + [zt(e, i) for e in ech] + list(F[i].get('people', []))
            for r in rows:
                if not any(z is not None and abs(r['range_m'] - z) <= WIDE(z) for z in zs): tot['nothing_' + r['sources']] += 1; tot['nothing_ge0.3'] += r['confidence'] >= 0.3; tot['nothing_ge0.5'] += r['confidence'] >= 0.5; tot['nothing_cls_' + r['class']] += 1
    out += ['', 'totals: ' + json.dumps({k: (round(v, 1) if isinstance(v, float) else v) for k, v in sorted(tot.items())})]
    return '\n'.join(out)


def echoes(folder, names):
    """rows of stored package runs (a folder with <package>.json = rows per picture, e.g. eval30's store or quickx's): for every thing and every simulated
    echo (pk['echoes']: kind 'switch' = an echo on a labelled switch with nothing on it, 'ghost' = the competing echo) the row on it by range: class and confidence.
    The test of the echo rule: an echo on an empty switch must fall, an echo on a thing lying on a switch must not."""
    out = []; AT_ = (500, 400, 300, 200, 150, 100, 70, 50, 40, 30)
    for pn in names:
        p = os.path.join(folder, pn + '.json')
        if not os.path.exists(p): out.append(f'{pn}: not played'); continue
        pk = package(pn); R = load(p); R = [fr[0] if (fr and isinstance(fr[0], list)) else fr for fr in R] if isinstance(R, list) else R['rows']; F = pk['frames']; zt = lambda o, i: o['z'].get(str(i))
        out += [f'### {pn} ({len(F)} pictures; zones {dict(collections.Counter(f.get("zone") for f in F))})', '', '| what | ids | first row m | rows >= 0.3 from-to m | rows >= 0.5 from-to m | ' + ' / '.join(map(str, AT_)) + ' m | classes | last row m |', '|---' * 8 + '|']
        for kind, o in [('thing ' + o['cls'], o) for o in pk['objects']] + [('echo ' + e.get('kind', '?'), e) for e in pk.get('echoes', [])]:
            idx = [i for i in range(len(F)) if zt(o, i) is not None and zt(o, i) > 0]; best = {}
            for i in idx:
                z = zt(o, i); rr = [r for r in R[i] if abs(r['range_m'] - z) <= TOL(z)]
                if rr: best[i] = max(rr, key=lambda r: r['confidence'])
            if not idx: continue
            at = []
            for a_ in AT_:
                k = next((i for i in idx if zt(o, i) <= a_), None); m = best.get(k) if k is not None and zt(o, idx[0]) >= a_ else None; at.append('-' if k is None or zt(o, idx[0]) < a_ else '.' if m is None else f"{m['confidence']:.2f}{m['class'][0]}")
            al = [zt(o, i) for i in idx if i in best and best[i]['confidence'] >= 0.3]; a5 = [zt(o, i) for i in idx if i in best and best[i]['confidence'] >= 0.5]; ids = collections.Counter(m['id'] for m in best.values()); cls = collections.Counter(m['class'] for m in best.values())
            out.append(f"| {kind} | {dict(ids)} | {'never' if not best else f'{zt(o, min(best)):.0f}'} | {'never' if not al else f'{max(al):.0f}-{min(al):.0f} ({len(al)} pictures)'} | {'never' if not a5 else f'{max(a5):.0f}-{min(a5):.0f} ({len(a5)} pictures)'} | {' / '.join(at)} | {dict(cls)} | {'-' if not best else f'{zt(o, max(best)):.0f}'} |")
        out.append('')
    return '\n'.join(out)


def compare(csv_path, rows_path):
    """a live inject.py results.csv of the ride against the harness rows of the same version (eval30's ride.json or an explain11 run): pictures with identical rows
    (id, class, sources, range to 0.01 m, confidence to 0.001), and what differs in the others"""
    pk = package('ride'); A = M.from_csv(csv_path, pk); B = load(rows_path)['rows']; B = B['ride'] if isinstance(B, dict) else B; same = 0; diff = collections.Counter(); worst = 0.0; wr = 0.0; first = None
    key = lambda r: (r['id'], r['class'], r['sources'], round(float(r['range_m']), 2), round(float(r['confidence']), 3))
    for i, (a, b) in enumerate(zip(A, B)):
        ka, kb = sorted(key(r) for r in a), sorted(key(r) for r in b)
        if ka == kb: same += 1; continue
        first = i if first is None else first; da, db = {k[0]: k for k in ka}, {k[0]: k for k in kb}
        for q in set(da) | set(db):
            if q not in da or q not in db: diff['row only in one'] += 1
            elif da[q][1] != db[q][1]: diff['class'] += 1
            elif da[q][2] != db[q][2]: diff['sources'] += 1
            else: worst = max(worst, abs(da[q][4] - db[q][4])); wr = max(wr, abs(da[q][3] - db[q][3])); diff['confidence or range'] += da[q] != db[q]
    return f"{same} of {len(A)} pictures have identical rows (live {sum(len(a) for a in A)} rows, harness {sum(len(b) for b in B)}); first different picture {first}; differences {dict(diff)}; largest confidence difference {worst:.3f}, largest range difference {wr:.2f} m"


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'picture':
        kw = dict(x.split('=', 1) for x in a[3:]); picture(a[1], a[2], [int(x) for x in kw.get('pictures', '120,230,330,400,450,520,560,620,680,720,750,777').split(',')])
    elif a[0] == 'cmp': print(compare(a[1], a[2]))
    elif a[0] == 'echo': print(echoes(a[1], a[2:]))
    elif a[0] == 'x':
        kw = dict(x.split('=', 1) for x in a[2:]); print(ext(a[1], kw.get('split', 'DEV')))
    else:
        for n in a: print(ride(n)); print()
