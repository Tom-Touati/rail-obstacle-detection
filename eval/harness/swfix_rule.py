"""Post-process stored v38e harness rows with the user's switch rule (exactly what A30_swsrc does inside all30.publish: the published
confidence of an echo at a switch is replaced; nothing upstream changes). python swrule.py ROWS_DIR STIFF_DIR SPANLOG_DIR PKG_DIR OUT_DIR"""
import json, math, os, sys, collections
CAM_PRIOR = -2.0
sg = lambda x: 1 / (1 + math.exp(-x))
FINAL = ('object', 'object at switch')
JOINS_RIDE = []   # OSM: no join point within the ride window (nearest 734 m / 1181 m from the two switch echoes)


def cam_positions(stiff, spanlog):
    """per picture k: blade-tip positions (range m) of the stiff follower's accumulated spans as of k (current + past pictures only)"""
    H = json.load(open(stiff))['H']; odo = {e['k']: e['odo'] for e in (json.loads(l) for l in open(spanlog))}
    out = {}
    for h in H:
        out[h['k']] = [s[s['points']] - h['odo'] for s in h['spans']]
    return out


def map_positions(pkg, n, kind):
    if kind == 'ride': return {k: [] for k in range(n)}
    P = json.load(open(pkg)); out = collections.defaultdict(list)
    for e in P['echoes']:
        if e['cls'] != 'switch': continue
        for k, z in e['z'].items(): out[int(k)].append(z)          # STAND-IN map: the labelled switch echo's range in this picture
    return out


def apply(rows, pos, tag):
    free = set(); out = []; log = []
    for k, R in enumerate(rows):
        P = pos.get(k, []); RR = []
        for r in R:
            r = dict(r); x = r.get('_ctx') or {}
            if x.get('echo') is not None and r['id'] not in free and r['class'] in FINAL:
                rg = r['range_m']; at = any(abs(rg - p) <= max(10.0, 0.03 * rg) for p in P)
                if at:
                    camsup = r['sources'] == 'radar+camera'; c = sg(CAM_PRIOR + x.get('cam', 0.0))
                    if camsup and 2 * c >= 0.5: free.add(r['id'])
                    else:
                        r['confidence'] = round(0.10 if not camsup else min(0.5, max(0.10, 2 * c)), 3); r['class'] = 'object at switch'; r['_rule'] = tag
                        log.append((k, r['id'], rg))
            RR.append(r)
        RR.sort(key=lambda r: -r['confidence']); out.append(RR)
    return out, log


if __name__ == '__main__':
    rd, sd, ld, pd, od = sys.argv[1:6]; os.makedirs(od, exist_ok=True)
    for pk in sys.argv[6:]:
        D = json.load(open(os.path.join(rd, pk + '.json'))); rows = D['rows']; n = len(rows)
        cam = cam_positions(os.path.join(sd, 'h_%s.json' % pk), os.path.join(ld, 'span_d0_%s.jsonl' % pk))
        mp = map_positions(os.path.join(pd, pk + '.json'), n, 'ride' if pk == 'ride' else 'ext')
        both = {k: cam.get(k, []) + mp.get(k, []) for k in range(n)}
        res = {}
        for tag, pos in (('cam', cam), ('map', mp), ('both', both)):
            R, log = apply(rows, pos, tag); res[tag] = dict(rows=R, n_rule=len(log), ids=dict(collections.Counter(i for _, i, _ in log)))
        json.dump(dict(v38e=rows, cam_pos={k: v for k, v in cam.items() if v}, map_pos={k: v for k, v in mp.items() if v}, **res), open(os.path.join(od, pk + '.json'), 'w'))
        print(pk, {t: (res[t]['n_rule'], res[t]['ids']) for t in res})
