import sys; sys.path.insert(0,'C:/Users/tomto/workspaces/n24_work/exp_n24'); from data import *
T=[]
for a in sys.argv[2:]:
    r,ks=a.split(':'); G=Goerl(r)
    for k in ks.split(','):
        k=int(k); v=G.view(k); im=cv2.imread(G.path(k))
        for z in (5,7,9,12,16,21,28):
            y=int(v['vh']+v['F']/z); c=float(v['line'](np.array([z]))[0]); w=.8*v['f']/z; cv2.line(im,(int(c-w),y),(int(c+w),y),(0,255,255),2); cv2.putText(im,str(z),(int(c+w)+6,y+6),0,.8,(0,0,255),2)
        im=im[120:720,240:1060]; cv2.putText(im,f'{r} #{k}',(6,50),0,1.6,(0,0,255),4); T.append(cv2.resize(im,(464,340)))
while len(T)%5: T.append(np.zeros_like(T[0]))
cv2.imwrite(sys.argv[1],np.vstack([np.hstack(T[i:i+5]) for i in range(0,len(T),5)]))
