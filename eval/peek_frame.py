import sys, os, csv, json, numpy as np
from PIL import Image
M=os.environ.get('RAIL_MAIN', '..') + '/'
sys.path.insert(0,'solution_v23')
import params as P
import camera as C
fr=list(csv.DictReader(open('frames.csv')))
def load(i):
    r=fr[i]; stem=f"{int(r['index']):04d}_{r['time_ms']}"
    return np.array(Image.open(M+'tools/rails/seg_m2f/labels/'+stem+'.png')), np.array(Image.open(M+'tools/rails/seg_m2f/rail/'+stem+'.png')), stem
if __name__=='__main__':
    i=int(sys.argv[1]); Z=float(sys.argv[2])
    lab,rail,stem=load(i)
    for en in (False,True):
        P.OT_ENABLE=en
        v=C.FrameView(lab,rail,P.V_H)
        c=v.cues(Z)
        print('OT',en,'top',v.top_row,'reach',round(v.reach_m),'own_ok',v.own_ok,'zones',v.turnout_zones)
        print({k:(round(x,2) if isinstance(x,float) else x) for k,x in c.items()})
        print('cands',[(round(b['Z']),round(b['lat'],2),b['h'],round(b['ratio'],2)) for b in v.candidates(Z)])
        print('uhat@v0', None if v._uhat is None else round(float(v._uhat[int(round(c['v0']))]),1), 'centre_at', v.centre_at(c['v0']))
