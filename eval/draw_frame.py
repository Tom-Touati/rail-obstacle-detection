import sys, numpy as np, cv2
sys.path.insert(0,'eval')
from peek_frame import *
i=int(sys.argv[1]); out=sys.argv[2]
tr=C.OwnTrack(); P.OT_ENABLE=True
n0=max(0,i-int(sys.argv[3])) if len(sys.argv)>3 else max(0,i-30)
for k in range(n0,i+1):
    lab,rail,stem=load(k); v=C.FrameView(lab,rail,P.V_H,tr)
img=cv2.imread(M+fr[i]['file']); ov=img.copy()
rm=rail>=128; ov[rm]=(0.6*ov[rm]+0.4*np.array([0,0,255])).astype(np.uint8)
for r in range(v.H):
    if v._uhat is not None and r>P.V_H+2: cv2.circle(ov,(int(v._uhat[r]),r),1,(255,255,0),-1)
    if np.isfinite(v.centre[r]): cv2.circle(ov,(int(v.centre[r]),r),1,(0,255,0),-1)
    if v.turnout_row[r]: cv2.circle(ov,(5,r),2,(0,255,255),-1)
cv2.imwrite(out,ov[330:720])
