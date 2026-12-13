"""side logs made by rows2side.py -> {variant: {oid: [[true range, conf], ...]}} for plot_dips.py.   python eval/dips/extra.py OUT.json name=side.jsonl=obj.csv ..."""
import csv, json, sys, collections
out = {}
for a in sys.argv[2:]:
    n, s, o = a.split('='); Z = collections.defaultdict(list)
    for r in csv.DictReader(open(o, encoding='utf-8')): Z[r['object_id']].append(float(r['true_range_m']))
    C = collections.defaultdict(list)
    for l in open(s, encoding='utf-8'):
        for r in json.loads(l)['rows']: C[r['id']].append(r['conf'])
    out[n] = {k: [[z, c] for z, c in zip(Z[k], C[k])] for k in C}
json.dump(out, open(sys.argv[1], 'w', encoding='utf-8'))
