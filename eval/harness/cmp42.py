"""cmp42: v42h vs v41jh replay rows (eval30 row stores), picture by picture.
  1. every row of both, matched by id: any difference other than the class word of a switch row ('object on switch' / 'empty switch') is listed
  2. switch-word rows labelled from the package: 'object' if a labelled thing (or person) is within max(5 m, 3 %) of the row's range in that
     picture, else 'empty' if a switch echo / switch place is, else 'other'; accuracy = objects worded 'object on switch', empties 'empty switch'
  3. word changes per (package, id): the frames where the word differs
  4. mdsw milliseconds per picture (v42h 'ms')
    python cmp42.py OLD_ROWS_DIR[:OLD2] NEW_ROWS_DIR OUT.json        Never reads evaluate.py."""
import glob, json, os, sys

import numpy as np

DATA = os.environ.get('HARNESS_DATA', os.path.expanduser('~/harness_dino/data'))
SW = ('object on switch', 'empty switch')


def label(p, i, z):
    f = p['frames'][i] if i < len(p['frames']) else None
    if f is None: return 'other'
    tol = max(5.0, 0.03 * z)
    for o in p.get('objects', []):
        zo = o['z'].get(str(f['i'])) if 'z' in o else o['s'] - f['odo']
        if zo is not None and abs(zo - z) <= tol: return 'object'
    for q in f.get('people', []):
        q = q if not isinstance(q, dict) else q.get('z', -1e9)
        if abs(float(q) - z) <= tol: return 'object'
    for e in p.get('echoes', []):
        ze = e['z'].get(str(f['i']))
        if e.get('kind') == 'switch' and ze is not None and abs(ze - z) <= tol: return 'empty'
    for s in p.get('switches', []):
        if abs((s - f['odo']) - z) <= tol: return 'empty'
    return 'other'


def main(old, new, out):
    olds = old.split(':'); R = dict(other_diffs=[], words={}, acc={}, changes={}, ms=[], ms_sw=[], packages=[])
    for fn in sorted(glob.glob(os.path.join(new, '*.json'))):
        pk = os.path.basename(fn)[:-5]
        if pk in ('timing',) or pk.startswith('ride@'): continue
        of = next((os.path.join(o, pk + '.json') for o in olds if os.path.exists(os.path.join(o, pk + '.json'))), None)
        if of is None: continue
        A, B = json.load(open(of, encoding='utf-8')), json.load(open(fn, encoding='utf-8')); R['packages'].append(pk)
        pn = pk.split('~')[0]; pf = os.path.join(DATA, 'packages', pn + '.json'); p = json.load(open(pf, encoding='utf-8')) if os.path.exists(pf) else {'frames': []}
        for i, (ra, rb) in enumerate(zip(A['rows'], B['rows'])):
            da, db = {r['id']: r for r in ra}, {r['id']: r for r in rb}
            if set(da) != set(db): R['other_diffs'].append([pk, i, 'ids', sorted(set(da) ^ set(db))]); continue
            for k, a in da.items():
                b = db[k]
                for f_ in ('range_m', 'confidence', 'sources', 'lateral_m'):
                    if a.get(f_) != b.get(f_): R['other_diffs'].append([pk, i, k, f_, a.get(f_), b.get(f_)])
                if a['class'] != b['class'] and not (a['class'] in SW and b['class'] in SW): R['other_diffs'].append([pk, i, k, 'class', a['class'], b['class']])
                if a['class'] in SW or b['class'] in SW:
                    lab = label(p, i, b['range_m']); key = f'{pk}|{k}'; w = R['words'].setdefault(key, dict(label=[], old=[], new=[], i=[], z=[]))
                    w['label'].append(lab); w['old'].append(a['class']); w['new'].append(b['class']); w['i'].append(i); w['z'].append(b['range_m'])
            ms = B['ms'][i] if i < len(B['ms']) else {}
            R['ms'].append(float(ms.get('mdsw', 0.0)))
            if 'mdsw' in ms: R['ms_sw'].append(float(ms['mdsw']))
    for key, w in R['words'].items():
        pk = key.split('|')[0]; grp = 'ride' if pk.startswith('ride') else 'ext'
        for lab, o, n in zip(w['label'], w['old'], w['new']):
            a = R['acc'].setdefault(f'{grp}|{lab}', dict(n=0, old_obj=0, new_obj=0, or_obj=0))
            a['n'] += 1; a['old_obj'] += o == 'object on switch'; a['new_obj'] += n == 'object on switch'; a['or_obj'] += (o == 'object on switch') or (n == 'object on switch')
        ch = [(i, o, n) for i, o, n in zip(w['i'], w['old'], w['new']) if o != n]
        if ch: R['changes'][key] = dict(n=len(ch), first=ch[0], last=ch[-1], labels=sorted(set(w['label'])))
    m = np.array(R['ms']); s = np.array(R['ms_sw']) if R['ms_sw'] else np.zeros(1)
    R['ms_summary'] = dict(pictures=len(m), median=float(np.median(m)), p95=float(np.quantile(m, 0.95)), max=float(m.max()), switch_pictures=len(R['ms_sw']), sw_median=float(np.median(s)), sw_p95=float(np.quantile(s, 0.95)))
    R.pop('ms'); R.pop('ms_sw'); json.dump(R, open(out, 'w', encoding='utf-8'), indent=1)
    print('packages', len(R['packages']), 'other diffs', len(R['other_diffs']), 'word changes', len(R['changes'])); print(json.dumps(R['acc'], indent=0)); print(R['ms_summary'])


if __name__ == '__main__':
    main(*sys.argv[1:4])
