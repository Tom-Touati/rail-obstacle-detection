"""csvdiff42: two results.csv files -> same (time_ms, object_id) keys? every field equal apart from switch words?   python csvdiff42.py A.csv B.csv"""
import collections, csv, sys

SW = {'object on switch', 'empty switch'}
a, b = [list(csv.DictReader(open(p, encoding='utf-8'))) for p in sys.argv[1:3]]
ka = {(r['time_ms'], r['object_id']): r for r in a}; kb = {(r['time_ms'], r['object_id']): r for r in b}
print('rows', len(a), len(b), 'only A', len(set(ka) - set(kb)), 'only B', len(set(kb) - set(ka)))
c = collections.Counter(); ex = []
for k in sorted(set(ka) & set(kb)):
    for f in ka[k]:
        if ka[k][f] != kb[k].get(f):
            sw = f == 'class' and ka[k][f] in SW and kb[k][f] in SW; c[(f, sw, ka[k][f] if f == 'class' else '', kb[k][f] if f == 'class' else '')] += 1
            if not sw and len(ex) < 5: ex.append((k, f, ka[k][f], kb[k][f]))
print('differences (field, switch-word only, old, new):', dict(c)); print('examples of non-switch differences:', ex)
