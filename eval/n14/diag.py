import sys,pickle,numpy as np
S=sys.argv[1]
F=10994.
from collections import defaultdict
for sc in sys.argv[2:]:
    R=pickle.load(open(f'{S}/{sc}.pkl','rb')); blob=defaultdict(list); rows=defaultdict(list)
    # true foot vs model horizon
    for r in R:
        for b in r['blobs']:
            if b['h']>=20 and abs(b['lat'])<=1.5: blob[b['target']].append((r['true'][b['target']]['Z'] if b['target'] else b['Z'],b,r))
        for q in r['rows']:
            c=[(abs(q['range_m']-t['range']),n) for n,t in r['true'].items()]; rows[q['object_id']].append((r['index'],q['range_m'],min(c)[1] if c else None,min(c)[0] if c else None))
    for k,v in blob.items():
        if k is None: print(sc,'unattributed',len(v),[(round(a),b['h'],r['index']) for a,b,r in v[:12]]); continue
        for lo,hi in((20,60),(60,100),(100,200),(200,320),(320,500)):
            q=[x for x in v if lo<=x[0]<hi]
            if not q: continue
            t=[r['true'][k] for _,_,r in q]; f=lambda a:'%.1f/%.1f/%.1f'%tuple(np.percentile(a,(10,50,90)))
            print(sc,k,lo,hi,len(q),'foot px err',f([b['v']-x['v'] for (_,b,_),x in zip(q,t)]),'head',f([b['top']-(x['v']-x['hp']+1) for (_,b,_),x in zip(q,t)]),'horizon (true foot - model)',f([x['v']-r['v_h']-F/x['Z'] for (_,_,r),x in zip(q,t)]),'range err m',f([b['Z']-x['Z'] for (_,b,_),x in zip(q,t)]),'hp %.0f'%np.median([x['hp'] for x in t]))
    for k,v in rows.items(): print('  row',sc,k,len(v),'frames',v[0][0],v[-1][0],'nearest',set(x[2] for x in v),'err median',np.median([x[3] for x in v]) if v[0][3] is not None else None)
