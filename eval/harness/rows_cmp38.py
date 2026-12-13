import json, sys, collections
def load(p):
    R = json.load(open(p, encoding='utf-8'))['rows']
    if isinstance(R, dict): R = R['ride'] if 'ride' in R else list(R.values())[0]
    return R
a = load(sys.argv[1]); b = load(sys.argv[2])
key = lambda r, c=True: (r['id'], r['range_m'], r['confidence'], r['sources']) + ((r['class'],) if c else ())
print('pictures identical incl class', sum([key(x) for x in A] == [key(x) for x in B] for A, B in zip(a, b)), 'excl class', sum([key(x, False) for x in A] == [key(x, False) for x in B] for A, B in zip(a, b)), 'of', len(a), len(b), 'rows', sum(map(len, a)), sum(map(len, b)))
print(collections.Counter((x['class'], y['class']) for A, B in zip(a, b) if len(A) == len(B) for x, y in zip(A, B) if x['id'] == y['id']))
