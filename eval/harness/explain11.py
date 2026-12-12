"""Step 11: where the leading version's gain comes from. Ablation ladder, leave-one-out and a sweep of every tuned number, on the headline metric.
    HARNESS_SET=real SW_CACHE=dir [SW_REF=quick9 store] X11_OUT=dir python explain11.py one NAME BASE [OVERRIDE...]     one run -> X11_OUT/NAME.json
    ... python explain11.py batch LIST.json [JOBS]        LIST = [[NAME, BASE, [OVERRIDE...]], ...]; runs that exist are skipped
    ... python explain11.py table NAME...                 one board line per stored run (markdown)
  BASE      a variant of variants/ (v16, v29_s8r, ..., v29_s10bh)
  OVERRIDE  E.NAME=value      environment, set before anything is imported (the switches of switch10.py and order9.py)
            V.attr=json       an attribute of the variant class (far_hold, naming, conf7, masks, far_excl, sw10 ...)
            M.module.NAME=json a constant of a module in variants/ (order9.REL, switch10.SIG_D ...), set after the import
            S.module.NAME=json a constant of a module of the solution folder (crop25.Z_MAX, params.MIN_PERSON_PX_FOR_ID), set after the variant is loaded
            T.key=json        the far crop's table (far25.json, part 'single'): threshold, or term (a factor on every term)
            PKG=name[,name]   packages to play instead of the ride (quickx.py)
Every run plays every picture in order with the disk memo of variants/cache10.py (stored far-crop maps and CLIP embeddings; what is missing is computed here).
Stored per run: the rows per picture, with `_x` on each radar row = [far-crop term of this picture, 1 if that term is the hold's, the whole-frame person
cue of this picture (the segmenter's label, 14 rows or more), the row's person evidence], so that the picture can show which part supplied the name.
The ride is development data. Never reads evaluate.py."""
import json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('X11_OUT', os.path.join(HERE, 'out', 'step11'))


def apply_env(ov):
    for o in ov:
        if o.startswith('E.'): k, v = o[2:].split('=', 1); os.environ[k] = v


def build(base, ov):
    """the variant, loaded, with the overrides in place and the memo installed"""
    import importlib
    sys.path.insert(0, HERE)
    import run as R
    C = importlib.import_module(f'variants.{base}').Variant
    for o in ov:
        if o.startswith('V.'): k, v = o[2:].split('=', 1); setattr(C, k, json.loads(v))
        if o.startswith('M.'): k, v = o[2:].split('=', 1); m, a = k.rsplit('.', 1); setattr(importlib.import_module('variants.' + m), a, json.loads(v))
    V = C(); V.load(); R.VAR = V
    for o in ov:
        if o.startswith('S.'): k, v = o[2:].split('=', 1); m, a = k.rsplit('.', 1); setattr(importlib.import_module(m), a, json.loads(v))
    T = {o[2:].split('=', 1)[0]: json.loads(o[2:].split('=', 1)[1]) for o in ov if o.startswith('T.')}
    try:
        import crop25
        from variants import cache10
        cache10.install()
        if T:
            i0 = crop25.FarCrop.__init__

            def init(self, seg):
                i0(self, seg)
                for part in ('single', 'stack'):
                    if 'threshold' in T: self.T[part]['threshold'] = T['threshold']
                    if 'term' in T: self.T[part]['term'] = [T['term'] * x for x in self.T[part]['term']]
            crop25.FarCrop.__init__ = init
    except ImportError: pass                                  # v16 has no far crop
    s0 = V.start

    def start(pk):
        s0(pk); p = V.p; f0 = p.on_frame; V._x11 = {}

        def on_frame(f):
            rows = f0(f); V._x11 = {}
            for o in (p.debug[-1]['objects'] if p.debug else []):
                fc = o.get('far') or {}; cu = o.get('cues') or {}
                V._x11[o['id']] = [round(float(fc.get('term', 0.0)), 3), int(bool(fc.get('held'))), round(float(cu.get('person', 0.0)), 3), round(float(o.get('person_lo', 0.0)), 3)]
            return rows
        p.on_frame = on_frame
    V.start = start; g0 = V.frame

    def frame(f):
        rows, ms = g0(f)
        for r in rows:
            if r['id'] in V._x11: r['_x'] = V._x11[r['id']]
        return rows, ms
    V.frame = frame; return R, V


def one(name, base, ov):
    apply_env(ov); t = time.time(); R, V = build(base, ov); out = {}
    for pn in os.environ.get('PKG', 'ride').split(','):
        n = len(R.pkg(pn)['frames']); out[pn] = [x[0] for x in R.play(pn, 0, n, 0)]
    from common import save
    save(os.path.join(OUT, name + '.json'), dict(name=name, base=base, ov=ov, seconds=round(time.time() - t, 1), rows=out)); print(name, 'done', round(time.time() - t), 's', flush=True)


def metrics(name, fixname='v29_s8r'):
    """the board's reading of one stored ride run"""
    sys.path.insert(0, HERE)
    import ride_person_metric as M
    from common import CFG, package, dist
    from score import near_real
    d = json.load(open(os.path.join(OUT, name + '.json'), encoding='utf-8')); R = d['rows']['ride']; w0 = M.whole
    fx = os.path.join(OUT, fixname + '.json'); RF = json.load(open(fx, encoding='utf-8'))['rows']['ride'] if os.path.exists(fx) else None
    M.whole = lambda v, pn, n: (R if pn == 'ride' else None) if v == name else ((RF if pn == 'ride' else None) if v == fixname and RF is not None else w0(v, pn, n))
    v = M.version(name); fix = M.version(fixname); b = M.board(v, fix); M.whole = w0; a = M.at(v, CFG['alarm']); ride = package('ride'); ech = {}; sw = {}
    for seg, pic, kind, rid, c in v['ride_F']:
        if kind == 'switch' and c >= CFG['alarm']: ech[rid] = ech.get(rid, 0) + 1
    for i, rows in enumerate(R):
        f = ride['frames'][i]
        for r in rows:
            if r['class'] == 'switch' and near_real(ride, f, r) != 'nothing':
                o = min(ride['objects'], key=lambda o: abs(dist(ride, o, f) - r['range_m']))['name']; sw[o] = sw.get(o, 0) + 1
    g = lambda x, w: None if x is None else x[2][w][0][0]
    return dict(name=name, base=d['base'], ov=d['ov'], thr=[t for _, t, _ in b['pts']], near=[g(x, 'person_near') for _, _, x in b['pts']], far=[g(x, 'person_far') for _, _, x in b['pts']],
                fa_ev=round(a[0][0], 2), fa_s=round(a[0][1], 2), wrong_person=round(a[3][0], 2), echo=ech, switch_on_real=sw, seconds=d['seconds'])


def line(m):
    f = lambda L: ' / '.join('never' if x is None else f'{x:.0f}' for x in L); t = ' / '.join('-' if x is None else f'{x:.2f}' for x in m['thr'])
    return f"| {m['name']} | {f(m['near'])} | {f(m['far'])} | {t} | {m['fa_ev']:.2f}, {m['fa_s']:.2f} | {m['wrong_person']:.2f} | {', '.join(f'{k}: {n}' for k, n in sorted(m['echo'].items())) or 'none'} | {m['switch_on_real'] or 0} |"


BG8 = ['a railway switch motor', 'a point machine', 'rail switch points', 'a metal box beside railway tracks', 'a paved level crossing', 'a road crossing railway tracks']      # veto.SWITCH + veto.CROSS
S8N = dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, cmem='score')            # v29_s8r's naming without its switch / crossing prompts and without the ring
LADDER = [['L0_v16', 'v16', []], ['L1_v29_s8r', 'v29_s8r', []], ['L2_own_masks', 'v29_s9o', []], ['L3_far_crop', 'v29_s9og', []], ['L4_order', 'v29_s9ogb', []], ['L5_hold', 'v29_s9ogbh', []], ['L6_switch', 'v29_s10bh', []]]
LOO = [['X_band_masks', 'v29_s10bh', ['V.masks="band"']], ['X_no_far_crop', 'v29_s10bh', ['V.env={"V26_BLOB": "1", "V26_ALONE": "1", "V26_RADAR": "0", "V25_CROP": "0"}']],
       ['X_no_order', 'v29_s10bh', ['V.far_excl=false']], ['X_no_hold', 'v29_s10bh', ['V.far_hold=0.0']], ['X_no_switch', 'v29_s9ogbh', []], ['X_no_zoom_rail', 'v29_s10bh', ['E.SW_ZOOM=0']],
       ['I_old_conf_table', 'v29_s10bh', ['V.conf7={"table": "out/llr_plain.json", "clear": 0.6, "kappa": 0.5}']], ['I_no_two_part_conf', 'v29_s10bh', ['V.conf7=null']],
       ['I_no_ring', 'v29_s10bh', ['V.naming=' + json.dumps(dict(S8N, extra_bg=BG8))]], ['I_no_veto', 'v29_s10bh', ['V.veto=null', 'V.crossing=false']],
       ['I_no_rail_tracking', 'v29_s10bh', ['V.track=false']], ['I_no_clip', 'v29_s10bh', ['V.naming=null', 'V.conf7=null', 'V.veto=null', 'V.crossing=false']]]
# part, name, override, default, the values tried (about -30, -20, +20, +30 %; whole numbers by one or two steps), where the default was set
PARAMS = [('far crop', 'Z_MAX (m)', 'S.crop25.Z_MAX', 700.0, [490.0, 560.0, 840.0], 'v25, reasoning (the radar range where a body is 4-12 rows high)'),
          ('far crop', 'Z_MIN (m)', 'S.crop25.Z_MIN', 200.0, [140.0, 160.0, 240.0, 260.0], 'v25, reasoning'),
          ('far crop', 'score threshold', 'T.threshold', 0.002944884356111288, [0.00206, 0.00236, 0.00353, 0.00383, 0.0088, 0.029], 'v25 table: DEV half of its far set'),
          ('far crop', 'term (factor on the table)', 'T.term', 1.0, [0.7, 0.8, 1.2, 1.3], 'v25 table: DEV half of its far set'),
          ('far crop', 'person label trusted from (rows)', 'S.params.MIN_PERSON_PX_FOR_ID', 14, [10, 11, 17, 18], 'v16, reasoning + ride'),
          ('far crop', 'HK = f x 1.7 m: the body box (px m)', 'S.crop25.HK', 7913.5, [5540.0, 6330.0, 9500.0, 10290.0], 'reasoning: an adult'),
          ('order rule', 'REL (second body at least this share of the best)', 'M.order9.REL', 0.3, [0.2, 0.24, 0.36, 0.4], 'ride'),
          ('order rule', 'PEAKS (bodies per crop)', 'M.order9.PEAKS', 3, [1, 2, 4], 'reasoning (two workers + one)'),
          ('order rule', 'CLUSTER (same column, body heights)', 'M.order9.CLUSTER', 0.35, [0.25, 0.28, 0.42, 0.46], "v25's person box width"),
          ('order rule', 'HIST (pictures)', 'M.order9.HIST', 15, [10, 12, 18, 20], 'ride'),
          ('order rule', 'MIN_N (pictures)', 'M.order9.MIN_N', 5, [3, 4, 6, 7], 'ride'),
          ('order rule', 'ABOVE (rows)', 'M.order9.ABOVE', 2.0, [1.4, 1.6, 2.4, 2.6], 'ride'),
          ('order rule', 'GATE_K (row tolerances)', 'M.order9.GATE_K', 2.0, [1.4, 1.6, 2.4, 2.6], "v25's tolerance doubled: reasoning"),
          ('hold', 'far_hold (share of recent pictures)', 'V.far_hold', 0.4, [0.28, 0.32, 0.48, 0.52], 'ride'),
          ('hold', 'EMA (memory per picture)', 'M.order9.EMA', 0.8, [0.7, 0.75, 0.85, 0.9], 'reasoning (1 s = the continuity gap)'),
          ('switch class', 'ROW_M (m of track per row)', 'M.switch10.ROW_M', 20.0, [14.0, 16.0, 24.0, 26.0], 'ride (sweep)'),
          ('switch class', 'OBJ_WIN (pictures)', 'M.switch10.OBJ_WIN', 20, [14, 16, 24, 26], 'ride (sweep)'),
          ('switch class', 'OBJ_N (pictures)', 'M.switch10.OBJ_N', 2, [1, 3], 'ride'),
          ('switch class', 'OBJ_KEEP (pictures)', 'M.switch10.OBJ_KEEP', 5, [3, 4, 6, 7], 'ride'),
          ('switch class', 'OFF (rows)', 'M.switch10.OFF', 3.4, [0.0, 2.4, 2.7, 4.1, 4.4], "ride: the workers' own lowest row"),
          ('switch class', 'ROW_TOL (rows)', 'M.switch10.ROW_TOL', 2.0, [1.4, 1.6, 2.4, 2.6], "ride: the workers' spread"),
          ('switch class', 'SIG_R (rows)', 'M.switch10.SIG_R', 1.0, [0.7, 0.8, 1.2, 1.3], 'ride'),
          ('switch class', 'SIG_D (rows)', 'M.switch10.SIG_D', 3.0, [2.1, 2.4, 3.6, 3.9], 'ride (picture jump 3-8 rows)'),
          ('switch class', 'FREE (cost of an unpaired piece)', 'M.switch10.FREE', 4.0, [2.8, 3.2, 4.8, 5.2], 'ride'),
          ('switch class', 'PIECE_P (person probability)', 'M.switch10.PIECE_P', 0.5, [0.35, 0.4, 0.6, 0.65], 'reasoning (0.5), 0.2 tried on the ride'),
          ('switch class', 'CORR (m)', 'M.switch10.CORR', 1.6, [1.1, 1.3, 1.9, 2.1], "v16's corridor"),
          ('switch class', 'NEAR (m)', 'M.switch10.NEAR', 15.0, [10.5, 12.0, 18.0, 19.5], 'ride + RailGoerl24 DEV'),
          ('switch class', 'BEYOND (m)', 'M.switch10.BEYOND', 60.0, [42.0, 48.0, 72.0, 78.0], 'ride + RailGoerl24 DEV'),
          ('switch class', 'WIDE (track widths)', 'M.switch10.WIDE', 1.35, [0.95, 1.08, 1.62, 1.76], 'ride + RailGoerl24 DEV'),
          ('switch class', 'GROW (m)', 'M.switch10.GROW', 0.5, [0.35, 0.4, 0.6, 0.65], 'ride + RailGoerl24 DEV'),
          ('switch class', 'GAP_NEAR (m)', 'M.switch10.GAP_NEAR', 1.0, [0.7, 0.8, 1.2, 1.3], 'ride + RailGoerl24 DEV'),
          ('switch class', 'GAP_GROW (m)', 'M.switch10.GAP_GROW', 0.8, [0.56, 0.64, 0.96, 1.04], 'ride + RailGoerl24 DEV'),
          ('switch class', 'KV (of 9 crops)', 'M.switch10.KV', 6, [4, 5, 7, 8], 'ride + RailGoerl24 DEV'),
          ('switch class', 'CELL (m)', 'M.switch10.CELL', 5.0, [3.5, 4.0, 6.0, 6.5], 'step 4 (forks.py)'),
          ('switch class', 'NEED (pictures)', 'M.switch10.NEED', 3, [2, 4], 'step 4 (forks.py)'),
          ('switch class', 'MIN_BAND_PX (px)', 'M.switch10.MIN_BAND_PX', 6.0, [4.2, 4.8, 7.2, 7.8], 'RailGoerl24 DEV')]


def sweep_name(o, v):
    return 'P_' + o.split('.', 1)[1].replace('.', '_') + '_' + str(v)


def lists(kind):
    if kind == 'ladder': return LADDER + LOO
    return [[sweep_name(o, v), 'v29_s10bh', [f'{o}={json.dumps(v)}']] for _, _, o, _, vals, _ in PARAMS for v in vals]



def report(files):
    """the sweep as one line per number: headline (near / far at 1 x) at every value tried; a value 'holds' when both distances are at least the default's"""
    R = {}
    for f in files:
        for l in open(f, encoding='utf-8'):
            m = json.loads(l)
            if 'error' not in m: R[m['name']] = m
    d0 = R.get('L6_switch') or metrics('L6_switch'); n0, f0 = d0['near'][1], d0['far'][1]; g = lambda m: f"{m['near'][1] or 0:.0f} / {m['far'][1] or 0:.0f}"
    print(f"default (v29_s10bh): {n0:.0f} / {f0:.0f} m\n\n| part | number | default | set on | values tried: near / far at 1 x (FA s/min at 0.30; * = 'switch' on a worker or the tripod) | holds over |\n|---|---|---|---|---|---|")
    for part, name, o, dflt, vals, src in PARAMS:
        pre = 'P_' + o.split('.', 1)[1].replace('.', '_') + '_'; got = sorted(((float(k[len(pre):]), m) for k, m in R.items() if k.startswith(pre)), key=lambda x: x[0]); ok = [v for v, m in got if (m['near'][1] or 0) >= n0 and (m['far'][1] or 0) >= f0 and not m['switch_on_real']] + [float(dflt)]
        lo = max([v for v, m in got if v < dflt and v not in ok] or [None], key=lambda x: -1e9 if x is None else x); hi = min([v for v, m in got if v > dflt and v not in ok] or [None], key=lambda x: 1e9 if x is None else x)
        a = min(v for v in ok if lo is None or v > lo); b = max(v for v in ok if hi is None or v < hi)
        print(f"| {part} | {name} | {dflt:g} | {src} | " + '; '.join(f"{v:g}: {g(m)} ({m['fa_s']:.2f}{'*' if m['switch_on_real'] else ''})" for v, m in got) + f" | {a:g} to {b:g}" + (' (all tried)' if lo is None and hi is None else '') + ' |')


HEAD = "| run | near 0.5x / 1x / 2x | far 0.5x / 1x / 2x | thresholds | FA ev, s /min at 0.30 | wrong 'person' /min | switch-echo alarm rows (id: pictures) | 'switch' on workers / tripod |\n|---|---|---|---|---|---|---|---|"

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'one': one(sys.argv[2], sys.argv[3], sys.argv[4:])
    elif cmd == 'batch':
        L = json.load(open(sys.argv[2], encoding='utf-8')); J = int(sys.argv[3]) if len(sys.argv) > 3 else 6; run = []; todo = [x for x in L if not os.path.exists(os.path.join(OUT, x[0] + '.json'))]
        os.makedirs(os.path.join(OUT, 'log'), exist_ok=True)
        while todo or run:
            run = [p for p in run if p.poll() is None]
            while todo and len(run) < J:
                n, b, ov = todo.pop(0); run.append(subprocess.Popen([sys.executable, os.path.abspath(__file__), 'one', n, b] + ov, stdout=open(os.path.join(OUT, 'log', n + '.txt'), 'w'), stderr=subprocess.STDOUT))
            time.sleep(1)
        print('batch done', len(L))
    elif cmd == 'lists': print(json.dumps(lists(sys.argv[2])))
    elif cmd == 'report': report(sys.argv[2:])
    elif cmd == 'table':
        print(HEAD)
        for n in sys.argv[2:]:
            try: print(line(metrics(n)), flush=True)
            except Exception as e: print(f'| {n} | not run: {type(e).__name__} {str(e)[:120]} |')
    elif cmd == 'json':
        for n in sys.argv[2:]:
            try: print(json.dumps(metrics(n)), flush=True)
            except Exception as e: print(json.dumps(dict(name=n, error=f'{type(e).__name__} {str(e)[:200]}')), flush=True)
