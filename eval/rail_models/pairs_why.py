"""Why lines of one picture are (not) accepted by switch_pairs: per traced line its side facts or the reason. python pairs_why.py MODEL_OUT m2f PKG:@odo"""
import json, os, sys
import cv2, numpy as np
import switch_pairs as SP
B, R = SP.B, SP.R
mo, model, a = sys.argv[1:4]; pkn, sv = a.split(':@'); pk, g, L = R.packs(pkn); e = min(L, key=lambda e: abs(e['odo'] - float(sv))); f = pk['frames'][e['k']]
stem = f.get('stem') or os.path.splitext(os.path.basename(f['img']))[0]; im = cv2.imread(os.path.join(mo, model, pkn, stem + '.png'), 0).astype(np.float32)
TL = {json.loads(l)['k']: json.loads(l) for l in open(os.path.join(mo, 'lines_%s.jsonl' % pkn), encoding='utf-8')}
prof = B.RM.tep_prof(TL.get(e['k'], {}), e['vh'], g, im.shape[0]); M = R.Mosaic(g, int((e['odo'] + R.ZMAX) / R.DS) + 8); i0, W = M.add(im, e['vh'], prof, e['odo'])
for ii, xx in SP.traced(W):
    s = ii * R.DS; keep = np.abs(np.abs(xx) - SP.HG) > B.OWN
    print('line s %.0f-%.0f x %.2f..%.2f n %d keep %d' % (i0 * R.DS + s[0], i0 * R.DS + s[-1], xx[0], xx[-1], len(ii), keep.sum()))
    for side in (-1, 1):
        o = side * xx[keep] - SP.HG
        if len(o) < 8: continue
        p, rms = SP.fit(s[keep], o); sl = np.median(np.polyval(np.polyder(p), s[keep]))
        print('   side %+d median o %.2f rms %.3f slope 1:%.0f curv R %.0f' % (side, np.median(o), rms, 1 / max(abs(sl), 1e-6), 1 / max(abs(2 * p[0]), 1e-9)))
    print('   facts', [(q['kind'], q.get('opens'), None if q.get('meet') is None else round(i0 * R.DS + q['meet'])) for q in SP.line_facts(ii, xx)])
