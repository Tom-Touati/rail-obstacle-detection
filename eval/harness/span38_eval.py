"""Switch spans against the by-eye labels (switch_spans.json), from the profile logs of a run with A30_SPANLOG (span_d0_<package>.jsonl in the working folder): python span38_eval.py [T]"""
import json, sys, numpy as np
sys.path.insert(0, 'variants'); import span38
LAB = json.load(open('switch_spans.json', encoding='utf-8'))
def run(pkn, T=0.10, zmax=400):
    M = span38.SpanMap(T=T); H = []
    for l in open('span_d0_%s.jsonl' % pkn, encoding='utf-8'):
        e = json.loads(l); M.update([r for r in e['prof'] if r[0] <= zmax], e['odo']); H.append((e['k'], e['odo'], M.spans()))
    return M, H
def score(pkn, T=0.10):
    M, H = run(pkn, T); fin = H[-1][2]; out = []; used = set()
    for sw in LAB[pkn]['switches']:
        a, b = sw['s0'], sw['s1']; m = [sp for sp in fin if sp['s1'] > a and sp['s0'] < b]
        if not m: out.append((sw['name'], 'MISSED', None, None, None, None, None, None)); continue
        sp = dict(s0=min(x['s0'] for x in m), s1=max(x['s1'] for x in m)); used |= {(x['s0'], x['s1']) for x in m}
        def first(key, true, tol):
            r = None
            for k, odo, S in H:                                      # range to the switch's near end at which this end is within tol and stays so
                mm = [x for x in S if x['s1'] > a and x['s0'] < b]; v = (min(x['s0'] for x in mm) if key == 's0' else max(x['s1'] for x in mm)) if mm else None
                ok = v is not None and abs(v - true) <= tol
                if ok and r is None: r = a - odo
                if not ok: r = None
                if odo > a - 28: break
            return r
        out.append((sw['name'], '%d-%d' % (sp['s0'], sp['s1']), sp['s0'] - a, sp['s1'] - b, first('s0', a, 10), first('s0', a, 20), first('s1', b, 10), first('s1', b, 20)))
    false = [sp for sp in fin if (sp['s0'], sp['s1']) not in used]
    return out, false, H[-1][1] - H[0][1], M
if __name__ == '__main__':
    T = float(sys.argv[1]) if len(sys.argv) > 1 else 0.10
    for pkn in LAB:
        if pkn.startswith('_'): continue
        o, f, km, M = score(pkn, T); print(pkn, LAB[pkn]['role'], 'nominal', [round(x, 2) for x in M.nom], 'line m', round(km))
        for r in o: print('   ', r)
        print('    false spans', [(x['s0'], x['s1'], x['peak']) for x in f])
