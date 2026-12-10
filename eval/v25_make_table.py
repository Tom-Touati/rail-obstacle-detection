"""solution_v25/far25.json from the DEV half of the FAR set: LLR bins, 5 % threshold, log-odds term per range bin (amendment A1).
    python eval/v25_make_table.py far_set.pkl maps_dir f:<N> """
import json, math, os, pickle, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v25_far_score as S  # noqa: E402

W = pickle.load(open(sys.argv[1], 'rb')); D = sys.argv[2]; meth = sys.argv[3]; sp, kd, bn = [np.array([w[x] for w in W]) for x in ('split', 'kind', 'bin')]
out = dict(source='eval/v25_make_table.py, FAR set DEV half only (eval/out/v25_amendments.md A1)', frames=int(meth.split(':')[1]))
for name, m in (('single', 'b'), ('stack', meth)):
    s, info = S.build(W, D, m, 0)
    if info:
        s = s / info['kappa']                                   # the solution uses the plain sum
    cl = (sp == 'dev') & (kd == 'clear'); ps = (sp == 'dev') & (kd == 'person'); t = float(np.quantile(s[cl], 1 - S.FPR, method='higher')); fu = S.wilson(int((s[cl] > t).sum()), int(cl.sum()))[1]; term = []
    for b in range(5):
        q = ps & (bn == b); lo = S.wilson(int((s[q] > t).sum()), int(q.sum()))[0]; term.append(round(float(min(2.0, max(0.0, math.log(max(lo, 1e-6) / fu)))), 3))
    out[name] = dict(threshold=t, term=term, bin_hi=[250, 350, 450, 600, 800], fpr_upper=round(fu, 4), **({k: info[k] for k in ('edges', 'llr', 'kappa')} if info else {}))
json.dump(out, open(os.path.join(S.PKG, 'solution_v25', 'far25.json'), 'w'), indent=1); print(json.dumps(out, indent=1))
