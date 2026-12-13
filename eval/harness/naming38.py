"""class and confidence of every track against range: python naming.py ROWS.json [ROWS2.json ...]  -> table (stdout, markdown) ; naming.pic(list, out)"""
import json, sys, collections
def tracks(path):
    R = json.load(open(path, encoding='utf-8'))['rows']; R = R['ride'] if isinstance(R, dict) and 'ride' in R else R
    if isinstance(R, dict): R = list(R.values())[0]
    T = collections.OrderedDict()
    for i, rows in enumerate(R):
        for r in rows: T.setdefault(r['id'], []).append((i, r['range_m'], r['class'], r['confidence'], r['sources'], (r.get('_ctx') or {})))
    return T, len(R)
def describe(tr):
    segs = []
    for i, z, c, p, s, x in tr:
        if not segs or segs[-1][0] != c: segs.append([c, z, z, i, i, p, p])
        segs[-1][2] = z; segs[-1][4] = i; segs[-1][6] = p
    ch = len(segs) - 1; st = [b[3] - a[3] for a, b in zip(tr, tr[1:]) if b[0] == a[0] + 1]; jumps = sum(1 for d in st if abs(d) > 0.2)
    drops = 0; run = 0.0
    for d in st:
        if d < 0: run += -d
        else: drops += run >= 0.1; run = 0.0
    drops += run >= 0.1
    alarm = sum(1 for q in tr if q[3] >= 0.30) * 0.2
    return segs, ch, jumps, drops, alarm, max(st, default=0), min(st, default=0)
def conf_at(tr, ranges):
    out = []
    for a in ranges:
        q = next((q for q in tr if q[1] <= a), None); out.append('-' if q is None or tr[0][1] < a else '%.2f' % q[3])
    return out
if __name__ == '__main__':
    AT = (900, 700, 500, 400, 300, 200, 100, 50)
    for p in sys.argv[1:]:
        T, n = tracks(p); print('\n###', p, n, 'pictures')
        print('| track | rows | class by range (m) | class changes | conf at ' + ' / '.join(map(str, AT)) + ' m | min-max conf | steps > 0.2 | falls >= 0.1 | largest step up / down | s at >= 0.30 |'); print('|---' * 10 + '|')
        for k, tr in T.items():
            segs, ch, j, d, al, up, dn = describe(tr)
            print('| %s | %d | %s | %d | %s | %.2f-%.2f | %d | %d | %+.2f / %+.2f | %.1f |' % (k, len(tr), '; '.join("'%s' %.0f -> %.0f (%.2f -> %.2f)" % (c, a, b, p0, p1) for c, a, b, i0, i1, p0, p1 in segs), ch, ' / '.join(conf_at(tr, AT)), min(q[3] for q in tr), max(q[3] for q in tr), j, d, up, dn, al))
