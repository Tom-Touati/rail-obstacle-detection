"""The 30-minute evaluation of one pipeline version: scores, an error analysis in plain language and a picture grid of the worst cases.
    . <env file>; $PY eval30.py VERSION [--out DIR] [--jobs 4] [--ride-only] [--no-latency] [--held] [--score-only] [--csv results.csv]
VERSION is a variant of variants/ (v16, v29_s9og, ...). It plays the ride and a FIXED subset of the external far packages (EXT below; DEV
recordings only; HELD only with --held), every picture in order, with the stored masks and the disk memo of variants/cache10.py, and writes
    DIR/eval30.json   every number
    DIR/ERRORS.md     findings ranked blocker / major / minor, then sections A-F
    DIR/errors.jpg    the worst cases drawn on the frames, each row at its range
    DIR/latency.jpg   the stage graph with the measured milliseconds (only where a GPU is present)
A  ride (DEVELOPMENT data: one ride, two workers): workers' lasting detection / classification distance at 0.5 x / 1 x / 2 x the fixed false-alarm
   seconds (v29_s8r's 3 alarm pictures on nothing in the scored segments = 0.30 s per minute); every other labelled thing; false alarms on nothing /
   switches / infrastructure at 0.3, 0.5 and for all rows; switch echoes, switch regions, motor cover: class and confidence by range
B  cleanliness of the output, one line per defect with frame numbers
C  several objects: separate rows, stable ids, wrong pairings
D  external transfer (simulated radar; '~g' a competing echo 50 m in front; '~n' no radar)
E  rule checks: prepared files and where their samples come from, colour / ride-specific constants, tuned numbers, causality (a prefix run)
F  latency per stage (live networks, GPU) and the stage graph
Rows are kept per version key (the variant's own version hash + the hash of the shared modules in variants/), so a second call only scores.
Environment: HARNESS_DATA, SW_CACHE (own store), SW_CACHE_RO (read-only stores, ':' separated), X11_OUT; E30_STORE (default X11_OUT/e30);
E30_HARNESS = the eval/harness folder of another clone whose variants are to be judged (this script then imports everything from there).
The radar of the external packages is SIMULATED and their pictures beyond about 510 m are downscaled (simx.py). Never reads evaluate.py."""
import argparse, collections, glob, hashlib, importlib, json, os, re, statistics, subprocess, sys, time

os.environ.setdefault('HARNESS_SET', 'real')
HERE = os.path.expanduser(os.environ.get('E30_HARNESS') or os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)      # E30_HARNESS: the eval/harness folder of ANOTHER clone whose variants are to be judged with this script
import numpy as np

from common import *

STORE = os.environ.get('E30_STORE', os.path.join(os.environ.get('X11_OUT', os.path.join(HERE, 'out', 'step11')), 'e30'))
# ---- fixed things -------------------------------------------------------------------------------------------------------------------------
FIX_PICTURES, SEG_PICTURES = 3, 340 + 261            # the fixed point: v29_s8r at 0.30 has 3 alarm pictures on nothing in the ride's scored segments (pictures 60-399, 440-700)
FIX_S0 = FIX_PICTURES * 0.2 / (SEG_PICTURES * 0.2 / 60)                                    # = 0.30 s per minute
EXT = ['x_rg05a_A', 'x_rg05a_A~n', 'x_rg05a_B', 'x_rg05a_B~g', 'x_rg60_B', 'x_rg60_B~g', 'x_rg60_B~n', 'x_rgs29_B',                    # far persons: real pixels (05a_A), downscaled (B); walking, standing
       'x_rg11_A', 'x_rg11_A~n', 'x_rg12_A', 'x_rg12_A~n', 'x_rg13_A', 'x_rg13_A~n', 'x_rg14_A', 'x_rg14_A~n',                          # box + branch, wheelchair + upright bicycle, lying bicycle, ladder
       'x_rg46_A', 'x_rg46_A~n', 'x_rg48_A', 'x_rg48_A~n', 'x_rg57a_A', 'x_rg57a_A~n',                                                  # lying persons (a paved level crossing in view), gate
       'x_rg54_A', 'x_rg54_A~n', 'x_rg55_A']                                                                                              # nothing on the track: clear / switch / parallel
HELD = ['x_rg02a_B', 'x_rg02a_B~g', 'x_rg37_B', 'x_rg37_B~g', 'x_rg15_B', 'x_rgs34_B', 'x_rg43_A', 'x_rg43_A~n', 'x_rg47_A', 'x_rg47_A~n']
HELD_SRC = {'rg02a', 'rg02b', 'rg02', 'rg15', 'rg37', 'rgs34', 'rgs31', 'rg43', 'rg47'}
CROSS = {'rg46': (17, 38), 'rg48': (17, 26), 'rg57a': (17, 21)}      # source pictures with a paved level crossing in view (by eye: step 16's 21-38 / 21-26, widened to 17 after looking at the core's false-alarm pictures: the paving is in view from source picture 17 in all three)
UNLABELLED = {'rg12': (70, 10 ** 9)}                 # source pictures in which a real thing stands on the track that the truth does not hold: not counted for false alarms. rg12: a wheelchair stands ahead of the bicycle (seen far ahead in
                                                     # source picture 77 and near in 126-128, in the false-alarm pictures of v29_s9og and v29_s11q); the truth has the wheelchair only on the first approach
SAME_PLACE = {'the yard track and turnout of recordings 11-14': {'rg11', 'rg12', 'rg13', 'rg14'}, 'the stretch with the paved crossing of recordings 43 / 46 / 47 / 48 / 57 (DEV and HELD)': {'rg43', 'rg46', 'rg47', 'rg48', 'rg57a', 'rg57b'},        # agent D's findings (night 2): the same place in several recordings; HELD drives 43 and 47 are the DEV crossing's stretch
              'recording 05 (parts a-c, by name)': {'rg05', 'rg05a', 'rg05b', 'rg05c'}, 'recording 02 (parts a-b, by name)': {'rg02', 'rg02a', 'rg02b'}}
ONE_EACH = "In the external data the box, the ladder, the branch, the gate and the wheelchair exist in ONE recording each (11, 14, 11, 57a, 12), the upright bicycle in one (12), the lying bicycle in one (13), and there is NO switch motor in any external recording; recordings 11-14 show the same yard track and turnout, 46 / 48 / 57a the same paved crossing. The HELD drives 43 and 47 are the same stretch as 46 / 48 / 57a (same sand pile, wagons and paving; agent D's HELD read), so HELD holds NO crossing at an unseen place and the lying person of 43 lies on a stretch the DEV stores know. Whatever removes false alarms at the crossing or at the turnout (an infrastructure class, a store of 'track furniture', a threshold) is therefore place-bound: it is untested at an unseen crossing and at an unseen switch (the external switch results come from one turnout; with the crossing-paving entries taken out of the store, D measured that 86 % of those false pictures are called a thing)."
PLACES = [('switch-2 echo', 1091.49, 'switch'), ('switch-1 echo', 932.86, 'switch'), ('motor cover', 1031.0, 'infrastructure'), ('road bridge', 895.0, 'infrastructure')]   # eval/labels/objects.json; cover: common.at_switch
BANDS = [(0, 100), (100, 200), (200, 400), (400, 700), (700, 1e9)]
GENERIC = {'unknown obstacle', 'obstacle', 'object', 'unknown', 'thing'}
INFRA = {'switch', 'infrastructure', 'turnout', 'track furniture'}
NEAR_M, FAR_M, CAM_FAR_M, PREFIX = 28.0, 1000.0, 700.0, 470
V16 = dict(near=437, far=427)                        # the submitted version's headline (BOARD.md), for the ranking of findings
conf = lambda r: r['confidence']
band = lambda z: next((f'{a}+' if b > 1e8 else f'{a}-{b}') for a, b in BANDS if a <= z < b)
fm = lambda x, d=0: 'never' if x is None else f'{x:.{d}f}'


def sig_of(r):
    """the row's own stated range uncertainty (m), where the version gives one in its side data (agent B's rows: _ctx.sigma_m)"""
    v = r.get('sigma_m', (r.get('_ctx') or {}).get('sigma_m') if isinstance(r.get('_ctx'), dict) else None)
    return float(v) if isinstance(v, (int, float)) and v > 0 else None


def sig_summary(L):
    """L = [(|range error| m, sigma m, camera-only?)] -> how honest the stated sigma is"""
    out = {}
    for lab, sel in (('camera-only rows', True), ('radar-backed rows', False)):
        v = [(e, sg) for e, sg, c in L if c == sel]
        if v: q = np.array([e / sg for e, sg in v]); out[lab] = dict(n=len(v), within_1_sigma=round(float((q <= 1).mean()), 2), within_2_sigma=round(float((q <= 2).mean()), 2), median_error_m=round(float(np.median([e for e, _ in v])), 1), median_sigma_m=round(float(np.median([sg for _, sg in v])), 1))
    return out


# ---- playing ------------------------------------------------------------------------------------------------------------------------------
def variant_class(version):
    return importlib.import_module(f'variants.{version}').Variant


def version_key(version):
    C = variant_class(version); V = C(); mods = {sys.modules[k.__module__].__file__ for k in C.__mro__ if k.__module__.startswith('variants.')}
    shared = [p for p in glob.glob(os.path.join(HERE, 'variants', '*.py')) if not re.match(r'v\d', os.path.basename(p))]
    return V.version() + '-' + sha(sorted(mods | set(shared)))[:6]


def patch_ro():
    """several read-only stores in SW_CACHE_RO (':' separated); cache10 knows one"""
    try: from variants import cache10
    except ImportError: return
    ros = [os.path.expanduser(p) for p in os.environ.get('SW_CACHE_RO', '').split(':') if p]

    def _get(p, d):
        for q in [p] + [os.path.join(ro, os.path.relpath(p, d)) for ro in ros]:
            if os.path.exists(q): return np.load(q).astype(np.float32)
        return None
    cache10._get = _get


def models_loaded():
    """the image-model switch every loaded module of variants/ ended up with (dino16.MODEL is read from the environment when the module is first imported: a module imported before
    the variant's own environment is set runs another model than its store was built with; agent D's finding, night 2)"""
    out = {k.split('.', 1)[1]: getattr(m, 'MODEL') for k, m in list(sys.modules.items()) if k.startswith('variants.') and isinstance(getattr(m, 'MODEL', None), str)}
    return dict(out, D16_MODEL_env=os.environ.get('D16_MODEL'), **{k: v for k, v in os.environ.items() if 'LEAVE' in k.upper()})


def play(version, d, names):
    """(a process of its own) the rows and milliseconds per stage of every picture of these packages; NAME@K = the first K pictures only (the causality check)"""
    import explain11 as X
    R, V = X.build(version, []); patch_ro()
    for name in names:
        pn, k = (name.split('@') + [None])[:2]; t = time.time(); n = len(R.pkg(pn)['frames']); n = min(n, int(k)) if k else n
        if V.masks is None and not os.path.exists(R.pkg(pn)['frames'][0].get('lab') or ''): V.masks = 'own'      # the package's own stored masks are not on this machine: the same network's whole-frame masks of the store
        try:
            from variants import cache10
            st0 = dict(cache10.STAT)
        except Exception: cache10 = None
        x = R.play(pn, 0, n, 0); st = {k: v - st0[k] for k, v in cache10.STAT.items()} if cache10 else {}
        try:
            import torch
            dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        except Exception: dev = 'none'
        save(os.path.join(d, name + '.json'), dict(rows=[a[0] for a in x], ms=[a[1] for a in x], seconds=round(time.time() - t, 1), version=V.version(), memo=st, device=dev, models=models_loaded())); print(name, 'done', round(time.time() - t), 's', st, flush=True)


def latency(version, d, n=110, first=560, skip=10):
    """(a process of its own, GPU) the live path as live/perception_s10.py runs it: real segmenter on every picture, far crop and CLIP live, no memo"""
    for k in ('D16_CACHE', 'SW_CACHE', 'SW_CACHE_RO', 'SW_REF'): os.environ.pop(k, None)
    import torch
    import run as R
    V = variant_class(version)(); note = []
    if V.masks not in (None, 'own'): note.append(f"the variant's own mask model '{V.masks}' is replaced by the solution's whole-frame segmenter here")
    V.masks = None; V.load('m2f'); V.needs_image = True; R.VAR = V
    try:
        from variants import cache10
        cache10.install_live()
    except Exception as e: note.append(f'cache10.install_live: {e}')
    cur = {}; s0 = V.start

    def start(pk):
        s0(pk); S = V.p.seg

        def seg(f):
            t = time.perf_counter(); r = S(f); cur['seg'] = cur.get('seg', 0.0) + 1e3 * (time.perf_counter() - t)
            if cur.get('f') is not None: cur['f']['labels'], cur['f']['rail'] = r
            return r
        V.p.seg = seg
    V.start = start; f0 = V.frame

    def frame(f):
        cur['seg'] = 0.0; cur['f'] = f; rows, ms = f0(f); ms = dict(ms, segmenter=round(cur['seg'], 2)); ms['rest'] = round(ms.get('rest', 0.0) - cur['seg'], 2); return rows, ms
    V.frame = frame; x = R.play('ride', first, n, 0)[skip:]; T = collections.defaultdict(list)
    for _, ms in x:
        for k, v in ms.items():
            if isinstance(v, (int, float)): T[k].append(v)
    q = lambda v, p: round(sorted(v)[min(len(v) - 1, int(p * len(v)))], 1)
    try: apps = subprocess.run(['nvidia-smi', '--query-compute-apps=pid,used_memory', '--format=csv,noheader'], capture_output=True, text=True).stdout.strip().splitlines()
    except Exception: apps = []
    others = [a for a in apps if not a.startswith(str(os.getpid()))]
    save(os.path.join(d, 'latency.json'), dict(pictures=len(x), first=first + skip, device=torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'cpu', median={k: q(v, .5) for k, v in T.items()}, p95={k: q(v, .95) for k, v in T.items()},
                                               over_200ms=round(sum(v > 200.0 for v in T['total']) / len(x), 3), gpu_shared_with=len(others), gpu_other_processes=others, load_average=round(os.getloadavg()[0], 1), cores=os.cpu_count(), notes=note))


def run_jobs(version, d, todo, jobs, log):
    if not todo: return
    os.makedirs(d, exist_ok=True); n = lambda p: len(package(p.split('@')[0])['frames']) if '@' not in p else int(p.split('@')[1]); todo = sorted(todo, key=lambda p: -n(p)); B = [[] for _ in range(min(jobs, len(todo)))]
    for p in todo: min(B, key=lambda b: sum(n(x) for x in b)).append(p)                    # balanced by pictures
    P = [subprocess.Popen([sys.executable, os.path.abspath(__file__), '--play', version, d] + b, stdout=open(os.path.join(d, f'log{j}.txt'), 'a'), stderr=subprocess.STDOUT) for j, b in enumerate(B)]
    for p in P: p.wait()
    miss = [p for p in todo if not os.path.exists(os.path.join(d, p + '.json'))]
    if miss: log.append(f"NOT RUN (see {d}/log*.txt): {', '.join(miss)}")


# ---- the ride -----------------------------------------------------------------------------------------------------------------------------
def kind_of(pk, f, r):
    """what a ride row is on: a labelled thing's name | misplaced | a labelled place | switch region | nothing"""
    from score import near_real
    k = near_real(pk, f, r)
    if k == 'on':
        c = [(abs(row_error(o, dist(pk, o, f), r)), o['name']) for o in pk['objects'] if o['hazard'] and abs(row_error(o, dist(pk, o, f), r)) <= TOL(dist(pk, o, f))]
        return min(c)[1] if c else 'bystander'
    p = f['odo'] + r['range_m']; tol = TOL(r['range_m'])
    for name, s, _ in PLACES[:2]:                                                            # a switch echo within the assignment's tolerance is that echo, also where a worker 51 m behind it is within 10 %
        if abs(p - s) <= tol: return name
    if k == 'misplaced': return 'misplaced'
    if abs(p - PLACES[2][1]) <= max(6.0, 0.05 * r['range_m']): return 'motor cover'
    if 885.0 <= p <= 905.0: return 'road bridge'
    return 'switch region' if at_switch(pk, p) else 'nothing'


GROUP = {'switch-2 echo': 'switches', 'switch-1 echo': 'switches', 'switch region': 'switches', 'motor cover': 'infrastructure', 'road bridge': 'infrastructure', 'nothing': 'nothing'}


def fa_made_of(K, R, n_frames, thr):
    """what the false-alarm seconds at one threshold are: per row id and place -> seconds, pictures, range, confidence, classes, sources"""
    ev = collections.defaultdict(list)
    for i in range(n_frames):
        for r, k in zip(R[i], K[i]):
            if k in GROUP and r['confidence'] >= thr: ev[(r['id'], k)].append((i, r))
    out = []
    for (rid, k), v in sorted(ev.items(), key=lambda x: -len(x[1])):
        z = [r['range_m'] for _, r in v]; c = [conf(r) for _, r in v]
        out.append(dict(id=rid, on=k, seconds=round(0.2 * len(v), 1), frames=runs([i for i, _ in v]), range_m=[round(max(z)), round(min(z))], conf=[round(min(c), 2), round(max(c), 2)], classes=dict(collections.Counter(r['class'] for _, r in v)), sources=dict(collections.Counter(r['sources'] for _, r in v)),
                        in_scored_segments_s=round(0.2 * sum(1 for i, _ in v if 60 <= i <= 399 or 440 <= i <= 700), 1)))
    return out


def fa_table(K, R, n_frames, a=0, b=None, thr1=None):
    """false alarms by group at 0.3, 0.5 and for all rows: events (the same id again after more than 1 s is a new event), seconds, per minute; and the worst rows"""
    b = n_frames - 1 if b is None else b; mn = (b - a + 1) * 0.2 / 60; out = {}
    for lab_, thr in (('0.3', 0.3), ('0.5', 0.5), ('all rows', 0.0)) + ((('1x', thr1),) if thr1 is not None else ()):
        t = {}
        for g in ('nothing', 'switches', 'infrastructure', 'all'):
            ev = 0; sec = set(); last = {}
            for i in range(a, b + 1):
                for r, k in zip(R[i], K[i]):
                    if k not in GROUP or r['confidence'] < thr or (g != 'all' and GROUP[k] != g): continue
                    sec.add(i)
                    if i - last.get(r['id'], -99) > 5: ev += 1
                    last[r['id']] = i
            t[g] = dict(events=ev, seconds=round(0.2 * len(sec), 1), events_per_min=round(ev / mn, 2), s_per_min=round(0.2 * len(sec) / mn, 2))
        out[lab_] = t
    worst = sorted(((r['confidence'], i, r['id'], r['class'], round(r['range_m'], 1), k) for i in range(a, b + 1) for r, k in zip(R[i], K[i]) if k in GROUP), reverse=True)
    ev = []; seen = {}
    for c, i, rid, cls, z, k in worst:                                                       # one line per event (id, place): its most confident picture
        if (rid, k) in seen: seen[(rid, k)]['frames'].append(i); continue
        seen[(rid, k)] = e = dict(id=rid, on=k, group=GROUP[k], peak=round(c, 3), peak_frame=i, cls=cls, range_m=z, frames=[i]); ev.append(e)
    for e in ev:
        fr = sorted(e.pop('frames')); e['first_frame'], e['last_frame'], e['pictures'] = fr[0], fr[-1], len(fr); e['classes'] = dict(collections.Counter(r['class'] for i in fr for r, k in zip(R[i], K[i]) if r['id'] == e['id'] and k == e['on']))
    return out, ev, round(mn, 2)


def by_range(seq):
    """seq = [(i, z, rows)] -> per range band: rows, classes, confidence min / median / max"""
    out = {}
    for a, b in BANDS:
        rr = [r for i, z, rows in seq if a <= z < b for r in rows]
        if rr: c = sorted(conf(r) for r in rr); out[band(a)] = dict(rows=len(rr), classes=dict(collections.Counter(r['class'] for r in rr).most_common()), conf=[round(c[0], 3), round(c[len(c) // 2], 3), round(c[-1], 3)])
    return out


def clean(name, seq, odo, real=True):
    """the cleanliness of one object's rows. seq = [(i, z, rows)] for the pictures in which the object is ahead. -> (figures, [(severity, text)])"""
    first = next((k for k, (i, z, rows) in enumerate(seq) if rows), None); D = []
    if first is None: return dict(name=name, pictures_with_row=0), D
    s = seq[first:]; prim = [(i, z, max(rows, key=conf) if rows else None, len(rows)) for i, z, rows in s]; have = [(i, z, m) for i, z, m, n in prim if m is not None]
    S = lambda a, b: a if real else b                                                           # severity: defects on a real thing weigh more than on an echo / place
    # class
    ch = [(b[0], a[2]['class'], b[2]['class'], b[1]) for a, b in zip(have, have[1:]) if a[2]['class'] != b[2]['class']]; settle = round((ch[-1][0] - have[0][0]) * 0.2, 1) if ch else 0.0
    if len(ch) >= 2: D.append((S('major' if len(ch) >= 4 else 'minor', 'minor'), f"{name}: the class changes {len(ch)} times (settles {settle:.0f} s after the first row, at {ch[-1][3]:.0f} m): " + ', '.join(f"{a}->{b} @{i}" for i, a, b, z in ch[:8]) + (' ...' if len(ch) > 8 else '')))
    # confidence
    jumps = [(b[0], round(conf(a[2]), 2), round(conf(b[2]), 2)) for a, b in zip(have, have[1:]) if b[0] - a[0] == 1 and abs(conf(b[2]) - conf(a[2])) > 0.2]
    if jumps: D.append((S('major' if len(jumps) >= 3 else 'minor', 'minor'), f"{name}: confidence jumps by more than 0.2 between two pictures {len(jumps)} times: " + ', '.join(f"{a}->{b} @{i}" for i, a, b in jumps[:8]) + (' ...' if len(jumps) > 8 else '')))
    c = [(i, conf(m), z) for i, z, m in have]; drops = []; peak = low = c[0]
    for x in c[1:]:
        if x[1] < low[1]: low = x
        if x[1] >= peak[1] or (peak[1] - low[1] >= 0.1 and x[1] - low[1] >= 0.05):
            if peak[1] - low[1] >= 0.1: drops.append((peak[0], low[0], round(peak[1], 2), round(low[1], 2), round(low[2])))
            peak = low = x
    if peak[1] - low[1] >= 0.1: drops.append((peak[0], low[0], round(peak[1], 2), round(low[1], 2), round(low[2])))
    if drops:
        big = max(drops, key=lambda d: d[2] - d[3]); D.append((S('major' if big[2] - big[3] >= 0.3 else 'minor', 'minor'), f"{name}: confidence falls while the train approaches, {len(drops)} drops of 0.1 or more; largest {big[2]}->{big[3]} over pictures {big[0]}-{big[1]} (at {big[4]} m): " + ', '.join(f"{a}->{b} @{i}-{j}" for i, j, a, b, z in drops[:6]) + (' ...' if len(drops) > 6 else '')))
    down = sum(1 for a, b in zip(c, c[1:]) if b[0] - a[0] == 1 and b[1] - a[1] < -0.02)
    # range against the odometer
    pl = [(i, odo[i] + m['range_m'], (sig_of(m) or 0.0) if 'radar' not in m['sources'] else 0.0) for i, z, m in have]; st = [(b[0], b[1] - a[1], b[2]) for a, b in zip(pl, pl[1:]) if b[0] - a[0] == 1]; sd = mx = 0.0
    if st:
        v = np.array([x for _, x, _ in st]); sd = float(1.4826 * np.median(np.abs(v - np.median(v)))); k = int(np.argmax(np.abs(v))); mx = float(v[k]); big = [(i, round(x, 1)) for i, x, sg in st if abs(x) > max(2.0, 2.0 * sg)]      # a camera-only row may move within 2 of its own stated sigmas
        if big: D.append((S('major' if any(abs(x) > 5 for _, x in big) else 'minor', 'minor'), f"{name}: the range steps by more than 2 m against the odometer in {len(big)} pictures: " + ', '.join(f"{x:+.1f} m @{i}" for i, x in big[:8]) + (' ...' if len(big) > 8 else '')))
    # identity, duplicates, gaps
    ids = [(b[0], a[2]['id'], b[2]['id']) for a, b in zip(have, have[1:]) if a[2]['id'] != b[2]['id']]
    if ids: D.append((S('major', 'minor'), f"{name}: the row's id changes {len(ids)} times: " + ', '.join(f"{a}->{b} @{i}" for i, a, b in ids[:8]) + (' ...' if len(ids) > 8 else '')))
    dup = [i for i, z, m, n in prim if n >= 2]
    if dup: D.append((S('major' if len(dup) > 5 else 'minor', 'minor'), f"{name}: two or more rows on it in {len(dup)} pictures ({runs(dup)})"))
    gaps = []; g = []
    for i, z, m, n in prim:
        if m is None: g.append(i)
        elif g: gaps.append(g); g = []
    tail = g                                                                                 # no row from here to the end of its view
    lg = [x for x in gaps if len(x) > 5]
    if lg: D.append((S('major', 'minor'), f"{name}: {len(lg)} gaps of more than 1 s after its first row: " + ', '.join(f"{x[0]}-{x[-1]}" for x in lg[:8])))
    sg = [x for x in gaps if len(x) <= 5]
    if sg: D.append(('minor', f"{name}: {len(sg)} short gaps (1 s or less): " + ', '.join(f"{x[0]}-{x[-1]}" if len(x) > 1 else str(x[0]) for x in sg[:10]) + (' ...' if len(sg) > 10 else '')))
    if len(tail) > 5 and real: D.append(('major', f"{name}: no row in its last {len(tail)} pictures in view ({tail[0]}-{tail[-1]}, from {s[len(s) - len(tail)][1]:.0f} m)"))
    return dict(name=name, pictures_with_row=len(have), of=len(s), first_row_m=round(have[0][1], 1), first_row_frame=have[0][0], classes=dict(collections.Counter(m['class'] for _, _, m in have).most_common()), class_changes=len(ch), settle_s=settle,
                conf_jumps=len(jumps), conf_drops=len(drops), largest_drop=round(max((d[2] - d[3] for d in drops), default=0.0), 2), pictures_falling=down, range_step_sd_m=round(sd, 3), range_step_max_m=round(mx, 2),
                id_switches=len(ids), ids=sorted({m['id'] for _, _, m in have}), duplicate_pictures=len(dup), gaps_over_1s=len(lg), short_gaps=len(sg), tail_missing=len(tail)), D


def runs(idx):
    """pictures as ranges: 12-15, 18, 30-41"""
    out = []; a = b = None
    for i in sorted(idx):
        if a is None: a = b = i
        elif i == b + 1: b = i
        else: out.append((a, b)); a = b = i
    if a is not None: out.append((a, b))
    return ', '.join(f'{x}-{y}' if y > x else str(x) for x, y in out[:8]) + (' ...' if len(out) > 8 else '')


def format_checks(R, D):
    """the assignment's row rules and the global row figures"""
    per = collections.Counter(len(r) for r in R); cls = collections.Counter(r['class'] for rows in R for r in rows); src = collections.Counter(r['sources'] for rows in R for r in rows)
    over = [i for i, r in enumerate(R) if len(r) > 10]; dup = [i for i, r in enumerate(R) if len({x['id'] for x in r}) < len(r)]
    bad = [i for i, rows in enumerate(R) for r in rows if not r['class'] or not r['sources'] or ',' in r['class'] or ',' in r['sources'] or not (0.0 <= r['confidence'] <= 1.0) or not np.isfinite(r['range_m']) or r['range_m'] < 0]
    if over: D.append(('blocker', f"more than 10 rows in {len(over)} pictures ({runs(over)}): the injector rejects them"))
    if dup: D.append(('blocker', f"the same object_id twice in one picture in {len(dup)} pictures ({runs(dup)})"))
    if bad: D.append(('blocker', f"malformed rows (empty or comma in class / sources, confidence outside 0-1, negative range) in pictures {runs(sorted(set(bad)))}"))
    close = [i for i, rows in enumerate(R) if any(abs(a['range_m'] - b['range_m']) <= max(3.0, 0.01 * a['range_m']) for k, a in enumerate(rows) for b in rows[k + 1:])]
    if close: D.append(('minor', f"two rows within 3 m (or 1 %) of each other in {len(close)} pictures ({runs(close)}): one thing reported twice, or two things the range cannot tell apart"))
    near = [(i, r) for i, rows in enumerate(R) for r in rows if r['range_m'] < NEAR_M]; far = [(i, r) for i, rows in enumerate(R) for r in rows if r['range_m'] > FAR_M]
    return dict(rows=sum(len(r) for r in R), pictures_with_two_rows_within_3m=len(close), rows_per_picture={str(k): v for k, v in sorted(per.items())}, max_rows=max(per), classes=dict(cls.most_common()), sources=dict(src.most_common()),
                nearer_than_28m=dict(rows=len(near), ids=dict(collections.Counter(r['id'] for _, r in near)), min_m=round(min((r['range_m'] for _, r in near), default=0.0), 1), frames=runs({i for i, _ in near}), alarm_rows=sum(conf(r) >= 0.3 for _, r in near)),
                beyond_1000m=dict(rows=len(far), ids=dict(collections.Counter(r['id'] for _, r in far)), max_m=round(max((r['range_m'] for _, r in far), default=0.0), 1), frames=runs({i for i, _ in far}), alarm_rows=sum(conf(r) >= 0.3 for _, r in far)))


def radar_state(pk):
    """per picture: [(track id, place on the line = odometer at the track's last measurement + range, seconds since that measurement)] of the newest report at or before the picture"""
    rep = load(pk['radar']) if pk.get('radar') else []; out = []; k = -1; ft = [f['t'] for f in pk['frames']]; fo = [f['odo'] for f in pk['frames']]
    for f in pk['frames']:
        while k + 1 < len(rep) and rep[k + 1]['time_ms'] <= f['t']: k += 1
        out.append([] if k < 0 else [(d['track_id'], float(np.interp(min(d['last_update_time_ms'], rep[k]['time_ms']), ft, fo)) + d['range_m'], (f['t'] - d['last_update_time_ms']) / 1e3) for d in rep[k]['detections']])      # a track that is no longer measured repeats its last range: its place is where it was measured
    return out


def source_checks(pk, R, K, D, real_names):
    """'sources' against the evidence that can exist (by place on the line, whatever the row ids are), and rows that outlive it"""
    RS = radar_state(pk); n = sum(len(r) for r in R); no_track = []; cam_far = []; cam_near = []; hidden = []; stale = collections.defaultdict(list); life = collections.defaultdict(list); only = collections.Counter()
    for i, rows in enumerate(R):
        odo = pk['frames'][i]['odo']
        for r, k in zip(rows, K[i]):
            near = [t for t in RS[i] if abs(odo + r['range_m'] - t[1]) <= TOL(r['range_m']) + 2.0]; life[r['id']].append(i)
            if 'radar' in r['sources'] and not near: no_track.append(i)
            if 'radar' not in r['sources'] and any(t[2] <= 2.5 for t in near): hidden.append(i)
            if 'camera' in r['sources'] and r['range_m'] > CAM_FAR_M: cam_far.append(i)
            if 'camera' in r['sources'] and r['range_m'] < NEAR_M: cam_near.append(i)
            if near and min(t[2] for t in near) > 5.0: stale[r['id']].append((i, min(t[2] for t in near), r['confidence'], k))
            if not near: only[r['id']] += 1
    if no_track: D.append(('major', f"'sources' names the radar on {len(no_track)} rows with no radar track at their place in the newest report (pictures {runs(set(no_track))})"))
    if hidden: D.append(('minor', f"'sources' leaves the radar out on {len(hidden)} rows that lie on a freshly measured radar track (pictures {runs(set(hidden))})"))
    if cam_far: D.append(('major' if len(cam_far) > 0.2 * n else 'minor', f"'sources' names the camera on {len(cam_far)} rows beyond {CAM_FAR_M:.0f} m ({100 * len(cam_far) / max(n, 1):.0f} % of all rows), where a person is under 12 px and the far crop does not look (pictures {runs(set(cam_far))})"))
    if cam_near: D.append(('minor', f"'sources' names the camera on {len(cam_near)} rows nearer than {NEAR_M:.0f} m, below the picture's lower edge (pictures {runs(set(cam_near))})"))
    S = {}
    for rid, v in stale.items():
        S[rid] = dict(rows=len(v), first_frame=v[0][0], last_frame=v[-1][0], longest_s=round(max(x[1] for x in v), 1), on=collections.Counter(x[3] for x in v).most_common(1)[0][0], conf_last=round(v[-1][2], 3))
        D.append(('minor', f"row {rid} ({S[rid]['on']}) is carried for {len(v)} pictures ({v[0][0]}-{v[-1][0]}) after the radar's last measurement of the track at its place, up to {S[rid]['longest_s']:.0f} s stale" + ('' if S[rid]['on'] in real_names else ': it outlives its evidence unless the camera holds it')))
    blips = {rid: v for rid, v in life.items() if len(v) < 3 and only.get(rid, 0) == len(v)}
    if blips: D.append(('minor', f"{len(blips)} camera-only ids live for 1-2 pictures only: " + ', '.join(f"{rid} @{v[0]}" for rid, v in list(blips.items())[:10]) + (' ...' if len(blips) > 10 else '')))
    return dict(radar_named_without_track=len(no_track), radar_left_out=len(hidden), camera_named_beyond_700m=len(cam_far), camera_named_under_28m=len(cam_near), stale=S, short_lived_ids=len(blips), ids=len(life), ids_never_on_a_radar_track=sum(1 for rid, v in life.items() if only.get(rid, 0) == len(v)))


def ride(R, D, log):
    import ride_person_metric as M
    pk = package('ride'); F = pk['frames']; n = len(F); odo = [f['odo'] for f in F]; S = subset(); out = {}
    if len(R) < n: log.append(f'ride: {len(R)} of {n} pictures'); R = R + [[] for _ in range(n - len(R))]
    w0 = M.whole; M.whole = lambda v, pn, k: R if pn == 'ride' else None
    try: v = M.version('x')
    finally: M.whole = w0
    fa = lambda v_, t: M.rate(v_['ride_F'], v_['ride_min'], t)[1]; pts = []
    for k in (0.5, 1.0, 2.0):
        th = M.matched(v, k * FIX_S0, fa); x = M.at(v, th) if th is not None else None; g = lambda w, j: None if x is None else x[2][w][j][0]
        pts.append(dict(x=k, thr=th, near_classified=g('person_near', 0), far_classified=g('person_far', 0), near_detected=g('person_near', 1), far_detected=g('person_far', 1), fa_s_per_min_segments=None if th is None else round(fa(v, th), 2)))
    R2 = [[x for x in rows if x['class'] not in INFRA] for rows in R]
    if any(len(a_) != len(b_) for a_, b_ in zip(R, R2)):                                     # second reading: a row named switch / infrastructure is information, not an alarm
        M.whole = lambda v_, pn, k: R2 if pn == 'ride' else None
        try: v2 = M.version('x')
        finally: M.whole = w0
        p2 = []
        for k in (0.5, 1.0, 2.0):
            th = M.matched(v2, k * FIX_S0, fa); x = M.at(v2, th) if th is not None else None; g = lambda w, j: None if x is None else x[2][w][j][0]
            p2.append(dict(x=k, thr=th, near_classified=g('person_near', 0), far_classified=g('person_far', 0), near_detected=g('person_near', 1), far_detected=g('person_far', 1)))
        out['headline_infra_rows_not_alarms'] = p2
    out['headline'] = pts; thr1 = pts[1]['thr'] if pts[1]['thr'] is not None else 0.30; out['thr_1x'] = thr1; x3 = M.at(v, 0.30); out['at_0.30'] = dict(near_classified=x3[2]['person_near'][0][0], far_classified=x3[2]['person_far'][0][0], near_detected=x3[2]['person_near'][1][0], far_detected=x3[2]['person_far'][1][0], wrong_person_events_per_min=round(x3[3][0], 2))
    K = [[kind_of(pk, f, r) for r in rows] for f, rows in zip(F, R)]
    # the same headline with the threshold matched on the FULL false-alarm count (every picture; a row on a switch echo is that echo also where a worker is within 10 % behind it)
    mn_all = n * 0.2 / 60; hf = []
    def sec_all(th): return 0.2 * sum(1 for i in range(n) if any(k in GROUP and conf(r_) >= th for r_, k in zip(R[i], K[i]))) / mn_all
    SA = {th: sec_all(th) for th in M.TH}
    for k in (0.5, 1.0, 2.0):
        bad = [t for t in M.TH if SA[t] > k * FIX_S0 + 1e-9]; th = next((t for t in M.TH if not bad or t > bad[-1]), None); x = M.at(v, th) if th is not None else None; g = lambda w, j: None if x is None else x[2][w][j][0]
        hf.append(dict(x=k, thr=th, near_classified=g('person_near', 0), far_classified=g('person_far', 0), near_detected=g('person_near', 1), far_detected=g('person_far', 1)))
    out['headline_full_count'] = hf
    # every labelled thing: the workers, the tripod
    vis = {q['object']: q['visible'] for q in S['sequences'] if q['package'] == 'ride'}; things = {}; seqs = {}
    for o in pk['objects']:
        win = vis.get(o['name'], [[0, n - 1]]); idx = [i for i in range(win[0][0], n) if dist(pk, o, F[i]) > 0]; seq = [(i, dist(pk, o, F[i]), [r for r, k in zip(R[i], K[i]) if k == o['name']]) for i in idx]; seqs[o['name']] = seq      # to the end of the ride: the last pictures count for the cleanliness
        sv = [s for s in seq if any(a <= s[0] <= b for a, b in win)]; z = [s[1] for s in sv]; best = [max(rows, key=conf) if rows else None for _, _, rows in sv]; d = {}
        for lab, th in (('any row', 0.0), ('0.30', 0.30), ('1x', thr1), ('0.50', 0.50)):
            d[lab] = dict(detected_m=M.lasting([m is not None and conf(m) >= th for m in best], z)[0], first_m=next((round(zz, 1) for m, zz in zip(best, z) if m is not None and conf(m) >= th), None))
            if o['cls'] == 'person': d[lab]['classified_m'] = M.lasting([m is not None and conf(m) >= th and m['class'] == 'person' for m in best], z)[0]
        nm = [(zz, m['class']) for m, zz in zip(best, z) if m is not None and m['class'] not in GENERIC]
        things[o['name']] = dict(cls=o['cls'], in_view_m=[round(z[0]), round(z[-1])], detection=d, first_specific_class=(dict(cls=nm[0][1], at_m=round(nm[0][0])) if nm else None), by_range=by_range(seq))
        c, dd = clean(o['name'], seq, odo); things[o['name']]['clean'] = c; D += dd
    SGr = [(abs(r['range_m'] - z_), sig_of(r), 'radar' not in r['sources']) for seq_ in seqs.values() for i, z_, rows in seq_ for r in rows if sig_of(r)]
    out['sigma'] = sig_summary(SGr); out['things'] = things
    # the places that are no hazard: switch echoes, switch regions, motor cover, bridge
    places = {}
    for name in ('switch-2 echo', 'switch-1 echo', 'motor cover', 'road bridge', 'switch region', 'nothing', 'misplaced'):
        seq = [(i, max(r['range_m'] for r in rr), rr) for i in range(n) for rr in [[r for r, k in zip(R[i], K[i]) if k == name]] if rr]
        if not seq: places[name] = dict(rows=0); continue
        flat = [(i, r) for i, _, rr in seq for r in rr]; al = [(i, r) for i, r in flat if conf(r) >= 0.3]
        places[name] = dict(rows=len(flat), pictures=len(seq), frames=runs([i for i, _, _ in seq]), ids=dict(collections.Counter(r['id'] for _, r in flat)), alarm_rows=len(al), alarm_classes=dict(collections.Counter(r['class'] for _, r in al)), peak=round(max(conf(r) for _, r in flat), 3),
                            by_range={k_: v_ for k_, v_ in by_range([(i, r['range_m'], [r]) for i, r in flat]).items()})
        if name in ('switch-2 echo', 'switch-1 echo', 'motor cover'):
            s = next(p[1] for p in PLACES if p[0] == name); first = min(i for i, _, _ in seq); sq = [(i, s - odo[i], [r for r, k in zip(R[i], K[i]) if k == name]) for i in range(first, n) if s - odo[i] > 0]
            c, dd = clean(name, sq, odo, real=False); places[name]['clean'] = c; D += dd
    out['places'] = places
    out['false_alarms'], out['fa_events'], out['minutes'] = fa_table(K, R, n, thr1=thr1)
    out['fa_made_of'] = {'0.30': fa_made_of(K, R, n, 0.30), '1x': fa_made_of(K, R, n, thr1)}
    out['fa_board_rule'] = {'0.30': round(fa(v, 0.30), 2), '1x': round(fa(v, thr1), 2)}                # the board's rule: scored segments only, rows within 10 % of a worker not counted
    out['format'] = format_checks(R, D); out['sources'] = source_checks(pk, R, K, D, {o['name'] for o in pk['objects']}); real = {o['name'] for o in pk['objects']}
    nr = [(i, r, k) for i in range(n) for r, k in zip(R[i], K[i]) if r['range_m'] < NEAR_M]; out['format']['nearer_than_28m'].update(on_a_labelled_thing=sum(k in real for _, _, k in nr), on_other=dict(collections.Counter(k for _, _, k in nr if k not in real)),
                                                                                                                                   other_alarm_rows=sum(conf(r) >= 0.3 for _, r, k in nr if k not in real), other_frames=runs({i for i, _, k in nr if k not in real}))
    # C: several objects
    prim = {nm: {i: max(rows, key=conf) for i, z, rows in seq if rows} for nm, seq in seqs.items()}; A, B, T = prim.get('person_near', {}), prim.get('person_far', {}), prim.get('tripod', {})
    st2 = max(min(A, default=n), min(B, default=n)); st3 = max(st2, min(T, default=n))                    # from the picture in which the last of them has its first row
    both_view = [i for i in range(st2, 715)]; sep2 = [i for i in both_view if i in A and i in B and A[i]['id'] != B[i]['id']]
    all3 = [i for i in range(st3, 715)]; sep3 = [i for i in all3 if i in A and i in B and i in T and len({A[i]['id'], B[i]['id'], T[i]['id']}) == 3]
    echo = {i for i in range(n) if 'switch-2 echo' in K[i]}; sep_e = [i for i in echo if i in A and i in B and A[i]['id'] != B[i]['id']]
    owner = collections.defaultdict(set)
    for nm, p in prim.items():
        for i, m in p.items(): owner[m['id']].add(nm)
    for nm in ('switch-2 echo', 'switch-1 echo', 'motor cover'):
        for i in range(n):
            for r, k in zip(R[i], K[i]):
                if k == nm: owner[r['id']].add(nm)
    shared = {rid: sorted(v) for rid, v in owner.items() if len(v) > 1}
    wrongp = collections.defaultdict(list)
    for i in range(n):
        for r, k in zip(R[i], K[i]):
            if r['class'] == 'person' and k not in ('person_near', 'person_far', 'bystander'): wrongp[k].append((i, conf(r)))
    infra_real = collections.defaultdict(list)
    for i in range(n):
        for r, k in zip(R[i], K[i]):
            if r['class'] in INFRA and k in ('person_near', 'person_far', 'tripod'): infra_real[k].append(i)
    mis = [(i, r['id']) for i in range(n) for r, k in zip(R[i], K[i]) if k == 'misplaced' and conf(r) >= 0.3]
    out['several'] = dict(from_picture=[st2, st3], workers_separate_rows=[len(sep2), len(both_view)], workers_and_tripod_separate=[len(sep3), len(all3)], with_switch2_echo_row_workers_separate=[len(sep_e), len(echo)], ids_used_on_more_than_one_thing=shared,
                          person_on_non_person={k: dict(rows=len(v), alarm_rows=sum(c >= 0.3 for _, c in v), frames=runs([i for i, _ in v]), peak=round(max(c for _, c in v), 3)) for k, v in wrongp.items()},
                          infra_class_on_real_thing={k: dict(rows=len(v), frames=runs(v)) for k, v in infra_real.items()}, misplaced_alarm_rows=len(mis), misplaced_frames=runs({i for i, _ in mis}))
    for rid, v in shared.items(): D.append(('major', f"id {rid} is the row of more than one thing over the ride: {', '.join(v)}"))
    for k, v in wrongp.items():
        al = [i for i, c in v if c >= 0.3]
        kn = 'a real thing at the wrong distance' if k == 'misplaced' else 'the ' + k if k != 'nothing' else 'nothing'
        if al: D.append(('major', f"wrong pairing: 'person' at alarm level on {kn} in {len(al)} pictures ({runs(al)}), peak {max(c for _, c in v):.2f}"))
        elif v: D.append(('minor', f"'person' below alarm level on {kn} in {len(v)} pictures ({runs([i for i, _ in v])})"))
    for k, v in infra_real.items(): D.append(('blocker', f"a real thing is named infrastructure: {k} in {len(v)} pictures ({runs(v)})"))
    if len(sep2) < 0.9 * len(both_view): D.append(('major' if len(sep2) < 0.5 * len(both_view) else 'minor', f"the two workers have separate rows in {len(sep2)} of {len(both_view)} pictures from the first row of the later one to 40 m (pictures {st2}-714)"))
    return out, K, seqs


# ---- external -----------------------------------------------------------------------------------------------------------------------------
def xzone(pk, f):
    c = CROSS.get(pk['sim']['src']); return 'crossing' if c and c[0] <= f.get('src', -1) <= c[1] else f.get('zone', 'unlabelled')


def place_of(src, store):
    """(place name, whether a version's store holds this place): none = the version has no store with a source list | other = another recording of the same place is
    in the store (leaving the played recording out does not remove the place) | own = only the played recording itself | no = the place is not in the store"""
    name, grp = next(((n, g) for n, g in SAME_PLACE.items() if src in g), (src, {src})); st = set(x for x in store if x != '__leave_place__')
    if '__leave_place__' in store and src in st: return name, 'out'                         # the store leaves out every entry of the played PLACE; it finds the place by the played recording's OWN entries, so a recording with none (HELD 43, 47) leaves nothing out
    return name, ('none' if not st else 'other' if (grp - {src}) & st else 'own' if src in st else 'no')


def xscore(pn, R, thr, D, store=()):
    """one external package at one threshold -> (things, package figures). As quickx.score / dino16.sys_score, plus wrong names, infrastructure names on a real thing,
    false alarms by zone in events and seconds, and the cleanliness of each thing's rows."""
    import ride_person_metric as M
    pk = package(pn); F = pk['frames']; N = min(len(F), len(R)); g = pk['geometry']; z0 = g['F_FOOT'] / (717.0 - g['V_H']); zt = lambda o, i: o['z'].get(str(i)); cond = '~' + pn.split('~')[1] if '~' in pn else ''
    zmin = [z0 if f.get('scale', 1.0) >= 0.9 else 1.15 * z0 / f['scale'] for f in F]; near = lambda r, ws, tol: any(w is not None and w[0] - tol(w[0]) <= r['range_m'] <= w[1] + tol(w[1]) for w in ws)
    # The truth range of a thing that is not the nearest one of its package is not consistent with the train's motion (the picture is scaled so that the NEAREST thing comes 1.72 m nearer per
    # picture; a farther thing then comes nearer too fast inside one source picture and jumps back at the next: x_rg11 box, x_rg12 bicycle and the switch echoes of 11 / 13 jump by up to 20-35 m;
    # agent B's finding, checked here). For such a thing a row counts when it lies between the per-picture truth and the motion-consistent place (median of range + odometer), plus the tolerance.
    fit = {}
    for o in pk['objects'] + pk.get('echoes', []):
        ks = [i for i in range(N) if zt(o, i) is not None]; s_ = np.array([zt(o, i) + F[i]['odo'] for i in ks]) if ks else np.zeros(1); fit[o['name']] = (float(np.median(s_)), float(np.std(s_)))
    def win(o, i):
        z = zt(o, i)
        if z is None: return None
        med, sd = fit[o['name']]
        return (z, z) if sd <= 0.5 else tuple(sorted((z, med - F[i]['odo'])))
    pw = lambda zs: [(z, z) for z in zs if z is not None]
    fa = collections.defaultdict(set); mis = collections.defaultdict(set); ev = collections.Counter(); last = {}; mins = collections.Counter(); wp = collections.Counter(); wlast = {}; infra = []; worst = None; odo = [f['odo'] for f in F]
    un = UNLABELLED.get(pk['sim']['src']); skipped = 0; mis2 = set(); SG = []
    for i in range(N):
        f = F[i]
        if un and un[0] <= f.get('src', -1) <= un[1]: skipped += 1; continue
        for r in R[i]:                                                                       # the stated sigma against the actual range error, for rows that are at a real thing (within 30 %)
            sg = sig_of(r); ws = [w_ for w_ in [win(o, i) for o in pk['objects']] + [(z_, z_) for z_ in f.get('people', [])] if w_ is not None]
            if sg and ws:
                e = min(0.0 if w_[0] <= r['range_m'] <= w_[1] else min(abs(r['range_m'] - w_[0]), abs(r['range_m'] - w_[1])) for w_ in ws); zr = min(ws, key=lambda w_: abs(r['range_m'] - w_[0]))[0]
                if e <= max(30.0, 0.30 * zr): SG.append((e, sg, 'radar' not in r['sources']))
        zn = xzone(pk, f); mins[zn] += 0.2 / 60; oz = [win(o, i) for o in pk['objects']]; pz = [win(o, i) for o in pk['objects'] if o['cls'] == 'person'] + pw(f.get('people', [])); gz = [win(e, i) for e in pk.get('echoes', [])]
        for r in R[i]:
            if r['class'] in INFRA and near(r, oz, TOL): infra.append(i)
            if r['confidence'] < thr or r['range_m'] < zmin[i]: continue
            if r['class'] == 'person' and not near(r, pz, WIDE):
                if i - wlast.get(r['id'], -99) > 5: wp[zn] += 1
                wlast[r['id']] = i
            if not near(r, oz + pw(f.get('people', [])) + gz, WIDE):
                sg = sig_of(r) if 'radar' not in r['sources'] else None
                if near(r, oz + pw(f.get('people', [])), lambda z: max(30.0, 0.30 * z, 3.0 * (sg or 0.0))):
                    mis[zn].add(i)
                    if sg and near(r, oz + pw(f.get('people', [])), lambda z: 2.0 * sg): mis2.add(i)
                    continue      # a real thing is there, the row's range is 10-30 % off (a camera-only range on another camera): counted apart, not as an alarm on nothing
                fa[zn].add(i)
                if i - last.get(r['id'], -99) > 5: ev[zn] += 1
                last[r['id']] = i
                if worst is None or conf(r) > worst[0]: worst = (conf(r), i, r['id'], r['class'], round(r['range_m'], 1), zn)
    things = []
    for o in pk['objects']:
        idx = [i for i in range(N) if zt(o, i) is not None and zt(o, i) >= max(40.0, zmin[i])]
        if not idx: continue
        z = [zt(o, i) for i in idx]; rr = [[r for r in R[i] if near(r, [win(o, i)], TOL)] for i, zz in zip(idx, z)]; best = [max(x, key=conf) if x else None for x in rr]
        det = [m is not None and conf(m) >= thr for m in best]; cl = [h and m['class'] == o['cls'] for h, m in zip(det, best)]; d = M.lasting(det, z)[0]; lost = None; run = 0; seen = False
        for i, zz, h in zip(idx, z, det):                                                    # lost = inside 200 m, after its first alarm picture there, a miss run over 1 s (quickx counts from the lasting distance, where by the lasting rule no such run can exist)
            seen = seen or (h and zz <= 200.0)
            if not seen: continue
            run = 0 if h else run + 1
            if run > 5 and zz <= 200.0 and lost is None: lost = (i, round(zz))
        wn = collections.Counter(m['class'] for h, m in zip(det, best) if h and m['class'] != o['cls'] and m['class'] not in GENERIC)
        d3 = [m is not None and conf(m) >= 0.30 for m in best]; at030 = dict(detected_m=M.lasting(d3, z)[0], first_m=next((round(zz) for h, zz in zip(d3, z) if h), None), classified_m=M.lasting([h and m['class'] == o['cls'] for h, m in zip(d3, best)], z)[0])
        nm = f"{pn} {o['cls']}{' (lying)' if o['kind'] == 'object' and o['cls'] == 'person' else ''}"; c, dd = clean(nm, list(zip(idx, z, rr)), odo)          # the lines go to eval30.json only; the findings get one line per kind of defect (external())
        things.append(dict(package=pn, cond=cond, truth_jump_sd_m=round(fit[o['name']][1], 1), place=place_of(pk['sim']['src'], store)[0], place_in_store=place_of(pk['sim']['src'], store)[1], name=o['name'], cls=o['cls'], kind=o['kind'], lying=o['w'] > 1.5 * o['h'], pixels='real' if all(F[i].get('kind', 'real') == 'real' for i in idx) else 'simulated', from_m=round(z[0]), to_m=round(z[-1]),
                           detected_m=d, first_alarm_m=next((round(zz) for h, zz in zip(det, z) if h), None), first_row_m=next((round(zz) for m, zz in zip(best, z) if m is not None), None), classified_m=M.lasting(cl, z)[0],
                           first_named_m=next((round(zz) for h, zz in zip(cl, z) if h), None), alarm_share=round(float(np.mean(det)), 2), names_at_alarm=dict(collections.Counter(m['class'] for h, m in zip(det, best) if h).most_common()),
                           wrong_names=dict(wn), at_030=at030, lost200_frame=lost, class_changes=c.get('class_changes', 0), id_switches=c.get('id_switches', 0), duplicate_pictures=c.get('duplicate_pictures', 0), conf_drops=c.get('conf_drops', 0), conf_jumps=c.get('conf_jumps', 0),
                           largest_drop=c.get('largest_drop', 0.0), range_step_max_m=c.get('range_step_max_m', 0.0), defect_lines=[t for _, t in dd],
                           frame_100m=min(idx, key=lambda i: abs(zt(o, i) - 100.0)), frame_first=idx[0]))
    EC = []                                                                                  # echoes with no thing behind them (a labelled switch echo, the competing echo): what the rows on them say
    for e in pk.get('echoes', []):
        v_ = [(i, r) for i in range(N) if win(e, i) is not None and zt(e, i) >= max(20.0, zmin[i]) for r in R[i] if near(r, [win(e, i)], TOL) and not near(r, [win(o_, i) for o_ in pk['objects']], TOL)]
        if not v_: EC.append(dict(package=pn, kind=e['kind'], rows=0)); continue
        a3 = [(i, r) for i, r in v_ if conf(r) >= 0.30]; at = [(i, r) for i, r in v_ if conf(r) >= thr]
        EC.append(dict(package=pn, kind=e['kind'], rows=len(v_), classes=dict(collections.Counter(r['class'] for _, r in v_).most_common()), peak=round(max(conf(r) for _, r in v_), 2), alarm_pictures_030=len({i for i, _ in a3}), range_030=[round(max(r['range_m'] for _, r in a3)), round(min(r['range_m'] for _, r in a3))] if a3 else None,
                       classes_030=dict(collections.Counter(r['class'] for _, r in a3).most_common()), alarm_pictures_1x=len({i for i, _ in at}), range_1x=[round(max(r['range_m'] for _, r in at)), round(min(r['range_m'] for _, r in at))] if at else None, classes_1x=dict(collections.Counter(r['class'] for _, r in at).most_common())))
    P = dict(package=pn, cond=cond, src=pk['sim']['src'], echoes=EC, pictures_not_counted=skipped, sigma=SG, misplaced_within_2_sigma_s=round(0.2 * len(mis2), 1), minutes={k: round(v, 3) for k, v in mins.items()}, fa_s={k: round(0.2 * len(v), 1) for k, v in fa.items()}, misplaced_s={k: round(0.2 * len(v), 1) for k, v in mis.items()}, fa_events=dict(ev), wrong_person_events=dict(wp), infra_on_real=len(infra), infra_on_real_frames=runs(set(infra)),
             worst_fa=worst, rows=sum(len(r) for r in R[:N]), max_rows=max((len(r) for r in R[:N]), default=0))
    return things, P


def external(rowsof, names, thr, D, log, store=()):
    T, P = [], []
    for pn in names:
        R = rowsof(pn)
        if R is None: log.append(f'external: {pn} not run'); continue
        t, p = xscore(pn, R, thr, D, store); T += t; P.append(p)
    out = dict(thr=thr, things=T, packages=P, summary={}, store_sources=sorted(x for x in store if x != '__leave_place__'), store_leaves_place_out='__leave_place__' in store, by_place={}, sigma=sig_summary([x for p in P for x in p.pop('sigma')]), misplaced_within_2_sigma_s=round(sum(p['misplaced_within_2_sigma_s'] for p in P), 1))
    for cond, lab in (('', 'radar'), ('~g', 'competing echo'), ('~n', 'no radar')):         # the same figures apart for things whose place is / is not in the version's store
        for kind, lab2 in (('person', 'persons'), ('object', 'objects')):
            for st in ('other', 'own', 'out', 'no', 'none'):
                k = [t for t in T if t['cond'] == cond and t['kind'] == kind and t['place_in_store'] == st]
                if k: out['by_place'].setdefault(lab, {}).setdefault(lab2, {})[st] = dict(n=len(k), detected=sum(t['detected_m'] is not None for t in k), detected_median_m=round(statistics.median(t['detected_m'] or 0 for t in k)), classified=sum(t['classified_m'] is not None for t in k),
                                                                                             classified_median_m=round(statistics.median(t['classified_m'] or 0 for t in k)), things=[f"{t['package']} {t['cls']}" for t in k])
    for cond, lab in (('', 'radar'), ('~g', 'competing echo'), ('~n', 'no radar')):
        tt = [t for t in T if t['cond'] == cond]; pp = [p for p in P if p['cond'] == cond]
        if not pp: continue
        s = {}; med = lambda v: round(statistics.median(v)) if v else None
        for kind, lab2 in (('person', 'persons'), ('object', 'objects')):
            k = [t for t in tt if t['kind'] == kind]
            if not k: continue
            s[lab2] = dict(n=len(k), detected=sum(t['detected_m'] is not None for t in k), detected_median_m=med([t['detected_m'] or 0 for t in k]), classified=sum(t['classified_m'] is not None for t in k), classified_median_m=med([t['classified_m'] or 0 for t in k]),
                           wrong_named=sum(bool(t['wrong_names']) for t in k), lost_within_200m=sum(t['lost200_frame'] is not None for t in k))
        zones = sorted({z for p in pp for z in p['minutes']}); s['zones'] = {}
        for z in zones + ['all']:
            m = sum(v for p in pp for k_, v in p['minutes'].items() if z in (k_, 'all')); sec = sum(v for p in pp for k_, v in p['fa_s'].items() if z in (k_, 'all')); e = sum(v for p in pp for k_, v in p['fa_events'].items() if z in (k_, 'all')); w = sum(v for p in pp for k_, v in p['wrong_person_events'].items() if z in (k_, 'all'))
            ms_ = sum(v for p in pp for k_, v in p.get('misplaced_s', {}).items() if z in (k_, 'all'))
            s['zones'][z] = dict(minutes=round(m, 1), fa_events_per_min=round(e / m, 2) if m else None, fa_s_per_min=round(sec / m, 2) if m else None, wrong_person_per_min=round(w / m, 2) if m else None, misplaced_s_per_min=round(ms_ / m, 2) if m else None)
        s['infra_on_real'] = sum(p['infra_on_real'] for p in pp); out['summary'][lab] = s
    tn = lambda t: f"{t['package']} {t['cls']}{' lying' if t['lying'] and t['cls'] == 'person' else ''}"
    lost = [t for t in T if t['lost200_frame'] is not None]
    if lost: D.append(('blocker', f"external: {len(lost)} of {len(T)} things are lost within 200 m (alarmed inside 200 m, then no alarm row for more than 1 s; must be 0): " + ', '.join(f"{tn(t)} at {t['lost200_frame'][1]} m (picture {t['lost200_frame'][0]})" for t in lost[:10]) + (' ...' if len(lost) > 10 else '')))
    ir = [p for p in P if p['infra_on_real']]
    if ir: D.append(('blocker', f"external: {sum(p['infra_on_real'] for p in ir)} rows name a real thing 'switch' / 'infrastructure' (must be 0): " + ', '.join(f"{p['package']} {p['infra_on_real']} (pictures {p['infra_on_real_frames']})" for p in ir[:10])))
    wn = [t for t in T if t['wrong_names']]
    if wn: D.append(('major', f"external: {len(wn)} of {len(T)} things carry a wrong name at alarm level: " + ', '.join(f"{tn(t)} {t['wrong_names']}" for t in wn[:10])))
    for key, lab, test, sev in (('class_changes', 'the class changes 4 times or more', lambda v: v >= 4, 'major'), ('conf_jumps', 'confidence jumps by more than 0.2 between two pictures, 3 times or more', lambda v: v >= 3, 'major'),
                                ('largest_drop', 'confidence falls by 0.3 or more while the train approaches', lambda v: v >= 0.3, 'major'), ('id_switches', "the row's id changes (count)", lambda v: v >= 1, 'major'),
                                ('duplicate_pictures', 'two or more rows on one thing in more than 5 pictures', lambda v: v > 5, 'major')):
        k = sorted([t for t in T if test(t[key])], key=lambda t: -t[key])
        if k: D.append((sev, f"external cleanliness: {lab}, on {len(k)} of {len(T)} things: " + ', '.join(f"{tn(t)} {t[key]}" for t in k[:8]) + (' ...' if len(k) > 8 else '')))
    return out


# ---- rule checks --------------------------------------------------------------------------------------------------------------------------
COLOUR = re.compile(r'\b(vest|hi-?vis|hivis|orange|yellow|hsv|hue|saturation|cv2\.COLOR_BGR2HSV|COLOR_BGR2LAB|clothing)\b', re.I)
RIDESPEC = re.compile(r'(1091\.\d|932\.\d|\b1031\b|osm_infra|1142\.\d|1167\.\d|1221\.\d|\bROW_M\b)')
RIDESET = re.compile(r'(\bride\b|worker|hi-?vis|this line|turnout 2|switch 2|T2\b)', re.I)
CONST = re.compile(r'^([A-Z][A-Za-z0-9_]*(?:\s*,\s*[A-Z][A-Za-z0-9_]*)*)\s*=\s*([^#]*\d[^#]*?)\s*(#.*)?$')
IMPORT = re.compile(r'from variants(?:\.(\w+))? import ([\w, ]+)|import variants\.(\w+)')


def code_files(start):
    """the variant's modules and every module of variants/ they import, recursively"""
    seen = []; todo = list(start)
    while todo:
        p = todo.pop()
        if p in seen or not os.path.exists(p): continue
        seen.append(p)
        if os.path.dirname(p) != os.path.join(HERE, 'variants'): continue
        for m in IMPORT.finditer(open(p, encoding='utf-8', errors='replace').read()):
            for n in ([m.group(1)] if m.group(1) else [x.strip().split(' as ')[0] for x in (m.group(2) or '').split(',')] if m.group(2) else [m.group(3)]):
                if n: todo.append(os.path.join(HERE, 'variants', n + '.py'))
    return seen


def rule_checks(version, D):
    C = variant_class(version); V = C(); out = {}; chain = [sys.modules[k.__module__].__file__ for k in C.__mro__ if k.__module__.startswith('variants.')]
    try: extra = V.extra_files()
    except Exception as e: extra = []; out['extra_files_error'] = str(e)
    files = sorted(set(V.files() + extra)); code = sorted(set(code_files([p for p in chain + files if p.endswith('.py')]))); data = [p for p in files if not p.endswith('.py')]; off = []
    for p in list(code):                                                                     # an optional module of variants/ whose switch on the variant is off is not part of this version
        m = os.path.splitext(os.path.basename(p))[0]; fx = getattr(V, 'far_excl', None)
        if os.path.dirname(p) == os.path.join(HERE, 'variants') and p not in chain and ((hasattr(V, m) and not getattr(V, m)) or (m == 'order9' and fx not in ('median', 'oracle')) or (m == 'order11' and fx != 'metres') or (m == 'switch10' and not getattr(V, 'sw10', None))):
            code.remove(p); off.append(m)
    w8 = os.path.join(HERE, 'variants', 'words8.py')                                         # the extra prompt lists (one names a high-visibility vest) are read by person9 and v29_s8q only
    if w8 in code and not getattr(V, 'person9', None) and not any(os.path.basename(c_) == 'v29_s8q.py' for c_ in chain): code.remove(w8); off.append('words8')
    out['modules_switched_off'] = off
    for attr in ('conf7', 'dino16', 'naming'):                                                 # tables and stores named in the variant's switches
        d = getattr(V, attr, None)
        if isinstance(d, dict):
            for v in d.values():
                if isinstance(v, str) and re.search(r'\.(json|npz|npy)$', v):
                    p = os.path.join(HERE, v); data.append(p) if p not in data else None
    arts = []
    for p in sorted(set(data)):
        a = dict(file=os.path.relpath(p, REPO).replace(os.sep, '/'), bytes=os.path.getsize(p) if os.path.exists(p) else None)
        if not os.path.exists(p): a['note'] = 'MISSING'; D.append(('major', f"prepared file {a['file']} named by the variant is missing here")); arts.append(a); continue
        try:
            if p.endswith('.npz'):
                z = np.load(p, allow_pickle=True); a['arrays'] = {k: list(z[k].shape) for k in z.files}; src = next((z[k] for k in ('src', 'source', 'rec', 'recording', 'pkg') if k in z.files), None)
                if src is not None:
                    ss = sorted({str(x) for x in src.tolist()}); a['sources'] = ss; bad = [x for x in ss if x == 'ride' or x.startswith('ride') or x in HELD_SRC or x.replace('x_', '').split('_')[0] in HELD_SRC]
                    if bad: a['violation'] = bad; D.append(('blocker', f"store {a['file']} holds samples from the ride or HELD recordings: {bad}"))
                else: a['note'] = 'no source field: origin cannot be checked from the file'; D.append(('minor', f"store {a['file']} carries no source field: that it is external-only cannot be checked from the file"))
            elif p.endswith('.json'):
                j = load(p); meta = {k: j[k] for k in j if k in ('source', 'data', 'from', 'made', 'note', 'description', 'fit', 'n', 'recordings', 'split')} if isinstance(j, dict) else {}; a['meta'] = json.dumps(meta)[:400]
                if re.search(r'\bride\b', a['meta']): a['note'] = 'its own description names the ride'
        except Exception as e: a['note'] = f'unreadable: {e}'
        arts.append(a)
    exp = {('v3' if re.search(r'_v3\b', os.path.basename(a['file'])) else 'v2') for a in arts if re.search(r'(store|llr)\w*_v\d|llr_dino', os.path.basename(a['file']))}
    out['dino_model_of_store_and_fit'] = sorted(exp)
    out['artefacts'] = arts; col, spec, tuned, rs = [], [], [], []; out['store_sources'] = sorted({x for a in arts for x in a.get('sources', [])})
    for p in code:
        rel = os.path.relpath(p, REPO).replace(os.sep, '/'); doc = False
        for k, line in enumerate(open(p, encoding='utf-8', errors='replace').read().splitlines(), 1):
            s = line.strip(); codepart = s.split('#')[0]
            q = s.count('"""') + s.count("'''")
            if q % 2: doc = not doc; continue
            if doc or q or not s or s.startswith('#'): continue
            if COLOUR.search(codepart): col.append(f'{rel}:{k}: {s[:170]}')
            if RIDESPEC.search(codepart): spec.append(f'{rel}:{k}: {s[:170]}')
            if CONST.match(line) and not line.startswith('HERE'):
                tuned.append(f'{rel}:{k}: {s[:260]}')
                if '#' in s and RIDESET.search(s.split('#', 1)[1]): rs.append(f'{rel}:{k}: {s[:260]}')
    lv = []                                                                                  # which entries of a store are left out when a package is played: none | the played recording | every recording of its place (agent D: leaving the recording out leaves its place in)
    for p in code:
        for k, line in enumerate(open(p, encoding='utf-8', errors='replace').read().splitlines(), 1):
            if re.search(r'leave\s*=|leave is not|!= leave|LEAVE', line) and not line.strip().startswith('#'): lv.append(os.path.relpath(p, REPO).replace(os.sep, '/') + f':{k}: ' + line.strip()[:220])
    has_place = any('place' in (a.get('arrays') or {}) for a in arts); txt_ = ' '.join(lv)
    out['store_leave_out'] = dict(rule=('no store' if not any(a.get('sources') for a in arts) else 'place' if has_place and 'place' in txt_ else 'recording' if lv else 'none'), lines=lv[:12], store_has_place_column=has_place)
    out['code_files'] = [os.path.relpath(p, REPO).replace(os.sep, '/') for p in code]; out['colour_lines'] = col; out['ride_specific_lines'] = spec; out['tuned_lines'] = tuned; out['ride_set_lines'] = rs
    sw = {k: v for k, v in vars(C).items() if not k.startswith('_') and not callable(v)}
    for B in C.__mro__[1:]:
        for k, v in vars(B).items():
            if not k.startswith('_') and not callable(v) and k not in sw and k not in ('stages',): sw[k] = v
    out['switches'] = {k: (v if isinstance(v, (int, float, str, bool, type(None))) else json.loads(json.dumps(v, default=str))) for k, v in sw.items() if k != 'stages'}
    if getattr(V, 'vest9', None) or 'vest9' in ' '.join(out['code_files']) and any('vest' in str(v) for v in out['switches'].values()): D.append(('blocker', 'the version uses the vest (clothing colour) cue'))
    if col: D.append(('major', f"{len(col)} code lines mention a colour / clothing cue (section E lists them; check whether they are active in this version)"))
    if spec: D.append(('major', f"{len(spec)} code lines carry ride-specific places or tables (section E)"))
    if rs: D.append(('minor', f"{len(rs)} constants say in their own comment that they were set with the ride, the workers or this line in view (section E)"))
    return out


# ---- picture grid -------------------------------------------------------------------------------------------------------------------------
COLS = {'person': (60, 60, 255), 'infra': (255, 220, 0), 'generic': (0, 220, 255), 'other': (0, 140, 255)}
TW, TH = 640, 400


def tile(img_path, geo, rows, truths, title, lines, zfocus=None, zmin_fixed=None):
    """one picture tile: the frame (zoomed on the track's far end when the rows are far), every row as a bar across the track at its range, truth ticks at the left"""
    import cv2
    im = cv2.imread(img_path)
    if im is None: im = np.zeros((720, 1280, 3), np.uint8)
    if im.shape[1] != 1280: im = cv2.resize(im, (1280, 720))
    vh, u0, FF, f = geo['V_H'], geo['U_VP'], geo['F_FOOT'], geo.get('F_PX', 4655.0); zs = [r['range_m'] for r in rows] + [z for _, z in truths] + ([zfocus] if zfocus else []); zs = [z for z in zs if z and z > 3]
    zmin = max(min(zs), 12.0) if zs else 40.0; zmin = zmin_fixed or zmin; vmax = min(719.0, vh + FF / zmin); hgt = max(90.0, (vmax - vh) / 0.62); hgt = min(hgt, 720.0); wid = hgt * TW / TH
    y0 = min(max(0.0, vh - 0.30 * hgt), 720.0 - hgt); x0 = min(max(0.0, u0 - wid / 2), 1280.0 - wid) if wid < 1280 else 0.0; k = TH / hgt
    M = np.float32([[k, 0, -x0 * k], [0, k, -y0 * k]]); t = cv2.warpAffine(im, M, (TW, TH), flags=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT)
    P = lambda u, v: (int((u - x0) * k), int((v - y0) * k)); used = {0: [], 1: []}; FONT = cv2.FONT_HERSHEY_SIMPLEX

    def label(side, y, x_from, s, col):
        """text in the left (truth) or right (rows) margin on a dark plate, moved down until it is free, with a leader to the bar"""
        y = min(max(y + 4, 12), TH - 4)
        while any(abs(y - q) < 14 for q in used[side]) and y < TH - 4: y += 14
        used[side].append(y); (tw, th_), _ = cv2.getTextSize(s, FONT, 0.42, 1); x = 4 if side == 0 else TW - tw - 5
        cv2.rectangle(t, (x - 2, y - th_ - 2), (x + tw + 2, y + 3), (25, 25, 25), -1); cv2.putText(t, s, (x, y), FONT, 0.42, col, 1, cv2.LINE_AA)
        cv2.line(t, (x + tw + 3, y - 4) if side == 0 else (x - 3, y - 4), (x_from, min(max(y - 4, 0), TH - 1)) if False else (x_from, yb), col, 1, cv2.LINE_AA)
    for nm, z in sorted(truths, key=lambda x: -(x[1] or 0)):
        if not z or z < 3: continue
        v = vh + FF / z; xa, yb = P(u0 - 1.6 * f / z, v); yb = min(max(yb, 1), TH - 2); xa = min(max(xa, 0), TW - 1); cv2.line(t, (max(xa - 10, 0), yb), (xa, yb), (80, 255, 80), 2); label(0, yb, max(xa - 10, 0), f'{nm} {z:.0f} m', (80, 255, 80))
    for r in sorted(rows, key=lambda r: -r['range_m']):
        z = max(r['range_m'], 3.0); v = vh + FF / z; col = COLS['person'] if r['class'] == 'person' else COLS['infra'] if r['class'] in INFRA else COLS['generic'] if r['class'] in GENERIC else COLS['other']
        lat = (r.get('lateral_m') or 0.0); (xa, yb), (xb, _) = P(u0 + (lat - 0.9) * f / z, v), P(u0 + (lat + 0.9) * f / z, v); yb = min(max(yb, 2), TH - 3); xa, xb = max(0, xa), min(TW - 1, max(xb, xa + 6))
        cv2.line(t, (xa, yb), (xb, yb), col, 3 if conf(r) >= 0.3 else 1); label(1, yb, xb, f"{r['id']} {r['class'][:18]} {conf(r):.2f} @{r['range_m']:.0f} m [{r['sources']}]", col)
    head = np.zeros((18 + 15 * len(lines), TW, 3), np.uint8); cv2.putText(head, title[:92], (4, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
    for j, s in enumerate(lines): cv2.putText(head, s[:100], (4, 28 + 15 * j), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (190, 190, 190), 1, cv2.LINE_AA)
    return np.concatenate([head, t], 0)


def grid(tiles, path, cols=3):
    import cv2
    if not tiles: return
    h = max(t.shape[0] for t in tiles); tiles = [np.concatenate([t, np.zeros((h - t.shape[0], TW, 3), np.uint8)], 0) for t in tiles]
    while len(tiles) % cols: tiles.append(np.zeros((h, TW, 3), np.uint8))
    rows = [np.concatenate([np.concatenate([t, np.zeros((h, 4, 3), np.uint8)], 1) for t in tiles[i:i + cols]], 1) for i in range(0, len(tiles), cols)]
    cv2.imwrite(path, np.concatenate([np.concatenate([r, np.zeros((4, r.shape[1], 3), np.uint8)], 0) for r in rows], 0), [cv2.IMWRITE_JPEG_QUALITY, 88])


RIDE_GEO = dict(V_H=355.3, U_VP=670.3, F_PX=4655.0, F_FOOT=10994.0)


def pictures(J, R, K, seqs, rowsof, path, version):
    """the worst cases, chosen from the figures: at most 12 tiles"""
    pk = package('ride'); F = pk['frames']; n = len(F); T = []; used = set(); thr = J['ride']['thr_1x']

    def rt(i, title, lines, zfocus=None):
        if i in used or i is None or not 0 <= i < n: return
        used.add(i); f = F[i]; tr = [(o['name'].replace('person_', '') + (' worker' if o['cls'] == 'person' else ''), dist(pk, o, f)) for o in pk['objects']] + [(nm, s - f['odo']) for nm, s, _ in PLACES[:3]]
        T.append(tile(f['img'], RIDE_GEO, R[i], [(a, z) for a, z in tr if z > 5], f'{version} ride picture {i}: {title}', lines, zfocus))
    h = J['ride']['headline'][1]
    for w, key in (('person_near', 'near_classified'), ('person_far', 'far_classified')):          # 3 s before the lasting classification: what the file says while the worker is visible but not named
        seq = seqs[w]; d = h[key]; i = next((i for i, z, rows in seq if d is not None and z <= d), None)
        if i is not None and i > seq[0][0] + 10:
            j = max(seq[0][0], i - 15); m = seq[j - seq[0][0]][2]; b = max(m, key=conf) if m else None
            rt(j, f"{w[7:]} worker not yet named 'person' ({d:.0f} m at 1x, thr {thr:.2f})", ["3 s before its lasting classification: " + (f"{b['class']} {conf(b):.2f}" if b else 'no row on it'), f"first row at {J['ride']['things'][w]['clean'].get('first_row_m', '?')} m"], seq[j - seq[0][0]][1])
        elif d is None: j = min(seq, key=lambda x: abs(x[1] - 300.0))[0]; rt(j, f"{w[7:]} worker never lastingly named 'person' at 1x (thr {thr:.2f}); here at 300 m", [f"classes of its row: {J['ride']['things'][w]['clean'].get('classes')}"])
    for e in [e for e in J['ride']['fa_events'] if e['peak'] >= 0.3][:2]:
        rt(e['peak_frame'], f"false alarm on {e['on']}", [f"row {e['id']} '{e['cls']}' peak {e['peak']:.2f} at {e['range_m']:.0f} m; pictures {e['first_frame']}-{e['last_frame']} ({e['pictures']})"], e['range_m'])
    for k_, v in sorted(J['ride']['several']['person_on_non_person'].items(), key=lambda x: -x[1]['peak'])[:2]:
        i = next((i for i in range(n) for r, k in zip(R[i], K[i]) if k == k_ and r['class'] == 'person' and conf(r) >= v['peak'] - 1e-6), None); rt(i, f"'person' on the {k_}", [f"{v['rows']} rows, {v['alarm_rows']} at alarm level, peak {v['peak']:.2f}; pictures {v['frames']}"])
    tp = J['ride']['things'].get('tripod')
    if tp:
        i = min(seqs['tripod'], key=lambda s: abs(s[1] - 150.0))[0]; d = tp['detection']; rt(i, 'the tripod at 150 m', [f"lasting detection: any row {fm(d['any row']['detected_m'])} m, at 0.30 {fm(d['0.30']['detected_m'])} m, at 1x {fm(d['1x']['detected_m'])} m", f"classes: {tp['clean'].get('classes')}"])
    worst = max(('person_near', 'person_far', 'tripod'), key=lambda w: J['ride']['things'][w]['clean'].get('largest_drop', 0)); c = J['ride']['things'][worst]['clean']
    if c.get('largest_drop', 0) >= 0.2:
        txt = next((t for s, t in J['defects'] if t.startswith(worst + ': confidence falls')), ''); m = re.search(r'largest (\S+) over pictures (\d+)-(\d+)', txt)
        if m: rt(int(m.group(3)), f"{worst}: confidence falls {m.group(1)} over pictures {m.group(2)}-{m.group(3)}", [f"{c['conf_drops']} drops of 0.1 or more, {c['conf_jumps']} jumps over 0.2, class changes {c['class_changes']}"])
    pl = [(nm, J['ride']['places'].get(nm, {})) for nm in ('motor cover', 'switch-1 echo', 'switch-2 echo', 'switch region', 'nothing')]
    for nm, p in sorted([x for x in pl if x[1].get('rows')], key=lambda x: -x[1]['peak'])[:2]:
        if len(T) >= 7: break
        i = max((i for i in range(n) for r, k in zip(R[i], K[i]) if k == nm), key=lambda i: max(conf(r) for r, k in zip(R[i], K[i]) if k == nm)); rt(i, f"rows on {'the ' if nm != 'nothing' else ''}{nm}", [f"{p['rows']} rows, {p['alarm_rows']} at alarm level, peak {p['peak']:.2f}, ids {p['ids']}"[:100], "by range: " + '; '.join(f"{b} m: {v['classes']}" for b, v in p['by_range'].items())[:90]])
    nr = J['ride']['format']['nearer_than_28m']
    if nr['rows'] and len(T) < 8: rt(n - 1, 'last picture: rows nearer than the visible track (28 m)', [f"{nr['rows']} rows under 28 m (min {nr['min_m']} m), ids {nr['ids']}"])
    T = T[:8]
    X = J.get('external')
    if X and len(T) < 12:
        def xt(pn, i, title, lines, zf=None):
            Rx = rowsof(pn); xp = package(pn)
            if Rx is None or i is None or i >= len(Rx): return
            f = xp['frames'][i]; tr = [(o['cls'] + (' lying' if o['kind'] == 'object' and o['cls'] == 'person' else ''), o['z'].get(str(i))) for o in xp['objects']] + [(e['kind'] + ' echo', e['z'].get(str(i))) for e in xp.get('echoes', [])]
            T.append(tile(f['img'], xp['geometry'], Rx[i], [(a, z) for a, z in tr if z and z > 5], f'{version} {pn} picture {i}: {title}', lines, zf))
        late = sorted([t for t in X['things'] if t['kind'] == 'object' and t['cond'] == ''] or [t for t in X['things'] if t['kind'] == 'object'], key=lambda t: (t['detected_m'] or 0)); seen_cls = set()
        for t in late:
            if len(T) >= 10 or (t['cls'], t['lying']) in seen_cls: continue
            seen_cls.add((t['cls'], t['lying']))
            xt(t['package'], t['frame_100m'], f"{t['cls']}{' lying' if t['lying'] and t['cls'] == 'person' else ''} at 100 m: " + ('never alarmed' if t['detected_m'] is None else f"alarmed from {t['detected_m']:.0f} m only"), [f"thr {X['thr']:.2f}; first row at {fm(t['first_row_m'])} m; names at alarm {t['names_at_alarm']}"], 100.0)
        pe = sorted([t for t in X['things'] if t['kind'] == 'person' and t['cond'] != '~n'], key=lambda t: (t['classified_m'] or 0))
        for t in pe[:1]:
            xp = package(t['package']); o = next(o for o in xp['objects'] if o['name'] == t['name']); zz = max((t['classified_m'] or 0) + 60, 300); i = min((i for i in range(len(xp['frames'])) if o['z'].get(str(i))), key=lambda i: abs(o['z'][str(i)] - zz))
            xt(t['package'], i, f"external person at {zz:.0f} m, " + ('never classified' if t['classified_m'] is None else f"classified from {t['classified_m']:.0f} m only"), [f"detected from {fm(t['detected_m'])} m; in view {t['from_m']}-{t['to_m']} m ({t['pixels']} pixels)"], zz)
        wf = sorted([p for p in X['packages'] if p['worst_fa']], key=lambda p: -p['worst_fa'][0])
        for p in wf[:1]:
            c, i, rid, cls, z, zn = p['worst_fa']; xt(p['package'], i, f"external false alarm ({zn} zone)", [f"row {rid} '{cls}' {c:.2f} at {z:.0f} m; this package: {sum(p['fa_s'].values()):.1f} s of false alarm, {sum(p['fa_events'].values())} events"], z)
        for p in [p for p in X['packages'] if p['infra_on_real']][:1]:
            xt(p['package'], int(re.match(r'\d+', p['infra_on_real_frames']).group()), "a real thing named 'switch' / 'infrastructure'", [f"{p['infra_on_real']} rows in this package (pictures {p['infra_on_real_frames']})"])
        for t in [t for t in X['things'] if t['lost200_frame']][:1]:
            xt(t['package'], t['lost200_frame'][0], f"{t['cls']} lost at {t['lost200_frame'][1]} m (no alarm row for more than 1 s)", [f"first alarm {fm(t['first_alarm_m'])} m, lasting from {fm(t['detected_m'])} m"], float(t['lost200_frame'][1]))
    grid(T[:12], path)
    return len(T[:12])


# ---- latency figure -----------------------------------------------------------------------------------------------------------------------
DEPS = {'read': [], 'segmenter': ['read'], 'evidence': ['segmenter'], 'blobs': ['segmenter'], 'scan': ['segmenter'], 'farcrop': ['segmenter'], 'naming': ['blobs', 'farcrop'], 'dino': ['read'], 'dino_name': ['dino'], 'dinotxt': ['naming', 'dino_name'], 'rest': None}
STAGE_NOTE = {'segmenter': 'whole-frame Mask2Former', 'evidence': 'rail band, cues (CPU)', 'blobs': 'holes in the rail (CPU)', 'farcrop': 'second look: far crops', 'naming': 'CLIP names', 'dino': 'DINO strip detector (previous mask)', 'dino_name': 'k-NN / ring name',
              'dinotxt': 'dino.txt on candidates', 'rest': 'radar tracks, fusion, rows', 'read': 'picture', 'scan': 'band scan'}


def latency_figure(L, path, version):
    import cv2
    med = {k: v for k, v in L['median'].items() if k not in ('total', 'read') and isinstance(v, (int, float))}; st = [k for k in med if k != 'rest']; dep = {k: [d for d in DEPS.get(k, ['segmenter']) if d in st] for k in st}; fin = {}

    def end(k):
        if k not in fin: fin[k] = med[k] + max([end(d) for d in dep[k]], default=0.0)
        return fin[k]
    for k in st: end(k)
    crit = max(fin.values(), default=0.0) + med.get('rest', 0.0); depth = {}

    def dp(k):
        if k not in depth: depth[k] = 1 + max([dp(d) for d in dep[k]], default=0)
        return depth[k]
    for k in st: dp(k)
    cols = collections.defaultdict(list)
    for k in st: cols[depth[k]].append(k)
    nc = max(cols, default=1) + 1; W, H = 230 * (nc + 1) + 40, 110 * max(max((len(v) for v in cols.values()), default=1), 2) + 110; im = np.full((H, W, 3), 255, np.uint8); pos = {}
    def box(k, c, r, txt):
        x, y = 30 + 230 * c, 70 + 110 * r; pos[k] = (x, y); cv2.rectangle(im, (x, y), (x + 190, y + 62), (60, 60, 60), 2); cv2.putText(im, k, (x + 8, y + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 1, cv2.LINE_AA)
        cv2.putText(im, txt, (x + 8, y + 40), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 200), 1, cv2.LINE_AA); cv2.putText(im, STAGE_NOTE.get(k, '')[:30], (x + 8, y + 56), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (90, 90, 90), 1, cv2.LINE_AA)
    box('picture', 0, 0, 'every 200 ms')
    for c in sorted(cols):
        for r, k in enumerate(sorted(cols[c], key=lambda k: -med[k])): box(k, c, r, f"{med[k]:.0f} ms (p95 {L['p95'].get(k, 0):.0f})")
    box('rest', nc, 0, f"{med.get('rest', 0):.0f} ms")
    for k in st:
        for d in (dep[k] or ['picture']): cv2.arrowedLine(im, (pos[d][0] + 190, pos[d][1] + 31), (pos[k][0], pos[k][1] + 31), (120, 120, 120), 1, cv2.LINE_AA, tipLength=0.04)
        if not any(k in dep[j] for j in st): cv2.arrowedLine(im, (pos[k][0] + 190, pos[k][1] + 31), (pos['rest'][0], pos['rest'][1] + 31), (120, 120, 120), 1, cv2.LINE_AA, tipLength=0.04)
    cv2.putText(im, f"{version}: ms per stage, median of {L['pictures']} ride pictures, live networks on {L['device']}" + (f" (GPU shared with {L['gpu_shared_with']} other processes)" if L.get('gpu_shared_with') else ''), (20, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.putText(im, f"summed {L['median'].get('total', 0):.0f} ms; critical path as wired here {crit:.0f} ms; budget 200 ms; over budget in {100 * L.get('over_200ms', 0):.0f} % of pictures", (20, 46), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 200), 1, cv2.LINE_AA)
    cv2.imwrite(path, im, [cv2.IMWRITE_JPEG_QUALITY, 90]); return round(crit, 1)


# ---- the report ---------------------------------------------------------------------------------------------------------------------------
def findings(J, D):
    """the ranked findings beside the defect lines: headline, false alarms, objects"""
    Fi = []; r = J['ride']; h = r['headline'][1]; a = lambda s, t: Fi.append((s, t))
    for w, key in (('near', 'near_classified'), ('far', 'far_classified')):
        d = h[key]
        if d is None: a('major', f"ride: the {w} worker is never lastingly classified 'person' at the 1x point (thr {fm(h['thr'], 2)})")
        elif d < V16[w] - 10: a('major', f"ride: the {w} worker is classified from {d:.0f} m at 1x, {V16[w] - d:.0f} m later than the submitted v16 ({V16[w]} m)")
    if h['thr'] is None: a('major', "ride: no threshold reaches the fixed false-alarm point (0.30 s per minute in the scored segments)")
    f3 = r['false_alarms']['0.3']
    if f3['all']['s_per_min'] > 1.0: a('major', f"ride: {f3['all']['events']} false-alarm events, {f3['all']['s_per_min']:.2f} s per minute at 0.30 over the whole ride (nothing {f3['nothing']['seconds']} s, switches {f3['switches']['seconds']} s, infrastructure {f3['infrastructure']['seconds']} s)")
    elif f3['all']['events']: a('minor', f"ride: {f3['all']['events']} false-alarm events, {f3['all']['s_per_min']:.2f} s per minute at 0.30 over the whole ride")
    fa_all = r['false_alarms']['all rows']['all']
    if fa_all['s_per_min'] > 6: a('minor', f"ride: rows on no hazard for {fa_all['seconds']} s ({fa_all['s_per_min']:.1f} s per minute) when every row counts")
    for nm, t in r['things'].items():
        d = t['detection']
        if t['clean'].get('pictures_with_row', 0) == 0: a('major', f"ride: the {nm} never has a row"); continue
        if d['0.30']['detected_m'] is None: a('major' if t['cls'] != 'person' else 'blocker', f"ride: the {nm} never reaches a lasting alarm at 0.30 (first row at {t['clean']['first_row_m']:.0f} m; classes {t['clean']['classes']})")
        elif t['cls'] != 'person' and d['0.30']['detected_m'] < 200: a('major', f"ride: the {nm} is lastingly alarmed from {d['0.30']['detected_m']:.0f} m only (first row {t['clean']['first_row_m']:.0f} m)")
    fmt = r['format']
    nr = fmt['nearer_than_28m']
    if nr.get('on_other'): a('major' if nr['other_alarm_rows'] else 'minor', f"ride: {sum(nr['on_other'].values())} rows nearer than the visible track (28 m) on something that is no labelled thing ({nr['on_other']}; {nr['other_alarm_rows']} at alarm level; pictures {nr['other_frames']}), down to {nr['min_m']} m")
    if fmt['beyond_1000m']['rows']: a('minor', f"ride: {fmt['beyond_1000m']['rows']} rows beyond 1000 m, up to {fmt['beyond_1000m']['max_m']} m (pictures {fmt['beyond_1000m']['frames']})")
    X = J.get('external')
    if X:
        for lab, s in X['summary'].items():
            o = s.get('objects'); p = s.get('persons')
            if o and o['detected'] < o['n']: a('major', f"external ({lab}): {o['n'] - o['detected']} of {o['n']} objects never reach a lasting alarm; median distance {o['detected_median_m']} m")
            if p and p['classified'] < p['n']: a('major', f"external ({lab}): {p['n'] - p['classified']} of {p['n']} persons never lastingly classified; median {p['classified_median_m']} m")
            z = s['zones']['all']
            if z['fa_s_per_min'] and z['fa_s_per_min'] > 1.0: a('major', f"external ({lab}): {z['fa_s_per_min']:.2f} false-alarm s per minute over {z['minutes']} min (" + ', '.join(f"{k} {v['fa_s_per_min']}" for k, v in s['zones'].items() if k != 'all') + ')')
            if z['wrong_person_per_min'] and z['wrong_person_per_min'] > 0.3: a('major', f"external ({lab}): {z['wrong_person_per_min']:.2f} wrong 'person' events per minute")
            if z.get('misplaced_s_per_min') and z['misplaced_s_per_min'] > 0.5: a('major', f"external ({lab}): alarm rows on a real thing at the wrong range (10-30 % off) for {z['misplaced_s_per_min']:.2f} s per minute")
    if X and X.get('store_sources'):
        ob = [t for t in X['things'] if t['kind'] == 'object']; leak = [t for t in ob if t['place_in_store'] == 'other']
        if X.get('store_leaves_place_out'): a('minor', f"external: the store leaves the played place out (place-left-out k-NN), but the evidence fit and the constants set on DEV come from the same places; all {len(ob)} object results are from two places (one yard turnout, one crossing stretch)")
        elif leak: a('major', f"external: {len(leak)} of {len(ob)} object results are at a place the version's store also holds through another recording (recordings 11-14 one yard turnout, 46 / 48 / 57a one crossing): they are not place-independent" + ('; no object of the subset is at a place absent from the store' if not any(t['place_in_store'] == 'no' for t in ob) else ''))
    E = J.get('rules', {})
    c = E.get('causal')
    if c and c.get('identical') is not None and c['identical'] < c['pictures']: a('blocker', f"not causal: a run of the first {c['pictures']} pictures differs from the full run in {c['pictures'] - c['identical']} pictures (first at {c.get('first_difference')})")
    L = J.get('latency')
    if L and 'median' in L and L['median'].get('total', 0) > 200: a('major', f"latency: {L['median']['total']:.0f} ms per picture summed (median, live, {L['device']}), critical path {L.get('critical_path_ms', '?')} ms against a 200 ms budget")
    order = {'blocker': 0, 'major': 1, 'minor': 2}; allf = Fi + D; seen = set(); out = []
    for s, t in sorted(allf, key=lambda x: order[x[0]]):
        if t not in seen: seen.add(t); out.append((s, t))
    return out


def report(J, path):
    r = J['ride']; L = []; w = L.append; v = J['version']
    w(f"# {v}: error analysis (eval30, {J['made']})\n")
    w(f"Version key `{J['key']}`; evaluation took {J['seconds_total']:.0f} s wall ({J['seconds_play']:.0f} s playing, {'rows from the store' if J['cached'] else 'played now'}; {J['machine']}). The ride is DEVELOPMENT data (one ride, two workers in hi-vis). "
      f"The external radar is SIMULATED; external pictures beyond about 510 m are downscaled. evaluate.py was not read or run.\n")
    for pr in J.get('play_runs', []): w(f"Played {pr['when']}: {pr['packages']} packages, {pr['pictures']} pictures in {pr['seconds']:.0f} s ({pr['seconds'] / 60:.1f} min) with {pr['jobs']} processes on {pr['cores']} cores (load average {pr['load_average']} at the end: {'the machine was shared' if pr['load_average'] > pr['jobs'] + 2 else 'not shared'}).\n")
    if J['log']: w('**Not run / notes:** ' + '; '.join(J['log']) + '\n')
    w('## Findings, ranked\n'); w('| # | severity | finding |'); w('|---|---|---|'); n = collections.Counter()
    for s, t in J['findings']: n[s] += 1; w(f"| {dict(blocker='B', major='M', minor='m')[s]}{n[s]} | {s} | {t.replace('|', '/')} |")
    w(f"\n{n['blocker']} blocker, {n['major']} major, {n['minor']} minor.\n")
    w('## A. The ride (development data)\n'); w(f"Fixed false-alarm point: {FIX_S0:.2f} s per minute in the scored segments (v29_s8r at 0.30). Lasting rule: 90 % of all later pictures and no miss run over 1 s. Distances in m.\n")
    w('| point | threshold | near worker classified | far worker classified | near detected | far detected |'); w('|---|---|---|---|---|---|')
    for p in r['headline']: w(f"| {p['x']} x | {fm(p['thr'], 2)} | {fm(p['near_classified'])} | {fm(p['far_classified'])} | {fm(p['near_detected'])} | {fm(p['far_detected'])} |")
    a3 = r['at_0.30']; w(f"| at 0.30 | 0.30 | {fm(a3['near_classified'])} | {fm(a3['far_classified'])} | {fm(a3['near_detected'])} | {fm(a3['far_detected'])} |")
    for p in r.get('headline_full_count', []): w(f"| {p['x']} x, threshold matched on the FULL count (every picture, the echo counted as the echo) | {fm(p['thr'], 2)} | {fm(p['near_classified'])} | {fm(p['far_classified'])} | {fm(p['near_detected'])} | {fm(p['far_detected'])} |")
    for p in r.get('headline_infra_rows_not_alarms', []): w(f"| {p['x']} x, rows named switch / infrastructure not counted as alarms | {fm(p['thr'], 2)} | {fm(p['near_classified'])} | {fm(p['far_classified'])} | {fm(p['near_detected'])} | {fm(p['far_detected'])} |")
    w('')
    w('Every labelled thing (lasting detection from, m; first picture at or above the level in brackets):\n'); w('| thing | in view m | first row | any row | at 0.30 | at the 1x threshold | at 0.50 | first specific class | classes of its row (pictures) |'); w('|---|---|---|---|---|---|---|---|---|')
    for nm, t in r['things'].items():
        d = t['detection']; g = lambda k: f"{fm(d[k]['detected_m'])} ({fm(d[k]['first_m'])})"; fs = t['first_specific_class']
        w(f"| {nm} | {t['in_view_m'][0]}-{t['in_view_m'][1]} | {fm(t['clean'].get('first_row_m'))} | {g('any row')} | {g('0.30')} | {g('1x')} | {g('0.50')} | {(fs['cls'] + ' from ' + str(fs['at_m']) + ' m') if fs else 'none'} | {t['clean'].get('classes', {})} |")
    w(f"\nFalse alarms over all {len(package('ride')['frames'])} pictures ({r['minutes']} min); events (same id again after more than 1 s = new event), seconds, per minute:\n"); w('| rows counted | on nothing | at switches (echo or region) | infrastructure (motor cover, bridge) | all |'); w('|---|---|---|---|---|')
    for k, t in r['false_alarms'].items(): w(f"| {('confidence >= ' + k) if k in ('0.3', '0.5') else k if k == 'all rows' else 'at its own 1x threshold ' + format(r['thr_1x'], '.2f')} | " + ' | '.join(f"{t[g]['events']} ev, {t[g]['seconds']} s ({t[g]['events_per_min']} ev, {t[g]['s_per_min']} s /min)" for g in ('nothing', 'switches', 'infrastructure', 'all')) + ' |')
    for lab, key in ((f"0.30", '0.30'), (f"the version's own 1x threshold {r['thr_1x']:.2f}", '1x')):
        w(f"\nWhat the false-alarm seconds at {lab} are made of (all pictures):" + ('' if r.get('fa_made_of', {}).get(key) else ' nothing.'))
        for e in r.get('fa_made_of', {}).get(key, []): w(f"- row {e['id']} on the {e['on']}: {e['seconds']} s, class {e['classes']}, from {e['range_m'][0]} m to {e['range_m'][1]} m, confidence {e['conf'][0]}-{e['conf'][1]}, sources {e['sources']}, pictures {e['frames']} ({e['in_scored_segments_s']} s of it inside the scored segments)")
    br = r.get('fa_board_rule')
    if br: w(f"\nBy the earlier board's rule the same rows give {br['0.30']} s per minute at 0.30 and {br['1x']} at the 1x threshold: that rule counts the scored segments only (pictures 60-399 and 440-700; 400-439 are left out) and does not count a row within 10 % of a worker's range (the switch-2 echo is 51 m in front of the near worker, so beyond about 460 m its rows are not counted there). The 1x threshold is matched by that rule; the table above counts every picture and the echo as the echo.")
    if r['fa_events']:
        w('\nThe events (rows on no hazard), most confident first:\n'); w('| id | on | pictures | peak (picture) | range at peak | classes |'); w('|---|---|---|---|---|---|')
        for e in r['fa_events'][:14]: w(f"| {e['id']} | {e['on']} | {e['first_frame']}-{e['last_frame']} ({e['pictures']}) | {e['peak']:.3f} ({e['peak_frame']}) | {e['range_m']:.0f} m | {e['classes']} |")
    w('\nSwitch echoes, switch regions, motor cover, bridge: class and confidence (min / median / max) by range:\n'); w('| place | rows (alarm rows) | ids | ' + ' | '.join(band(a) + ' m' for a, _ in BANDS) + ' |'); w('|---|---|---|' + '---|' * len(BANDS))
    for nm, p in r['places'].items():
        if nm in ('nothing', 'misplaced'): continue
        if not p.get('rows'): w(f"| {nm} | no row | | " + ' | ' * (len(BANDS) - 1) + ' |'); continue
        w(f"| {nm} | {p['rows']} ({p['alarm_rows']}: {p['alarm_classes']}) | {p['ids']} | " + ' | '.join((f"{b['rows']}: {b['classes']}; {b['conf'][0]} / {b['conf'][1]} / {b['conf'][2]}" if b else '-') for b in (p['by_range'].get(band(a)) for a, _ in BANDS)) + ' |')
    for nm in ('nothing', 'misplaced'):
        p = r['places'].get(nm, {})
        if p.get('rows'): w(f"\nRows on {nm if nm == 'nothing' else 'a real thing at the wrong distance (misplaced)'}: {p['rows']} ({p['alarm_rows']} at alarm level; classes {p['alarm_classes']}), ids {p['ids']}, pictures {p['frames']}.")
    w('\n## B. Cleanliness of the output\n'); f = r['format']
    w(f"{f['rows']} rows; rows per picture {f['rows_per_picture']} (max {f['max_rows']}); classes {f['classes']}; sources {f['sources']}.")
    w(f"Rows nearer than 28 m (below the picture's lower edge): {f['nearer_than_28m']['rows']}, of them {f['nearer_than_28m'].get('on_a_labelled_thing', '?')} on a labelled thing (a worker the train stops in front of: wanted) and {sum(f['nearer_than_28m'].get('on_other', {}).values())} on something else {f['nearer_than_28m'].get('on_other', {})} ({f['nearer_than_28m']['alarm_rows']} at alarm level in all; ids {f['nearer_than_28m']['ids']}). Rows beyond 1000 m: {f['beyond_1000m']['rows']} (ids {f['beyond_1000m']['ids']}).")
    s = r['sources']; w(f"Sources: radar named with no radar track at the row's place {s['radar_named_without_track']}; radar left out on a freshly measured track {s['radar_left_out']}; camera named beyond 700 m {s['camera_named_beyond_700m']}; camera named under 28 m {s['camera_named_under_28m']}; ids in the file {s['ids']} ({s.get('ids_never_on_a_radar_track', '?')} never on a radar track; {s['short_lived_ids']} of them live 1-2 pictures).\n")
    if r.get('sigma'): w(f"The rows' own stated range uncertainty (sigma_m) against the actual range error on the labelled things: {r['sigma']}.\n")
    w('| object | pictures with a row / in view | class changes (settle s) | confidence: jumps > 0.2, drops >= 0.1 (largest), pictures falling | range step vs odometer: sd, max m | id switches (ids) | duplicate pictures | gaps > 1 s / short | missing at the end |'); w('|---|---|---|---|---|---|---|---|---|')
    for nm, t in list(r['things'].items()) + [(k, p) for k, p in r['places'].items() if 'clean' in p]:
        c = t['clean']
        if not c.get('pictures_with_row'): w(f"| {nm} | no row | | | | | | | |"); continue
        w(f"| {nm} | {c['pictures_with_row']} / {c['of']} | {c['class_changes']} ({c['settle_s']}) | {c['conf_jumps']}, {c['conf_drops']} ({c['largest_drop']}), {c['pictures_falling']} | {c['range_step_sd_m']}, {c['range_step_max_m']} | {c['id_switches']} ({', '.join(c['ids'][:6])}) | {c['duplicate_pictures']} | {c['gaps_over_1s']} / {c['short_gaps']} | {c['tail_missing']} |")
    w('\nDefects, one per line (picture numbers of the ride unless a package is named):\n')
    for sv, t in J['defects']: w(f"- [{sv}] {t}")
    w('\n## C. Several objects\n'); c = r['several']
    w(f"- The two workers (25 m apart) have separate rows in {c['workers_separate_rows'][0]} of {c['workers_separate_rows'][1]} pictures ({c['from_picture'][0]}-714: from the first row of the later worker to 40 m).")
    w(f"- Workers and tripod all three separate: {c['workers_and_tripod_separate'][0]} of {c['workers_and_tripod_separate'][1]} pictures ({c['from_picture'][1]}-714).")
    w(f"- While the switch-2 echo (51 m in front of the near worker) has a row, both workers keep their own rows in {c['with_switch2_echo_row_workers_separate'][0]} of {c['with_switch2_echo_row_workers_separate'][1]} pictures.")
    w(f"- Ids used on more than one thing: {c['ids_used_on_more_than_one_thing'] or 'none'}. 'person' on something that is no person: {c['person_on_non_person'] or 'none'}. Infrastructure class on a real thing: {c['infra_class_on_real_thing'] or 'none'}. Alarm rows on a real thing at the wrong distance: {c['misplaced_alarm_rows']} ({c['misplaced_frames'] or '-'}).")
    X = J.get('external')
    w('\n## D. External transfer' + (' (HELD)' if J.get('held') else ' (DEV subset, fixed)') + '\n')
    if not X: w('Not run.')
    else:
        w(f"Read at the version's own 1x threshold of the ride ({X['thr']:.2f}). {len(X['packages'])} packages. Distances in metres of our lens; lasting rule as on the ride; a thing counts from 40 m outwards.\n")
        w('| radar | persons: detected n/N, median m | persons: classified n/N, median m | objects: detected n/N, median m | objects: named with their class n/N | wrong names (things) | lost within 200 m | switch / infrastructure on a real thing |'); w('|---|---|---|---|---|---|---|---|')
        for lab, s in X['summary'].items():
            p, o = s.get('persons'), s.get('objects'); g = lambda d, k: '-' if not d else f"{d[k]}/{d['n']}, {d[k + '_median_m']}"
            w(f"| {lab} | {g(p, 'detected')} | {g(p, 'classified')} | {g(o, 'detected')} | {'-' if not o else str(o['classified']) + '/' + str(o['n'])} | {(p or {}).get('wrong_named', 0) + (o or {}).get('wrong_named', 0)} | {(p or {}).get('lost_within_200m', 0) + (o or {}).get('lost_within_200m', 0)} | {s['infra_on_real']} |")
        w('\n' + ONE_EACH)
        ST = dict(other='another recording of the same place is in the store', own='only the played recording itself is in the store', out='the place is in the store file; every entry of it is LEFT OUT when the package is played', no='the place is NOT in the store', none='the version has no store with a source list')
        if X.get('store_sources'):
            w(f"\nThe version's stores hold samples of: {', '.join(X['store_sources'])}. A store that leaves the played recording out still holds the PLACE when another recording of the same place is in it, so those results are not place-independent. The same figures apart:\n")
            w('| radar | kind | place and store | n | alarmed (lasting) n, median m | classified n, median m | things |'); w('|---|---|---|---|---|---|---|')
            for lab, bk in X['by_place'].items():
                for kind, bs in bk.items():
                    for st, b in bs.items(): w(f"| {lab} | {kind} | {ST[st]} | {b['n']} | {b['detected']}, {b['detected_median_m']} | {b['classified']}, {b['classified_median_m']} | {', '.join(b['things'])} |")
            if X.get('store_leaves_place_out'): w("\nThe store of this version leaves out every entry of the played place, so its k-NN answers are place-left-out. What is still made from the same places: the evidence fit that turns the k-NN share into log-odds, and the constants set on DEV (section E).")
            elif not any(st == 'no' for bk in X['by_place'].values() for bs in bk.values() for st in bs): w("\n**No thing of this subset stands at a place that is absent from the store: none of the external object results of this version is place-independent.**")
        else: w("\nThis version loads no store with a source list; whether its tables and thresholds (section E) were set on recordings of the same places cannot be told from the files beyond what their descriptions say.")
        nc = {p['package']: p['pictures_not_counted'] for p in X['packages'] if p.get('pictures_not_counted')}
        w("\nFalse alarms per minute by zone (events, seconds; wrong 'person' events). An alarm row counts as false when no labelled thing, bystander or simulated echo lies within max(15 m, 10 %) of it; an alarm row 10-30 % off a real thing is counted apart as 'wrong range' (s per minute); rows nearer than a downscaled picture's lower edge are not counted" + (f"; pictures not counted because an unlabelled real thing stands on the track: {nc}" if nc else '') + '.\n'); zs = sorted({z for s in X['summary'].values() for z in s['zones']} - {'all'}) + ['all']; w('| radar | ' + ' | '.join(f"{z}" for z in zs) + ' |'); w('|---|' + '---|' * len(zs))
        for lab, s in X['summary'].items(): w(f"| {lab} | " + ' | '.join((f"{d['minutes']} min: {d['fa_events_per_min']} ev, {d['fa_s_per_min']} s; wp {d['wrong_person_per_min']}; wrong range {d.get('misplaced_s_per_min')} s" if d else '-') for d in (s['zones'].get(z) for z in zs)) + ' |')
        w('\nPer thing (cleanliness of its rows: class changes, confidence jumps over 0.2, largest confidence drop, id switches, pictures with two rows on it):\n'); w('| package | thing | pixels | in view m | detected from (first alarm) | first row | classified from (first named) | names at alarm (pictures) | lost < 200 m | class changes, jumps, largest drop, id switches, duplicates |'); w('|---|---|---|---|---|---|---|---|---|---|')
        for t in X['things']: w(f"| {t['package']} | {t['cls']}{' lying' if t['lying'] and t['cls'] == 'person' else ''} | {t['pixels']} | {t['from_m']}-{t['to_m']} | {fm(t['detected_m'])} ({fm(t['first_alarm_m'])}) | {fm(t['first_row_m'])} | {fm(t['classified_m'])} ({fm(t['first_named_m'])}) | {t['names_at_alarm']} | {('at ' + str(t['lost200_frame'][1]) + ' m') if t['lost200_frame'] else ''} | {t['class_changes']}, {t['conf_jumps']}, {t['largest_drop']}, {t['id_switches']}, {t['duplicate_pictures']} |")
        if X.get('sigma'): w(f"\nThe rows' own stated range uncertainty (sigma_m of the side data) against the actual range error, rows at a real thing (within 30 %): {X['sigma']}. Of the 'wrong range' seconds, {X.get('misplaced_within_2_sigma_s', 0)} s are within 2 of the row's own sigmas (the row says itself that its range is that uncertain); the assignment's match tolerance max(5 m, 3 %) is not widened by it.")
        tj = sorted({f"{t['package'].split('~')[0]} {t['cls']} (sd {t['truth_jump_sd_m']} m)" for t in X['things'] if t.get('truth_jump_sd_m', 0) > 0.5})
        if tj: w(f"\nTruth that is not consistent with the train's motion: {', '.join(tj)}. These are the farther thing of a package with two things: the picture is scaled so that the nearest thing comes 1.72 m nearer per picture, so the farther one comes nearer too fast within one source picture and jumps back at the next (by up to 20 m). For them a row counts when it lies between the per-picture truth and the motion-consistent place (median of range + odometer), plus the usual tolerance; all versions are scored the same way. The labelled switch echoes of 11 and 13 jump likewise (sd 6 m) and are treated the same in the false-alarm count.")
        ec = [e for p in X['packages'] for e in p.get('echoes', [])]
        if ec:
            w(f"\nEchoes with no thing behind them (simulated: a labelled switch echo; the competing echo 50 m in front of a person). An alarm row on such an echo is not counted in the false-alarm seconds above (the echo is 'known' to the truth); this table says what the rows on it are:\n")
            w(f"| package | echo | rows; classes | peak | alarm pictures at 0.30: n, range m, classes | at the 1x threshold {X['thr']:.2f}: n, range m, classes |"); w('|---|---|---|---|---|---|')
            for e in ec:
                if not e['rows']: w(f"| {e['package']} | {e['kind']} | no row | | | |"); continue
                w(f"| {e['package']} | {e['kind']} | {e['rows']}; {e['classes']} | {e['peak']} | {e['alarm_pictures_030']}, {e['range_030'] or '-'}, {e['classes_030']} | {e['alarm_pictures_1x']}, {e['range_1x'] or '-'}, {e['classes_1x']} |")
        w('\nThe same things read at 0.30 (lasting alarm from; first alarm picture; lasting class from), m: ' + '; '.join(f"{t['package']} {t['cls']}{' lying' if t['lying'] and t['cls'] == 'person' else ''}: {fm(t['at_030']['detected_m'])} ({fm(t['at_030']['first_m'])}; {fm(t['at_030']['classified_m'])})" for t in X['things'] if 'at_030' in t) + '.')
        w("\n'Lost within 200 m' here = inside 200 m, after the thing's first alarm picture there, no alarm row on it for more than 1 s (down to 40 m). quickx.py counts from the lasting distance, where by the lasting rule no such run can exist, so its figure is always 0.")
    E = J.get('rules'); w('\n## E. Rule checks\n')
    if not E: w('Not run.')
    else:
        for k_ in ('colour_lines', 'ride_specific_lines', 'ride_set_lines', 'tuned_lines', 'code_files'): E.setdefault(k_, [])
        E.setdefault('switches', {})
        w('Prepared files the version loads (from the variant\'s file list and switches):\n'); w('| file | bytes | samples from | note |'); w('|---|---|---|---|')
        for a in E.get('artefacts', []): w(f"| {a['file']} | {a['bytes']} | {', '.join(a.get('sources', [])) or a.get('meta', '')[:160] or '-'} | {('VIOLATION: ' + str(a['violation'])) if a.get('violation') else a.get('note', '')} |")
        if E.get('store_sources') and X:
            grp = {}
            for t in X['things']: grp.setdefault(t['place_in_store'], set()).add(t['package'].split('~')[0])
            w(f"\nStores and places: the stores hold {', '.join(E['store_sources'])}. External packages of this evaluation whose PLACE is in the store through another recording: {', '.join(sorted(grp.get('other', []))) or 'none'}; only through their own recording: {', '.join(sorted(grp.get('own', []))) or 'none'}; place not in the store: {', '.join(sorted(grp.get('no', []))) or 'none'}. " + ONE_EACH)
        else: w('\n' + ONE_EACH)
        lo = E.get('store_leave_out')
        if lo and lo['rule'] != 'no store':
            w(f"\nStore leave-out rule (read from the code lines that apply it and from whether the store file carries a place column): **{lo['rule']}**" + {'recording': ": when a package is played, the entries of that RECORDING are left out; the other recordings of the same place stay in (the leak of section D).", 'place': ': the entries of every recording of the played PLACE are left out.', 'none': ': nothing is left out: the played recording itself is in the store.'}.get(lo['rule'], '.'))
            for x in lo['lines'][:6]: w(f"- `{x}`")
        if E.get('dino_model_of_store_and_fit') or E.get('models_loaded'):
            w(f"\nImage model of the store / evidence fit (by file name): {', '.join(E.get('dino_model_of_store_and_fit') or []) or 'no DINO store'}; model switches the run's modules had ({E.get('models_loaded_source')}): `{json.dumps(E.get('models_loaded'))}`.")
        c = E.get('causal'); w(f"\nCausality: " + ('not run' if not c else f"a separate run of the first {c['pictures']} ride pictures gives the same rows as the full run in {c['identical']} of {c['pictures']} pictures" + ('' if c['identical'] == c['pictures'] else f" (first difference at picture {c['first_difference']})") + '.'))
        w(f"\nSwitches of the variant: `{json.dumps(E['switches'], default=str)[:1500]}`\n")
        for title, key, cap in (('Code lines that mention a colour or clothing cue', 'colour_lines', 40), ('Code lines with ride-specific places or tables', 'ride_specific_lines', 40), ('Constants whose own comment names the ride, the workers or this line', 'ride_set_lines', 60),
                                ('All module-level numbers of the version\'s code files, with the comment that says where each was set (first 120; all in eval30.json)', 'tuned_lines', 120)):
            w(f"{title}: {len(E[key])}"); [w(f"- `{x}`") for x in E[key][:cap]]; w('')
        w('Code files read: ' + ', '.join(E['code_files']) + (f". Optional modules whose switch is off in this version (not read): {', '.join(E.get('modules_switched_off', []))}." if E.get('modules_switched_off') else ''))
    La = J.get('latency'); w('\n## F. Latency\n')
    if not La or 'median' not in La: w('Live latency not run' + (f": {La.get('error')}" if La else ' (no GPU here or --no-latency)') + '.')
    else:
        w(f"Live path (real segmenter, far crop, CLIP and other networks live, no memo), {La['pictures']} ride pictures from {La['first']}, {La['device']}" + (f"; **the GPU was shared with {La['gpu_shared_with']} other processes during the run**" if La.get('gpu_shared_with') else '; no other process on the GPU') + f"; machine load average {La.get('load_average', '?')} on {La.get('cores', '?')} cores" + (' (**the CPU was shared: the figures are inflated**)' if La.get('load_average', 0) > 1.5 * La.get('cores', 1e9) / 4 + 2 else '') + ". Figure: latency.jpg.\n")
        w('| stage | median ms | p95 ms |'); w('|---|---|---|')
        for k, m in sorted(La['median'].items(), key=lambda x: -x[1] if isinstance(x[1], (int, float)) else 0): w(f"| {k} | {m} | {La['p95'].get(k)} |")
        w(f"\nCritical path as wired in the harness: {La.get('critical_path_ms')} ms; over the 200 ms budget in {100 * La['over_200ms']:.0f} % of pictures." + (' Notes: ' + '; '.join(La['notes']) if La.get('notes') else ''))
    pm = J.get('play_ms')
    if pm: w(f"\nReplay from stored masks and memo (not a latency figure; network stages are read from disk): median total {pm.get('total')} ms per picture; stages {pm}.")
    w(f"\nPictures: errors.jpg ({J.get('tiles', 0)} tiles).")
    open(path, 'w', encoding='utf-8').write('\n'.join(L) + '\n')


def board_line(J):
    r = J['ride']; h = r['headline'][1]; X = J.get('external'); n = collections.Counter(s for s, _ in J['findings']); oth = []
    for nm, t in r['things'].items():
        if t['cls'] != 'person': oth.append(f"{nm} {fm(t['detection']['0.30']['detected_m'])} m at 0.30 ({'/'.join(list(t['clean'].get('classes', {}))[:2]) or 'no row'})")
    xo = xp = xf = '-'
    if X and 'radar' in X['summary']:
        s = X['summary']; g = lambda lab, k: s.get(lab, {}).get(k)
        xo = '; '.join(f"{lab}: {o['detected']}/{o['n']}, {o['detected_median_m']} m" for lab in s for o in [g(lab, 'objects')] if o); xp = '; '.join(f"{lab}: cls {p['classified']}/{p['n']}, {p['classified_median_m']} m" for lab in s for p in [g(lab, 'persons')] if p)
        xf = '; '.join(f"{lab} {s[lab]['zones']['all']['fa_s_per_min']} s/min" for lab in s)
    f3 = r['false_alarms']['0.3']['all']; f1 = r['false_alarms'].get('1x', {}).get('all'); La = J.get('latency') or {}
    lat = f"{La['median'].get('total', 0):.0f} ms sum, {La.get('critical_path_ms')} crit" + (' (machine shared)' if La.get('gpu_shared_with') or La.get('load_average', 0) > 3 else '') if 'median' in La else 'not run'
    h2 = (r.get('headline_infra_rows_not_alarms') or [None, None])[1]; alt = f"; infrastructure-named rows not counted: {fm(h2['near_classified'])} / {fm(h2['far_classified'])} (thr {fm(h2['thr'], 2)})" if h2 and (h2['near_classified'], h2['far_classified']) != (h['near_classified'], h['far_classified']) else ''
    hf = (r.get('headline_full_count') or [None, None])[1]
    if hf and (hf['thr'], hf['near_classified'], hf['far_classified']) != (h['thr'], h['near_classified'], h['far_classified']): alt += f"; matched on the full count: {fm(hf['near_classified'])} / {fm(hf['far_classified'])} (thr {fm(hf['thr'], 2)})"
    return f"| {J['version']} | {fm(h['near_classified'])} / {fm(h['far_classified'])} (thr {fm(h['thr'], 2)}){alt} | {'; '.join(oth) or '-'} | {xo} | {xp} | ride {f3['events']} ev, {f3['s_per_min']} s/min at 0.30{'' if not f1 or abs(r['thr_1x'] - 0.30) < 1e-9 else ', ' + str(f1['s_per_min']) + ' s/min at its 1x thr'}; ext {xf} | {n['blocker']} B, {n['major']} M, {n['minor']} m | {lat} | |"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('version'); ap.add_argument('--out'); ap.add_argument('--jobs', type=int, default=4); ap.add_argument('--ride-only', action='store_true'); ap.add_argument('--no-latency', action='store_true'); ap.add_argument('--held', action='store_true')
    ap.add_argument('--csv', help='an inject.py results.csv of the ride instead of playing (ride sections only)'); ap.add_argument('--force', action='store_true'); ap.add_argument('--score-only', action='store_true', help='play nothing: score the rows that are in the store'); ap.add_argument('--latency-json', help='a latency.json measured elsewhere (eval30.py --latency VERSION DIR on the GPU machine) to report here'); ap.add_argument('--rows', help='score this folder of stored rows (E30_STORE/rows/<key>) as it is: nothing is played, the key is not recomputed'); a = ap.parse_args(); a.score_only = a.score_only or bool(a.rows); t0 = time.time(); log = []; D = []
    out = a.out or os.path.join(STORE, 'report', a.version + ('_HELD' if a.held else '')); os.makedirs(out, exist_ok=True); J = dict(version=a.version, made=time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), held=a.held, machine=f"{os.cpu_count()} cores", log=log)
    ext = [] if (a.ride_only or a.csv) else [p for p in (HELD if a.held else EXT) if os.path.exists(os.path.join(DATA, 'packages', p + '.json'))]
    if a.csv:
        import ride_person_metric as M
        J['key'] = 'csv:' + hashlib.sha256(open(a.csv, 'rb').read()).hexdigest()[:12]; R = M.from_csv(a.csv, package('ride')); rowsof = lambda pn: R if pn == 'ride' else None; J['cached'] = True; J['seconds_play'] = 0.0; d = None
    else:
        J['key'] = key = os.path.basename(a.rows.rstrip('/')) if a.rows else version_key(a.version); d = a.rows or os.path.join(STORE, 'rows', key); want = ['ride', f'ride@{PREFIX}'] + ext; todo = [p for p in want if a.force or not os.path.exists(os.path.join(d, p + '.json'))]; J['cached'] = not todo
        if a.score_only and todo: log.append('score only, not in the store: ' + ', '.join(todo)); todo = []
        if a.rows:
            try:
                cur = version_key(a.version)
                if cur != key: log.append(f"the code of the clone has changed since these rows were played (their key {key}, the clone's key now {cur}): section E reads the clone as it is now")
            except Exception as e: log.append(f'the version key of the clone could not be computed: {e!r}')
        t = time.time(); run_jobs(a.version, d, todo, a.jobs, log); J['seconds_play'] = round(time.time() - t, 1); tp = os.path.join(d, 'timing.json')
        if todo: save(tp, (load(tp) if os.path.exists(tp) else []) + [dict(when=time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), seconds=J['seconds_play'], packages=len(todo), pictures=sum(len(package(p.split('@')[0])['frames']) if '@' not in p else int(p.split('@')[1]) for p in todo), jobs=a.jobs, cores=os.cpu_count(), load_average=round(os.getloadavg()[0], 1))])
        J['play_runs'] = load(tp) if os.path.exists(tp) else []
        P = {}
        def rowsof(pn):
            if pn not in P: p = os.path.join(d, pn + '.json'); P[pn] = load(p) if os.path.exists(p) else None
            return P[pn]['rows'] if P[pn] else None
        R = rowsof('ride')
        if R is None: sys.exit(f"the ride was not played: see {d}/log*.txt")
        MS = collections.Counter(); dev = set()
        for pn in ['ride'] + ext:
            if rowsof(pn) is not None: MS.update(P[pn].get('memo') or {}); dev.add(P[pn].get('device'))
        J['memo'] = dict(MS); J['play_device'] = sorted(x for x in dev if x)
        if MS.get('far_miss') or MS.get('clip_miss'): log.append(f"network outputs not in the store and computed in this run on {'/'.join(J['play_device'])}: {MS.get('far_miss', 0)} far crops, {MS.get('clip_miss', 0)} CLIP crops (read from the store: {MS.get('far_hit', 0)}, {MS.get('clip_hit', 0)})")
        ms = P['ride']['ms']; keys = sorted({k for m in ms for k in m}); J['play_ms'] = {k: round(float(np.median([m.get(k, 0.0) for m in ms if isinstance(m.get(k, 0.0), (int, float))])), 1) for k in keys}; J['play_seconds'] = {pn: (P[pn] or {}).get('seconds') for pn in P}
    J['ride'], K, seqs = ride(R, D, log)
    if not a.csv:
        try: J['rules'] = rule_checks(a.version, D)
        except Exception as e: log.append(f'rule checks failed: {e!r}')
        E_ = J.get('rules')
        if E_ is not None:
            ml = (P['ride'] or {}).get('models'); src = 'recorded when the rows were played'
            if ml is None:                                                                     # rows of an older eval30: build the variant once in a process of its own and read the switch
                r = subprocess.run([sys.executable, os.path.abspath(__file__), '--models', a.version], capture_output=True, text=True); l = [x for x in r.stdout.splitlines() if x.startswith('{')]
                ml = json.loads(l[-1]) if l else None; src = 'NOT recorded when the rows were played: read from a build of the clone as it is now'
            E_['models_loaded'] = ml; E_['models_loaded_source'] = src; exp = E_.get('dino_model_of_store_and_fit') or []; got = {v for k, v in (ml or {}).items() if k != 'D16_MODEL_env' and v in ('v2', 'v3')}
            if exp and ml is None: log.append('the DINO model the run loaded could not be read')
            elif exp and got and got != set(exp): D.append(('blocker', f"wrong model: the run loaded DINO {sorted(got)} ({ml}) but the version's store / evidence fit are for {exp} (by their file names): its DINO rows are void"))
    E2 = J.get('rules') or {}; st_ = list(E2.get('store_sources', ())) + (['__leave_place__'] if (E2.get('store_leave_out') or {}).get('rule') == 'place' and E2.get('store_sources') else [])
    if ext: J['external'] = external(rowsof, ext, J['ride']['thr_1x'], D, log, st_)
    if not a.csv:
        try:
            Rp = rowsof(f'ride@{PREFIX}')
            if Rp is not None:
                same = [json.dumps(x, sort_keys=True) == json.dumps(y, sort_keys=True) for x, y in zip(Rp, R)]; J.setdefault('rules', {})['causal'] = dict(pictures=len(Rp), identical=sum(same), first_difference=next((i for i, s in enumerate(same) if not s), None))
        except Exception as e: log.append(f'causality check failed: {e!r}')
        lp = a.latency_json or os.path.join(d, 'latency.json')
        if not a.no_latency and not a.held:
            import shutil
            gpu = shutil.which('nvidia-smi') is not None
            if gpu and not a.score_only and (a.force or not os.path.exists(lp)):
                r = subprocess.run([sys.executable, os.path.abspath(__file__), '--latency', a.version, d], capture_output=True, text=True)
                if not os.path.exists(lp): J['latency'] = dict(error=(r.stderr.strip().splitlines() or ['?'])[-1][:300]); log.append('live latency failed: ' + J['latency']['error'])
            elif not gpu and not os.path.exists(lp): log.append('live latency not run: no GPU on this machine')
        if os.path.exists(lp):
            J['latency'] = load(lp)
            try: J['latency']['critical_path_ms'] = latency_figure(J['latency'], os.path.join(out, 'latency.jpg'), a.version)
            except Exception as e: log.append(f'latency figure failed: {e!r}')
    J['defects'] = sorted(set(D), key=lambda x: ({'blocker': 0, 'major': 1, 'minor': 2}[x[0]], x[1])); J['findings'] = findings(J, D)
    try: J['tiles'] = pictures(J, R, K, seqs, rowsof, os.path.join(out, 'errors.jpg'), a.version)
    except Exception as e: log.append(f'picture grid failed: {e!r}'); J['tiles'] = 0
    J['seconds_total'] = round(time.time() - t0, 1); J['board_line'] = board_line(J); save(os.path.join(out, 'eval30.json'), J, indent=1, default=str); report(J, os.path.join(out, 'ERRORS.md'))
    h = J['ride']['headline']; n = collections.Counter(s for s, _ in J['findings'])
    print(f"{a.version}: near {' / '.join(fm(p['near_classified']) for p in h)}  far {' / '.join(fm(p['far_classified']) for p in h)}  thr {' / '.join(fm(p['thr'], 2) for p in h)}; findings {n['blocker']} blocker, {n['major']} major, {n['minor']} minor; {J['seconds_total']:.0f} s -> {out}")
    print(J['board_line'])


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--play': play(sys.argv[2], sys.argv[3], sys.argv[4:]); sys.exit()
    if len(sys.argv) > 1 and sys.argv[1] == '--latency': latency(sys.argv[2], sys.argv[3]); sys.exit()
    if len(sys.argv) > 1 and sys.argv[1] == '--models':
        import explain11 as X
        X.build(sys.argv[2], []); print(json.dumps(models_loaded())); sys.exit()
    main()
