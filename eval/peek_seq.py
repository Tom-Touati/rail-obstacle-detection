import sys, numpy as np
sys.path.insert(0,'eval')
from peek_frame import *
a,b,Z=int(sys.argv[1]),int(sys.argv[2]),float(sys.argv[3])
P.OT_ENABLE=True
tr=C.OwnTrack()
for i in range(0,b+1):
    lab,rail,stem=load(i)
    v=C.FrameView(lab,rail,P.V_H,tr)
    if i>=a:
        c=v.cues(Z)
        print(i,'th',np.round(tr.theta,1),'ok',v.own_ok,'top',v.top_row,'u0',None if c is None else round(c['u0'],1),'on',None if c is None else c['on_mask'],'occl',None if c is None else c['occluded'],'thing',None if c is None else round(c['thing'],2),'lat',None if c is None or c['lateral'] is None else round(c['lateral'],2),'zones',[(round(x),round(y)) for x,y in v.turnout_zones])
