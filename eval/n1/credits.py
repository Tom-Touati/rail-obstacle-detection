"""N1: whose body is the blob that each radar object was given? Only credits that raised the score (a blob was given). Evaluation only.
    python eval/n1/credits.py <run dir> <truth_boxes.json> [-v]"""
import collections, json, os, sys
import numpy as np
SC = dict(A20='A', A60='A', G100='G', G80='G', E120='E', F40='F', F100='F', B80='B', B30='B', I60='I', Af60='A', Ef50='E', Gf30='G', Ff50='F', Bf40='B', If50='I', SA='A', SG='G', SF='F', SI='I')


def owner(b, boxes):
    """nearest true object that covers at least 60 % of the blob box (3 px margin), or is at least half inside it"""
    x0, x1, y0, y1 = b['u'] - b['w'] / 2, b['u'] + b['w'] / 2, b['top'], b['v'] + 1
    for t in sorted(boxes, key=lambda t: t['Z']):
        i = lambda m: max(0, min(x1, t['u'] + t['w'] / 2 + m) - max(x0, t['u'] - t['w'] / 2 - m)) * max(0, min(y1, t['v'] + 1 + m) - max(y0, t['v'] - t['h'] - m))
        if i(3) >= .6 * (x1 - x0) * (y1 - y0) or i(0) >= .5 * t['w'] * t['h']: return t
    return None


def crop_table(run, truth, verbose=False):
    """the same for the far crop pass: the person place that gave an object its extra log-odds"""
    PK = json.load(open(os.path.join(run, 'packages.json'))); tot = {}
    for name, (pk, half) in PK.items():
        f = os.path.join(run, name + '.json')
        if not os.path.exists(f): continue
        T = truth[SC.get(name, name)]; per = {}
        for r in json.load(open(f)):
            for o in r['objects']:
                e = o.get('far')
                if not e or e['term'] <= 0: continue
                w = owner(dict(u=e['u'], w=.35 * e['hp'], top=e['v'] - e['hp'], v=e['v']), T[r['index']])
                k = 'background' if w is None else 'right' if abs(w['s'] - o['s_obj']) <= max(5, .03 * o['range']) else 'nearer body' if w['s'] < o['s_obj'] else 'farther body'
                per.setdefault(o['id'], collections.Counter())[k + ('' if k in ('right', 'background') else ' (%s)' % w['name'])] += 1; tot.setdefault(half, collections.Counter())[k] += 1
        if verbose:
            for i, c in per.items(): print('crop', name, i, dict(c))
    return tot


def table(run, truth, verbose=False):
    PK = json.load(open(os.path.join(run, 'packages.json'))); tot = {}
    for name, (pk, half) in PK.items():
        f = os.path.join(run, name + '.json')
        if not os.path.exists(f): continue
        T = truth[SC.get(name, name)]; per = {}
        for r in json.load(open(f)):
            for o in r['objects']:
                c = o['cues']
                if not o['confirmed'] or c is None or not c['n_blobs'] or c.get('occluded'): continue
                q = [q for q in r['cue_calls'] if q['blobs'] and abs(q['Z'] - o['range']) < 3]
                if not q: continue
                q = min(q, key=lambda q: abs(q['Z'] - o['range'])); b = max(q['blobs'], key=lambda b: (b['person_frac'] >= .5, b['ratio'])); w = owner(b, T[r['index']])
                k = 'background' if w is None else 'right' if abs(w['s'] - o['s_obj']) <= max(5, .03 * o['range']) else 'nearer body' if w['s'] < o['s_obj'] else 'farther body'
                per.setdefault(o['id'], collections.Counter())[k + ('' if k in ('right', 'background') else ' (%s)' % w['name'])] += 1; tot.setdefault(half, collections.Counter())[k] += 1
        if verbose:
            for i, c in per.items(): print(name, i, dict(c))
    return tot


if __name__ == '__main__':
    tr = json.load(open(sys.argv[2]))
    for what, t in (('whole frame', table), ('far crop', crop_table)):
        for h, c in t(sys.argv[1], tr, '-v' in sys.argv).items():
            n = sum(c.values()); bad = c['nearer body'] + c['farther body']; print(h, what, dict(c), 'wrong credits %d of %d = %.0f %%' % (bad, n, 100 * bad / max(n, 1)))
