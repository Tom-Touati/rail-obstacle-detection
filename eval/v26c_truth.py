"""Places of the real objects on the outside sequences (metres on the measured line), from the data-set boxes and the by-eye boxes of v26_rg_objects.json -> eval/labels/v26c_objects.json"""
import collections, sys
from v26c_seq import *
T = {e['stem']: e['boxes'] for e in json.load(open(MAIN + '/eval/external/railgoerl24/truth.json'))}
H = json.load(open(PKG + '/eval/labels/v26_rg_objects.json'))['objects']; OUT = {}


def add(seq, name, kind, box):
    """box: function stem -> [x0, y0, x1, y1] or None"""
    an = geom(PARTS.get(seq, (seq,))[0]); z_, pl, n_ = [], [], []
    for n, (st, odo) in enumerate(frames(seq)):
        b = box(st)
        if b is None or b[3] >= 716: continue
        z = P.F_FOOT / max(3.0, b[3] - P.V_H)
        if z <= 40: pl.append(odo + z); z_.append(z); n_.append(n)
    if not pl: print(seq, name, 'no box'); return
    near = np.argsort(z_)[:8]; s = float(np.median(np.array(pl)[near])); OUT.setdefault(seq, []).append(dict(name=name, kind=kind, s=round(s, 1), frames=[min(n_), max(n_)]))
    print(f'{seq} {name}: place {s:.1f} (spread of all boxes {np.std(pl):.1f}, {len(pl)} boxes, {max(z_):.0f} to {min(z_):.0f} m)')


def biggest(cls, ok=lambda st, b: True):
    return lambda st: max((b['box'] for b in T.get(st, []) if b['cls'] == cls and ok(st, b['box'])), key=lambda b: b[3], default=None)


if sys.argv[1:] == ['CHECK']:                                   # written before any v26 blob output on these recordings; gate rows read by eye, person boxes from the data set
    gate = {3900: 197, 3930: 207, 3990: 236, 4020: 252, 4050: 279, 4080: 307, 4110: 350, 4140: 409, 7530: 472, 7560: 424, 7590: 381, 7620: 340, 7650: 309, 7680: 290}
    g = {f'57_{k:08d}': [560, v - 60, 760, v] for k, v in gate.items()}
    add('57a', 'closed gate', 'gate', g.get); add('57b', 'closed gate', 'gate', g.get)
    for seq in ('43', '47', '57a', '57b'):                      # persons on the track line (line from the mask, no blobs)
        an = geom(PARTS.get(seq, (seq,))[0]); tm = B.TrackMap(an); hit = []
        for n, (st, odo) in enumerate(frames(seq)):
            ax = B.fit(png('rail', st) >= 128, tm, odo, v_h=P.V_H)
            for b in T.get(st, []):
                x0, y0, x1, y1 = b['box']
                if b['cls'] == 'person' and y1 < 716 and y1 - P.V_H > 55:
                    z = P.F_FOOT / (y1 - P.V_H); lat = ((x0 + x1) / 2 - P.U_VP) * z / P.F_PX - B.lat_of(ax, z)
                    if abs(lat) < .8: hit.append((n, st, round(z, 1), round(lat, 2), round(odo + z, 1)))
        print(seq, len(hit), 'person boxes on the line', hit[:3], hit[len(hit) // 2:len(hit) // 2 + 2], hit[-2:])
        if len(hit) > 5: add(seq, 'person lying', 'person lying', lambda st, H=[h[1] for h in hit]: biggest('person', lambda s_, b: True)(st) if st in H else None)
    json.dump(OUT, open(PKG + '/eval/labels/v26c_objects_check.json', 'w'), indent=1); sys.exit()
hand = collections.defaultdict(dict)
for e in H:
    if e['boxes'] != 'truth':
        for f in (e['f'] if isinstance(e['f'], list) else [e['f']]): hand[(e['rec'], e['kind'])][f"{e['rec']:02d}_{f:08d}"] = e['boxes'][0]
for (rec, kind), m in hand.items(): add(str(rec), kind, kind, m.get)
num = lambda st: int(st[3:])
add('13', 'bicycle', 'bicycle', biggest('bicycle', lambda st, b: num(st) <= 1900)); add('12', 'bicycle', 'bicycle', biggest('bicycle', lambda st, b: num(st) >= 2000))
for r in ('46', '48'): add(r, 'person lying', 'person lying', biggest('person', lambda st, b: 560 < (b[0] + b[2]) / 2 < 760 and num(st) < 1100))
json.dump(OUT, open(PKG + '/eval/labels/v26c_objects_dev.json', 'w'), indent=1)
