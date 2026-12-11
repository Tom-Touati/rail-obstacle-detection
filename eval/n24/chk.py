import sys; from data import *; from ana import truth
for r in sys.argv[1:]:
    G=Goerl(r); T=truth(G); s=T.get('_spread')
    if s is not None:
        z=np.array([a-G.odo[int(k)] for a,_,k in s]); print(r,'h %.2f'%G.h,T['person lying'],'S by frame',[(int(k),round(a,1),round(l,1),round(q,1)) for (a,l,k),q in list(zip(s,z))[::4]])
