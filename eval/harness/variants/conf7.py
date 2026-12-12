"""Step 7.5: two outputs per row and CLIP's evidence scaled by size.
  'something is there' = the row's confidence:
      log-odds = v26/v29's own log-odds (prior + radar + segmenter)                         [radar: re-detection count, staleness decay and
                                                                                             still-object consistency, set by reasoning in
                                                                                             solution_v26, not learned: only the ride has radar]
               + KAPPA * (LLR_o[size bin](CLIP object score) + LLR_u[size bin](unusual score))   [tables: calib_llr.py on DEV crops of
                                                                                             RailGoerl24; KAPPA = 0.5 because o and u come from
                                                                                             one embedding]
      A person's body and its hole are already one joint cue cell in v26's camera term, and CLIP is not run on person rows, so they count once.
      No part may lower what another clearly saw: if v29's own confidence is at least CLEAR, CLIP cannot lower it; CLIP can always raise.
      Rows held by the switch / crossing veto ('infrastructure') keep the veto's cap.
  'what it is' = the class with its own confidence (row key class_conf; harness only, inject.py has no column for it):
      named by CLIP (p of the best class prompt >= tau on the frame-averaged embedding): that class, class_conf = that p;
      otherwise 'unknown obstacle' (the user's rule: a blob is always reported), class_conf = the best class prompt's p;
      a person from the segmenter keeps 'person'; its class_conf is the row confidence (v26 does not expose its person evidence).
      With a table that has 'class_curve' (out/llr_plain_v2.json), class_conf is CLIP's p mapped through that DEV curve."""
import json, math

import numpy as np

from variants.naming import sbin


def llr(T, feat, b, x):
    t = T[feat].get(str(b))
    if not t or x is None or not t['edges']: return 0.0
    return float(t['llr'][int(np.searchsorted(t['edges'], x))])


def install(V, table, clear=0.6, kappa=0.5):
    T = json.load(open(table, encoding='utf-8')); f0 = V.frame; lg = lambda p: math.log(max(p, 1e-4) / max(1 - p, 1e-4))

    def frame(f):
        rows, ms = f0(f); N = V.namer
        for r in rows:
            p0 = float(r['confidence']); st = N.mem.get(r['id'])
            if r['class'] == 'person' and not r.get('_cp'): r['class_conf'] = round(p0, 3); continue      # _cp (step 8.11): 'person' named by CLIP on a non-person row: treated like any CLIP name
            if r['class'] == 'infrastructure' or st is None or st.get('p') is None or st.get('o') is None:
                if r['class'] == 'obstacle': r['class'] = 'unknown obstacle'
                r['class_conf'] = 0.0; continue
            b = sbin(st['size']); e = kappa * (llr(T, 'o', b, st['o']) + llr(T, 'u', b, st.get('u')))
            p = 1 / (1 + math.exp(-(lg(p0) + e)))
            if p0 >= clear: p = max(p, p0)
            r['confidence'] = round(p, 3); r['_e'] = round(e, 3)
            pc = st['p'][:N.ncls]; k = int(np.argmax(pc))
            cc = (lambda q: float(np.interp(q, T['class_curve']['x'], T['class_curve']['y']))) if 'class_curve' in T else float      # DEV class-confidence curve (calib_llr.py), if the table has one
            if r['class'] in N.names[:N.ncls]: r['class_conf'] = round(cc(float(st['p'][N.names.index(r['class'])])), 3)
            else: r['class'] = 'unknown obstacle'; r['class_conf'] = round(cc(float(pc[k])), 3)
        return rows, ms
    V.frame = frame
