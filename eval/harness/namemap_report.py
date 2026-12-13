"""Tables and the picture of the 'name verify' study (see namemap_tables.py for the definitions). Never reads evaluate.py."""
import collections, json, os, sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import namemap_tables as T
from namemap_tables import BN, sbin

THINGS = ['ride worker near', 'ride worker far', 'walker', 'person standing (29)', 'lying person', 'ride tripod', 'box', 'branch', 'wheelchair', 'upright bicycle', 'lying bicycle', 'ladder', 'gate']
NOTHING = ['ride switch-2 echo', 'ride switch-1 echo', 'ride motor cover', 'lever (switch echo of 11)', 'switch echo (yard 12-14)', 'empty switch echo (54)', 'ghost echo', 'clear track']


class Study:
    def __init__(self, od):
        self.S, self.Z, self.names = T.load_all(od); T.prep(self.S, self.Z); self.L = {}; self.D = {}

    def d(self, m, form, q):
        return T.dmap(self.Z[m['pn']]['p_' + form][m['forms'][form][0]], q, self.names)

    def level(self, m, form, q, zero=False):
        if zero: return 0.0
        k = (form, m['place'])
        if k not in self.L: self.L[k] = {}
        if (q, True) not in self.L[k]: self.L[k].update(T.levels(self.S, self.Z, self.names, form, [q], leave=m['place']))
        return self.L[k][(q, m['s'] < 20)]

    def read(self, m, form, q, zero=False):
        """(regions, the located one or None, shape verdict of the located one for the name q)"""
        k = (id(m), form, q, zero)
        if k not in self.D:
            R = T.regions(self.d(m, form, q), self.level(m, form, q, zero), m, form); loc = T.located(R, m, form); self.D[k] = (R, loc, None if loc is None else T.shape_ok(loc, q))
        return self.D[k]

    def crop_name(self, m, form='n28'):
        """the namer's answer of today for this crop: the class of the one softmax (dtxt30.Txt.read: log-odds > 0 and the best prompt is a class)"""
        c = self.Z[m['pn']]['c_' + form][m['forms'][form][0]].astype(np.float32); nc = len(self.names); sc = 100.0
        lo = np.logaddexp.reduce(sc * c[:nc]) - np.logaddexp.reduce(sc * c[nc:]); kb = int(np.argmax(c)); return self.names[kb] if lo > 0 and kb < nc else None


def pct(v): return f'{100 * np.mean(v):3.0f} ({len(v):3d})' if len(v) else '    .    '


def table(od, *a):
    st = Study(od); S = st.S; out = []; P = lambda s='': (print(s), out.append(s))
    by = lambda g, b, form: [m for m in S if m['group'] == g and sbin(m['s']) == b and form in m['forms']]
    row = lambda g, f: f'| {g} | ' + ' | '.join(f(b) for b in range(6)) + ' |'
    head = lambda t: (P(), P(t), P(), P('| | ' + ' | '.join(f'{x} px/m' for x in BN) + ' |'), P('|---' * 7 + '|'))
    P(f'# Name map: offline tables ({len(S)} place-pictures; every 3rd picture; level = 95 % of external nothing-there zone maxima, place left out)')
    P(); P('Size bins in px per metre at the place: <8 = beyond 582 m, 8-12 = 388-582 m, 12-20 = 233-388 m, 20-40 = 116-233 m, 40-80 = 58-116 m, 80+ = nearer than 58 m. Cells: % of pictures (n).')
    for form in ('n28', 'x4', 'w56', 'h56'):
        for zero in (False, True):
            lv = 'level from external data' if not zero else "level 0 ('name beats every background prompt')"
            head(f'## 1. LOCATION, form {form}, {lv}: a region of the TRUE name located at the label (things)')
            for g in THINGS:
                q = lambda m: m['cls'] if m['cls'] in st.names else 'any'
                P(row(g, lambda b: pct([st.read(m, form, q(m), zero)[1] is not None for m in by(g, b, form)])))
            head(f"## 1b. LOCATION, form {form}, {lv}: a 'person' region located at a place that is NOT a person (should be 0)")
            for g in NOTHING + ['ride tripod', 'gate', 'box', 'lying bicycle', 'ladder', 'wheelchair', 'branch']:
                P(row(g, lambda b: pct([st.read(m, form, 'person', zero)[1] is not None for m in by(g, b, form)])))
            head(f"## 1c. LOCATION, form {form}, {lv}: a region of ANY thing name located at the place")
            for g in THINGS + NOTHING:
                P(row(g, lambda b: pct([st.read(m, form, 'any', zero)[1] is not None for m in by(g, b, form)])))
        head(f'## 1d. form {form}: median |range read from the located region\'s foot row - label| in % of the range (true name, external level)')
        for g in THINGS:
            def f(b):
                v = [abs(st.read(m, form, m['cls'] if m['cls'] in st.names else 'any')[1]['z'] - m['z']) / m['z'] for m in by(g, b, form) if st.read(m, form, m['cls'] if m['cls'] in st.names else 'any')[1]]
                return f'{100 * np.median(v):4.1f} ({len(v):3d})' if v else '    .    '
            P(row(g, f))
    for form in ('n28', 'w56', 'h56'):
        head(f'## 2. SHAPE, form {form}: the located region of the TRUE name, median height x width in m (label: h x w) and % of located regions plausible for the name')
        for g in THINGS:
            ms = [m for m in S if m['group'] == g]
            if not ms: continue
            q = ms[0]['cls'] if ms[0]['cls'] in st.names else 'any'

            def f(b):
                v = [st.read(m, form, q) for m in by(g, b, form)]; v = [x for x in v if x[1]]
                return f"{np.median([x[1]['h'] for x in v]):.1f}x{np.median([x[1]['w'] for x in v]):.1f} {100 * np.mean([bool(x[2]) for x in v]):3.0f}% ({len(v)})" if v else '.'
            P(row(f"{g} ({ms[0]['h']}x{ms[0]['w']})", f))
        head(f'## 2b. CONFIRM (located AND plausible shape), form {form}: right names against wrong names, % of all pictures of the place')
        for g, q in [(g, None) for g in THINGS] + [('lying bicycle', 'tripod'), ('box', 'tripod'), ('ladder', 'tripod'), ('lying person', 'tripod'), ('gate', 'person'), ('lever (switch echo of 11)', 'person'), ('ghost echo', 'person'), ('ride switch-2 echo', 'person'), ('ride switch-1 echo', 'person'), ('ride motor cover', 'person'),
                     ('ride tripod', 'person'), ('empty switch echo (54)', 'person'), ('clear track', 'person'), ('switch echo (yard 12-14)', 'person'), ('ride worker near', 'tripod'), ('ride worker far', 'tripod'), ('walker', 'tripod'), ('ride tripod', 'tripod')]:
            ms = [m for m in S if m['group'] == g]
            if not ms: continue
            qq = q or (ms[0]['cls'] if ms[0]['cls'] in st.names else None)
            if qq is None or qq not in T.SHAPE: continue
            P(row(f"{g} as '{qq}'" + ('' if q is None else ' (WRONG)'), lambda b: pct([bool(st.read(m, form, qq)[2]) for m in by(g, b, form)])))
    # what v36b said, and whether the map confirms it
    P(); P("## 2c. The pictures in which v36b's row at the place carries a name: does the map confirm THAT name (located and plausible shape)? form n28 | w56 | h56, external level"); P()
    P('| place | v36b class | pictures | confirmed n28 | w56 | h56 | located only n28 | w56 | h56 |'); P('|---' * 9 + '|')
    C = collections.defaultdict(list)
    for m in S:
        for nm, r in m['rows'].items():
            if r['cls'] in T.SHAPE: C[(m['group'] + (' ~g' if '~g' in nm else ''), r['cls'])].append(m)
    for (g, c), ms in sorted(C.items()):
        P(f'| {g} | {c} | {len(ms)} | ' + ' | '.join(f"{100 * np.mean([bool(st.read(m, f, c)[2]) for m in ms]):.0f}" for f in ('n28', 'w56', 'h56')) + ' | ' + ' | '.join(f"{100 * np.mean([st.read(m, f, c)[1] is not None for m in ms]):.0f}" for f in ('n28', 'w56', 'h56')) + ' |')
    # count
    for form in ('w56', 'h56'):
        for q in ('person', 'any'):
            head(f"## 3. COUNT, form {form} (5.6 m across), map of '{q}': pictures with 0 / 1 / 2+ regions in the crop, %")

            def f(g):
                def ff(b):
                    v = [len(st.read(m, form, q)[0]) for m in by(g, b, form)]
                    return f'{100 * np.mean([x == 0 for x in v]):.0f}/{100 * np.mean([x == 1 for x in v]):.0f}/{100 * np.mean([x >= 2 for x in v]):.0f} ({len(v)})' if v else '.'
                return ff
            for g in ['ride worker near', 'ride worker far', 'walker', 'person standing (29)', 'lying person', 'ghost echo', 'ride switch-2 echo', 'clear track', 'empty switch echo (54)', 'gate']: P(row(g, f(g)))
    # the two workers: is the other worker a separate region?
    head("## 3b. The ride's near worker, crop w56 | h56: % of pictures with a 'person' region located at the near worker AND a separate 'person' region nearer to the far worker's place in the crop")
    for form in ('w56', 'h56'):
        def f(b):
            v = []
            for m in by('ride worker near', b, form):
                o = next((x for x in m['others'] if x['name'] == 'person_far'), None)
                if o is None: continue
                R, loc, _ = st.read(m, form, 'person'); k, x0, y0, side = T.frame_of(m, form); n = 16 if form != 'h56' else 32; pp = side / n; ox = (o['u'] - x0) / pp
                v.append(loc is not None and any(r is not loc and r['box'][0] - 1 <= ox <= r['box'][0] + r['box'][2] + 1 for r in R))
            return pct(v)
        P(row(form, f))
    # ghost: the walker's region must not be located at the ghost's place
    head("## 3c. Ghost echo 50 m in front of a walker: a 'person' region located at the ghost's place (wrong) | at the walker's own place in the walker's crop (right), form n28 / w56 / h56")
    for form in ('n28', 'w56', 'h56'):
        P(row(form + ' ghost', lambda b: pct([st.read(m, form, 'person')[1] is not None for m in by('ghost echo', b, form)])))
        P(row(form + ' walker (same recordings)', lambda b: pct([st.read(m, form, 'person')[1] is not None for m in by('walker', b, form) if m['pn'] in ('x_rg05a_B', 'x_rg60_B')])))
    # range of working for persons: map against the crop-level answer
    head("## 4. Persons: the crop-level answer of today (dino.txt names the namer's crop 'person') against the patch map (a 'person' region located at the place; then: located and plausible shape)")
    for g in ['ride worker near', 'ride worker far', 'walker', 'person standing (29)', 'lying person']:
        P(row(g + ': crop-level n28', lambda b: pct([st.crop_name(m) == 'person' for m in by(g, b, 'n28')])))
        P(row(g + ': crop-level x4', lambda b: pct([st.crop_name(m, 'x4') == 'person' for m in by(g, b, 'x4')])))
        for form in ('n28', 'x4', 'w56', 'h56'):
            P(row(f'{g}: map {form} located', lambda b: pct([st.read(m, form, 'person')[1] is not None for m in by(g, b, form)])))
        P(row(f'{g}: map n28 confirmed', lambda b: pct([bool(st.read(m, 'n28', 'person')[2]) for m in by(g, b, 'n28')])))
    head("## 4b. The same crop-level answer 'person' on places that are not persons (n28)")
    for g in NOTHING + ['ride tripod', 'gate']: P(row(g, lambda b: pct([st.crop_name(m) == 'person' for m in by(g, b, 'n28')])))
    P(); P('Levels used (x100; the place left out is the key):'); P()
    for k, v in sorted(st.L.items()): P(f'- {k[0]} without {k[1]}: ' + ', '.join(f"{q}{' far' if f else ' near'} {('none' if x is None else round(100 * x, 1))}" for (q, f), x in sorted(v.items())))
    open(os.path.join(od, 'tables.md'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')


CASES = [('ride worker near', 600, 'person'), ('ride worker near', 450, 'person'), ('ride worker near', 300, 'person'), ('ride worker far', 450, 'person'), ('ride tripod', 300, 'tripod'), ('ride tripod', 90, 'tripod'),
         ('ride switch-2 echo', 450, 'person'), ('ride switch-2 echo', 250, 'person'), ('gate', 150, 'person'), ('gate', 150, 'gate'), ('lever (switch echo of 11)', 150, 'person'), ('ghost echo', 300, 'person', 'x_rg05a_B'), ('ghost echo', 300, 'person', 'x_rg60_B'), ('walker', 300, 'person', 'x_rg05a_B'), ('walker', 150, 'person', 'x_rg05a_A'),
         ('lying bicycle', 60, 'tripod'), ('lying bicycle', 60, 'bicycle'), ('box', 60, 'tripod'), ('box', 60, 'box')]


def picture(od, dst):
    """crop | name map | regions with their metres and count | verdict, for the fixed list of cases; forms n28 (the namer's crop), x4 (far) or w56, h56 (5.6 m, 448 px)"""
    import namemap as NM
    from common import package
    st = Study(od); rows = []; PK = {}; txt = lambda im, s, y, c=(255, 255, 255), x=6, sc=0.42: cv2.putText(im, s, (x, y), cv2.FONT_HERSHEY_SIMPLEX, sc, c, 1, cv2.LINE_AA)
    for g, z0, q, *pn in CASES:
        pn = pn[0] if pn else None
        ms = [m for m in st.S if m['group'] == g and 'h56' in m['forms'] and (pn is None or m['pn'] == pn)]
        if not ms: continue
        pref = [m for m in ms if any(r['cls'] == q for r in m['rows'].values()) and abs(m['z'] - z0) < 0.35 * z0] if g in ('gate', 'lever (switch echo of 11)', 'ghost echo', 'lying bicycle', 'box') else []
        m = min(pref or ms, key=lambda m: abs(m['z'] - z0))
        if m['pn'] not in PK: PK[m['pn']] = {f['i']: f for f in package(m['pn'])['frames']}
        im = cv2.imread(PK[m['pn']][m['i']]['img']); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im; panels = []; lines = []
        v36 = ', '.join(f"{r['cls']} {r['conf']:.2f} ({r['src']})" for r in m['rows'].values()) or 'no row'
        want = m['cls'] == q                                                                    # is the asked name the labelled thing's name? (then the map should confirm it; otherwise it should not)
        lines += [(f"{g}, {m['z']:.0f} m, {m['s']:.1f} px/m ({m['pn']} picture {m['i']})", (120, 255, 255)), (f"v36b row here: {v36[:60]}", (255, 255, 255)), (f"map asked for '{q}': it {'SHOULD' if want else 'should NOT'} confirm (the label is '{m['cls']}')", (255, 255, 255))]
        for form in ('n28', 'x4' if 'x4' in m['forms'] else 'w56', 'h56'):
            k, bx = m['forms'][form]; N = 448 if form == 'h56' else 224; c = cv2.resize(NM.cut(im, bx, N), (224, 224), interpolation=cv2.INTER_AREA); d = st.d(m, form, q); L = st.level(m, form, q); R, loc, ok = st.read(m, form, q); n = d.shape[0]; e = 224.0 / n
            h = cv2.applyColorMap(np.clip((d + 0.04) / 0.12 * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_JET); h = cv2.resize(h, (224, 224), interpolation=cv2.INTER_NEAREST); o = c.copy()
            pp = bx[2] / n; fx = (m['u'] - bx[0]) / pp * e; fy = (m['v'] - bx[1]) / pp * e
            for a in (c, o, h): cv2.drawMarker(a, (int(fx), int(fy)), (255, 255, 255), cv2.MARKER_CROSS, 9, 1)
            for r in R:
                x, y, w, hh = r['box']; col = (0, 255, 0) if r is loc else (0, 220, 255); cv2.rectangle(o, (int(x * e), int(y * e)), (int((x + w) * e), int((y + hh) * e)), col, 1); txt(o, f"{r['h']:.1f}x{r['w']:.1f}m", max(10, int(y * e) - 3), col, int(x * e), 0.36)
            txt(c, f'{form}: {bx[2] / m["s"]:.1f} m across', 12); txt(h, f"map '{q}' level {100 * L:.1f}", 12); txt(o, f'{len(R)} region(s)', 218)
            verdict = 'CONFIRMED' if ok else 'located, shape not plausible' if loc is not None and ok is False else 'located' if loc is not None else 'NOT confirmed (no region at the place)'
            lines.append((f"{form}: {len(R)} region(s); {verdict}" + (f"; {loc['h']:.1f} x {loc['w']:.1f} m, foot reads {loc['z']:.0f} m" if loc else ''), (0, 255, 0) if bool(ok) == want else (60, 60, 255)))
            panels += [c, h, o]
        lines.append((f"crop-level name today: {st.crop_name(m)}      (text: green = the map's answer is right, red = wrong)", (200, 200, 200)))
        t = np.zeros((224, 640, 3), np.uint8)
        for j, (s, col) in enumerate(lines): txt(t, s, 20 + 22 * j, col)
        rows.append(np.hstack(panels + [t]))
    head = np.zeros((40, rows[0].shape[1], 3), np.uint8); txt(head, "dino.txt name map, three crop forms (n28 = the namer's 2.8 m crop; x4 = 4x enlargement, far only, else w56 = 5.6 m; h56 = 5.6 m at 448 px), each: crop | map | regions; then the verdict.   white cross = the place's foot point; green box = region located at the place; yellow = other regions; h x w in metres at the place's range", 25, sc=0.45)
    cv2.imwrite(dst, np.vstack([head] + rows), [cv2.IMWRITE_JPEG_QUALITY, 88]); print(dst, len(rows), 'rows')


def fog(od, od2):
    """the ride's places on the clear ride (od) against a changed copy of the ride (od2: the same places and pictures, NM_IMG_DIR): a 'person' region located | confirmed, %"""
    a = Study(od); b = Study(od2); out = []; P = lambda s='': (print(s), out.append(s))
    for m in b.S: m['place'] = 'ride'
    b.L = a.L                                                                               # the levels are the external ones of the clear study (the copy holds the ride only)
    for form in ('n28', 'x4', 'w56'):
        for q in ('person',): a.level(next(m for m in a.S if m['pn'] == 'ride'), form, q)
        P(); P(f"## Fog copy of the ride (eval/stress.py, visibility 800 m), form {form}: a 'person' region located at the place / located and plausible shape, % of pictures (n); clear ride | fog copy"); P()
        P('| | ' + ' | '.join(f'{x} px/m' for x in BN) + ' |'); P('|---' * 7 + '|')
        for g in ('ride worker near', 'ride worker far', 'ride switch-2 echo', 'ride switch-1 echo', 'ride motor cover', 'ride tripod'):
            for st, lab in ((a, 'clear'), (b, 'fog')):
                def f(bn):
                    v = [st.read(m, form, 'person') for m in st.S if m['group'] == g and sbin(m['s']) == bn and form in m['forms']]
                    return f'{100 * np.mean([x[1] is not None for x in v]):.0f} / {100 * np.mean([bool(x[2]) for x in v]):.0f} ({len(v)})' if v else '.'
                P(f'| {g}, {lab} | ' + ' | '.join(f(bn) for bn in range(6)) + ' |')
    open(os.path.join(od2, 'tables_fog.md'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')


def bg(od):
    """a diagnostic (not a setting): the 'person' map with fewer background prompts; a person region located / located and plausible, % by size bin; the level is re-derived each time"""
    S, Z, names = T.load_all(od); T.prep(S, Z); nc = len(names); text = [str(x)[11:] for x in Z['ride']['text']]; out = []; P = lambda s='': (print(s), out.append(s)); P('background prompts: ' + '; '.join(f'{i} {t}' for i, t in enumerate(text[nc:])))
    G_ = ['ride worker near', 'ride worker far', 'walker', 'person standing (29)', 'lying person', 'ride switch-2 echo', 'ride switch-1 echo', 'ride motor cover', 'lever (switch echo of 11)', 'switch echo (yard 12-14)', 'empty switch echo (54)', 'clear track', 'gate', 'ghost echo', 'ride tripod']
    for lab, keep in (('all 13', None), ("without 'track furniture'", [i for i in range(13) if i != 11]), ("without 'track furniture', 'a railway switch part', 'a metal box beside railway tracks'", [i for i in range(13) if i not in (11, 12, 7)]),
                      ('empty track, shadow, railway switch, gravel (CLIP\'s four)', [0, 1, 2, 3]), ('empty track, gravel, clear track', [0, 3, 10])):
        T.BG_KEEP = keep
        for form in ('n28', 'x4'):
            L = T.levels(S, Z, names, form, ['person']); lv2 = [None if L[('person', f)] is None else round(100 * L[('person', f)], 1) for f in (True, False)]
            P(); P(f'## backgrounds: {lab}; form {form}; level far / near x100: {lv2}'); P(); P('| | ' + ' | '.join(f'{x} px/m' for x in BN) + ' |'); P('|---' * 7 + '|')
            for g in G_:
                line = []
                for b in range(6):
                    v = []
                    for m in S:
                        if m['group'] != g or sbin(m['s']) != b or form not in m['forms'] or L[('person', m['s'] < 20)] is None: continue
                        R = T.regions(T.dmap(Z[m['pn']]['p_' + form][m['forms'][form][0]], 'person', names), L[('person', m['s'] < 20)], m, form); loc = T.located(R, m, form); v.append((loc is not None, bool(loc and T.shape_ok(loc, 'person'))))
                    line.append(f'{100 * np.mean([x[0] for x in v]):.0f} / {100 * np.mean([x[1] for x in v]):.0f} ({len(v)})' if v else '.')
                P(f'| {g} | ' + ' | '.join(line) + ' |')
    T.BG_KEEP = None; open(os.path.join(od, 'tables_bg.md'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
