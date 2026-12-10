import json,sys,os
sys.path.insert(0,os.path.dirname(__file__))
from blob_study_score import ride_metrics
for t in sys.argv[1:]:
    m=ride_metrics(json.load(open(f'eval/out/v23/{t}/summary.json')))
    print(t.ljust(14),'FAfr',m['fa_frames'],'FAs',m['fa_s'],'wrongP',m['wrong_person'],'auc',m['auc'],'alarm far/near',m['person_far']['alarm'],m['person_near']['alarm'],'label',m['person_far']['label'],m['person_near']['label'],'cov near/far/trip',[ [m[k]['cov'][b] for b in ('0-100','100-200','200-400')] for k in ('person_near','person_far','tripod')])
