"""Shared parts of the evaluation harness: sequences, truth, matching, cache.  Never reads evaluate.py.

A *package* is one recording (pictures, stored masks, INS, radar, truth): data/<package>.json, written by prepare.py.
A *sequence* is one object in one package, approached by the train: one entry of subset.json."""
import hashlib, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..'))                 # the solution folder (holds core/ and harness/)
DATA = os.environ.get('HARNESS_DATA', os.path.join(HERE, 'data'))        # packages and cache; not in git
CACHE = os.path.join(DATA, 'cache')
CFG = json.load(open(os.path.join(HERE, 'config.json'), encoding='utf-8'))
K_PASTE = 10994.0 / 10572.0      # ballast plane / rail-top plane: how much too far a pasted object of scenes A-J looks
TOL = lambda z: max(5.0, 0.03 * z)                 # the assignment's rule: this row is on the object
WIDE = lambda z: max(15.0, 0.10 * z)               # still the same object, but at the wrong distance


def load(p):
    return json.load(open(p, encoding='utf-8'))


def save(p, x, **kw):
    os.makedirs(os.path.dirname(p), exist_ok=True); t = f'{p}.{os.getpid()}.tmp'
    json.dump(x, open(t, 'w', encoding='utf-8'), **kw); os.replace(t, p)


def memo(kind, key, fn):
    """Cache for anything slow: kind = rows | masks | blobs | crops | embeddings ...; key must name everything the result depends on."""
    p = os.path.join(CACHE, kind, key + '.json')
    if os.path.exists(p):
        return load(p)
    x = fn(); save(p, x); return x


def sha(paths, extra=''):
    h = hashlib.sha256(extra.encode())
    for p in sorted(paths):
        h.update(os.path.basename(p).encode()); h.update(open(p, 'rb').read().replace(b'\r\n', b'\n'))
    return h.hexdigest()


def package(name):
    return load(os.path.join(DATA, 'packages', name + '.json'))


SET = os.environ.get('HARNESS_SET', 'subset')                       # subset = step 1 (pasted scenes); real = the judging set of step 2
RES = os.path.join(DATA, 'results' if SET == 'subset' else 'results_' + SET)


def subset():
    return load(os.path.join(HERE, SET + '.json'))


def px(obj, z, f):
    """apparent size in pixels: the height; for things much wider than high (beam, branch, gate, lying person) the side of a square of the same area"""
    h, w = obj['h'], obj['w']
    return f * (h if w <= 2 * h else (w * h) ** 0.5) / max(z, 1.0)


def dist(pk, obj, fr):
    """distance of the object from the train at the time of the picture (m); objects of a standing train carry it per picture"""
    if 'z' in obj: return obj['z'].get(str(fr['i']))
    return obj['s'] - fr['odo']


def row_error(obj, z, row):
    """metres between a row and the object. A distance read from the picture is compared with where the object APPEARS
    (k_cam: 1.04 for things pasted on the wrong plane), a radar distance with where it is."""
    return row['range_m'] - z * (1.0 if 'radar' in row['sources'] else obj['k_cam'])


def on(obj, z, rows, conf):
    """rows on this object: within max(5 m, 3 %) and at least this confident"""
    return [r for r in rows if r['confidence'] >= conf and abs(row_error(obj, z, r)) <= TOL(z)]


def hit(obj, z, rows):
    return len(on(obj, z, rows, CFG['alarm'])) > 0


def identified(obj, z, rows):
    r = on(obj, z, rows, CFG['alarm'])
    return bool(r) and max(r, key=lambda x: x['confidence'])['class'] == obj['cls']


def of4(flags):
    """3 of the 4 pictures of a burst"""
    return sum(flags) >= CFG['need']


def at_switch(pk, place):
    """a switch is a stretch, not a point: its blades and motor cover lie up to 60 m before the point the radar sees (cover of the ride's switch 2: 1031 m, radar point 1091 m)"""
    a, b = CFG['switch_zone_m']; return pk.get('switch_yard', False) or any(s - a <= place <= s + b for s in pk['switches'])
