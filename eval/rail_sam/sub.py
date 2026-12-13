"""python sub.py SRC DST K0 K1 : a package restricted to span-log pictures K0..K1 (for quick looks), written as packages/DST.json + log/span_d0_DST.jsonl"""
import json, os, sys
import common as C
src, dst, k0, k1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
pk = json.load(open(os.path.join(C.DATA, 'packages', src + '.json'), encoding='utf-8')); json.dump(pk, open(os.path.join(C.DATA, 'packages', dst + '.json'), 'w', encoding='utf-8'))
with open(os.path.join(C.DATA, 'log', 'span_d0_%s.jsonl' % dst), 'w', encoding='utf-8') as fo:
    for l in open(os.path.join(C.DATA, 'log', 'span_d0_%s.jsonl' % src), encoding='utf-8'):
        if k0 <= json.loads(l)['k'] <= k1: fo.write(l)
