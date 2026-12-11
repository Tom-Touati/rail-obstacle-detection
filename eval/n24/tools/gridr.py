import sys; sys.path.insert(0,'../n24_work/exp_n24'); from data import *
G=Ride('rideall'); T=[]
for s0 in map(float,sys.argv[2:]):
    k=int(np.argmin(abs(G.odo-s0))); v=G.view(k); im=cv2.imread(G.path(k))
    for S in np.arange(np.ceil((s0+30)/10)*10,s0+130,10):
        z=S-G.odo[k]; y=int(v['vh']+v['F']/z); c=float(v['line'](np.array([z]))[0]); w=.8*v['f']/z; cv2.line(im,(int(c-w),y),(int(c+w),y),(0,255,255),1); cv2.putText(im,str(int(S)),(int(c+w)+6,y+6),0,.6,(0,0,255),2)
    T.append(cv2.resize(im[380:720,300:1000],(1050,510)))
cv2.imwrite(sys.argv[1],np.vstack(T))
