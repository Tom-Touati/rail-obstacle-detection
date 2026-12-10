"""N1 score: seconds of alarm (confidence >= 0.3) per radar object; false objects and true objects that stand behind a nearer true object.
    python eval/n1/score.py <before dir> <after dir>      (json files written by eval/n1/dbg.py, name = package)
Labels: <package>/labels.json, list in packages.json of the folder."""
import json, os, sys
TRUE_BEHIND_M = 400          # a true object counts as 'behind another' when a nearer true object stands within this distance


def objects(rec, labels):
    """per radar object: label, frames under alarm, first steady alarm (4 of 5 frames)"""
    dt = (rec[-1]['time_ms'] - rec[0]['time_ms']) / 1000 / (len(rec) - 1); out = {}
    for f in rec:
        for o in f['objects']:
            if o['confirmed']:
                e = out.setdefault(o['id'], dict(s=0, a=[], r=[], p=[])); e['s'] = o['s_obj']; e['a'].append(o['p'] >= .3 and o['range'] > 0); e['r'].append(o['range']); e['p'].append(o['p'])
    for e in out.values():
        l = min(labels, key=lambda l: abs(l['s_label_m'] - e['s'])); e['label'] = l; a = e.pop('a'); r = e.pop('r'); p = e.pop('p')
        e['sec'] = round(sum(a) * dt, 1); e['steady'] = next((round(r[k]) for k in range(len(a) - 4) if sum(a[k:k + 5]) >= 4), None); e['min_p'] = min(p)
        e['sec_close'] = round(sum(x for x, q in zip(a, r) if q <= 200) * dt, 1)
    return out


def behind(l, labels):
    return any(o['hazard'] and 0 < l['s_label_m'] - o['s_label_m'] <= TRUE_BEHIND_M and o is not l for o in labels)


def load(d, name, pk):
    return objects(json.load(open(os.path.join(d, name + '.json'), encoding='utf-8')), json.load(open(os.path.join(pk, 'labels.json'), encoding='utf-8'))['objects'])


if __name__ == '__main__':
    A, B = sys.argv[1:3]; PK = json.load(open(os.path.join(A, 'packages.json'))); tot = {}
    for name, (pk, half) in PK.items():
        if not all(os.path.exists(os.path.join(d, name + '.json')) for d in (A, B)): continue
        L = json.load(open(os.path.join(pk, 'labels.json'), encoding='utf-8'))['objects']; a, b = load(A, name, pk), load(B, name, pk)
        for i in a:
            l = a[i]['label']; g = 'front'
            if not l['hazard']: g = 'FALSE behind' if behind(l, L) else 'false'
            elif behind(l, L): g = 'true behind'
            if l['class'] == 'phantom' and half.endswith('9'): g = 'FALSE front'
            if half.startswith(('DEV', 'CHECK')) and l['class'] != 'phantom' and not l['hazard']: g = 'other false'
            if half in ('DEV', 'CHECK') and l['class'] != 'phantom' and not l['hazard']: g = 'other false'
            x, y = a[i], b.get(i, dict(sec=0, steady=None, sec_close=0)); t = tot.setdefault((half, g), [0, 0]); t[0] += x['sec']; t[1] += y['sec']
            if x['sec'] or y['sec'] or '-v' in sys.argv: print(f"{half:6}{name:6}{i:4}{l['name'][:18]:19}{g:13} alarm s {x['sec']:5} -> {y['sec']:5}   steady from {x['steady']} -> {y['steady']} m   within 200 m {x['sec_close']} -> {y['sec_close']} s")
    for k in sorted(tot): print(k, '%.1f -> %.1f s' % tuple(tot[k]))
